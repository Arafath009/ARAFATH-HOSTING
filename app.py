import os, re, shutil, zipfile, threading, subprocess, secrets, pty, shlex, signal, base64, time
from pathlib import Path
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template_string, flash
from flask_socketio import SocketIO, emit

ROOT = Path(__file__).resolve().parent
SERVERS = ROOT / 'servers'
SERVERS.mkdir(exist_ok=True)
PORT = int(os.environ.get('PORT', os.environ.get('SERVER_PORT', '8080')))
USERNAME = os.environ.get('DASHBOARD_USER', 'admin')
PASSWORD = os.environ.get('DASHBOARD_PASSWORD', 'Arafath@12')
SECRET = os.environ.get('SECRET_KEY', secrets.token_urlsafe(48))
MAX_UPLOAD = 100 * 1024 * 1024
MAX_UNPACKED = 300 * 1024 * 1024
MAX_FILES = 5000

app = Flask(__name__)
app.secret_key = SECRET
app.config['MAX_CONTENT_LENGTH'] = MAX_UPLOAD
socketio = SocketIO(app, async_mode='threading', cors_allowed_origins=[])
server_shells = {}  # One persistent PTY shell per workspace; browser sockets only attach/detach.
sid_servers = {}
terminal_lock = threading.RLock()

def safe_name(value):
    value = re.sub(r'[^A-Za-z0-9_-]', '-', (value or '').strip())[:48].strip('-_')
    return value or 'server'

def server_dir(name):
    root = SERVERS.resolve()
    p = (SERVERS / safe_name(name)).resolve()
    if root not in p.parents:
        raise ValueError('Invalid server path')
    return p

def inside(root, rel):
    target = (root / rel).resolve()
    if target != root.resolve() and root.resolve() not in target.parents:
        raise ValueError('Path outside server blocked')
    return target

def extract_archive(archive_path, destination):
    total = count = 0
    with zipfile.ZipFile(archive_path) as zf:
        for info in zf.infolist():
            count += 1
            total += info.file_size
            if count > MAX_FILES or total > MAX_UNPACKED:
                raise ValueError('ZIP exceeds the extraction limits (5,000 files / 300 MB).')
            rel = info.filename.replace('\\', '/')
            if not rel or rel.startswith('/') or re.match(r'^[A-Za-z]:', rel):
                raise ValueError('Unsafe ZIP path blocked.')
            target = inside(destination, rel)
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('Symbolic links inside ZIP files are not allowed.')
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, open(target, 'wb') as out:
                    shutil.copyfileobj(src, out)

def auth_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get('authenticated'):
            return redirect(url_for('login'))
        return fn(*args, **kwargs)
    return wrapper

def list_python_files(folder):
    found = []
    for p in folder.rglob('*.py'):
        if any(part in {'.venv', 'venv', '__pycache__', '.git'} for part in p.parts):
            continue
        found.append(str(p.relative_to(folder)))
    return sorted(found)[:1000]

def list_files(folder):
    items = []
    for p in sorted(folder.rglob('*'), key=lambda x: str(x.relative_to(folder)).lower()):
        if p.is_file() and not any(part in {'.venv', 'venv', '__pycache__', '.git'} for part in p.parts):
            items.append({'path': str(p.relative_to(folder)), 'is_zip': p.suffix.lower() == '.zip', 'size': p.stat().st_size})
    return items[:5000]

def shell_reader(name, fd):
    output_buffer = ''
    while True:
        try:
            data = os.read(fd, 4096)
            if not data:
                break
            decoded = data.decode('utf-8', errors='replace')
            output_buffer = (output_buffer + decoded)[-8192:]
            with terminal_lock:
                item = server_shells.get(name)
                if not item:
                    break
                item['history'] = (item.get('history', '') + decoded)[-50000:]
                marker = item.get('done_marker')
                if marker and marker in output_buffer:
                    item['running'] = False
                    item['done_marker'] = None
                clients = list(item['clients'])
            for sid in clients:
                socketio.emit('terminal_output', {'text': decoded}, to=sid)
            if marker and marker in output_buffer:
                output_buffer = ''
                for sid in clients:
                    socketio.emit('server_status', {'status': 'stopped'}, to=sid)
        except OSError:
            break
        except Exception:
            break
    with terminal_lock:
        item = server_shells.get(name)
        if item and item['fd'] == fd:
            item['running'] = False
            item['alive'] = False


def get_server_shell(name, folder):
    with terminal_lock:
        existing = server_shells.get(name)
        if existing and existing['proc'].poll() is None:
            return existing
        master, slave = pty.openpty()
        env = os.environ.copy()
        env['TERM'] = 'xterm-256color'
        env['PYTHONUNBUFFERED'] = '1'
        proc = subprocess.Popen(
            ['/bin/bash', '--noprofile', '--norc', '-i'],
            cwd=str(folder), stdin=slave, stdout=slave, stderr=slave,
            close_fds=True, start_new_session=True, env=env
        )
        os.close(slave)
        item = {'proc': proc, 'fd': master, 'clients': set(), 'running': False,
                'alive': True, 'selected': None, 'done_marker': None, 'history': ''}
        server_shells[name] = item
        socketio.start_background_task(shell_reader, name, master)
        return item


def stop_server_process(name):
    with terminal_lock:
        item = server_shells.get(name)
        if not item:
            return False
        if item['proc'].poll() is not None:
            item['running'] = False
            return False
        try:
            os.write(item['fd'], b'\x03')
            item['running'] = False
            item['done_marker'] = None
            return True
        except OSError:
            try:
                os.killpg(item['proc'].pid, signal.SIGTERM)
            except Exception:
                pass
            item['running'] = False
            return False


def close_server_shell(name):
    with terminal_lock:
        item = server_shells.pop(name, None)
    if item:
        try: os.killpg(item['proc'].pid, signal.SIGTERM)
        except Exception: pass
        try: os.close(item['fd'])
        except OSError: pass


def server_status(name):
    with terminal_lock:
        item = server_shells.get(name)
        if not item or item['proc'].poll() is not None:
            return 'stopped'
        return 'running' if item.get('running') else 'stopped'

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form.get('username') == USERNAME and request.form.get('password') == PASSWORD:
            session.clear(); session['authenticated'] = True; session.permanent = True
            return redirect(url_for('home'))
        flash('Incorrect username or password.')
    return render_template_string(LOGIN_PAGE)

@app.route('/logout')
def logout():
    session.clear(); return redirect(url_for('login'))

@app.route('/')
@auth_required
def home():
    servers = []
    for folder in sorted(SERVERS.iterdir()):
        if folder.is_dir():
            files = list_files(folder)
            servers.append({'name': folder.name, 'files': len(files), 'python': len(list_python_files(folder)), 'status': server_status(folder.name)})
    return render_template_string(HOME_PAGE, servers=servers)

@app.route('/server/create', methods=['POST'])
@auth_required
def create_server():
    name = safe_name(request.form.get('name'))
    folder = server_dir(name)
    if folder.exists():
        flash('A server with that name already exists.')
    else:
        folder.mkdir(parents=True)
        flash(f'Server {name} created.')
    return redirect(url_for('home'))

@app.route('/server/<name>')
@auth_required
def server(name):
    name = safe_name(name); folder = server_dir(name)
    if not folder.is_dir(): return redirect(url_for('home'))
    return render_template_string(SERVER_PAGE, name=name, pyfiles=list_python_files(folder), files=list_files(folder), runtime_status=server_status(name))

@app.route('/server/<name>/upload', methods=['POST'])
@auth_required
def upload_files(name):
    folder = server_dir(safe_name(name))
    if not folder.is_dir(): return redirect(url_for('home'))
    uploads = request.files.getlist('files')
    saved = 0
    try:
        for item in uploads:
            if not item or not item.filename: continue
            filename = Path(item.filename.replace('\\', '/')).name
            if filename in {'', '.', '..'}: continue
            target = inside(folder, filename)
            if target.exists() and target.is_dir(): raise ValueError(f'{filename} is a folder.')
            target.parent.mkdir(parents=True, exist_ok=True)
            item.save(target); saved += 1
        flash(f'{saved} file(s) uploaded successfully.' if saved else 'Choose one or more files to upload.')
    except Exception as exc:
        flash('Upload failed: ' + str(exc))
    return redirect(url_for('server', name=safe_name(name)))

@app.route('/server/<name>/extract', methods=['POST'])
@auth_required
def extract_file(name):
    folder = server_dir(safe_name(name)); rel = request.form.get('path', '')
    try:
        archive = inside(folder, rel)
        if not archive.is_file() or archive.suffix.lower() != '.zip': raise ValueError('Select a ZIP file.')
        extract_archive(archive, folder)
        flash(f'Extracted {Path(rel).name}. Choose a Python file and press Start.')
    except Exception as exc: flash('Extract failed: ' + str(exc))
    return redirect(url_for('server', name=safe_name(name)))

@app.route('/server/<name>/delete-file', methods=['POST'])
@auth_required
def delete_file(name):
    folder = server_dir(safe_name(name)); rel = request.form.get('path', '')
    try:
        target = inside(folder, rel)
        if target == folder or not target.exists(): raise ValueError('File not found.')
        if target.is_dir(): shutil.rmtree(target)
        else: target.unlink()
        flash(f'Deleted {rel}.')
    except Exception as exc: flash('Delete failed: ' + str(exc))
    return redirect(url_for('server', name=safe_name(name)))

@app.route('/server/<name>/delete-server', methods=['POST'])
@auth_required
def delete_server(name):
    close_server_shell(safe_name(name))
    shutil.rmtree(server_dir(safe_name(name)), ignore_errors=True)
    flash(f'Server {safe_name(name)} deleted.')
    return redirect(url_for('home'))

@socketio.on('connect')
def socket_connect(auth_data=None):
    if not session.get('authenticated'):
        return False
    name = safe_name((auth_data or {}).get('server', ''))
    folder = server_dir(name)
    if not folder.is_dir():
        return False
    try:
        item = get_server_shell(name, folder)
        sid = request.sid
        with terminal_lock:
            item['clients'].add(sid)
            sid_servers[sid] = name
            running = item['running']
            selected = item.get('selected')
            history = item.get('history', '')
        if history:
            emit('terminal_output', {'text': history})
        emit('terminal_output', {'text': f'\r\nConnected to {name}. Persistent terminal attached.\r\n'})
        emit('server_status', {'status': 'running' if running else 'stopped', 'file': selected})
    except Exception as exc:
        emit('terminal_output', {'text': f'Could not attach terminal: {exc}\r\n'})


@socketio.on('terminal_input')
def terminal_input(data):
    with terminal_lock:
        name = sid_servers.get(request.sid)
        item = server_shells.get(name) if name else None
    if not item:
        return
    value = (data or {}).get('text', '')
    if isinstance(value, str):
        try:
            os.write(item['fd'], value.encode('utf-8', errors='ignore')[:8192])
        except OSError:
            emit('terminal_output', {'text': '\r\nTerminal input failed.\r\n'})


@socketio.on('server_start')
def server_start(data):
    with terminal_lock:
        name = sid_servers.get(request.sid)
        item = server_shells.get(name) if name else None
    if not name or not item:
        emit('terminal_output', {'text': '[Panel] Terminal is not connected.\r\n'})
        return
    folder = server_dir(name)
    filename = (data or {}).get('file', '')
    try:
        target = inside(folder, filename)
        if not target.is_file() or target.suffix.lower() != '.py':
            raise ValueError('Select a valid Python (.py) file.')
        if item['proc'].poll() is not None:
            raise ValueError('Terminal process is unavailable. Re-open this server.')
        if item.get('running'):
            emit('terminal_output', {'text': '[Panel] This server is already running. Stop it before starting another script.\r\n'})
            return
        rel = str(target.relative_to(folder))
        if (folder / 'requirements.txt').is_file():
            command = 'python -m pip install -r requirements.txt && python -u ' + shlex.quote(rel)
        else:
            command = 'python -u ' + shlex.quote(rel)
        marker = '__ARAFATH_DONE_' + secrets.token_hex(12) + '__'
        command += "; printf '\\n" + marker + "\\n'"
        encoded = base64.b64encode(command.encode()).decode()
        wrapped = "eval \"$(printf %s '" + encoded + "' | base64 -d)\"\n"
        with terminal_lock:
            item['running'] = True
            item['selected'] = rel
            item['done_marker'] = marker
        os.write(item['fd'], wrapped.encode())
        emit('terminal_output', {'text': f'\r\n[ARAFATH HOSTING] Starting {rel}. This process will stay active when you leave this page.\r\n'})
        emit('server_status', {'status': 'running', 'file': rel})
    except Exception as exc:
        emit('terminal_output', {'text': f'\r\n[Panel] {exc}\r\n'})


@socketio.on('server_stop')
def server_stop():
    with terminal_lock:
        name = sid_servers.get(request.sid)
        item = server_shells.get(name) if name else None
    if not name or not item:
        return
    if not item.get('running'):
        emit('terminal_output', {'text': '[Panel] This server is not running a selected script.\r\n'})
        emit('server_status', {'status': 'stopped'})
        return
    stop_server_process(name)
    emit('terminal_output', {'text': '\r\n[ARAFATH HOSTING] Stop requested. Sending Ctrl+C to this server only...\r\n'})


@socketio.on('disconnect')
def socket_disconnect():
    with terminal_lock:
        name = sid_servers.pop(request.sid, None)
        item = server_shells.get(name) if name else None
        if item:
            item['clients'].discard(request.sid)
    # Deliberately do not terminate the server shell or its running script.

LOGIN_PAGE = r'''<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>ARAFATH HOSTING SITE · Login</title><style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#07090d;color:#f3f4f6;font:14px Inter,Arial}.card{width:min(390px,92vw);padding:30px;background:#101318;border:1px solid #252a32;border-radius:15px;box-shadow:0 24px 70px #0009}.brand{font-weight:800;letter-spacing:.4px;font-size:20px}.brand i{color:#9ce65b;font-style:normal}.sub,.muted{color:#8b929e}.field{width:100%;padding:13px;margin:8px 0;border-radius:8px;border:1px solid #303641;background:#090c11;color:white}.btn{width:100%;padding:13px;margin-top:12px;border:0;border-radius:8px;background:#9ce65b;color:#111;font-weight:800;cursor:pointer}.err{color:#ff8585}
</style></head><body><div class="card"><div class="brand">ARAFATH <i>·</i> HOSTING SITE</div><h2>Welcome back</h2><p class="sub">Sign in to manage your servers.</p>{% for m in get_flashed_messages() %}<p class="err">{{m}}</p>{% endfor %}<form method="post"><input class="field" name="username" placeholder="Username" autocomplete="username" required><input class="field" name="password" type="password" placeholder="Password" autocomplete="current-password" required><button class="btn">Sign in</button></form></div></body></html>'''

HOME_PAGE = r'''<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>ARAFATH HOSTING SITE</title><style>
*{box-sizing:border-box}body{margin:0;background:#080a0e;color:#eceff3;font:14px Inter,system-ui,Arial}.top{height:62px;border-bottom:1px solid #242932;background:#0c0f14;display:flex;align-items:center;padding:0 max(18px,calc((100% - 1100px)/2));gap:12px}.logo{font-weight:850;letter-spacing:.5px}.logo b{color:#9ce65b}.right{margin-left:auto;color:#aab1bc;text-decoration:none}main{max-width:1100px;margin:30px auto;padding:0 18px}.eyebrow{color:#9ce65b;font-size:11px;letter-spacing:1.6px;font-weight:700}.head{display:flex;align-items:end;justify-content:space-between;gap:15px;flex-wrap:wrap}.head h1{font-size:28px;margin:7px 0}.muted{color:#89919e}.card{background:#101319;border:1px solid #272d36;border-radius:12px;padding:18px;margin:16px 0}.card h3{font-size:14px;margin:0 0 13px}.formrow{display:flex;gap:9px;flex-wrap:wrap}.field{min-width:0;flex:1;padding:12px;border:1px solid #303741;border-radius:7px;background:#090c11;color:#fff}.btn{padding:11px 16px;border:0;border-radius:7px;background:#9ce65b;color:#111;font-weight:800;cursor:pointer}.server{display:flex;align-items:center;gap:14px;background:#101319;border:1px solid #272d36;border-radius:10px;padding:15px;margin:10px 0}.servericon{width:42px;height:42px;border-radius:9px;background:#1b2520;color:#9ce65b;display:grid;place-items:center;font-size:20px}.serverinfo{flex:1;min-width:0}.serverinfo strong{font-size:14px}.stats{font-size:12px;color:#89919e;margin-top:5px}.open{color:#9ce65b;text-decoration:none;font-weight:700}.msg{color:#9ce65b}.empty{padding:26px;text-align:center;border:1px dashed #333b46;border-radius:10px;color:#8b929e}@media(max-width:600px){main{margin:22px auto}.head h1{font-size:24px}.server{align-items:flex-start}.open{font-size:12px}}
</style></head><body><header class="top"><div class="logo">ARAFATH <b>HOSTING SITE</b></div><a class="right" href="/logout">Sign out ↗</a></header><main><div class="head"><div><div class="eyebrow">CONTROL PANEL / OVERVIEW</div><h1>All Servers</h1><div class="muted">View and manage every server. Running servers keep working while you switch workspaces.</div></div><span class="muted">{{servers|length}} SERVER(S)</span></div>{% for m in get_flashed_messages() %}<p class="msg">{{m}}</p>{% endfor %}<section class="card"><h3>＋ Create a new server</h3><form class="formrow" method="post" action="/server/create"><input class="field" name="name" placeholder="Server name (e.g. my-python-bot)" maxlength="48" required><button class="btn">Create server</button></form></section><h3 style="margin-top:28px">All servers</h3>{% for s in servers %}<section class="server"><div class="servericon">▣</div><div class="serverinfo"><strong>{{s.name}}</strong><div class="stats">{{s.files}} files · {{s.python}} Python scripts · <span style="color:{% if s.status == 'running' %}#9ce65b{% else %}#89919e{% endif %}">● {{s.status|upper}}</span></div></div><a class="open" href="/server/{{s.name}}">Manage →</a></section>{% else %}<div class="empty">No servers yet. Create your first server above.</div>{% endfor %}<p class="muted" style="font-size:11px;margin-top:25px">ARAFATH HOSTING SITE · Resources and process limits depend on your hosting provider.</p></main></body></html>'''

SERVER_PAGE = r'''<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no"><title>{{name}} · ARAFATH HOSTING SITE</title><script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script><link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/xterm@5.3.0/css/xterm.min.css"><script src="https://cdn.jsdelivr.net/npm/xterm@5.3.0/lib/xterm.min.js"></script><script src="https://cdn.jsdelivr.net/npm/xterm-addon-fit@0.8.0/lib/xterm-addon-fit.min.js"></script><style>
:root{--bg:#080a0e;--panel:#101319;--line:#272d36;--muted:#89919e;--lime:#9ce65b}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:#edf0f4;font:14px Inter,system-ui,Arial}.top{height:58px;background:#0c0f14;border-bottom:1px solid var(--line);display:flex;align-items:center;gap:14px;padding:0 18px;position:sticky;top:0;z-index:10}.top a{color:#aeb6c2;text-decoration:none}.top .back-link{display:inline-flex;align-items:center;justify-content:center;gap:6px;flex:0 0 auto;min-height:42px;padding:9px 12px;margin-left:-8px;border:1px solid #343b46;border-radius:9px;background:#171c24;color:#b9c2ce;font-size:13px;font-weight:700;white-space:nowrap;cursor:pointer;position:relative;z-index:20;pointer-events:auto;touch-action:manipulation}.top .back-link:active{background:#26303b;color:#9ce65b;transform:scale(.98)}.top strong{font-size:13px;min-width:0;overflow-wrap:anywhere}.status{margin-left:auto;color:var(--lime);font-size:10px;letter-spacing:1px}main{max-width:1100px;margin:auto;padding:20px 18px}.crumb{font-size:11px;color:var(--lime);letter-spacing:1.4px}.hero{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:18px}.hero h1{font-size:25px;margin:6px 0}.muted{color:var(--muted);font-size:12px}.panel{background:var(--panel);border:1px solid var(--line);border-radius:11px;padding:16px;margin:13px 0}.panelhead{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:14px}.panelhead h3{font-size:14px;margin:0}.pill{font-size:10px;padding:5px 8px;border-radius:20px;background:#1d2b1b;color:var(--lime);letter-spacing:.5px}.tabs{display:flex;gap:7px;border-bottom:1px solid var(--line);padding-bottom:10px;margin-bottom:14px}.tab{background:transparent;border:1px solid transparent;color:#aab2be;padding:9px 14px;border-radius:7px;cursor:pointer}.tab.active{background:#1a2119;color:var(--lime);border-color:#35452c}.view{display:none}.view.active{display:block}input,select{padding:10px 11px;border-radius:7px;border:1px solid #343b46;background:#090c11;color:#edf0f4;font-size:13px}.btn{padding:10px 14px;border-radius:7px;border:0;background:var(--lime);color:#111;font-size:12px;font-weight:800;cursor:pointer}.btn.secondary{background:#242a33;color:#e9edf2;border:1px solid #343b46}.btn.danger{background:#422326;color:#ffaaaa}.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.row select{min-width:180px;flex:1}.msg{color:var(--lime);font-size:12px}.filelist{display:grid;gap:7px}.filerow{display:flex;align-items:center;gap:10px;padding:10px;border:1px solid #292f39;background:#0b0e13;border-radius:8px;min-width:0}.fileicon{width:34px;height:34px;border-radius:7px;background:#1a2029;color:var(--lime);display:grid;place-items:center;flex-shrink:0;font-weight:800;font-size:12px}.filemeta{flex:1;min-width:0}.filename{font-size:12px;overflow-wrap:anywhere}.filesize{font-size:10px;color:var(--muted);margin-top:4px}.actions{position:relative;flex-shrink:0}details.actions>summary{list-style:none;display:grid;place-items:center;width:36px;height:36px;border:1px solid #343b46;background:#171c24;border-radius:7px;cursor:pointer;font-size:21px;color:#e4e8ee;user-select:none}details.actions>summary::-webkit-details-marker{display:none}.dropdown{position:absolute;right:0;top:41px;z-index:30;min-width:150px;padding:5px;background:#171c24;border:1px solid #3a424e;border-radius:8px;box-shadow:0 12px 30px #000c}.dropdown form{margin:0}.dropdown button{display:block;width:100%;padding:10px;text-align:left;background:transparent;border:0;border-radius:5px;color:#e8edf3;font-size:12px;cursor:pointer}.dropdown button:hover{background:#29313c}.dropdown .del{color:#ff9b9b}.uploadbox{padding:14px;border:1px dashed #39414c;border-radius:9px;margin-bottom:13px}.empty{padding:22px;text-align:center;color:var(--muted);border:1px dashed #343b46;border-radius:8px}#terminal-wrap{background:#020305;border:1px solid #343b46;border-radius:9px;overflow:hidden}.termbar{height:34px;background:#171c24;color:#aeb6c2;display:flex;align-items:center;justify-content:space-between;padding:0 10px;font-size:10px}#terminal{height:54vh;min-height:290px;padding:6px}.term-actions{display:flex;gap:7px;flex-wrap:wrap;margin-top:9px}.term-actions .btn{background:#252c35;color:#e6eaf0;border:1px solid #363e49;padding:8px 10px}.dangerzone{display:flex;justify-content:flex-end;margin-top:18px}@media(max-width:600px){main{padding:13px 10px}.panel{padding:12px}.hero h1{font-size:22px}#terminal{height:48vh;min-height:260px}.row select{min-width:0}}
</style></head><body><header class="top"><a class="back-link" href="{{ url_for('home') }}" role="button" aria-label="Back to all servers" onclick="window.location.assign('/');return false;">‹ <span>All Servers</span></a><strong>ARAFATH HOSTING / {{name}}</strong><span class="status">● WORKSPACE</span></header><main><section class="hero"><div><div class="crumb">SERVER WORKSPACE / PYTHON</div><h1>{{name}}</h1><div class="muted">Manage your runtime and project files.</div></div><span class="pill">READY</span></section>{% for m in get_flashed_messages() %}<p class="msg">{{m}}</p>{% endfor %}<div class="tabs"><button class="tab active" data-tab="terminal-view" onclick="showTab(this)">⌁ Terminal</button><button class="tab" data-tab="files-view" onclick="showTab(this)">▤ Files <span style="color:#9ce65b">{{files|length}}</span></button></div><section id="terminal-view" class="view active"><div class="panel"><div class="panelhead"><h3>Python runtime</h3><span class="pill">AUTO INSTALL</span></div><div class="row"><select id="pyfile" {% if not pyfiles %}disabled{% endif %}>{% for f in pyfiles %}<option value="{{f}}">{{f}}</option>{% endfor %}</select><button class="btn" onclick="runSelected()" {% if not pyfiles %}disabled{% endif %}>▶ Start</button><button class="btn danger" onclick="stopSelected()">■ Stop</button><span id="conn" class="muted">CONNECTING</span><span id="runtime-status" class="pill">{{runtime_status|upper}}</span></div><p class="muted">Select a Python entry file and press Start. Dependencies install automatically. This server keeps running when you switch to another server or leave the page. Use Stop to stop only this server. The terminal accepts input() responses.</p></div><div class="panel"><div class="panelhead"><h3>Live terminal</h3><span class="pill">PERSISTENT INTERACTIVE TERMINAL</span></div><div id="terminal-wrap"><div class="termbar"><span>bash · {{name}}</span><span>SESSION LOG RETAINED</span></div><div id="terminal"></div></div><div class="term-actions"><button class="btn" onclick="sendControl('c')">CTRL + C</button><button class="btn" onclick="sendControl('l')">CTRL + L</button><button class="btn" onclick="sendText('clear\r')">Clear</button><button class="btn" onclick="sendText('exit\r')">Exit shell</button></div><p class="muted">Tap terminal to type commands. Enter submits; arrow keys show command history. Python input() works here.</p></div></section><section id="files-view" class="view"><div class="panel"><div class="panelhead"><h3>Upload files</h3><span class="pill">MULTI-FILE</span></div><form class="uploadbox" method="post" action="/server/{{name}}/upload" enctype="multipart/form-data"><div class="row"><input type="file" name="files" multiple required style="flex:1;min-width:190px"><button class="btn">Upload selected</button></div><p class="muted">Upload ZIP archives, Python scripts, TXT, JSON, configuration files and other file types.</p></form><div class="panelhead"><h3>File manager</h3><span class="muted">{{files|length}} FILE(S)</span></div><div class="filelist">{% for f in files %}<div class="filerow"><div class="fileicon">{% if f.is_zip %}ZIP{% elif f.path.endswith('.py') %}PY{% elif f.path.endswith('.txt') %}TXT{% else %}FILE{% endif %}</div><div class="filemeta"><div class="filename">{{f.path}}</div><div class="filesize">{{(f.size / 1024)|round(1)}} KB{% if f.is_zip %} · ZIP ARCHIVE{% endif %}</div></div><details class="actions"><summary aria-label="File actions">⋮</summary><div class="dropdown">{% if f.is_zip %}<form method="post" action="/server/{{name}}/extract"><input type="hidden" name="path" value="{{f.path}}"><button type="submit">⇩ Extract ZIP</button></form>{% endif %}<form method="post" action="/server/{{name}}/delete-file" onsubmit="return confirm('Delete this file?')"><input type="hidden" name="path" value="{{f.path}}"><button class="del" type="submit">⌫ Delete file</button></form></div></details></div>{% else %}<div class="empty">No files uploaded yet. Choose files above to get started.</div>{% endfor %}</div></div></section><div class="dangerzone"><form method="post" action="/server/{{name}}/delete-server" onsubmit="return confirm('Permanently delete this server and all its files?')"><button class="btn danger">Delete server</button></form></div></main><script>
function showTab(btn){document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));document.querySelectorAll('.view').forEach(x=>x.classList.remove('active'));btn.classList.add('active');document.getElementById(btn.dataset.tab).classList.add('active');if(btn.dataset.tab==='terminal-view')setTimeout(()=>{try{fitAddon.fit();term.focus()}catch(e){}},80)}
document.addEventListener('click',e=>{document.querySelectorAll('details.actions[open]').forEach(d=>{if(!d.contains(e.target))d.removeAttribute('open')})});
const socket=io({auth:{server:{{name|tojson}}}});const term=new Terminal({cursorBlink:true,convertEol:true,scrollback:5000,fontFamily:'ui-monospace,Menlo,monospace',fontSize:13,theme:{background:'#020305',foreground:'#d9e0e8',cursor:'#9ce65b',selectionBackground:'#384a32'}});const fitAddon=new FitAddon.FitAddon();term.loadAddon(fitAddon);term.open(document.getElementById('terminal'));function fit(){try{fitAddon.fit()}catch(e){}}setTimeout(fit,150);window.addEventListener('resize',()=>setTimeout(fit,100));socket.on('connect',()=>{document.getElementById('conn').textContent='CONNECTED';term.focus()});socket.on('disconnect',()=>{document.getElementById('conn').textContent='DISCONNECTED'});socket.on('terminal_output',d=>term.write(d.text||''));socket.on('server_status',d=>{const el=document.getElementById('runtime-status');if(el)el.textContent=(d.status||'online').toUpperCase();if(d.file){const f=document.getElementById('pyfile');if(f)f.value=d.file}});term.onData(data=>socket.emit('terminal_input',{text:data}));function sendText(text){socket.emit('terminal_input',{text});term.focus()}function sendControl(key){sendText(key==='c'?'\x03':'\x0c')}function runSelected(){const f=document.getElementById('pyfile');if(f.value){socket.emit('server_start',{file:f.value});term.focus()}}function stopSelected(){socket.emit('server_stop');term.focus()}term.write('Connecting to ARAFATH HOSTING terminal…\r\n');
</script></body></html>'''

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=PORT, allow_unsafe_werkzeug=True)
