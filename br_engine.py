# -*- coding: utf-8 -*-
# ==============================================================================
#  OB56 ARAFATH GLORY BOT — Battle Royale Core Engine
#  Developer & Owner: Arafath (Dev Arafath)
#
#  [WARNING / সতর্কবার্তা]
#  This software and source code are exclusively developed & owned by Dev ARAFATH.
#  Unauthorized copying, stealing, or rebranding under another name/credit
#  is strictly prohibited. Strict legal & technical action will be taken
#  against anyone caught stealing or misusing these files.
# ==============================================================================

import sys, asyncio, httpx, random, json, socket, struct, time, os, uuid, threading, multiprocessing, queue, atexit
import itertools, secrets, traceback, base64, collections, math
import requests, hmac, string, hashlib
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any

_IS_TERMUX = ('com.termux' in os.environ.get('PREFIX', '')) or os.path.exists('/data/data/com.termux') or hasattr(sys, 'getandroidapilevel')
_IS_CLOUD = bool(os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('RAILWAY_PROJECT_ID') or os.environ.get('RAILWAY_SERVICE_ID') or os.environ.get('RENDER') or os.environ.get('FLY_APP_NAME'))

def _detect_low_mem() -> bool:
    try:
        if os.path.exists('/proc/meminfo'):
            with open('/proc/meminfo', 'r', encoding='utf-8', errors='ignore') as _mf:
                for _ml in _mf:
                    if _ml.startswith('MemTotal:'):
                        _kb = int(_ml.split()[1])
                        return _kb < 1200 * 1024
    except Exception:
        pass
    return False

_IS_LOW_MEM = _detect_low_mem()

if sys.platform == 'win32':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
else:
    try:
        import resource
        _soft_fd, _hard_fd = resource.getrlimit(resource.RLIMIT_NOFILE)
        _target_fd = min(65535, _hard_fd) if _hard_fd and _hard_fd > 0 else 65535
        if _soft_fd < _target_fd:
            resource.setrlimit(resource.RLIMIT_NOFILE, (_target_fd, _hard_fd))
    except Exception:
        pass
    if not _IS_TERMUX:
        try:
            import uvloop
            if 'uvloop' not in type(asyncio.get_event_loop_policy()).__module__:
                uvloop.install()
        except Exception:
            pass

import warnings
warnings.filterwarnings('ignore')
try:
    import urllib3
    urllib3.disable_warnings()
except Exception:
    pass

from google_play_scraper import app as play_scraper
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from protobuf_decoder.protobuf_decoder import Parser
from message_ids import MESSAGE_ID_TO_NAME
import thunderFF_pb2
try:
    import reqClan_pb2
    _CLAN_PB_AVAILABLE = True
except Exception:
    _CLAN_PB_AVAILABLE = False

class _StubState:

    def __init__(self):
        self.accounts = {}
        self.account_workers = {}
        self.account_credentials = {}
        self.refresh_callbacks = {}
        self.auth_to_game_id = {}
        self.game_to_auth_id = {}
        self.logs = []

    def log(self, *a, **k):
        pass

    def register_account(self, **k):
        pass

    def update_status(self, *a, **k):
        pass

    def update_exp(self, *a, **k):
        pass

    def increment_match(self, *a, **k):
        pass

    def increment_match_started(self, *a, **k):
        pass

    def is_paused(self, *a):
        return False

    def toggle_pause(self, *a):
        return False

    def register_writer(self, *a, **k):
        pass

    def unregister_writer(self, *a, **k):
        pass

    def close_writers_for_account(self, *a, **k):
        pass

bot_state = _StubState()

def set_bot_state(state):
    global bot_state
    bot_state = state

async def start_web_dashboard(*a, **k):
    return None

HEX_KEY = '2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3'
API_KEY = HEX_KEY.encode()
REGION_LANG = {'ME': 'ar', 'IND': 'hi', 'ID': 'id', 'VN': 'vi', 'TH': 'th', 'BD': 'bn', 'PK': 'ur', 'TW': 'zh', 'RU': 'ru', 'CIS': 'ru', 'SAC': 'es', 'BR': 'pt', 'NA': 'es', 'SG': 'en', 'US': 'es', 'EU': 'de', 'EUROPE': 'de', 'LK': 'en'}

_REGIONAL_IPS: Dict[str, List[str]] = {
    'BD': ['103.145.210.140', '103.191.178.178', '103.191.179.228', '103.205.180.12', '103.108.144.50'],
    'IND': ['103.212.144.10', '49.36.128.45', '106.51.72.18', '117.211.89.20'],
    'ME': ['178.130.120.15', '82.167.12.33', '212.100.220.14', '185.125.190.22'],
    'SG': ['103.252.112.5', '118.189.15.22', '165.225.112.44'],
    'ID': ['103.10.66.12', '180.252.88.19', '114.124.200.55'],
    'PK': ['110.37.224.15', '182.185.120.25', '39.42.110.18', '119.155.88.42'],
    'VN': ['113.161.72.18', '14.161.24.55', '171.244.18.90'],
    'TH': ['110.168.42.19', '171.96.178.44', '58.11.45.80'],
    'TW': ['114.32.45.18', '61.220.112.40'],
    'LK': ['112.134.88.15', '124.43.12.77'],
    'BR': ['177.67.80.12', '187.115.44.90', '200.147.67.142', '191.252.110.18'],
    'NA': ['172.56.21.44', '104.192.80.15', '74.125.140.22', '99.180.42.11'],
    'US': ['172.56.21.44', '104.192.80.15', '74.125.140.22', '99.180.42.11'],
    'SAC': ['181.46.120.15', '190.192.88.40', '200.75.112.18'],
    'EUROPE': ['185.60.112.15', '88.198.24.110', '195.82.146.22', '176.59.40.18'],
    'EU': ['185.60.112.15', '88.198.24.110', '195.82.146.22'],
    'CIS': ['95.165.40.18', '178.176.72.44'],
    'RU': ['95.165.40.18', '178.176.72.44'],
}

_REGIONAL_AREAS: Dict[str, List[Tuple[str, str]]] = {
    'BD': [('Dhaka', 'A'), ('Chittagong', 'B'), ('Rajshahi', 'C'), ('Sylhet', 'E'), ('Khulna', 'D')],
    'IND': [('Mumbai', 'A'), ('Delhi', 'B'), ('Bangalore', 'C'), ('Kolkata', 'D')],
    'ME': [('Riyadh', 'A'), ('Dubai', 'B'), ('Jeddah', 'C'), ('Cairo', 'D')],
    'SG': [('Singapore', 'A')],
    'ID': [('Jakarta', 'A'), ('Surabaya', 'B'), ('Bandung', 'C')],
    'PK': [('Karachi', 'A'), ('Lahore', 'B'), ('Islamabad', 'C')],
    'VN': [('Hanoi', 'A'), ('Ho Chi Minh', 'B')],
    'TH': [('Bangkok', 'A'), ('Chiang Mai', 'B')],
    'TW': [('Taipei', 'A')],
    'LK': [('Colombo', 'A')],
    'BR': [('Sao Paulo', 'SP'), ('Rio de Janeiro', 'RJ')],
    'NA': [('New York', 'NY'), ('Dallas', 'TX'), ('Los Angeles', 'CA')],
    'US': [('New York', 'NY'), ('Dallas', 'TX'), ('Los Angeles', 'CA')],
    'SAC': [('Buenos Aires', 'BA'), ('Santiago', 'RM')],
    'EUROPE': [('Frankfurt', 'HE'), ('Amsterdam', 'NH'), ('Paris', 'IDF')],
    'EU': [('Frankfurt', 'HE'), ('Amsterdam', 'NH')],
    'CIS': [('Moscow', 'MOW')],
    'RU': [('Moscow', 'MOW')],
}

def _canonical_region(region: Optional[str]) -> str:
    r = str(region or 'BD').strip().upper()
    return 'EUROPE' if r == 'EU' else (r or 'BD')

def _get_regional_ip(region: Optional[str]) -> str:
    r = _canonical_region(region)
    return random.choice(_REGIONAL_IPS.get(r, _REGIONAL_IPS['BD']))

WEB_HOST = '0.0.0.0'
WEB_PORT = 20333
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(CURRENT_DIR, 'accounts.json')
TOKEN_CACHE_FILE = os.path.join(CURRENT_DIR, 'token_cache.json')
DEVICES_FILE = os.path.join(CURRENT_DIR, 'devices.json')
CLAN_STATE_FILE = os.path.join(CURRENT_DIR, 'clan_state.json')
GLORY_FILE = os.path.join(CURRENT_DIR, 'glory.json')
TEAMS_DIR = os.path.join(CURRENT_DIR, 'teams')
TOKEN_CACHE_TTL = 21600
START_MATCH_INTERVAL = 0.015
NEW_MATCH_DELAY = 6.0
MAX_CONCURRENT_MATCHES = 0
ENABLE_UDP_SHARDING = False if (_IS_TERMUX or _IS_LOW_MEM) else True
UDP_SHARD_WORKERS = 2 if _IS_CLOUD else min(6, max(2, os.cpu_count() or 4))
MAX_MATCH_DURATION = 2400
MATCH_IDLE_TIMEOUT = 60.0
MATCH_GAME_IDLE_TIMEOUT = 90.0
EXP_REFRESH_INTERVAL = 30.0
EXP_REFRESH_AFTER_MATCH_DELAY = 4.0
MAX_CONSECUTIVE_PARSE_FAILURES = 5
NON_MATCH_RECONNECT_DELAY = 0.05
BR_MODE_ID = 1
BR_MAP_ID = 1
ANTI_AFK_MIN_INTERVAL = 1.8
ANTI_AFK_MAX_INTERVAL = 3.5
MATCH_SEARCH_TIMEOUT = 45.0
MATCH_WATCHDOG_CHECK = 10.0
REGION_ROTATION_LIST = ['ID', 'SG', 'TH', 'MY', 'VN', 'PH']
REGION_ROTATE_EVERY_N = 2
MAX_SEARCH_ATTEMPTS = 12
SAFE_PLAY_MODE = True
BYPASS_TIMING_JITTER = True
BYPASS_PACKET_JITTER = True
BYPASS_HELLO_DELAY = True
BYPASS_KA_JITTER = True
ENABLE_SPEED_MOVEMENT = False
MOVEMENT_SPEED_MIN = 1.0
MOVEMENT_SPEED_MAX = 1.4
MOVEMENT_PATTERN = 'circle'
MOVEMENT_TICK_MS = 240
MOVEMENT_RADIUS = 180
MOVEMENT_UPDATE_SPEED_EVERY = 4.0
MOVEMENT_STATE_IDLE_CHANCE = 0.1
MOVEMENT_STATE_WALK_CHANCE = 0.28
MOVEMENT_STATE_RUN_CHANCE = 0.32
MOVEMENT_STATE_SPRINT_CHANCE = 0.1
MOVEMENT_STATE_JUMP_CHANCE = 0.08
MOVEMENT_STATE_CROUCH_CHANCE = 0.06
MOVEMENT_STATE_PRONE_CHANCE = 0.06
ENABLE_HTTP_PING = True
PING_INTERVAL = 20.0
PING_TIMEOUT = 8.0
PING_URL = 'https://loginbp.ppmainecoonghj.com/Ping'
PING_REAL_IP = '103.109.214.211'
FALLBACK_UID = ''
FALLBACK_PASSWORD = ''
TEAM_MODE = True
TEAM_SIZE = 4
TEAM_BOTS = 4
USER_GAME_UID = ''
CLAN_ID = ''
AUTO_JOIN_CLAN = False
TEAM_PEER_WAIT_TIMEOUT = 10.0
TEAM_CREATE_WAIT = 0.03
TEAM_INVITE_CYCLE_WAIT = 0.06
TEAM_INVITE_MAX_TIME = 30.0
TEAM_HEARTBEAT_INTERVAL = 0.8
TEAM_IDLE_ITERS_TEAM = 340
TEAM_MEMBER_START_DELAY = 0.02
TEAM_FINAL_WAIT = 0.02
TEAM_READY_DELAY = 0.01
_accept_friend_request = True
DEBUG_TEAM_PACKETS = False

def bypass_jitter(base, spread=0.35):
    if not (SAFE_PLAY_MODE and BYPASS_TIMING_JITTER):
        return base
    return max(0.02, base + random.uniform(-spread, spread))

def bypass_packet_jitter(base, spread_ratio=0.35):
    if not (SAFE_PLAY_MODE and BYPASS_PACKET_JITTER):
        return base
    return max(0.05, base + random.uniform(-base * spread_ratio, base * spread_ratio))

def bypass_hello_delay():
    if not (SAFE_PLAY_MODE and BYPASS_HELLO_DELAY):
        return 0.0
    return random.uniform(0.005, 0.02)

def bypass_ka_jitter(base=3.0):
    if not (SAFE_PLAY_MODE and BYPASS_KA_JITTER):
        return base
    return max(2.0, base + random.uniform(-0.5, 0.8))

def bypass_human_reconnect_delay(attempt):
    if not (SAFE_PLAY_MODE and BYPASS_TIMING_JITTER):
        return min(attempt * 0.15, 0.5)
    return max(0.05, min(attempt * 0.15, 0.5) + random.uniform(-0.04, 0.08))

GEN_uVer = '2018.4.12f1'
GEN_GameVer = '1.135.3'
GEN_ReleaseVer = 'OB56'
GEN_UaUnity = f'UnityPlayer/{GEN_uVer} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)'
GEN_Hkey = '2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3'
GEN_Akey = GEN_Hkey.encode()
GEN_SharedCookie = 'datadome=nmP601L~4DvFBNemgIhE2d3Y~tR68_GHUaV8WhUdKLhjg74S_YsRWpOCnYL8cNtz58Olr_SEm1GSttQImpJO1j15k2AGGY~bFDp0hfrk6p0Dv_JZSGXJUGhhY_QsQ~5H'
GEN_UserAgents = ['GarenaMSDK/4.0.44(samsung SM-E135F;Android 14;bn;BD;app 1.135.3 2019121489;)', 'GarenaMSDK/4.0.44(Samsung SM-E135F;Android 14;en;BD;app 1.135.3 2019121489;)']
GEN_GgreBlob = bytes.fromhex('47475245010101006d020000b260ee08e1f86b4c57f9c70f86bba26ed5d1436bcf52e142db3249d905eded757764991ca31a8373cdd26eab91b80f3f1f6f262f4f10b895d7b6937ddba30a27197453890e9da49373f736c679b8254e2f8e1623e91084a5fdd5374fe478ff99e010834553fddeb0bec4018d142e49df9bb236675b67e852f92a43586f7a7d4d0d7a197a1d4da32714dab4d069ad53214e2c33b3877420a12459738c4c619cbd815fa878bbd104776bb3e1ac7818d5397b04a666ac57f682763ff2df31bc2f846ddc7904f3dce1bda0c4b01f9698e9166f98c84f92640abe3f6317834a42e5c12573b46842c1a6ea8fe6ca9c006dca48a2087e1f983dfb5692771e4a0b15b337ad669b1d08b40862b176bace5331b49a767375b1a8469012aa70a67b55fe71b72478201d0b3ac7269c064c960361e92ee7ba8a42cc6b582bf9b965fb388fa9172ad44c4b073ac23c02080a6bcd106b691ffdf4c7cf71e42f2063fcf196e9bddc5e85be1fe5048eb1b31b460efbb46d76195eef9904c4cba326f2e17ff51fec17dd965aa06dadd4ab07d6966e4a7c38e8afd66dfde56c872bb87516a8f7313c797e4d80e5ad4a5f7afad95c1e0449254adae052e71a3fb98399f93ab30848e0d23252dd45e6fd41bc5fa7303dfb846a8fd713a0032a0b0ae96dfba1bbe41d20abd8099e2cb7fccc329d25bd153029139ef05d090a5093ea557693c0a8d491395b8a23ca844b3887dd5dfc29ac06f4b9be87883a793211b973465e2644c4f5de02b8ab01571401203fc2740423826858cc6da0194c195d27aac4ec4b9d23d506c1501d06440aca3fc180926d75d4a004d3dff21eb4ea1e8c86e6c9627248eff953e1d192d5c8efc006a7e512388ef2ebdb72ee3ad42d719f28e8f994e12ebf4c79f2ffe3abd7408ccd2236a7b89b2606247a732c10c4')
GEN_LoginDataApi = 'http://148.113.25.200:2849/getlogindata'

def _gen_veraddr():
    r = httpx.get('https://version.ggwhitehawk.com/live/ver.php', params={'version': '1.135.1', 'lang': 'bn', 'device': 'android', 'channel': 'android', 'appstore': 'googleplay', 'region': 'BD', 'whitelist_version': '1.3.0', 'whitelist_sp_version': '1.0.0'}, timeout=15, verify=False)
    d = r.json()
    Ob = d['remote_version']
    Ver = d['latest_release_version']
    LoginBp = d['server_url'].replace('https://', '').replace('http://', '').rstrip('/')
    return (Ver, Ob, LoginBp)

GEN_NAME_PREFIX = 'ARAFATH_'

def _gen_name():
    chars = string.ascii_lowercase + string.digits
    return GEN_NAME_PREFIX + ''.join(random.choices(chars, k=4))

def _gen_pwd():
    return ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=64))

def _gen_sig(payload):
    return hmac.new(GEN_Akey, payload.encode(), hashlib.sha256).hexdigest()

def _gen_reg(app_ver):
    Pwd = _gen_pwd()
    UaStr = random.choice(GEN_UserAgents)
    Url = 'https://100067.connect.garena.com/api/v2/oauth/guest:register'
    Data = {'app_id': 100067, 'client_type': 2, 'password': Pwd, 'source': 2}
    Text = json.dumps(Data, separators=(',', ':'))
    Sig = _gen_sig(Text)
    Hdr = {'User-Agent': UaStr, 'Authorization': f'Signature {Sig}', 'Cookie': GEN_SharedCookie, 'Accept': 'application/json', 'Content-Type': 'application/json; charset=utf-8', 'Host': '100067.connect.garena.com', 'Connection': 'Keep-Alive', 'Accept-Encoding': 'gzip'}
    r = requests.post(Url, headers=Hdr, data=Text, verify=False, timeout=25)
    j = r.json()
    if 'data' in j and 'uid' in j['data']:
        return (j['data']['uid'], Pwd, Sig)
    raise Exception(f'Reg failed: {j}')

def _gen_accs(uid, pwd, app_ver):
    UaStr = random.choice(GEN_UserAgents)
    Url = 'https://100067.connect.garena.com/api/v2/oauth/guest/token:grant'
    Hdr = {'User-Agent': UaStr, 'Accept': 'application/json', 'Content-Type': 'application/json; charset=utf-8', 'Host': '100067.connect.garena.com', 'Connection': 'Keep-Alive', 'Accept-Encoding': 'gzip'}
    Prm = {'client_id': 100067, 'client_secret': GEN_Hkey, 'client_type': 2, 'device_id': '', 'password': pwd, 'response_type': 'token', 'uid': uid}
    payload = json.dumps(Prm, separators=(',', ':'))
    r = requests.post(Url, headers=Hdr, data=payload, verify=False, timeout=25)
    j = r.json()
    if 'data' in j and 'access_token' in j['data']:
        return (j['data']['access_token'], j['data']['open_id'])
    raise Exception(f'Token grant failed: {j}')

def _gen_crvr(n):
    if n < 0:
        return b''
    H = []
    while True:
        S = n & 127
        n >>= 7
        if n:
            S |= 128
        H.append(S)
        if not n:
            break
    return bytes(H)

def _gen_f_vint(f, v):
    return _gen_crvr(f << 3 | 0) + _gen_crvr(v)

def _gen_f_str(f, s):
    enc = s.encode() if isinstance(s, str) else s
    return _gen_crvr(f << 3 | 2) + _gen_crvr(len(enc)) + enc

def _gen_f_bytes(f, b):
    return _gen_crvr(f << 3 | 2) + _gen_crvr(len(b)) + b

def _gen_enaes(hex_data):
    key = b'4>!?DMF*4U+:T$.4'
    iv = b'tru1*eN!tIC.b}j~'
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return cipher.encrypt(pad(bytes.fromhex(hex_data), AES.block_size)).hex()

def _gen_encode_open_id(open_id):
    ks = [48, 48, 48, 50, 48, 49, 55, 48, 48, 48, 48, 48, 50, 48, 49, 55, 48, 48, 48, 48, 48, 50, 48, 49, 55, 48, 48, 48, 48, 48, 50, 48]
    return ''.join((chr(ord(c) ^ ks[i % len(ks)]) for i, c in enumerate(open_id))).encode('latin1')

def _gen_majreg(nick, access_tok, open_id, pwd, host, ob):
    Url = f'https://{host}/MajorRegister'
    fields = {1: nick, 2: access_tok, 3: open_id, 5: 102000007, 6: 4, 7: 1, 13: 1, 14: _gen_encode_open_id(open_id), 15: 'hi', 16: 2, 20: GEN_GameVer, 21: 1, 22: GEN_GgreBlob}
    body = b''
    for k, v in fields.items():
        if isinstance(v, int):
            body += _gen_f_vint(k, v)
        elif isinstance(v, bytes):
            body += _gen_f_bytes(k, v)
        else:
            body += _gen_f_str(k, v)
    Payload = bytes.fromhex(_gen_enaes(body.hex()))
    for rver in (GEN_ReleaseVer,):
        Hdr = {'User-Agent': GEN_UaUnity, 'Accept': '*/*', 'Accept-Encoding': 'deflate, gzip', 'Authorization': 'Bearer', 'X-GA': 'v1 1', 'X-GA-SV': str(int(time.time())), 'ReleaseVersion': rver, 'Content-Type': 'application/x-www-form-urlencoded', 'X-Unity-Version': GEN_uVer, 'Host': host, 'Connection': 'Keep-Alive'}
        r = requests.post(Url, headers=Hdr, data=Payload, verify=False, timeout=25)
        if r.status_code == 200 or r.status_code not in (401, 500):
            return r
    return r

def _gen_check_active(uid, pwd):
    try:
        r = requests.get(GEN_LoginDataApi, params={'uid': uid, 'pass': pwd}, timeout=20, verify=False)
        return r.json()
    except Exception:
        return {}

def _gen_save_account(uid, pwd):
    filename = ACCOUNTS_FILE
    accounts = []
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    accounts = data
        except Exception:
            accounts = []
    for acc in accounts:
        if str(acc.get('uid')) == str(uid):
            return
    accounts.append({'uid': str(uid), 'password': str(pwd)})
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(accounts, f, indent=2)
    except Exception as e:
        print(f'  Save error: {e}')

def _gen_one_account(ver, ob, host):
    Uid, Pwd, Sig = _gen_reg(ver)
    AccessTok, OpenId = _gen_accs(Uid, Pwd, ver)
    sfx = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
    tag = GEN_NAME_PREFIX.strip().rstrip('_')
    candidates = [f'{tag}_{sfx}', f'{tag}{sfx}', f'ab_{sfx}']
    reg_ok = False
    Nick = candidates[-1]
    for cand in candidates:
        Resp = _gen_majreg(cand, AccessTok, OpenId, Pwd, host, ob)
        if Resp.status_code == 200:
            Nick = cand
            reg_ok = True
            break
        try:
            err_txt = Resp.text[:100]
        except Exception:
            err_txt = '<no body>'
        print(f"  MajReg    => {Resp.status_code} | {err_txt} | rejected: '{cand}'")
        if 'DIRTY_NAME' not in err_txt.upper():
            break
    return (Uid, Pwd, Nick, reg_ok)

async def auto_generate_accounts(count=4):
    print_info(f'GEN: {count} accounts ({GEN_NAME_PREFIX}xxxx)')
    loop = asyncio.get_running_loop()
    try:
        Ver, Ob, Host = await loop.run_in_executor(None, _gen_veraddr)
    except Exception as e:
        print_error(f'version config fail: {e}')
        return 0
    saved = 0
    for i in range(count):
        try:
            Uid, Pwd, Nick, reg_ok = await loop.run_in_executor(None, _gen_one_account, Ver, Ob, Host)
        except Exception as e:
            print_error(f'[{i + 1}/{count}] err: {e}')
            continue
        print_success(f'UID => {Uid}')
        print_success(f'PASS => {Pwd}')
        acc = await process_account_uid_pass(str(Uid), str(Pwd))
        if acc:
            saved += 1
            _gen_save_account(str(Uid), str(Pwd))
        else:
            print_error(f'[{i + 1}/{count}] login fail')
    print_success(f'GEN done: {saved}/{count} saved')
    return saved

_FILE_WRITE_LOCK = threading.Lock()
_IS_LOW_CORE_ENV = (os.cpu_count() or 2) <= 2 or os.path.exists('/data/data/com.termux')

def _atomic_write_json_sync(path: str, payload_str: str) -> None:
    with _FILE_WRITE_LOCK:
        try:
            tmp = path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                f.write(payload_str)
            os.replace(tmp, path)
        except Exception:
            pass

def _bg_write_json(path: str, data: Any, indent=None, default=None) -> None:
    try:
        if indent is not None:
            s = json.dumps(data, indent=indent, default=default)
        else:
            s = json.dumps(data, separators=(',', ':'), default=default)
        threading.Thread(target=_atomic_write_json_sync, args=(path, s), daemon=True).start()
    except Exception:
        pass

def _load_glory() -> int:
    try:
        with open(GLORY_FILE, 'r', encoding='utf-8') as f:
            return int(json.load(f).get('glory', 0))
    except Exception:
        return 0

def _save_glory(n: int) -> None:
    _bg_write_json(GLORY_FILE, {'glory': n, 'updated_at': datetime.now().isoformat()})

GLORY_COUNT = _load_glory()
_glory_lock = asyncio.Lock()

async def add_glory(n: int=1) -> int:
    global GLORY_COUNT
    async with _glory_lock:
        GLORY_COUNT = GLORY_COUNT + n
        _save_glory(GLORY_COUNT)
        total = GLORY_COUNT
    print_success(f'GLORY +{n} => TOTAL: {total}')
    return total

_DEVICES_MEMORY_CACHE: Dict[str, dict] = {}
_DEVICES_CACHE_LOADED = False

def _load_devices_cache_once():
    global _DEVICES_MEMORY_CACHE, _DEVICES_CACHE_LOADED
    if _DEVICES_CACHE_LOADED:
        return
    if os.path.exists(DEVICES_FILE):
        try:
            with open(DEVICES_FILE, 'r', encoding='utf-8') as f:
                d = json.load(f)
                if isinstance(d, dict):
                    _DEVICES_MEMORY_CACHE = d
        except Exception:
            _DEVICES_MEMORY_CACHE = {}
    _DEVICES_CACHE_LOADED = True

def get_device_for_account(account_identifier, region='BD'):
    _load_devices_cache_once()
    key = str(account_identifier)
    reg = _canonical_region(region)
    if key in _DEVICES_MEMORY_CACHE and isinstance(_DEVICES_MEMORY_CACHE[key], dict):
        entry = _DEVICES_MEMORY_CACHE[key]
        cip = str(entry.get('client_ip') or '')
        is_bd_or_asian_ip = cip.startswith(('103.', '27.', '202.', '110.'))
        if (not cip) or (reg in ('ME', 'BR', 'NA', 'US', 'SAC', 'EUROPE', 'CIS', 'RU') and is_bd_or_asian_ip):
            entry['client_ip'] = _get_regional_ip(reg)
            _bg_write_json(DEVICES_FILE, dict(_DEVICES_MEMORY_CACHE), indent=2)
        return entry
    dev_list = [('Samsung', 'SM-E135F', 'Mali-G52', 'Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)', 1672, 750, '338', 3702, 'ARMv7 VFPv3 NEON | 2002 | 8')]
    brand, model, gpu, os_ver, sw, sh, dpi, mem, proc = random.choice(dev_list)
    dev = {'unique_device_id': f'Google|{uuid.uuid4()}', 'brand': brand, 'model': model, 'gpu_renderer': gpu, 'system_software': os_ver, 'screen_width': sw, 'screen_height': sh, 'screen_dpi': dpi, 'memory': mem, 'processor_details': proc, 'client_ip': _get_regional_ip(reg)}
    _DEVICES_MEMORY_CACHE[key] = dev
    _bg_write_json(DEVICES_FILE, dict(_DEVICES_MEMORY_CACHE), indent=2)
    return dev

_DNS_CACHE: Dict[str, Tuple[str, float]] = {}
_DNS_CACHE_TTL = 300.0

def _make_ipv4_http_client() -> httpx.AsyncClient:
    lim = httpx.Limits(max_connections=150, max_keepalive_connections=60)
    try:
        if _IS_TERMUX:
            tr = httpx.AsyncHTTPTransport(verify=False, retries=1)
        else:
            tr = httpx.AsyncHTTPTransport(verify=False, local_address='0.0.0.0', retries=1)
        return httpx.AsyncClient(verify=False, timeout=10.0, limits=lim, transport=tr)
    except Exception:
        return httpx.AsyncClient(verify=False, timeout=10.0, limits=lim)

client = _make_ipv4_http_client()

async def resolve_host_cloudflare(hostname, fallback_tcp: bool=False):
    if not hostname:
        return hostname
    h = str(hostname).strip()
    parts = h.split('.')
    if len(parts) == 4 and all((p.isdigit() and 0 <= int(p) <= 255 for p in parts)):
        return h
    now = time.time()
    cached = _DNS_CACHE.get(h)
    if cached and now < cached[1]:
        return cached[0]
    try:
        loop = asyncio.get_running_loop()
        info = await asyncio.wait_for(loop.getaddrinfo(h, None, family=socket.AF_INET), timeout=2.0)
        if info:
            ip = info[0][4][0]
            _DNS_CACHE[h] = (ip, now + _DNS_CACHE_TTL)
            return ip
    except Exception:
        pass
    for doh_url, doh_hdrs in (
        (f'https://1.1.1.1/dns-query?name={h}&type=A', {'accept': 'application/dns-json', 'Host': 'cloudflare-dns.com'}),
        (f'https://8.8.8.8/resolve?name={h}&type=A', {'accept': 'application/json'}),
    ):
        try:
            r = await client.get(doh_url, headers=doh_hdrs, timeout=2.5)
            if r.status_code == 200:
                answers = r.json().get('Answer') or []
                ips = [a['data'] for a in answers if a.get('type') == 1 and a.get('data')]
                if ips:
                    ip = ips[0]
                    _DNS_CACHE[h] = (ip, now + _DNS_CACHE_TTL)
                    return ip
        except Exception:
            pass
    return '202.81.106.94' if fallback_tcp else h

def optimize_tcp_socket(sock):
    try:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)
    except Exception:
        pass

def optimize_udp_socket(sock):
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 262144)
    except Exception:
        pass

headers = {'User-Agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)', 'Accept': '*/*', 'Accept-Encoding': 'deflate, gzip', 'Content-Type': 'application/x-www-form-urlencoded', 'X-Unity-Version': '2018.4.12f1', 'X-GA-SV': '1791861029', 'X-GA': 'v1 1', 'ReleaseVersion': 'OB56'}
AES_KEY = b'4>!?DMF*4U+:T$.4'
AES_IV = b'tru1*eN!tIC.b}j~'
CRC7_TABLE = bytes([0, 9, 18, 27, 36, 45, 54, 63, 72, 65, 90, 83, 108, 101, 126, 119, 25, 16, 11, 2, 61, 52, 47, 38, 81, 88, 67, 74, 117, 124, 103, 110, 50, 59, 32, 41, 22, 31, 4, 13, 122, 115, 104, 97, 94, 87, 76, 69, 43, 34, 57, 48, 15, 6, 29, 20, 99, 106, 113, 120, 71, 78, 85, 92, 100, 109, 118, 127, 64, 73, 82, 91, 44, 37, 62, 55, 8, 1, 26, 19, 125, 116, 111, 102, 89, 80, 75, 66, 53, 60, 39, 46, 17, 24, 3, 10, 86, 95, 68, 77, 114, 123, 96, 105, 30, 23, 12, 5, 58, 51, 40, 33, 79, 70, 93, 84, 107, 98, 121, 112, 7, 14, 21, 28, 35, 42, 49, 56, 65, 72, 83, 90, 101, 108, 119, 126, 9, 0, 27, 18, 45, 36, 63, 54, 88, 81, 74, 67, 124, 117, 110, 103, 16, 25, 2, 11, 52, 61, 38, 47, 115, 122, 97, 104, 87, 94, 69, 76, 59, 50, 41, 32, 31, 22, 13, 4, 106, 99, 120, 113, 78, 71, 92, 85, 34, 43, 48, 57, 6, 15, 20, 29, 37, 44, 55, 62, 1, 8, 19, 26, 109, 100, 127, 118, 73, 64, 91, 82, 60, 53, 46, 39, 24, 17, 10, 3, 116, 125, 102, 111, 80, 89, 66, 75, 23, 30, 5, 12, 51, 58, 33, 40, 95, 86, 77, 68, 123, 114, 105, 96, 14, 7, 28, 21, 42, 35, 56, 49, 70, 79, 84, 93, 98, 107, 112, 121])
_DELTA = 2654435769
_ROUNDS = 16
_FIELD_SIZES = {0: 1, 1: 2, 2: 2, 3: 1, 4: 2}
_FIELD_NAMES = {0: 'sendOption', 1: 'cmd', 2: 'orderId', 3: 'flags', 4: 'length'}

class Colors:
    GREEN = '\x1b[92m'
    FAIL = '\x1b[91m'
    WARNING = '\x1b[93m'
    CYAN = '\x1b[96m'
    MAGENTA = '\x1b[95m'
    WHITE = '\x1b[97m'
    HEADER = '\x1b[95m'
    ENDC = '\x1b[0m'
    RESET = '\x1b[0m'

def _pb(tag, t, color=Colors.WHITE):
    try:
        if not isinstance(bot_state, _StubState) or getattr(bot_state, '_is_shard_state', False):
            return
        t_str = datetime.now().strftime('%H:%M:%S')
        print(f'{color}[{t_str}] [ARAFATH{tag}] {t}{Colors.RESET}', flush=True)
    except Exception:
        pass

def print_colored(t, c=Colors.WHITE):
    _pb('', t, c)
    try:
        bot_state.log(t, 'info')
    except Exception:
        pass

def print_success(t):
    _pb(' ✓', t, Colors.GREEN)
    try:
        bot_state.log(t, 'success')
    except Exception:
        pass

def print_error(t):
    _pb(' ✗', t, Colors.FAIL)
    try:
        bot_state.log(t, 'error')
    except Exception:
        pass

def print_warning(t):
    _pb(' !', t, Colors.WARNING)
    try:
        bot_state.log(t, 'warning')
    except Exception:
        pass

def print_info(t):
    _pb(' i', t, Colors.CYAN)
    try:
        bot_state.log(t, 'info')
    except Exception:
        pass

def get_proto_field(d, key, default=None):
    if not d or not isinstance(d, dict):
        return default
    if key in d:
        v = d[key].get('data')
        return v if v is not None else default
    if str(key) in d:
        v = d[str(key)].get('data')
        return v if v is not None else default
    return default

_match_counters: Dict[str, int] = {}
_match_counter_lock = asyncio.Lock()
_active_match_tasks: Dict[str, set] = {}
_clan_file_lock = threading.Lock()

def register_match_task(uid: Any, task: asyncio.Task):
    k = str(uid)
    s = _active_match_tasks.setdefault(k, set())
    s.add(task)

    def _done(_t):
        try:
            _active_match_tasks.get(k, set()).discard(_t)
        except Exception:
            pass
    task.add_done_callback(_done)

def cancel_matches_for_uid(uid: Any, force: bool=True):
    k = str(uid)
    if not force:
        live = [t for t in _active_match_tasks.get(k, set()) if t and not t.done()]
        if live:
            print_info(f'[MATCH] Retaining {len(live)} live UDP matches for {k} until completion')
        return len(live)
    try:
        udp_shard_pool.cancel_uid(k)
    except Exception:
        pass
    tasks = list(_active_match_tasks.pop(k, set()))
    for t in tasks:
        if t and (not t.done()):
            try:
                t.cancel()
            except Exception:
                pass
    return len(tasks)

async def _inc_match(uid):
    async with _match_counter_lock:
        _match_counters[uid] = _match_counters.get(uid, 0) + 1
        return _match_counters[uid]

async def _dec_match(uid):
    async with _match_counter_lock:
        if uid in _match_counters and _match_counters[uid] > 0:
            _match_counters[uid] -= 1
        return _match_counters.get(uid, 0)

async def _get_match_count(uid):
    async with _match_counter_lock:
        return _match_counters.get(uid, 0)

async def _get_total_match_count():
    async with _match_counter_lock:
        return sum(_match_counters.values())

def _new_team_state():
    return {'peers': {}, 'known_uids': set(), 'expected_bots': None, 'fixed_leader': None, 'leader_uid': None, 'team_code': None, 'team_creating': False, 'invites_sent': False, 'pk_code': None, 'searching': False, 'search_started_at': None, 'queue_acked': False, 'queue_cooldown_at': 0.0, 'last_cooldown_rx_at': 0.0, 'queue_cooldown_seen': False, 'queue_ack_event': None, 'server_in_match_hold': False, 'match_done_event': asyncio.Event(), 'resent_sm_epoch': -1, 'ready_seq': 0, 'ready_seq_event': None, 'epoch': 0, 'consecutive_search_timeouts': 0, 'search_refresh_cycles': 0, 'search_stopped': False, 'last_timeout_epoch': -1, 'members': set(), 'confirmed_members': set(), 'ready_members': set(), 'last_accept': {}, 'ready_event': None, 'confirmed_event': None, 'all_ready_event': None, 'team_code_event': None, 'create_failed_event': None, 'peers_event': asyncio.Event(), 'members_lock': asyncio.Lock(), 'lock': asyncio.Lock()}

def _resolve_req_bots(ts: Optional[dict] = None) -> int:
    eb = ts.get('expected_bots') if isinstance(ts, dict) else None
    if eb is not None:
        try:
            return max(1, min(4, int(eb)))
        except Exception:
            pass
    return max(1, min(4, int(TEAM_BOTS or 4)))

def _resolve_req_team_size(ts: Optional[dict] = None) -> int:
    rb = _resolve_req_bots(ts)
    if USER_GAME_UID:
        return max(rb, min(4, int(TEAM_SIZE or 4)))
    return rb

def set_group_expected_bots(group_id: Optional[str], count: int):
    ts = _get_team_state(group_id)
    ts['expected_bots'] = max(1, min(4, int(count or 4)))

def reset_team_search_state(group_id: Optional[str]=None):
    ts = _get_team_state(group_id)
    ts['consecutive_search_timeouts'] = 0
    ts['search_refresh_cycles'] = 0
    ts['search_stopped'] = False
    ts['last_timeout_epoch'] = -1
    ts['queue_cooldown_at'] = 0.0
    ts['last_cooldown_rx_at'] = 0.0
    ts['queue_cooldown_seen'] = False
    ts['server_in_match_hold'] = False
    return ts

async def _trigger_squad_restart(ts: dict, reason: str='Squad restart', rotate_leader: bool=False):
    peers_snap = []
    async with ts['lock']:
        ts['epoch'] = int(ts.get('epoch', 0)) + 1
        ts['searching'] = False
        ts['search_started_at'] = None
        ts['queue_acked'] = False
        ts['queue_cooldown_at'] = 0.0
        ts['last_cooldown_rx_at'] = 0.0
        ts['queue_cooldown_seen'] = False
        ts['server_in_match_hold'] = False
        ts['resent_sm_epoch'] = -1
        ts['ready_seq'] = 0
        ts['team_code'] = None
        ts['team_creating'] = False
        ts['invites_sent'] = False
        ts['pk_code'] = None
        ts['last_accept'] = {}
        if rotate_leader and len(ts.get('known_uids') or ()) > 1:
            ordered_uids = sorted(str(u) for u in ts['known_uids'])
            cur_ldr = str(ts.get('fixed_leader') or ts.get('leader_uid') or '')
            if cur_ldr in ordered_uids:
                nxt_idx = (ordered_uids.index(cur_ldr) + 1) % len(ordered_uids)
                nxt_ldr = ordered_uids[nxt_idx]
            else:
                nxt_ldr = ordered_uids[0]
            ts['fixed_leader'] = nxt_ldr
            ts['leader_uid'] = nxt_ldr
        elif ts.get('fixed_leader'):
            ts['leader_uid'] = ts['fixed_leader']
        peers_snap = list(ts.get('peers', {}).items())
        ts['peers'].clear()
        for _ek in ('ready_event', 'team_code_event', 'create_failed_event', 'peers_event', 'confirmed_event', 'all_ready_event', 'queue_ack_event', 'ready_seq_event', 'match_done_event'):
            _eobj = ts.get(_ek)
            if _eobj is not None:
                _eobj.set()
        ts['peers_event'] = asyncio.Event()
        ts['match_done_event'] = asyncio.Event()
    for p_uid, p_info in peers_snap:
        try:
            w = p_info.get('writer')
            k = p_info.get('key')
            iv = p_info.get('iv')
            pdata = p_info.get('data') or {}
            if w and (not w.is_closing()) and k and iv:
                reg = str(pdata.get('region', 'BD') or 'BD')
                aid = int(pdata.get('account_id') or p_uid)
                w.write(leave_team(aid, k, iv, region=reg))
        except Exception:
            pass
    await _team_member_reset(keep_leader=False, ts=ts)
    _ldr_note = f" | next leader: {ts['fixed_leader']}" if rotate_leader and ts.get('fixed_leader') else ''
    print_warning(f"[SQUAD] {reason}{_ldr_note} (cycle #{ts['epoch']})")

_team_state = _new_team_state()
_team_states: Dict[str, dict] = {'default': _team_state}

def _get_team_state(group_id: Optional[str]=None) -> dict:
    gid = str(group_id or 'default')
    if gid not in _team_states:
        _team_states[gid] = _new_team_state()
    return _team_states[gid]

async def _team_member_join(uid, ts=None, confirmed: bool=False):
    ts = ts or _team_state
    req_sz = _resolve_req_team_size(ts)
    uid = str(uid)
    async with ts['members_lock']:
        before = len(ts['members'])
        ts['members'].add(uid)
        if confirmed:
            ts.setdefault('confirmed_members', set()).add(uid)
        after = len(ts['members'])
        conf_after = len(ts.get('confirmed_members', set()))
    if confirmed and conf_after >= req_sz:
        cev = ts.get('confirmed_event')
        if cev is not None:
            cev.set()
    if after != before:
        print_success(f'[TEAM]  In team ({after}/{req_sz}) | joined: {uid}')
        if after >= req_sz:
            ev = ts.get('ready_event')
            if ev is not None:
                ev.set()
        try:
            for p_uid in list(ts['peers'].keys()):
                role = 'LEADER' if ts['leader_uid'] == p_uid else 'MEMBER'
                joined = p_uid in ts['members']
                tag = f'IN_TEAM ({after}/{req_sz}) [{role}]' if joined else f'JOINING ({after}/{req_sz}) [{role}]'
                bot_state.update_status(p_uid, tag, await _get_match_count(p_uid))
        except Exception:
            pass
    return after

async def _team_member_leave(uid, ts=None):
    ts = ts or _team_state
    async with ts['members_lock']:
        ts['members'].discard(str(uid))
        ts.setdefault('confirmed_members', set()).discard(str(uid))
        ts.setdefault('ready_members', set()).discard(str(uid))

async def _team_member_mark_ready(uid, ts=None):
    ts = ts or _team_state
    req_sz = _resolve_req_team_size(ts)
    uid = str(uid)
    async with ts['members_lock']:
        rm = ts.setdefault('ready_members', set())
        rm.add(uid)
        cnt = len(rm)
    if cnt >= req_sz:
        aev = ts.get('all_ready_event')
        if aev is not None:
            aev.set()
    return cnt

async def _team_member_count(ts=None):
    ts = ts or _team_state
    async with ts['members_lock']:
        return len(ts['members'])

async def _team_member_reset(keep_leader=True, ts=None):
    ts = ts or _team_state
    async with ts['members_lock']:
        ts['members'].clear()
        ts.setdefault('confirmed_members', set()).clear()
        ts.setdefault('ready_members', set()).clear()
        if keep_leader and ts['leader_uid']:
            ts['members'].add(ts['leader_uid'])
            ts['confirmed_members'].add(ts['leader_uid'])

_token_cache_memo = {}
_token_cache_memo_time = 0.0
_TOKEN_CACHE_MEMO_TTL = 60.0

def _json_serializer(obj):
    if isinstance(obj, (bytes, bytearray)):
        return {'__bytes_hex__': bytes(obj).hex()}
    raise TypeError(f'not serializable: {type(obj)}')

def _json_deserializer(obj):
    if isinstance(obj, dict):
        if '__bytes_hex__' in obj and len(obj) == 1:
            try:
                return bytes.fromhex(obj['__bytes_hex__'])
            except Exception:
                return b''
        return {k: _json_deserializer(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_deserializer(x) for x in obj]
    return obj

def _load_token_cache():
    global _token_cache_memo, _token_cache_memo_time
    now = time.time()
    if _token_cache_memo and now - _token_cache_memo_time < _TOKEN_CACHE_MEMO_TTL:
        return _token_cache_memo
    if not os.path.exists(TOKEN_CACHE_FILE):
        return {}
    try:
        with open(TOKEN_CACHE_FILE, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        if not content:
            return {}
        data = json.loads(content)
        if not isinstance(data, dict):
            raise ValueError('root must be dict')
        parsed = _json_deserializer(data)
        _token_cache_memo = parsed
        _token_cache_memo_time = now
        return parsed
    except Exception as e:
        print_error(f'Token cache corrupt -> delete: {e}')
        try:
            os.remove(TOKEN_CACHE_FILE)
        except Exception:
            pass
        return {}

def _save_token_cache(cache):
    global _token_cache_memo, _token_cache_memo_time
    try:
        snap = dict(cache)
        _token_cache_memo = snap
        _token_cache_memo_time = time.time()
        payload = json.dumps(snap, separators=(',', ':'), default=_json_serializer)
        threading.Thread(target=_atomic_write_json_sync, args=(TOKEN_CACHE_FILE, payload), daemon=True).start()
    except Exception as e:
        print_error(f'Cache save: {e}')

_INVALIDATED_CACHE_UIDS = set()

def cache_get(uid):
    uid_s = str(uid)
    cache = _load_token_cache()
    e = cache.get(uid_s)
    if e:
        ca = float(e.get('cached_at') or 0)
        if not e.get('token') or (ca > 0 and time.time() - ca > TOKEN_CACHE_TTL):
            cache_invalidate(uid)
            e = None
    if not e and uid_s not in _INVALIDATED_CACHE_UIDS:
        if os.path.exists(ACCOUNTS_FILE):
            try:
                with open(ACCOUNTS_FILE, 'r', encoding='utf-8') as f:
                    accs = json.load(f)
                    for a in accs:
                        if str(a.get('uid')) == str(uid):
                            jwt = a.get('jwt_token') or a.get('token')
                            if jwt:
                                _acv = str(a.get('client_version') or '1.135.4')
                                _acvc = str(a.get('client_version_code') or '2019121489')
                                _arv = 'OB56'
                                e = {'account_id': int(a.get('account_id') or uid), 'nickname': a.get('nickname') or a.get('name') or f'ARAFATH_{str(uid)[-4:]}', 'region': a.get('region', 'BD'), 'level': int(a.get('level', 2) or 2), 'exp': int(a.get('exp', 48) or 48), 'likes': 0, 'token': jwt, 'server_time': int(a.get('server_time') or time.time()), 'aes_ak': bytes.fromhex(a['aes_ak']) if a.get('aes_ak') and isinstance(a['aes_ak'], str) else a.get('aes_ak') or AES_KEY, 'iv_i': bytes.fromhex(a['iv_i']) if a.get('iv_i') and isinstance(a['iv_i'], str) else a.get('iv_i') or AES_IV, 'functional_addrs': a.get('functional_addrs') or '202.81.106.94:39699', 'informational_addrs': a.get('informational_addrs') or '202.81.106.13:39801', 'release_version': _arv, 'client_version': _acv, 'client_version_code': _acvc, 'server_url': a.get('server_url') or 'https://clientbp.ppmainecoonghj.com', 'login_host': a.get('server_url') or 'https://clientbp.ppmainecoonghj.com', 'login_payload_data': b'', 'auth_type': 'guest', 'auth_uid': str(uid), 'auth_password': a.get('password', ''), 'access_token': a.get('access_token', ''), 'cached_at': time.time()}
                                cache[str(uid)] = e
                                break
            except Exception:
                pass
        if not e and os.path.exists(TEAMS_DIR):
            try:
                for tf in os.listdir(TEAMS_DIR):
                    if tf.startswith('group_') and tf.endswith('.json'):
                        try:
                            with open(os.path.join(TEAMS_DIR, tf), 'r', encoding='utf-8') as tfp:
                                tdata = json.load(tfp)
                                if time.time() - float(tdata.get('created_at') or 0) > TOKEN_CACHE_TTL:
                                    continue
                                for a in tdata.get('accounts', []):
                                    if str(a.get('uid')) == str(uid):
                                        jwt = a.get('jwt_token') or a.get('token')
                                        if jwt:
                                            _acv = str(a.get('client_version') or '1.135.4')
                                            _acvc = str(a.get('client_version_code') or '2019121489')
                                            _arv = 'OB56'
                                            e = {'account_id': int(a.get('account_id') or uid), 'nickname': a.get('nickname') or a.get('name') or f'ARAFATH_{str(uid)[-4:]}', 'region': tdata.get('region', 'BD'), 'level': int(a.get('level', 2) or 2), 'exp': int(a.get('exp', 48) or 48), 'likes': 0, 'token': jwt, 'server_time': int(a.get('server_time') or time.time()), 'aes_ak': bytes.fromhex(a['aes_ak']) if a.get('aes_ak') and isinstance(a['aes_ak'], str) else a.get('aes_ak') or AES_KEY, 'iv_i': bytes.fromhex(a['iv_i']) if a.get('iv_i') and isinstance(a['iv_i'], str) else a.get('iv_i') or AES_IV, 'functional_addrs': a.get('functional_addrs') or '202.81.106.94:39699', 'informational_addrs': a.get('informational_addrs') or '202.81.106.13:39801', 'release_version': _arv, 'client_version': _acv, 'client_version_code': _acvc, 'server_url': a.get('server_url') or 'https://clientbp.ppmainecoonghj.com', 'login_host': a.get('server_url') or 'https://clientbp.ppmainecoonghj.com', 'login_payload_data': b'', 'auth_type': 'guest', 'auth_uid': str(uid), 'auth_password': a.get('password', ''), 'access_token': a.get('access_token', ''), 'cached_at': time.time()}
                                            cache[str(uid)] = e
                                            break
                                if e:
                                    break
                        except Exception:
                            pass
            except Exception:
                pass
    if not e or not e.get('token'):
        return None
    _reg_c = str(e.get('region') or 'BD').upper()
    _rv_c = str(e.get('release_version') or '')
    _cv_c = str(e.get('client_version') or '')
    if (_rv_c and _rv_c != 'OB56') or (_cv_c and _cv_c.startswith(('1.130.', '1.132.', '1.134.'))):
        cache_invalidate(uid)
        return None
    _srv_c = str(e.get('server_url') or '')
    _faddr_c = str(e.get('functional_addrs') or '')
    if _reg_c == 'IND' and ('client.ind.freefiremobile.com' in _srv_c or not _faddr_c or _faddr_c == '202.81.106.94:39699'):
        cache_invalidate(uid)
        return None
    e['server_url'] = _normalize_server_url(e.get('server_url'), _reg_c)
    e['login_host'] = _normalize_server_url(e.get('login_host') or e['server_url'], _reg_c)
    if str(e.get('account_id', '')).isdigit():
        e['account_id'] = int(e['account_id'])
    if not isinstance(e.get('login_payload_data'), (bytes, bytearray)):
        if isinstance(e.get('login_payload_data'), str):
            try:
                e['login_payload_data'] = bytes.fromhex(e['login_payload_data'])
            except Exception:
                e['login_payload_data'] = b''
        else:
            e['login_payload_data'] = b''
    if not e.get('functional_addrs'):
        e['functional_addrs'] = '202.81.106.94:39699'
    if isinstance(e.get('aes_ak'), str) and e['aes_ak']:
        try:
            e['aes_ak'] = bytes.fromhex(e['aes_ak'])
        except Exception:
            e['aes_ak'] = AES_KEY
    elif isinstance(e.get('aes_ak'), dict) and '__bytes_hex__' in e['aes_ak']:
        try:
            e['aes_ak'] = bytes.fromhex(e['aes_ak']['__bytes_hex__'])
        except Exception:
            e['aes_ak'] = AES_KEY
    elif not isinstance(e.get('aes_ak'), (bytes, bytearray)):
        e['aes_ak'] = AES_KEY
    if isinstance(e.get('iv_i'), str) and e['iv_i']:
        try:
            e['iv_i'] = bytes.fromhex(e['iv_i'])
        except Exception:
            e['iv_i'] = AES_IV
    elif isinstance(e.get('iv_i'), dict) and '__bytes_hex__' in e['iv_i']:
        try:
            e['iv_i'] = bytes.fromhex(e['iv_i']['__bytes_hex__'])
        except Exception:
            e['iv_i'] = AES_IV
    elif not isinstance(e.get('iv_i'), (bytes, bytearray)):
        e['iv_i'] = AES_IV
    return e

def cache_set(uid, data):
    uid_s = str(uid)
    _INVALIDATED_CACHE_UIDS.discard(uid_s)
    if isinstance(data, dict):
        for _ck in (data.get('auth_uid'), data.get('account_id')):
            if _ck:
                _INVALIDATED_CACHE_UIDS.discard(str(_ck))
        if data.get('auth_token'):
            _INVALIDATED_CACHE_UIDS.discard(f"tok_{data['auth_token'][:20]}")
    cache = _load_token_cache()
    e = dict(data)
    jitter = random.uniform(-TOKEN_CACHE_TTL * 0.2, TOKEN_CACHE_TTL * 0.2)
    e['cached_at'] = time.time() + jitter
    cache[uid_s] = e
    _save_token_cache(cache)
    if DEBUG_TEAM_PACKETS:
        print_success(f'[CACHE] Saved UID {uid}')

def cache_invalidate(uid):
    uid_s = str(uid)
    _INVALIDATED_CACHE_UIDS.add(uid_s)
    cache = _load_token_cache()
    if uid_s in cache:
        del cache[uid_s]
        _save_token_cache(cache)

def _update_cache_profile(data, level, exp):
    try:
        keys = []
        if data.get('auth_uid'):
            keys.append(str(data['auth_uid']))
        if data.get('auth_token'):
            keys.append(f"tok_{data['auth_token'][:20]}")
        if not keys:
            return
        cache = _load_token_cache()
        ch = False
        for k in keys:
            if k in cache and isinstance(cache[k], dict):
                cache[k]['level'] = level
                cache[k]['exp'] = exp
                ch = True
        if ch:
            _save_token_cache(cache)
    except Exception:
        pass

async def aes_encrypt(payload, key, iv):
    return AES.new(key, AES.MODE_CBC, iv).encrypt(pad(payload, AES.block_size))

async def get_playstore_version():
    loop = asyncio.get_event_loop()
    res = await loop.run_in_executor(None, lambda: play_scraper('com.dts.freefireth', lang='hi', country='id'))
    return res.get('version')

_VER_CACHE: Dict[str, Tuple[Tuple, float]] = {}
_VER_CACHE_LOCK = asyncio.Lock()
_VERCFG_SIGN_CACHE: Dict[str, str] = {'IND': '1.d730388340c30660', 'BD': '1.d730388340c30660'}
_APP_VER_CACHE: Dict[str, Tuple[str, float]] = {}
_HTTP_REL_OVERRIDE: Dict[str, str] = {}
_ACTIVE_OB55_MODE: Dict[str, bool] = {}
DEFAULT_VERCFG_SIGN = '1.d730388340c30660'

def _http_rel_candidates(release_version: str, host: str = 'default') -> List[str]:
    rv = str(release_version or 'OB56').strip() or 'OB56'
    if rv == 'OB55':
        rv = 'OB56'
    return [rv]

def version_config_invalidate():
    _VER_CACHE.clear()
    print_warning('[VERSION] Cache invalidated')

async def _get_app_version_async(reg: str) -> str:
    now = time.time()
    cached = _APP_VER_CACHE.get(reg)
    if cached and now - cached[1] < 21600.0:
        return cached[0]
    prof = _get_region_profile(reg)
    try:
        ver = await asyncio.wait_for(asyncio.to_thread(get_app_version, reg), timeout=2.5)
        ver = ver or prof['default_client_version']
    except Exception:
        ver = prof['default_client_version']
    _APP_VER_CACHE[reg] = (ver, now)
    return ver

async def version_config(region='ID'):
    reg = str(region or 'BD').upper()
    now = time.time()
    if reg in _VER_CACHE and now - _VER_CACHE[reg][1] < 7200.0:
        return _VER_CACHE[reg][0]
    async with _VER_CACHE_LOCK:
        if reg in _VER_CACHE and time.time() - _VER_CACHE[reg][1] < 7200.0:
            return _VER_CACHE[reg][0]
        app_version = await _get_app_version_async(reg)
        lang = REGION_LANG.get(reg, 'en')
        url = f'https://version.ggwhitehawk.com/live/ver.php?version={app_version}&lang={lang}&device=android&channel=android&appstore=googleplay&region={reg}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0'
        try:
            r = await client.get(url)
            r.raise_for_status()
            d = r.json()
            su = d.get('server_url')
            rv = d.get('remote_version')
            lr = d.get('latest_release_version')
            gops = [u.strip() for u in d.get('gop_url', '').split(';') if u.strip()]
            gop_1 = gops[0] if gops else 'https://ffmconnect.ppmainecoonghj.com'
            if su:
                res = (lr or 'OB56', rv or '1.135.4', su, gop_1, app_version)
                _VER_CACHE[reg] = (res, time.time())
                return res
        except Exception as e:
            print_error(f'[VERCONFIG] {e}')
        fallback = ('OB56', '1.135.4', 'https://loginbp.ppmainecoonghj.com/', 'https://ffmconnect.ppmainecoonghj.com', app_version or '1.135.1')
        _VER_CACHE[reg] = (fallback, time.time())
        return fallback

async def get_access_token(uid, password):
    url = 'https://100067.connect.garena.com/oauth/guest/token/grant'
    hdrs = {'Host': '100067.connect.garena.com', 'User-Agent': 'Dalvik/2.1.0 (Linux; U; Android 12; SM-G998B Build/SP1A.210812.016)', 'Content-Type': 'application/x-www-form-urlencoded', 'Accept-Encoding': 'gzip, deflate, br', 'Connection': 'close'}
    data = {'uid': str(uid), 'password': password, 'response_type': 'token', 'client_type': '2', 'client_secret': HEX_KEY, 'client_id': '100067'}
    _BAN_CODES = {1013, 1014, 1015, 10013, 10014, 10015, 4026531857}
    _BAN_WORDS = ('ban', 'suspend', 'frozen', 'freeze', 'terminated', 'blocked', 'disabled', 'restricted')
    for attempt in range(5):
        try:
            r = await client.post(url, headers=hdrs, data=data)
            if r.status_code == 403:
                print_error(f'[BANNED] Account {uid} HTTP 403')
                return 'BANNED'
            if r.status_code == 200:
                j = r.json()
                oid = j.get('open_id')
                at = j.get('access_token')
                pf = j.get('platform', 4)
                if oid and at:
                    return (oid, at, pf)
                ec = j.get('error_code') or j.get('code') or j.get('errno')
                em = str(j.get('error_message') or j.get('msg') or '').lower()
                if ec in _BAN_CODES or any((w in em for w in _BAN_WORDS)):
                    print_error(f'[BANNED] Account {uid} banned/suspended (code={ec})')
                    return 'BANNED'
            if r.status_code == 429:
                await asyncio.sleep(2.0 * (attempt + 1) + random.uniform(0.5, 1.5))
                continue
        except Exception:
            pass
        await asyncio.sleep(random.uniform(0.3, 0.8))
    return None

async def parse_results(parsed):
    out = {}
    for r in parsed:
        fd = {'wire_type': r.wire_type}
        if r.wire_type in ('varint', 'string', 'bytes'):
            fd['data'] = r.data
        elif r.wire_type == 'length_delimited':
            fd['data'] = await parse_results(r.data.results)
        out[r.field] = fd
    return out

async def decode_protobuf(data):
    parsed = Parser().parse(data)
    return json.dumps(await parse_results(parsed))

def _manual_dict_to_pb(d):
    if not isinstance(d, dict):
        return d
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out[str(k)] = {'wire_type': 'length_delimited', 'data': _manual_dict_to_pb(v)}
        elif isinstance(v, int):
            out[str(k)] = {'wire_type': 'varint', 'data': v}
        else:
            out[str(k)] = {'wire_type': 'string', 'data': v}
    return out

def decode_protobuf_dict_safe(data):
    try:
        if isinstance(data, (bytes, bytearray, memoryview)):
            raw = bytes(data)
            hex_s = raw.hex()
        else:
            hex_s = str(data)
            raw = bytes.fromhex(hex_s)
        man = _decode_proto_manual(raw)
        if man:
            return _manual_dict_to_pb(man)
        parsed = Parser().parse(hex_s)
        return _recursive_dict(parsed)
    except Exception:
        try:
            hex_s = data.hex() if isinstance(data, (bytes, bytearray, memoryview)) else str(data)
            parsed = Parser().parse(hex_s)
            return _recursive_dict(parsed)
        except Exception:
            return {}

def _recursive_dict(results):
    out = {}
    for r in results:
        fd = {'wire_type': r.wire_type}
        if r.wire_type in ('varint', 'string', 'bytes'):
            fd['data'] = r.data
        elif r.wire_type == 'length_delimited':
            if hasattr(r.data, 'results'):
                fd['data'] = _recursive_dict(r.data.results)
            elif isinstance(r.data, list):
                fd['data'] = _recursive_dict(r.data)
            else:
                fd['data'] = str(r.data)
        out[str(r.field)] = fd
    return out

def _decode_proto_manual(data):
    result = {}
    offset = 0
    data_len = len(data)
    while offset < data_len:
        header = 0
        shift = 0
        while offset < data_len:
            b = data[offset]
            offset += 1
            header |= (b & 127) << shift
            if not b & 128:
                break
            shift += 7
            if shift > 28:
                break
        if header == 0:
            break
        fn = header >> 3
        wt = header & 7
        if fn == 0:
            break
        if wt == 0:
            v = 0
            shift = 0
            while offset < data_len:
                b = data[offset]
                offset += 1
                v |= (b & 127) << shift
                if not b & 128:
                    break
                shift += 7
                if shift > 63:
                    break
            result[fn] = v
        elif wt == 2:
            length = 0
            shift = 0
            while offset < data_len:
                b = data[offset]
                offset += 1
                length |= (b & 127) << shift
                if not b & 128:
                    break
                shift += 7
                if shift > 28:
                    break
            if length > data_len - offset:
                break
            value = data[offset:offset + length]
            offset += length
            try:
                s = value.decode('utf-8')
                if s and all((31 < ord(c) < 127 or ord(c) in (9, 10, 13) for c in s)):
                    result[fn] = s
                else:
                    nested = _decode_proto_manual(value)
                    result[fn] = nested if nested else value.hex()
            except UnicodeDecodeError:
                nested = _decode_proto_manual(value)
                result[fn] = nested if nested else value.hex()
        elif wt == 5:
            offset += 4
        elif wt == 1:
            offset += 8
        else:
            break
    return result

def encode_varint(n):
    if n < 0:
        return b''
    out = bytearray()
    while True:
        b = n & 127
        n >>= 7
        if n:
            b |= 128
        out.append(b)
        if not n:
            break
    return bytes(out)

def build_proto(fields):
    parts = []
    for k, v in fields.items():
        if isinstance(v, dict):
            nested = build_proto(v)
            parts.append(encode_varint(k << 3 | 2) + encode_varint(len(nested)) + nested)
        elif isinstance(v, int):
            parts.append(encode_varint(k << 3 | 0) + encode_varint(v))
        elif isinstance(v, (str, bytes)):
            ev = v.encode() if isinstance(v, str) else v
            parts.append(encode_varint(k << 3 | 2) + encode_varint(len(ev)) + ev)
    return b''.join(parts)

def encrypt_api(plain_hex):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(bytes.fromhex(plain_hex), AES.block_size)).hex()

def encrypt_api_bytes(plain_bytes):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(plain_bytes, AES.block_size))

encrypt_aes = encrypt_api

def _pb_varint(fn, val):
    return encode_varint(fn << 3 | 0) + encode_varint(val)

def _pb_length(fn, val):
    enc = val.encode('utf-8') if isinstance(val, str) else val
    return encode_varint(fn << 3 | 2) + encode_varint(len(enc)) + enc

def create_proto(fields):
    packet = bytearray()
    for field, value in fields.items():
        if isinstance(field, str):
            field = int(field)
        if isinstance(value, dict):
            packet.extend(_pb_length(field, bytes(create_proto(value))))
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    packet.extend(_pb_length(field, bytes(create_proto(item))))
                elif isinstance(item, str):
                    packet.extend(_pb_length(field, item))
                elif isinstance(item, (bytes, bytearray)):
                    packet.extend(_pb_length(field, bytes(item)))
                elif isinstance(item, bool):
                    packet.extend(_pb_varint(field, 1 if item else 0))
                elif isinstance(item, int):
                    packet.extend(_pb_varint(field, item))
        elif isinstance(value, bool):
            packet.extend(_pb_varint(field, 1 if value else 0))
        elif isinstance(value, int):
            packet.extend(_pb_varint(field, value))
        elif isinstance(value, str):
            packet.extend(_pb_length(field, value))
        elif isinstance(value, (bytes, bytearray)):
            packet.extend(_pb_length(field, bytes(value)))
    return bytes(packet)

def create_packet(Pk, N, K, V):
    if isinstance(K, str):
        K = bytes.fromhex(K) if len(K) == 32 else K.encode()
    if isinstance(V, str):
        V = bytes.fromhex(V) if len(V) == 32 else V.encode()
    PkEnc = AES.new(K, AES.MODE_CBC, V).encrypt(pad(bytes.fromhex(Pk), 16)).hex()
    L = len(PkEnc) // 2
    hexlen = hex(L)[2:]
    if len(hexlen) % 2 != 0:
        hexlen = '0' + hexlen
    pad_len = 12 - len(N) - len(hexlen)
    if pad_len < 0:
        pad_len = 0
    return bytes.fromhex(N + '0' * pad_len + hexlen + PkEnc)

def _sq_prefix(base, region='BD'):
    reg = str(region).upper() if region else 'BD'
    if reg in ('ID', 'BD'):
        return base + '19'
    if reg == 'IND':
        return base + '14'
    return base + '15'

OB56_MAP_RESOURCES = [{1: 3, 2: 395}, {1: 4, 2: 392}, {1: 5, 2: 192}, {1: 29, 2: 204}, {1: 22, 2: 120}, {1: 14, 2: 175}, {1: 21}]
OB55_MAP_RESOURCES = OB56_MAP_RESOURCES

def create_team(key, iv, region='BD', game_version='1.135.3', mode=1, match_mode=1):
    region = str(region).upper() if region else 'BD'
    cmd = _sq_prefix('05', region)
    fields = {1: 1, 2: {2: bytes.fromhex('01'), 3: int(mode), 4: 3, 5: 'en', 8: {1: 'IDC1', 2: 123, 3: region}, 9: 2, 10: bytes.fromhex('01090a0b1219202729'), 11: 1, 13: int(match_mode), 14: {1: '08FBA33B4BABE2790205390333330000009700050092005F72697EB2134DCBB2467625142201040e38e848dc0e748c3f6aa04d81000000ff1113090dcacfa16d', 2: 478, 3: '7e585d55', 4: 'y[Z]', 6: 12, 7: '15686677735a7506101c', 8: str(game_version or '1.135.3'), 9: 3, 10: 1, 11: '03626253513637754174'}, 19: 329, 21: bytes.fromhex('374f521955'), 24: OB56_MAP_RESOURCES, 27: 'a_6534489873065906362'}}
    return create_packet(create_proto(fields).hex(), cmd, key, iv)

def team_fresh(account_id, key, iv, region='BD'):
    cmd = _sq_prefix('05', region)
    return create_packet(create_proto({1: 72, 2: {1: int(account_id)}}).hex(), cmd, key, iv)

def leave_team(account_id, key, iv, region='BD'):
    cmd = _sq_prefix('05', region)
    return create_packet(create_proto({1: 7, 2: {1: int(account_id)}}).hex(), cmd, key, iv)

def invite_player_in_team(target_uid, key, iv, region='BD'):
    reg = str(region).upper() if region else 'BD'
    return create_packet(create_proto({1: 2, 2: {1: int(target_uid), 2: reg, 4: 1}}).hex(), _sq_prefix('05', region), key, iv)

def accept_team_invite(target_uid, group_id, key, iv, region='BD', game_version='1.135.3'):
    reg = str(region).upper() if region else 'BD'
    fields = {1: 4, 2: {1: int(target_uid), 3: int(target_uid), 4: bytes.fromhex('0107090a0b120f19202729'), 8: 1, 9: {1: '08FBA33B0522052002041B0222220007000C00010004000547E265AE1080779546762514110104076fa2e8770e748c3f6a68ed75000000ff08080500cacfa16d', 2: 235, 3: {14: 80, 11: 86}, 4: '{Y\\R', 6: 13, 7: {2: 4}, 8: str(game_version or '1.135.3'), 9: 2, 10: 1, 11: '0362625351'}, 10: str(group_id), 11: {'1': 'IDC1', '2': 107, '3': reg}, 13: 'en', 16: '374f5219', 20: {1: 21}, 23: 'a_6534489873065906362', 24: 'https://dl-sg-production.freefiremobile.com/', 27: {1: 2, 2: 4}}}
    return create_packet(create_proto(fields).hex(), _sq_prefix('05', region), key, iv)

def start_match_team(account_id, key, iv, region='BD', mode=1, match_mode=1):
    cmd = _sq_prefix('05', region)
    reg = str(region).upper() if region else 'BD'
    fields = {1: 9, 2: {1: int(account_id), 3: int(mode), 4: 3, 7: {1: 'IDC1', 2: 410, 3: reg}, 8: int(match_mode), 13: int(match_mode), 14: int(match_mode)}}
    return create_packet(create_proto(fields).hex(), cmd, key, iv)

def ready_for_game(uid, key, iv, region='BD'):
    cmd = _sq_prefix('05', region)
    return create_packet(create_proto({1: 15, 2: {1: int(uid), 2: 1}}).hex(), cmd, key, iv)

REGION_PROFILES: Dict[str, Dict[str, Any]] = {'IND': {'pkg_name': 'com.garena.game.ffi', 'apk_hash': 'dd9d4c174e0472d34b7fd34bd5924bc9', 'app_dir': '/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==', 'lib_arch': 'arm64', 'lib_field_73': 3, 'lib_field_76': 3, 'cpu_arch_field_81': '64', 'cpu_details': 'ARM64 FP ASIMD AES | 2200 | 8', 'screen_w': 2340, 'screen_h': 1080, 'dpi': '295', 'mem_field_16': 5586, 'gpu_renderer': 'Mali-G57 MC2', 'gpu_version': 'OpenGL ES 3.2 v1.r38p1', 'model': 'samsung SM-A155F', 'os_version': 'Android OS 14 / API-34 (UP1A.231005.007/E156BXXS6AYD4)', 'carrier': 'airtel', 'net_type': 'CarrierDataNetwork', 'net_apn': 'airtel', 'net_gen': '4G', 'city': 'Coimbatore', 'state': 'TN', 'client_version_code': '2019121489', 'memory_sig_94': 'KqsHT54jON6bxITmlrRyOrXWBqKqZ4BoqPzT/mhtriAfRt2dt7gC8pnAJfj11alcEUA5sD8BshSYQhxXT9RFmU6YzcI1FKK4MwxJcF4+kvelPD1H', 'storage_95': 111207, 'hotfix_106': 'https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87', 'hotfix_hash_107': '1.763c4ba554933976', 'mem_60': 108009, 'mem_61': 3859, 'mem_62': 5023, 'mem_64': 3987, 'mem_65': 108009, 'mem_66': 3987, 'mem_67': 108009, 'field_70': 4, 'region_code_26': 'IND', 'field_104': 11921, 'default_client_version': '1.135.3', 'play_pkg': 'com.garena.game.ffi'}, 'DEFAULT': {'pkg_name': 'com.dts.freefireth', 'apk_hash': 'b8e0cd5e295eee42f5860d3c86e483dd', 'app_dir': '/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==', 'lib_arch': 'arm', 'lib_field_73': 2, 'lib_field_76': 1, 'cpu_arch_field_81': '32', 'cpu_details': 'ARMv7 VFPv3 NEON | 2002 | 8', 'screen_w': 1672, 'screen_h': 750, 'dpi': '338', 'mem_field_16': 3702, 'gpu_renderer': 'Mali-G52', 'gpu_version': 'OpenGL ES 3.2 v1.r38p1-01bet0-mbs2v41_0.6d20ec041e51b2f2d25dfc265586ebe8', 'model': 'samsung SM-E135F', 'os_version': 'Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)', 'carrier': 'airtel', 'net_type': 'CarrierDataNetwork', 'net_apn': 'airtel', 'net_gen': 'Cellular', 'city': 'Khulna', 'state': 'D', 'client_version_code': '2019121489', 'memory_sig_94': 'KqsHT3Yeqo3RLRl8efNiL3aL/1SHwlSrtK0DwNAqdkNBQz70TeVy+icaIwuR3UK4b65Uf3IG5xBFEv0uu+jQZI+rOYCmNCsXjJT4QcZaYgoaaUGG', 'storage_95': 111107, 'hotfix_106': 'https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6b2078db9d22dd98f8e9386a39af8462', 'hotfix_hash_107': '1.ca0297f5195a4bdf', 'mem_60': 52037, 'mem_61': 5355, 'mem_62': 3723, 'mem_64': 5483, 'mem_65': 52037, 'mem_66': 5483, 'mem_67': 52037, 'field_70': 2, 'region_code_26': 'ID', 'field_104': 53792, 'default_client_version': '1.135.3', 'play_pkg': 'com.dts.freefireth'}}

def _get_region_profile(region: str) -> Dict[str, Any]:
    return REGION_PROFILES.get((region or 'ID').upper(), REGION_PROFILES['DEFAULT'])

def get_app_version(region: str='ID') -> str:
    prof = _get_region_profile(region)
    try:
        return play_scraper(prof['play_pkg']).get('version') or prof['default_client_version']
    except Exception:
        return prof['default_client_version']

_BRR_14_1 = '088B823F5EADA61E020101000000000000130002001100014F7328B60F0000004676251400000000000000000000000000000000000000ff00000000cacfa16d'
_BRR_14_3 = '7e585b531407064e5c060f5c545605510454060e0f565a0855000f5700035a530501545107070f061109074b7d5c47424e1e061e091f1409034b0651787401576e46627e7d644e407464567f730e770f637c047f7f051506447b5a645670557f4279637f76515773704f597657585a5b565764410b115e59594c1e647e1a714642094a606a66470644425348544360134b7f4e400f6f7d705d426a1e410e0a150701447c7d404954417d7c43047e42537d64797c07467f780c5c6e0e797e0b140e4a460f6618536265196d0f7241625c4453437e5d4e1d7819574e44790c14044b1d704a5c70461740565e78586c404f455a5a03070f634e0640517f0a1b084b734f02707b5b4f79080300447a664575624c725b7d5552565b5c02051506004d060f475f4e737f7d5f0c677342414c7066536701705f70615d4c510f1b054b701a0652646507764e1d055e055f600257431957057013771c61070b150644504e7f50407c6e770763610345696871036442551d4b4c007f74720b1404064e49710113505e4479517a405363634a434207004e78014d5f784f700a15024a59444b5f7f5e5f5c774554435f1362705041547c6641190b6c6c4005'
_BRR_14_7 = '1c07444b420505050507161c627f716373697b5f547150535453'
_BRR_14_11 = 'bbSQ68RnTqvPAtV2KyoVlUpGpMXJXdsTiFVIfJ+7BSOgmZQUjUvIfl0abSNF8A1HaobXTtLCKIlke271rUesYIqWs6tBxcqptWSENyp+OpIiHEebgPPkp8mJfTKx7/xyTOd5+r5nUtDiWOsvk4x70kFRzYYsXslFyxgcs7i+Gd8pistEh4oIKBhK/pqObAPonP2MRfykXVlwr2aqYNWaiKvwg160yg5QMrxBhKPEktDUEREOLOOqTn7BgyPCchOSmO3O8665pTjHzZx4wKV+Hz7KcuPNqZMWBrsFwcw8/eACZfvSWDZKhXivvchspGQatFjdQV83z+czsP+ALOPx2Rvf1Yw1LAp5PgOw2clCOQ9hOxyyv8mq4RDK1cJDGOT/L8xrv08eZpExjA7g5P6uf0B8To3U8sKTKHevbdoRAC/lUfWL9PaS6jLp9cN9VLgpe1/xpLkc8dw9X4PpGswKOeeuR2Vm8oX15lhOWj3oLMfzgXssimHxrAQrRG/nHre5Nn4cXhnA/MAG3SrDErspw+lquHeq4ZGjUpxo+fjKk2SymcYgAO2RW0IsyV9b9vJ5j771OZd2PJs05ThGtVgFA/hWg/tAmYv5S0y4y52b1AOiaqtkmp6HNjguqYIaE90v5uOmlBOBeMwMD/Lb3mRs9vQRTZNxN3nsQ/2FZwMbt52n3pUNmSvfLyacmJ1nZy2LDTIXAbRXgk561x4='

def arafath_br_create_team(key, iv, game_version='1.135.3', region='BD'):
    reg = str(region or 'BD').upper()
    fields = {1: 1, 2: {2: bytes.fromhex('01'), 3: 1, 4: 3, 5: 'en', 8: [{1: 'IDC2', 3: reg}, {1: 'IDC3', 3: reg}, {1: 'IDC1', 3: reg}], 9: 2, 10: bytes.fromhex('01090a0b1219202729'), 11: 1, 13: 1, 14: {1: _BRR_14_1, 2: 181, 3: bytes.fromhex(_BRR_14_3), 4: 'vYY]', 6: 12, 7: bytes.fromhex(_BRR_14_7), 8: str(game_version or '1.135.2'), 9: 6, 10: 1, 11: b'\x03' + _BRR_14_11.encode()}, 19: 329, 21: bytes.fromhex('374f521955'), 24: OB56_MAP_RESOURCES}}
    return arafath_br_create_packet(arafath_br_create_proto(fields).hex(), _arafath_br_prefix(reg), key, iv)

def arafath_br_create_proto(fields):
    return create_proto(fields)

def arafath_br_create_packet(hex_data, prefix, key, iv):
    return create_packet(hex_data, prefix, key, iv)

def _arafath_br_prefix(region='BD'):
    reg = str(region).upper() if region else 'BD'
    if reg == 'IND':
        return '0514'
    if reg == 'BD':
        return '0519'
    return '0515'

def arafath_br_join_match(account_id, group_id, key, iv, region='BD', game_version='1.135.3'):
    reg = str(region or 'BD').upper()
    fields = {1: 4, 2: {1: int(account_id), 3: int(account_id), 4: bytes.fromhex('0107090a0b120f19202729'), 8: 1, 9: {1: '08FBA33B0522052002041B0222220007000C00010004000547E265AE1080779546762514110104076fa2e8770e748c3f6a68ed75000000ff08080500cacfa16d', 2: 235, 3: {14: 80, 11: 86}, 4: '{Y\\R', 6: 13, 7: {2: 4}, 8: str(game_version), 9: 2, 10: 1, 11: '0362625351'}, 10: str(group_id), 11: {1: 'IDC1', 2: 107, 3: reg}, 13: 'en', 16: '374f5219', 20: {1: 21}, 23: 'a_6534489873065906362', 24: 'https://dl-sg-production.freefiremobile.com/', 27: {1: 2, 2: 4}}}
    return arafath_br_create_packet(arafath_br_create_proto(fields).hex(), _arafath_br_prefix(reg), key, iv)

def arafath_br_start_match(account_id, key, iv, region='BD'):
    reg = str(region or 'BD').upper()
    fields = {1: 9, 2: {1: int(account_id), 7: {1: 'IDC1', 2: 410, 3: reg}}}
    return arafath_br_create_packet(arafath_br_create_proto(fields).hex(), _arafath_br_prefix(reg), key, iv)

def arafath_br_get_team(account_id, key, iv):
    return arafath_br_create_packet(arafath_br_create_proto({1: 72, 2: {1: int(account_id)}}).hex(), '0515', key, iv)

_REAL_CLIENT_PROFILE = {8: 'Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)', 9: 'Handheld', 12: 1672, 13: 750, 14: '338', 15: 'ARMv7 VFPv3 NEON | 2002 | 8', 16: 3702, 17: 'Mali-G52', 18: 'OpenGL ES 3.2 v1.r38p1-01bet0-mbs2v41_0.6d20ec041e51b2f2d25dfc265586ebe8', 24: 'Handheld', 25: 'samsung SM-E135F', 57: '7428b253defc164018c604a1ebbfebdf', 60: 52037, 61: 5355, 62: 3723, 63: 3, 64: 5483, 65: 52037, 66: 5483, 67: 52037, 74: '/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==/lib/arm', 77: '7428b253defc164018c604a1ebbfebdf|/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==/base.apk', 90: 'Khulna', 91: 'D', 94: 'KqsHT3Yeqo3RLRl8efNiL3aL/1SHwlSrtK0DwNAqdkNBQz70TeVy+icaIwuR3UK4b65Uf3IG5xBFEv0uu+jQZI+rOYCmNCsXjJT4QcZaYgoaaUGG', 96: '{"cur_rate":null,"support_etc2":false}', 104: 53792, 105: 1, 106: 'https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6b2078db9d22dd98f8e9386a39af8462', 107: DEFAULT_VERCFG_SIGN}

def _pb_encode_ordered(fields: Dict[int, Any]) -> bytes:
    buf = bytearray()
    for num in sorted((int(k) for k in fields.keys())):
        val = fields[num] if num in fields else fields.get(str(num))
        if val is None:
            continue
        if isinstance(val, bool):
            val = int(val)
        if isinstance(val, int):
            buf.extend(_pb_varint(num, val))
        elif isinstance(val, (bytes, bytearray)):
            buf.extend(_pb_length(num, bytes(val)))
        else:
            buf.extend(_pb_length(num, str(val)))
    return bytes(buf)

_FIELD_102_BYTES = bytes.fromhex('4503454457550c0766')

_OB56_102 = bytes.fromhex('4a521717585a5f0848530e170e58110d173a5d0508545c730914076a1507525b436b5a0162')
_OB56_108 = bytes.fromhex(
    '474752450101010074020000a1c032da9739fca9d42675b36ae2d8bb1eb62363db9e9aacf5e31b69bba429f196af2a8d'
    '07fc613241718f7b614109fa3ad737f74ed07d8102719606abe4a08b9535b4edebc820f32a71b5ec6c13691b95ff26dc'
    '3fc04c7b56961743ba398580cc82fe653005f417a05814f4d9a724a4b0c88954c141c765de7ee4833cf72db56cb65b04'
    '1440fbc85cb901eb6a8c391989645e18233d40eb488411d71cda9af027b9746d05a8d4eafa737db9dd4a876eee8ccb5a'
    '7d76ae9ac3c786a2e601bc0ebd50696a34b3b0e0e6ba74b4608cd73b3a513acda9eddc05d23dad74b4840d99e1c7abb7'
    'd880c1519806124ba63aeda42a5658e45b7311d5a7d0e1d1e17c95bb83c9f23c6d5ffa32ef2aa1314084727fff95704f'
    '5194e2f79cd02c5dd5407a31fade65f53246d7f1f2672ebad8ecbd5cef2f55358f20307b80642f2b694bb34bb51a3eeb'
    'f615f9e0dc8157f15adea4fb1187daeaf11141c5f4299bdfebf5da802ffcaa2d2c1dcda0ecba2af2fb95a03a93a60189'
    '508f1d55a3e8759fc12f1589a40be776f941250127a3a4c50cfb3c5272201181c615a479ff73b269f4d0ad427ec9579fe'
    'c714ce46821db1285f3aa6c4ac08c18d209dd1db665c497f24926fb63ffc299236bc12b8b0a8eec7b02fa1bd2a0d163b'
    '52520706a96aeda5b715144ad6f43760ac1b8e64d5513c4eb0a7beb8f1fc45acc92a8f7cee77fee3e3411a94fb81921a'
    'b347a61284d2031899677a0efe11a4fa40a46e53ff3d9e1e333de215eeaab16d8f16885c45f1a11cf28d4fe3d08f58d3'
    '4a0a326bb9bc4374fc5ebf3f8df781630b04d106791397c26a37f891aeb1722b72c3c21789f0753d63d508b2705d62a4b'
    '5671aefae8e902c041dea04bdbf71523a85bbbb3798e162133017d4751665cd1f6f3959dd5d48d7873541b8c0ade5731'
    'e94b8177f6b089'
)

def _build_real_login_fields(access_token, open_id, platform, client_version, dev=None, lang_code='en', region='BD', client_version_code=None) -> Dict[int, Any]:
    plat_str = str(platform)
    plat_int = int(platform) if str(platform).isdigit() else 4
    reg = _canonical_region(region)
    prof = _get_region_profile(reg)
    f = dict(_REAL_CLIENT_PROFILE)
    if isinstance(dev, dict):
        if dev.get('system_software'):
            f[8] = str(dev['system_software'])
        if dev.get('screen_width'):
            try:
                f[12] = int(dev['screen_width'])
            except Exception:
                pass
        if dev.get('screen_height'):
            try:
                f[13] = int(dev['screen_height'])
            except Exception:
                pass
        if f.get(12, 0) < f.get(13, 0):
            f[12], f[13] = (f[13], f[12])
        if dev.get('screen_dpi'):
            f[14] = str(dev['screen_dpi'])
        if dev.get('processor_details'):
            f[15] = str(dev['processor_details'])
        if dev.get('memory'):
            try:
                f[16] = int(dev['memory'])
            except Exception:
                pass
        if dev.get('gpu_renderer'):
            f[17] = str(dev['gpu_renderer'])
        if dev.get('gpu_version'):
            f[18] = str(dev['gpu_version'])
        if dev.get('model'):
            br = str(dev.get('brand') or '').strip()
            md = str(dev['model']).strip()
            f[25] = md if not br or md.lower().startswith(br.lower()) else f'{br} {md}'
    dev_id = (dev or {}).get('unique_device_id') or f'Google|{uuid.uuid4()}'
    area_pool = _REGIONAL_AREAS.get(reg, _REGIONAL_AREAS['BD'])
    city_name, state_code = area_pool[abs(hash(str(dev_id))) % len(area_pool)]
    _eff_cv = '1.135.3'
    _eff_cvc = '2019121489'
    _cip = str((dev or {}).get('client_ip') or '')
    if (not _cip) or _cip == 'direct' or (reg in ('ME', 'BR', 'NA', 'US', 'SAC', 'EUROPE', 'CIS', 'RU') and _cip.startswith(('103.', '27.', '202.', '110.'))):
        _cip = _get_regional_ip(reg)
    f.update({
        3: str(datetime.now())[:-7], 4: 'free fire', 5: 1 if plat_str in ('1', '4') else plat_int,
        7: _eff_cv, 11: 'CarrierDataNetwork', 19: dev_id, 20: _cip,
        21: lang_code, 22: str(open_id), 23: plat_str, 26: reg, 29: str(access_token), 30: 1,
        42: 'Cellular', 73: 1, 74: '/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/lib/arm64',
        76: 1, 77: '2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/base.apk',
        78: 3, 79: 2, 81: '64', 83: _eff_cvc, 85: 3, 86: 'OpenGLES2', 87: 8191, 88: plat_int,
        90: city_name, 91: state_code, 92: random.randint(8000, 18000), 93: 'android',
        95: int(prof.get('storage_95', 111107)), 97: 1, 98: 1, 99: plat_str, 100: plat_str,
        102: _OB56_102, 103: 1,
        106: 'https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685',
        107: DEFAULT_VERCFG_SIGN, 108: _OB56_108,
    })
    if reg == 'IND':
        f.update({
            57: 'dd9d4c174e0472d34b7fd34bd5924bc9',
            73: 3,
            74: '/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/lib/arm64',
            76: 3,
            77: 'dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/base.apk',
            106: 'https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87',
            107: DEFAULT_VERCFG_SIGN,
        })
    return f

async def get_payload(access_token, open_id, platform, version, lang_code='en', region='ID', uid_hint=None, client_version_code=None):
    dev = get_device_for_account(str(uid_hint or open_id))
    major_login = _build_real_login_fields(access_token, open_id, platform, version, dev=dev, lang_code=lang_code, region=region, client_version_code=client_version_code)
    get_login_data = dict(major_login)
    get_login_data[99] = '0'
    get_login_data[103] = 1
    proto1 = _pb_encode_ordered(major_login).hex()
    proto2 = _pb_encode_ordered(get_login_data).hex()
    return (bytes.fromhex(encrypt_aes(proto1)), bytes.fromhex(encrypt_aes(proto2)))

async def build_majorlogin_payload(open_id, access_token, platform, client_version, dev, region='BD', client_version_code=None):
    try:
        f = _build_real_login_fields(access_token, open_id, platform, client_version, dev=dev, region=region, client_version_code=client_version_code)
        return encrypt_api_bytes(_pb_encode_ordered(f))
    except Exception as e:
        print_error(f'build_majorlogin_payload: {e}')
        return None

async def gl_major_login(payload, login_url, release_version):
    url = f"{login_url.rstrip('/')}/MajorLogin"
    from urllib.parse import urlparse as _urlp
    _ml_host = _urlp(url).hostname or 'loginbp.ppmainecoonghj.com'
    try:
        import aiohttp, ssl
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=ssl_context)
        async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=15)) as session:
            response_content = b''
            got_ok = False
            for rver in _http_rel_candidates(release_version, _ml_host):
                req_headers = {'Host': _ml_host, 'Accept': '*/*', 'Accept-Encoding': 'deflate, gzip', 'Content-Type': 'application/x-www-form-urlencoded', 'ReleaseVersion': rver, 'User-Agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)', 'X-GA': 'v1 1', 'X-GA-SV': str(int(time.time())), 'X-Unity-Version': '2018.4.12f1'}
                async with session.post(url, headers=req_headers, data=payload) as response:
                    response_content = await response.read()
                    print_info(f'MAJOR-LOGIN status={response.status} rel={rver} len={len(response_content)}')
                    if _check_majorlogin_ban(None, response_content):
                        return 'BANNED'
                    if response.status in (401, 500):
                        continue
                    if response.status != 200 or len(response_content) < 40:
                        return None
                    _HTTP_REL_OVERRIDE[_ml_host] = rver
                    got_ok = True
                    break
            if not got_ok:
                return None
            best = None
            best_score = -1
            best_off = 0
            for offset in [0, 64, 48, 32, 80, 16, 128, 8, 96, 60, 56, 40, 24, 20, 12, 4]:
                if offset >= len(response_content):
                    continue
                cb = response_content[offset:]
                cand = None
                try:
                    cand = decode_protobuf_dict_safe(cb)
                except Exception:
                    cand = None
                if not cand:
                    try:
                        c2 = _decode_proto_manual(cb)
                        if c2:
                            cand = {str(k): {'data': v} for k, v in c2.items()}
                    except Exception:
                        cand = None
                if not cand:
                    continue
                keys = set(cand.keys())
                has_jwt = '8' in keys or 8 in keys
                has_url = '10' in keys or 10 in keys
                score = len(cand) + (100 if has_jwt else 0) + (50 if has_url else 0)
                if score > best_score:
                    best = cand
                    best_score = score
                    best_off = offset
                if has_jwt and has_url:
                    break
            if not best or ('8' not in best and 8 not in best):
                version_config_invalidate()
                return None
            best['__RAW_HEX__'] = response_content.hex()
            best['__OFFSET__'] = best_off
            return best
    except Exception as e:
        print_error(f'MAJOR-LOGIN {e}')
        return None

async def gl_get_login_data(payload, jwt_token, server_url, release_version):
    url = f"{server_url.rstrip('/')}/GetLoginData"
    _host = server_url.replace('https://', '').replace('http://', '').split('/')[0] or 'clientbp.ppmainecoonghj.com'
    try:
        import aiohttp, ssl
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=ssl_ctx)
        async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=10)) as s:
            for rver in _http_rel_candidates(release_version, _host):
                hdrs = {'Host': _host, 'Accept': '*/*', 'Accept-Encoding': 'deflate, gzip', 'Authorization': f'Bearer {jwt_token}', 'Content-Type': 'application/x-www-form-urlencoded', 'ReleaseVersion': rver, 'User-Agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)', 'X-GA': 'v1 1', 'X-GA-SV': str(int(time.time())), 'X-Unity-Version': '2018.4.12f1'}
                async with s.post(url, headers=hdrs, data=payload) as r:
                    if r.status in (401, 500):
                        continue
                    if r.status != 200:
                        return None
                    _HTTP_REL_OVERRIDE[_host] = rver
                    content = await r.read()
                    for off in [0, 64, 48, 32, 80, 16, 128, 8, 96]:
                        if off >= len(content):
                            continue
                        try:
                            from protobuf_decoder.protobuf_decoder import Parser
                            c = {str(f.id): f for f in Parser().parse(content[off:])}
                            if c and len(c) >= 3:
                                return c
                        except Exception:
                            pass
                    return None
        return None
    except Exception:
        return None

def _check_majorlogin_ban(proto, raw_bytes: bytes=b'') -> bool:
    _BAN_STATUS = {2, 3, 8, 9, 10, 14, 15}
    status = getattr(proto, 'status', None) or getattr(proto, 'error_code', None)
    if status in _BAN_STATUS:
        return True
    _BAN_WORDS = ('protection bypass', 'ban', 'suspend', 'frozen', 'terminat', 'block', 'disabled', 'restricted', 'abnormal data', 'abnormal_game_client', 'modifier')
    msg = str(getattr(proto, 'error_msg', '') or getattr(proto, 'msg', '') or '').lower()
    if any((w in msg for w in _BAN_WORDS)):
        return True
    if raw_bytes:
        low_raw = raw_bytes.decode('latin1', errors='ignore').lower()
        if any((w in low_raw for w in ('protection bypass', 'suspended', 'account banned', 'frozen', 'abnormal data', 'abnormal_game_client', 'modifiers'))):
            return True
    return False

async def send_majorlogin(data, release_version, server_url):
    try:
        url = f'{server_url}MajorLogin' if server_url.endswith('/') else f'{server_url}/MajorLogin'
        from urllib.parse import urlparse as _urlp
        _ml_host = _urlp(url).hostname or 'loginbp.ppmainecoonghj.com'
        r = None
        for rver in _http_rel_candidates(release_version, _ml_host):
            hdrs = headers.copy()
            hdrs['ReleaseVersion'] = rver
            hdrs['X-GA-SV'] = str(int(time.time()))
            hdrs['Host'] = _ml_host
            r = await client.post(url, headers=hdrs, data=data)
            if r.status_code == 200:
                _HTTP_REL_OVERRIDE[_ml_host] = rver
                break
            if r.status_code not in (401, 500) and 'PROTOCOL_NOT_AVAILABLE' not in (r.text or ''):
                break
        if r is None or r.status_code != 200:
            print_error(f"[MAJORLOGIN] HTTP {getattr(r, 'status_code', '?')}")
            return None
        c = r.content
        if _check_majorlogin_ban(None, c):
            return 'BANNED'
        if len(c) < 40:
            return None
        for off in [0, 64] + list(range(128)):
            try:
                m = thunderFF_pb2.MajorLoginRes()
                m.ParseFromString(c[off:])
                if _check_majorlogin_ban(m, c):
                    return 'BANNED'
                if m.region and m.token:
                    return m
            except Exception:
                continue
        version_config_invalidate()
        return None
    except Exception as e:
        print_error(f'[MAJORLOGIN] {e}')
        if 'DecodeError' in repr(e):
            version_config_invalidate()
        return None

async def send_getlogin(data, base_url, token, release_version):
    try:
        url = f"{base_url.rstrip('/')}/GetLoginData"
        try:
            from urllib.parse import urlparse as _urlp
            _gl_host = _urlp(base_url).hostname or 'clientbp.ppmainecoonghj.com'
        except Exception:
            _gl_host = 'clientbp.ppmainecoonghj.com'
        r = None
        for rver in _http_rel_candidates(release_version, _gl_host):
            hdrs = headers.copy()
            hdrs['ReleaseVersion'] = rver
            hdrs['X-GA-SV'] = str(int(time.time()))
            hdrs['Authorization'] = f'Bearer {token}'
            hdrs['Host'] = _gl_host
            r = await client.post(url, headers=hdrs, data=data)
            if r.status_code == 200:
                _HTTP_REL_OVERRIDE[_gl_host] = rver
                break
            if r.status_code not in (401, 500) and 'PROTOCOL_NOT_AVAILABLE' not in (r.text or ''):
                break
        if r is None or r.status_code != 200:
            return None
        c = r.content
        rp = thunderFF_pb2.GetLoginDataRes()
        ok = False
        try:
            rp.ParseFromString(c)
            if rp.functional_addrs or rp.informational_addrs:
                ok = True
        except Exception:
            pass
        if not ok:
            for off in range(min(128, len(c))):
                try:
                    cand = thunderFF_pb2.GetLoginDataRes()
                    cand.ParseFromString(c[off:])
                    if cand.functional_addrs or cand.informational_addrs:
                        rp = cand
                        break
                except Exception:
                    continue
        dd = {}
        try:
            man = _decode_proto_manual(c)
            if man:
                dd = {str(k): {'data': v} for k, v in man.items()}
            else:
                parsed = Parser().parse(c.hex())
                dd = await parse_results(parsed)
        except Exception:
            pass
        return (rp, dd)
    except Exception:
        return None

async def send_ping(account_id, token, release_version, ping_url=None):
    try:
        try:
            acc = int(account_id)
        except Exception:
            acc = 0
        now_ms = int(time.time() * 1000)
        payload = struct.pack('<Q', acc & 18446744073709551615) + struct.pack('<Q', now_ms & 18446744073709551615)
        req_id = secrets.token_urlsafe(18)[:22]
        _p_url = str(ping_url or PING_URL)
        _p_host = _p_url.replace('https://', '').replace('http://', '').split('/')[0]
        for rver in _http_rel_candidates(release_version, _p_host):
            hdrs = {'accept': '*/*', 'accept-encoding': 'deflate, gzip', 'authorization': f'Bearer {token}', 'content-type': 'application/x-www-form-urlencoded', 'releaseversion': rver, 'user-agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)', 'x-ga': 'v1 1', 'x-unity-version': '2018.4.12f1'}
            r = await client.post(_p_url, headers=hdrs, content=payload, timeout=PING_TIMEOUT)
            if r.status_code == 200:
                _HTTP_REL_OVERRIDE[_p_host] = rver
                return True
            if r.status_code not in (401, 500):
                return False
        return False
    except Exception:
        return False

async def ping_worker(account_id, token, release_version, region='ID', ping_url=None):
    if not ENABLE_HTTP_PING:
        return
    _purl = str(ping_url or PING_URL)
    uid_str = str(account_id)
    ok_count = 0
    fails = 0
    try:
        await asyncio.sleep(5.0 + random.uniform(0, 2.0))
        while True:
            ok = await send_ping(uid_str, token, release_version, _purl)
            if ok:
                ok_count += 1
                fails = 0
                if DEBUG_TEAM_PACKETS and ok_count % 10 == 0:
                    print_info(f'[PING] {uid_str} OK total={ok_count}')
            else:
                fails += 1
                if DEBUG_TEAM_PACKETS and fails <= 3:
                    print_warning(f'[PING] {uid_str} fail #{fails}')
            await asyncio.sleep(max(5.0, PING_INTERVAL + random.uniform(-3.0, 3.0)))
    except asyncio.CancelledError:
        pass
    finally:
        if DEBUG_TEAM_PACKETS:
            print_info(f'[PING] Stopped {uid_str} OK={ok_count}')

async def build_tcp_startup_packet(account_id, token, server_time, key, iv, region='ID', typ='OnLine'):
    if isinstance(key, str) and key:
        try:
            key = bytes.fromhex(key)
        except Exception:
            key = AES_KEY
    elif isinstance(key, dict) and '__bytes_hex__' in key:
        try:
            key = bytes.fromhex(key['__bytes_hex__'])
        except Exception:
            key = AES_KEY
    elif not isinstance(key, (bytes, bytearray)):
        key = AES_KEY
    if isinstance(iv, str) and iv:
        try:
            iv = bytes.fromhex(iv)
        except Exception:
            iv = AES_IV
    elif isinstance(iv, dict) and '__bytes_hex__' in iv:
        try:
            iv = bytes.fromhex(iv['__bytes_hex__'])
        except Exception:
            iv = AES_IV
    elif not isinstance(iv, (bytes, bytearray)):
        iv = AES_IV
    uid_hex = f'{int(account_id):016x}'
    ts_hex = f'{int(server_time):08x}'
    enc = (await aes_encrypt(token.encode(), key, iv)).hex()
    enc_len = f'{len(enc) // 2:08x}'
    reg = str(region).upper() if region else 'BD'
    if typ == 'OnLine':
        pfx = '7319' if reg in ('ID', 'BD') else '7314' if reg == 'IND' else '7315'
        return f'{pfx}{uid_hex}{ts_hex}00000000{ts_hex}{enc_len}{enc}'
    pfx = '9219' if reg in ('ID', 'BD') else '9214' if reg == 'IND' else '9215'
    return f'{pfx}{uid_hex}{ts_hex}{enc_len}{enc}'

async def send_keep_alive(region='BD'):
    try:
        reg = str(region).upper() if region else 'BD'
        return bytes.fromhex('0219' if reg in ('ID', 'BD') else '0214' if reg == 'IND' else '0215')
    except Exception:
        return bytes.fromhex('0219')

BR_HEX = '12ff093a111a064555524f50450a044944433110aa013a101a064555524f50450a044944433210316290094207312e3133352e320a80013038384638324246303241393637363730323031303130303030303030303030303030313630303031303031353030303232324639374545453046303030303030343637363235313430303030303030303030303030303030303030303030303030303030303030303030303066663030303030303030636163666131366410241afb02735d5e571400024a775d45414d1a041b1c001f11010449715f4243481a001e1d071c1703004b1a4066785c524570735c51486775421b5c5a4c07504042685a63610816054e19025e75196001477c015165406370195f5547404e4550640103020f1304064863754268676c755f65576e40467e5f0a417a4701026d675d6e73670b1108495a4c6a0b78470b740065645e525a057258425f584a447d4e6759440c11044e7c596d7f4b625f7d04055a47505c4e1d6b5b4107447d7201057d7f0f14084e430457674f7e517d72015172415d027473577c4d615f79535256780911030f4d5e027a797f614165067806505d53777750475e75064257076500460817014e741e7e5078487e7a7c465e7669767153497064605a7376677773550d160148037e18675966787f4c42607a645f577e7b441b460776026b18685d0b110205490060020f70676175654674706671797f41067346677c4e06585e780f15074c57047b40517075415f6364027259674b5b0166407f7340600407770a22047a5d5c52300b3a0a16730506716272751613480350015ae90403626253513635686e556f4e36416456324b796f566c636f477776484f624e56526c4d727073504b4f43654177616848494176795556497273743752737149734a7a786b3247525268377a2f637664626d504f6a73552f79626d38547a4c69586d2f474351696d494b53486833447955726f39515152756c34545350626d6d624b7949565937545671577059455372323646572f59624578507338514f706d317372785455736c30796a434144444d4f34616a654b615753366361496c554b4963797a494e396d52516f715277687939797257476d337a644345337a6a61436f492f5a585233656f65365a42647a64677654636b6b665733356e4d4c6a6a565072564b6433523172756174394e50514150724a5546627859696c4c5a3859707336654d5447666b6649793574666a526c314d4648706b51774c6373374439656378566c41636f374e664f6d2b30654756466c4434744478706771385533595973587645384842502f70666c767a737138316a32524f4d7857437556445442492f684735625462773166456e4249725162762b636144775147696f74554e316d4c4b77734379456f4766706746614251457645672b736a764c4c78704743334c304a5344532f74526169504354553344374e6249306547516651622f5a466f4c36455630775a324d6f583932414c572f5049752f56634663584e70596b356f7966326151416a536971486a2f363276354843644f525551303578754e6171795251625653704654303137655237675255636b4966366c6f447476342b514e4a4670766d74757077707774396a5a5974437a4b56743657726d6e36785837706658456251555434684f37580a0101100140014a0801090a0b121920275801a201050803108b03a201050804108803a20105080510c001a20105081d10cc01a2010408161078a20105080e10af01a2010208150801'

async def start_game_battle_royale(region, client_version, writer, key, iv):
    packet = bytes.fromhex(BR_HEX)
    try:
        proto = thunderFF_pb2.StartMatch()
        proto.ParseFromString(packet)
        if hasattr(proto.main, 'region_list') and len(proto.main.region_list) > 0:
            proto.main.region_list[0].region = region
            if len(proto.main.region_list) > 1:
                proto.main.region_list[1].region = region
        if hasattr(proto.main, 'client_version'):
            proto.main.client_version.remote_version = client_version
        packet = proto.SerializeToString()
    except Exception:
        pass
    enc = (await aes_encrypt(packet, key, iv)).hex()
    plen = len(enc) // 2
    hl = hex(plen)[2:]
    hl = hl if len(hl) > 1 else '0' + hl
    reg = str(region).upper() if region else 'BD'
    pfx = '031900' if reg in ('BD', 'ID') else '031400' if reg == 'IND' else '031500'
    final = pfx + '0' * (6 - len(hl)) + hl + enc
    writer.write(bytes.fromhex(final))
    await writer.drain()
    print_info(f'[BR] search sent ({plen}B) R={reg}')

def _udp_send(loop, sock_or_transport, data: bytes, addr):
    if hasattr(sock_or_transport, 'sendto') and not isinstance(sock_or_transport, socket.socket):
        sock_or_transport.sendto(data, addr)
        return None
    return loop.sock_sendto(sock_or_transport, data, addr)

def _sync_has_ssan_zig(n):
    z = (n << 1) & 18446744073709551615
    out = bytearray()
    while z >= 128:
        out.append((z & 127) | 128)
        z >>= 7
    out.append(z)
    return bytes(out)

async def has_ssan_zig(n):
    return _sync_has_ssan_zig(n)

def _uleb_raw(n):
    out = bytearray()
    while True:
        b = n & 127
        n >>= 7
        if n:
            out.append(b | 128)
        else:
            out.append(b)
            break
    return bytes(out)

_ULEB_SMALL = tuple(_uleb_raw(i) for i in range(4096))

def _sync_uleb_encode(n):
    if 0 <= n < 4096:
        return _ULEB_SMALL[n]
    return _uleb_raw(n)

async def uleb_encode(n):
    return _sync_uleb_encode(n)

def _sync_zigzag_encode_signed(n):
    try:
        n = int(n)
    except Exception:
        n = 0
    zz = (n << 1) ^ (n >> 63)
    if zz < 0:
        zz = -zz
    out = bytearray()
    while True:
        b = zz & 127
        zz >>= 7
        if zz:
            b |= 128
        out.append(b)
        if not zz:
            break
    return bytes(out)

async def zigzag_encode_signed(n):
    return _sync_zigzag_encode_signed(n)

def _sync_tea_enc(v0, v1, k0, k1, k2, k3):
    s = 0
    delta = _DELTA
    for _ in range(_ROUNDS):
        s = (s + delta) & 4294967295
        v0 = (v0 + ((((v1 << 4) & 4294967295) + k0) & 4294967295 ^ (v1 + s) & 4294967295 ^ ((v1 >> 5) + k1) & 4294967295)) & 4294967295
        v1 = (v1 + ((((v0 << 4) & 4294967295) + k2) & 4294967295 ^ (v0 + s) & 4294967295 ^ ((v0 >> 5) + k3) & 4294967295)) & 4294967295
    return (v0, v1)

async def tea_enc(v0, v1, k0, k1, k2, k3):
    return _sync_tea_enc(v0, v1, k0, k1, k2, k3)

def _sync_tea_dec(v0, v1, k0, k1, k2, k3):
    delta = _DELTA
    s = (delta * _ROUNDS) & 4294967295
    for _ in range(_ROUNDS):
        v1 = (v1 - ((((v0 << 4) & 4294967295) + k2) & 4294967295 ^ (v0 + s) & 4294967295 ^ ((v0 >> 5) + k3) & 4294967295)) & 4294967295
        v0 = (v0 - ((((v1 << 4) & 4294967295) + k0) & 4294967295 ^ (v1 + s) & 4294967295 ^ ((v1 >> 5) + k1) & 4294967295)) & 4294967295
        s = (s - delta) & 4294967295
    return (v0, v1)

async def tea_dec(v0, v1, k0, k1, k2, k3):
    return _sync_tea_dec(v0, v1, k0, k1, k2, k3)

def _sync_tea_cbc_encrypt(padded, key_bytes):
    k0, k1, k2, k3 = struct.unpack_from('<4I', key_bytes, 0)
    n = len(padded)
    out = bytearray(n)
    unpack_2I = struct.unpack_from
    pack_2I = struct.pack_into
    pc0 = pc1 = 0
    pi0 = pi1 = 0
    delta = _DELTA
    rounds = _ROUNDS
    M = 4294967295
    for i in range(0, n, 8):
        p0, p1 = unpack_2I('<2I', padded, i)
        x0 = p0 ^ pc0
        x1 = p1 ^ pc1
        v0, v1 = x0, x1
        s = 0
        for _ in range(rounds):
            s = (s + delta) & M
            v0 = (v0 + ((((v1 << 4) & M) + k0) & M ^ (v1 + s) & M ^ ((v1 >> 5) + k1) & M)) & M
            v1 = (v1 + ((((v0 << 4) & M) + k2) & M ^ (v0 + s) & M ^ ((v0 >> 5) + k3) & M)) & M
        o0 = v0 ^ pi0
        o1 = v1 ^ pi1
        pack_2I('<2I', out, i, o0, o1)
        pc0, pc1 = o0, o1
        pi0, pi1 = x0, x1
    return bytes(out)

async def tea_cbc_encrypt(padded, key_bytes):
    return _sync_tea_cbc_encrypt(padded, key_bytes)

def _sync_tea_cbc_decrypt(body, key_bytes):
    k0, k1, k2, k3 = struct.unpack_from('<4I', key_bytes, 0)
    n = len(body)
    out = bytearray(n)
    unpack_2I = struct.unpack_from
    pack_2I = struct.pack_into
    pi0 = pi1 = 0
    pc0 = pc1 = 0
    delta = _DELTA
    rounds = _ROUNDS
    M = 4294967295
    s_init = (delta * rounds) & M
    for i in range(0, n, 8):
        b0, b1 = unpack_2I('<2I', body, i)
        v0 = b0 ^ pi0
        v1 = b1 ^ pi1
        s = s_init
        for _ in range(rounds):
            v1 = (v1 - ((((v0 << 4) & M) + k2) & M ^ (v0 + s) & M ^ ((v0 >> 5) + k3) & M)) & M
            v0 = (v0 - ((((v1 << 4) & M) + k0) & M ^ (v1 + s) & M ^ ((v1 >> 5) + k1) & M)) & M
            s = (s - delta) & M
        pack_2I('<2I', out, i, v0 ^ pc0, v1 ^ pc1)
        pc0, pc1 = b0, b1
        pi0, pi1 = v0, v1
    return bytes(out)

async def tea_cbc_decrypt(body, key_bytes):
    return _sync_tea_cbc_decrypt(body, key_bytes)

def _sync_build_padded(content):
    pad_len = (8 - (len(content) + 10) % 8) % 8
    return bytes([pad_len, 0, 0]) + b'\x00' * pad_len + content + b'\x00' * 7

async def build_padded(content):
    return _sync_build_padded(content)

def _sync_encode_header(layout, so, cmd, oid, flags, length, k, v80):
    out = bytearray()
    for code in layout:
        if code == 0:
            val = so
        elif code == 1:
            val = cmd
        elif code == 2:
            val = oid
        elif code == 3:
            val = flags
        else:
            val = length
        if _FIELD_SIZES[code] == 1:
            out.append((val & 255) ^ k)
        else:
            v = ((val & 65535) ^ v80) & 65535
            out.append(v & 255)
            out.append((v >> 8) & 255)
    return bytes(out)

async def encode_header(layout, so, cmd, oid, flags, length, k, v80):
    return _sync_encode_header(layout, so, cmd, oid, flags, length, k, v80)

def _sync_crc7_buff(crc, buf):
    c = crc & 127
    tbl = CRC7_TABLE
    for b in buf:
        c = tbl[((c << 1) ^ b) & 255]
    return c & 127

async def crc7_buff(crc, buf):
    return _sync_crc7_buff(crc, buf)

def _sync_sv_frame(msg_key, layout, so, cmd, oid, flags, content, key, encrypted=True):
    k = key[0]
    v80 = (k << 8 | k) & 65535
    body = _sync_tea_cbc_encrypt(_sync_build_padded(content), key) if encrypted else content
    hdr = _sync_encode_header(layout, so, cmd, oid, flags, len(body), k, v80)
    pkt = bytearray(2 + len(hdr) + len(body))
    pkt[0] = msg_key
    pkt[2:2 + len(hdr)] = hdr
    pkt[2 + len(hdr):] = body
    pkt[1] = _sync_crc7_buff(0, memoryview(pkt)[2:]) & 127
    return bytes(pkt)

async def sv_frame(msg_key, layout, so, cmd, oid, flags, content, key, encrypted=True):
    return _sync_sv_frame(msg_key, layout, so, cmd, oid, flags, content, key, encrypted=encrypted)

def _sync_build_packet(msg_key, layout, so, cmd, oid, flags, content, key, encrypted=True):
    k = key[0]
    v80 = (k << 8 | k) & 65535
    body = _sync_tea_cbc_encrypt(_sync_build_padded(content), key) if encrypted else content
    hdr = _sync_encode_header(layout, so, cmd, oid, flags, len(body), k, v80)
    pkt = bytearray(2 + len(hdr) + len(body))
    pkt[0] = msg_key
    pkt[2:2 + len(hdr)] = hdr
    pkt[2 + len(hdr):] = body
    pkt[1] = _sync_crc7_buff(0, memoryview(pkt)[2:]) & 127
    return bytes(pkt)

async def build_packet(msg_key, layout, so, cmd, oid, flags, content, key, encrypted=True):
    return _sync_build_packet(msg_key, layout, so, cmd, oid, flags, content, key, encrypted=encrypted)

_LAYOUT_CACHE: Dict[str, Tuple[list, list]] = {}

def _sync_layouts_from_mask(mask):
    ms = str(mask).strip()
    cached = _LAYOUT_CACHE.get(ms)
    if cached is not None:
        return cached
    ru = [int(c) for c in ms]
    nr = [c for c in ru if c != 2]
    res = (ru, nr)
    if len(_LAYOUT_CACHE) < 1024:
        _LAYOUT_CACHE[ms] = res
    return res

async def layouts_from_mask(mask):
    return _sync_layouts_from_mask(mask)

def _sync_build_hello_packet(text, key, layout):
    data = text.encode('utf-8')
    if len(data) > 25:
        raise ValueError('too long')
    content = b'\x10\x00\x00\x00' + data + b'\x00' * (29 - 4 - len(data))
    k = key[0] if key else 10
    v80 = (k << 8 | k) & 65535
    layout = [int(c) for c in str(layout).strip()] if isinstance(layout, str) else list(layout)
    padded = _sync_build_padded(content)
    enc_body = _sync_tea_cbc_encrypt(padded, key)
    hdr = _sync_encode_header(layout, 1, 1, 0, 1, len(enc_body), k, v80)
    pkt = bytearray(2 + len(hdr) + len(enc_body))
    pkt[0] = 99
    pkt[2:2 + len(hdr)] = hdr
    pkt[2 + len(hdr):] = enc_body
    pkt[1] = _sync_crc7_buff(0, memoryview(pkt)[2:]) & 127
    return bytes(pkt).hex()

async def build_hello_packet(text, key, layout):
    return _sync_build_hello_packet(text, key, layout)

def _sync_classify(frame):
    cmd = frame['cmd']
    name = MESSAGE_ID_TO_NAME.get(cmd, f'UNKNOWN_{cmd}')
    if name == 'UDP_HELLO':
        return 'HELLO'
    if name == 'UDP_ACK':
        return 'ACK'
    if name == 'UDP_PING':
        return 'PING'
    if name == 'RUDP_JOIN_MATCH':
        return 'JOIN_MATCH'
    if name.startswith('RUDP_'):
        return name
    if name.startswith('UDP_'):
        return name
    return 'DATA'

async def classify(frame):
    return _sync_classify(frame)

def _sync_reply_for(frame, key, mask, ack_key=104, ping_key=109, hello_key=91, ack_style='short'):
    _, nr = _sync_layouts_from_mask(mask)
    typ = _sync_classify(frame)
    if typ == 'HELLO':
        if ack_style == 'echo':
            content = frame['content'] if frame['content'] else b'\x10\x00\x00\x00'
            return (typ, _sync_build_packet(hello_key, nr, 1, 1, None, 1, content, key))
        return (typ, _sync_build_packet(ack_key, nr, 0, 2, None, 1, b'\x01\x00', key))
    if typ == 'ACK':
        return (typ, None)
    if typ == 'PING':
        c = frame['content']
        counter = c[:4] if len(c) >= 4 else c
        return (typ, _sync_build_packet(ping_key, nr, 0, 3, None, 0, counter + b'\x00\x00\x00', key, encrypted=False))
    if typ == 'JOIN_MATCH':
        oid = frame.get('orderId')
        ack_val = ((int(oid) + 1) & 0xFFFF) if oid is not None else 2
        return (typ, _sync_build_packet(ack_key, nr, 0, 2, None, 1, struct.pack('<H', ack_val), key))
    return (typ, None)

async def reply_for(frame, key, mask, ack_key=104, ping_key=109, hello_key=91, ack_style='short'):
    return _sync_reply_for(frame, key, mask, ack_key=ack_key, ping_key=ping_key, hello_key=hello_key, ack_style=ack_style)

_PROC_T0 = time.monotonic()

async def keepalive_ping(sock, ip, port, key_bytes, mask, stop_event):
    nr = _sync_layouts_from_mask(mask)[1]
    ping_keys = [102, 109, 105, 108, 107, 110, 111, 112]
    loop = asyncio.get_running_loop()
    i = 0
    while not stop_event.is_set():
        pk = ping_keys[i % len(ping_keys)]
        counter = (int((time.monotonic() - _PROC_T0) * 1000) + 120000) & 4294967295
        pkt = _sync_build_packet(pk, nr, 0, 3, None, 0, struct.pack('<I', counter) + b'\x00\x00', key_bytes, encrypted=False)
        try:
            res = _udp_send(loop, sock, pkt, (ip, port))
            if res is not None:
                await res
        except Exception:
            pass
        i += 1
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=bypass_packet_jitter(_adaptive_ping_interval(), 0.3))
        except asyncio.TimeoutError:
            pass

def _sync_try_header(buf, layout, k, v80):
    off = 2
    n = len(buf)
    out = {}
    for code in layout:
        size = _FIELD_SIZES[code]
        if off + size > n:
            return None
        out[_FIELD_NAMES[code]] = (buf[off] ^ k) if size == 1 else (((buf[off] | (buf[off + 1] << 8)) ^ v80) & 65535)
        off += size
    out['headerLen'] = off
    return out

async def try_header(buf, layout, k, v80):
    return _sync_try_header(buf, layout, k, v80)

def _sync_oicq_unpad(padded):
    if not padded or len(padded) < 8:
        return None
    if padded[-7:] != b'\x00\x00\x00\x00\x00\x00\x00':
        return None
    pad_len = padded[0] & 7
    s = 3 + pad_len
    e = len(padded) - 7
    return padded[s:e] if s < e else b''

async def oicq_unpad(padded):
    return _sync_oicq_unpad(padded)

def _sync_decode_packet(packet, key, mask=None, needed_cmds=None):
    data = bytes(packet) if isinstance(packet, (bytes, bytearray, memoryview)) else bytes.fromhex(packet)
    n = len(data)
    if n < 8:
        return None
    k = key[0]
    v80 = (k << 8 | k) & 65535
    crc_ok = None
    candidates = []
    if mask:
        ru, nr = _sync_layouts_from_mask(mask)
        layouts = (('RUDP', ru), ('nonRUDP', nr))
    else:
        layouts = [('RUDP', list(p)) for p in itertools.permutations([0, 1, 2, 3, 4])]
        layouts += [('nonRUDP', list(p)) for p in itertools.permutations([0, 1, 3, 4])]
    for kind, layout in layouts:
        f = _sync_try_header(data, layout, k, v80)
        if not f:
            continue
        if f['flags'] > 31 or f['sendOption'] > 7:
            continue
        if f['flags'] & 4:
            if f['headerLen'] + 3 > n:
                continue
            ack_ext = 3 + (data[f['headerLen'] + 2] ^ k)
        else:
            ack_ext = 0
        hdr_len = f['headerLen'] + ack_ext
        if hdr_len + f['length'] != n:
            continue
        cmd = f['cmd']
        if needed_cmds is not None:
            if cmd not in needed_cmds:
                if cmd in (4, 5, 103, 407, 3500):
                    if crc_ok is None:
                        crc_ok = (data[1] & 127) == _sync_crc7_buff(0, memoryview(data)[2:])
                    if not crc_ok:
                        continue
                return {'kind': kind, 'layout': layout, 'headerLen': hdr_len, 'msgKey': data[0], 'cmd': cmd, 'flags': f['flags'], 'sendOption': f['sendOption'], 'orderId': f.get('orderId'), 'length': f['length'], 'content': b'', 'crcOk': True if crc_ok is None else crc_ok, 'score': 2, 'total': n}
            if cmd in (MSG_PLAYER_STATE_SYNC, 2001, 20001) and not (f['flags'] & 17):
                flen = f['length']
                if flen < 16 or data[hdr_len] != 0 or data[hdr_len + 1] != 2:
                    return {'kind': kind, 'layout': layout, 'headerLen': hdr_len, 'msgKey': data[0], 'cmd': cmd, 'flags': f['flags'], 'sendOption': f['sendOption'], 'orderId': f.get('orderId'), 'length': flen, 'content': b'', 'crcOk': True, 'score': 2, 'total': n}
        if crc_ok is None:
            crc_ok = (data[1] & 127) == _sync_crc7_buff(0, memoryview(data)[2:])
        body = data[hdr_len:hdr_len + f['length']]
        if f['flags'] & 1:
            if needed_cmds is not None and cmd not in needed_cmds:
                content = b''
            else:
                if len(body) < 8 or len(body) % 8 != 0:
                    continue
                padded = _sync_tea_cbc_decrypt(body, key)
                content = _sync_oicq_unpad(padded)
                if content is None:
                    continue
        else:
            content = body
        score = (1 if crc_ok else 0) + (1 if content is not None else 0)
        cand = {'kind': kind, 'layout': layout, 'headerLen': hdr_len, 'msgKey': data[0], 'cmd': cmd, 'flags': f['flags'], 'sendOption': f['sendOption'], 'orderId': f.get('orderId'), 'length': f['length'], 'content': content, 'crcOk': crc_ok, 'score': score, 'total': n}
        if mask and crc_ok:
            return cand
        candidates.append(cand)
    if not candidates:
        return None
    if len(candidates) > 1:
        candidates.sort(key=lambda c: c['score'], reverse=True)
    return candidates[0]

async def decode_packet(packet, key, mask=None):
    return _sync_decode_packet(packet, key, mask=mask)

_OB56_JOIN_PREPARE_EXT_HEX = (
    '00800161313166373466306437643664333662336337306532333632346165663439323538333832346133333430353566666139613638393061353263303637313461f005'
    '21deff2ef63d2f50cee5572bedf6bee09ab931086cfa78683cc9f1846c5fca65e80f42688484edf8e38eb4f66a1867c2cff711cb67dddf83305e1d9e30c41bee6bd4a651'
    'a82261e54c182a456c88e4feffeb2d262310b654b1a952fb91310d81eac5d8f1dda266806c06d090f9e0a00223356666da52cbf74bb5931f3b4397da632155108224764468'
    'ff8976337ac498588aa3f3a0eb39b5709ab985b9fb0254894ea898d24cc3f387edccbe2b6c5a3493b6727aa8fca8d4b629c0f9893a68ecf26a9dc259c11fa66c54db7a5c74'
    '491845452adac03bdf50f7543b1df60a6258e65e975f195c0a71a5a4946f3d678a443df88069774e006328ffd132bc5c1a0ab1cfe7ca5f75d0081bd1222949117dd6cda0fd23'
    'f6bb2b5e93c8a63e9a74e4d78f1b1c70fd079f682331e064332b05bebe14723045c7101941b6c963e96f16348ae1f7a947d567c0bf2ce952fd8ad9f2d431e8e02c68edec5ac3'
    '914c29d6f570d2bc85f8c8f2be12b905b9e7c7f44b2bfc6a7f54748cbe69'
)

async def build_match_startup_packets(token, udp_key, match_code, account_id, block_val, server_ip='', region='ID', client_version='1.135.3', client_version_code='2019121489', access_token='', mode_id=BR_MODE_ID, map_id=BR_MAP_ID, client_launch_ticks=None):
    token = token.strip()
    udp_key = bytes.fromhex(udp_key)
    match_code = [int(ch) for ch in str(match_code).strip()]
    _is_ob56 = str(client_version or '').startswith('1.135') or str(client_version_code or '') == '2019121489' or len(token) > 1060
    _split = 1060 if _is_ob56 else 660
    _cvc = str(client_version_code or ('2019121489' if _is_ob56 else '2019121229'))
    if not _is_ob56 and _cvc == '2019121489':
        _cvc = '2019121229'
    thunder_jwt = token[:_split] if len(token) > _split else token
    sharma_jwt = token[_split:] if len(token) > _split else ''
    eth = thunder_jwt.encode() if isinstance(thunder_jwt, str) else thunder_jwt
    esh = sharma_jwt.encode() if isinstance(sharma_jwt, str) else sharma_jwt
    garena420 = _sync_has_ssan_zig(len(eth)) + eth + (b'\x00\x00' if _is_ob56 else b'')
    reg = str(region).upper() if region else 'ID'
    if client_launch_ticks is None:
        client_launch_ticks = int((time.time() - random.uniform(25.0, 90.0)) * 10000000) + 621355968000000000
    if _is_ob56:
        csoversea_block = bytes.fromhex('ca0163736f7665727365612e7374726f6e67686f6c642e66726565666972656d6f62696c652e636f6d3b302e302e302e303b33342e3132362e37362e34353b33342e38372e3137372e31343b33342e38372e3137302e3233303b33352e3138352e3138332e353700000000000001000000000000000000000000010000ae0600000000020000030200') + _sync_has_ssan_zig(int(client_launch_ticks)) + b'\x02\x00'
        mid = bytes.fromhex('0000000001010102030101') + _sync_has_ssan_zig(len(reg)) + reg.encode()
    else:
        csoversea_block = bytes.fromhex('ca0163736f7665727365612e7374726f6e67686f6c642e66726565666972656d6f62696c652e636f6d3b302e302e302e303b33342e3132362e37362e34353b33342e38372e3137372e31343b33342e38372e3137302e3233303b33352e3138352e3138332e3537000000000000010000000000000000000000000100000000000100000000030200') + _sync_has_ssan_zig(int(client_launch_ticks)) + b'\x02\x00'
        mid = bytes.fromhex('0000000001010101030101') + _sync_has_ssan_zig(len(reg)) + reg.encode()
    mid += bytes.fromhex('0001030001000004')
    mid += _sync_has_ssan_zig(len(client_version)) + client_version.encode()
    mid += _sync_has_ssan_zig(len(_cvc)) + _cvc.encode()
    mid += csoversea_block
    clean_ip = server_ip.split(':')[0] if server_ip else '0.0.0.0'
    mid += _sync_has_ssan_zig(len(clean_ip)) + clean_ip.encode()
    if access_token and not _is_ob56:
        clean_acc = access_token.strip()
        mid += _sync_has_ssan_zig(len(clean_acc)) + clean_acc.encode()
    mid += _sync_has_ssan_zig(len(esh)) + esh
    tg = _sync_uleb_encode(int(account_id)) + _sync_uleb_encode(int(block_val)) + _sync_uleb_encode(1) + _sync_uleb_encode(int(mode_id)) + _sync_uleb_encode(int(block_val)) + _sync_uleb_encode(int(map_id)) + mid
    process = _sync_sv_frame(94, match_code, 2, 447, 0, 1, garena420, udp_key)
    if _is_ob56:
        process_ext = _sync_sv_frame(95, match_code, 2, 447, 1, 1, bytes.fromhex(_OB56_JOIN_PREPARE_EXT_HEX), udp_key)
        loading = _sync_sv_frame(90, match_code, 2, 448, 2, 1, tg, udp_key)
        return (f'{process.hex()}|{process_ext.hex()}', loading.hex())
    loading = _sync_sv_frame(90, match_code, 2, 448, 1, 1, tg, udp_key)
    return (process.hex(), loading.hex())

async def build_movement_packet_2001(key_bytes, msg_key, player_state, x, y, z, tick, counter, move_state, account_uid, room_code, phase='arena'):
    if phase == 'game':
        TAIL = b'\x00' * 7 + b'\x93\xca\xd5\xf9\x0b' + b'\x8e\xfe\xfc\xf7\x0b' + b'\xf4\xe0\xfe\xf7\x03' + b'\x00\x00'
    else:
        TAIL = b'\x00' * 7 + b'\xbd\xb6\xe1\xf3\x03' + b'\x00' + b'\xc4\xb6\xe1\xfb\x0b' + b'\x00\x00'
    body = bytearray()
    body += await uleb_encode(int(account_uid))
    body += await uleb_encode(int(player_state))
    body += await zigzag_encode_signed(int(x))
    body += await zigzag_encode_signed(int(y))
    body += await zigzag_encode_signed(int(z))
    body += b'\x00'
    body += await uleb_encode(int(move_state))
    body += TAIL
    body += await uleb_encode(int(tick))
    body += b'\x00\x00\x00'
    body += await uleb_encode(int(counter))
    body = bytes(body)
    k = key_bytes[0]
    v80 = (k << 8 | k) & 65535
    h = bytearray()
    h.append(msg_key & 255)
    h.append(0)
    h.append(0 ^ k)
    h += ((2001 ^ v80) & 65535).to_bytes(2, 'little')
    h += ((len(body) ^ v80) & 65535).to_bytes(2, 'little')
    h.append(0 ^ k)
    h[1] = await crc7_buff(0, bytes(h[2:]) + body) & 127
    return bytes(h) + body

class MovementTracker:
    PLAYER_STATE = {'idle': 0, 'walk': 1, 'run': 2, 'sprint': 3, 'jump': 4, 'crouch': 5, 'prone': 6}

    def __init__(self, pattern='circle', radius=180):
        self.pattern = pattern
        self.radius = int(radius)
        self.tick = 0
        self.counter = 0
        self.angle = random.uniform(0, 6.2832)
        self.speed_multiplier = 1.0
        self.dir_flip = 1
        self._next_speed_roll = time.time()
        self.state = 'walk'
        self.state_start = time.time()
        self.state_duration = random.uniform(2.0, 4.0)
        self._roll_new_speed()

    def _roll_new_speed(self):
        try:
            lo, hi = (float(MOVEMENT_SPEED_MIN), float(MOVEMENT_SPEED_MAX))
            if hi < lo:
                lo, hi = (hi, lo)
            self.speed_multiplier = round(random.uniform(lo, hi), 2)
        except Exception:
            self.speed_multiplier = 1.0
        self._next_speed_roll = time.time() + MOVEMENT_UPDATE_SPEED_EVERY

    def _pick_next_state(self):
        r = random.random()
        ci = MOVEMENT_STATE_IDLE_CHANCE
        cw = ci + MOVEMENT_STATE_WALK_CHANCE
        cr = cw + MOVEMENT_STATE_RUN_CHANCE
        cs = cr + MOVEMENT_STATE_SPRINT_CHANCE
        cj = cs + MOVEMENT_STATE_JUMP_CHANCE
        cc = cj + MOVEMENT_STATE_CROUCH_CHANCE
        if r < ci:
            return ('idle', random.uniform(0.6, 1.6))
        elif r < cw:
            return ('walk', random.uniform(1.6, 3.0))
        elif r < cr:
            return ('run', random.uniform(2.0, 4.0))
        elif r < cs:
            return ('sprint', random.uniform(1.2, 2.5))
        elif r < cj:
            return ('jump', random.uniform(0.35, 0.65))
        elif r < cc:
            return ('crouch', random.uniform(1.2, 2.5))
        else:
            return ('prone', random.uniform(1.5, 3.5))

    def _generate_movement(self):
        p = (self.pattern or 'circle').lower()
        x = y = z = 0
        ms = 0
        if p == 'circle':
            self.angle += 0.35 * self.dir_flip
            if self.angle > 6.2832:
                self.angle -= 6.2832
            elif self.angle < 0:
                self.angle += 6.2832
            x = int(self.radius * random.uniform(0.9, 1.1) * (1.0 if self.angle % 3.14 < 1.57 else -1.0))
            y = int(self.radius * random.uniform(0.4, 0.6))
            z = int(self.radius * random.uniform(0.9, 1.1) * (1.0 if self.angle % 6.28 < 3.14 else -1.0))
            ms = 15
        else:
            x = random.randint(-self.radius, self.radius)
            y = random.randint(-40, 40)
            z = random.randint(-self.radius, self.radius)
            ms = random.choice([1, 2, 4, 8, 15])
        return (x, y, z, ms)

    def next(self):
        now = time.time()
        if now >= self._next_speed_roll:
            self._roll_new_speed()
        if now - self.state_start > self.state_duration:
            old = self.state
            self.state, self.state_duration = self._pick_next_state()
            self.state_start = now
            if old != self.state:
                print_info(f'[MOVE] {old} -> {self.state} ({self.state_duration:.2f}s)')
        self.tick = self.tick + 1 & 4294967295
        self.counter = self.counter + 1 & 4294967295
        ps = self.PLAYER_STATE.get(self.state, 1)
        if self.state in ('idle', 'crouch', 'prone'):
            x = y = z = 0
            move_state = 0
        else:
            x, y, z, move_state = self._generate_movement()
        return (ps, x, y, z, move_state, self.tick, self.counter, self.speed_multiplier, self.state)

async def movement_worker(sock, ip, port, udp_key_bytes, match_code, account_id, stop_event, match_index):
    loop = asyncio.get_event_loop()
    addr = (ip, port)
    tracker = MovementTracker(pattern=MOVEMENT_PATTERN, radius=MOVEMENT_RADIUS)
    sent = 0
    try:
        await asyncio.sleep(bypass_jitter(3.0, 0.5))
        while not stop_event.is_set():
            try:
                ps, x, y, z, ms, tick, cnt, sm, st = tracker.next()
                pkt = await build_movement_packet_2001(udp_key_bytes, 107, ps, x, y, z, tick, cnt, ms, account_id, match_code, phase='arena')
                await loop.sock_sendto(sock, pkt, addr)
                sent += 1
                if sent % 30 == 0:
                    print_info(f'[MOVE] #{match_index} sent={sent} {st}({ps}) rate={sm}x')
                base = MOVEMENT_TICK_MS / 1000.0
                try:
                    smx = max(0.7, min(float(sm), 1.6))
                except Exception:
                    smx = 1.0
                wait = max(0.1, min(base / smx, 0.4))
                wait = bypass_packet_jitter(wait, 0.2)
                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=wait)
                    break
                except asyncio.TimeoutError:
                    pass
            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(0.5)
    except asyncio.CancelledError:
        pass
    finally:
        print_info(f'[MOVE] #{match_index} stopped sent={sent}')

async def send_anti_afk_fire(sock, addr, udp_key_bytes, match_code, account_id):
    try:
        _, nr = _sync_layouts_from_mask(match_code)
        try:
            pid = int(account_id)
        except Exception:
            pid = 0
        ts = int(time.time() * 1000) & 4294967295
        wid = random.choice([101, 102, 103, 201, 202])
        fire = struct.pack('<IIHB', pid & 4294967295, ts, wid, 1)
        fp = _sync_build_packet(104, nr, 0, 104, None, 0, fire, udp_key_bytes, encrypted=False)
        loop = asyncio.get_running_loop()
        res = _udp_send(loop, sock, fp, addr)
        if res is not None:
            await res
        await asyncio.sleep(bypass_jitter(random.uniform(0.15, 0.3), 0.05))
        stop = struct.pack('<IIHB', pid & 4294967295, ts + 200, wid, 0)
        sp = _sync_build_packet(104, nr, 0, 105, None, 0, stop, udp_key_bytes, encrypted=False)
        res2 = _udp_send(loop, sock, sp, addr)
        if res2 is not None:
            await res2
        return True
    except Exception:
        return False

async def anti_afk_worker(sock, ip, port, udp_key_bytes, match_code, account_id, stop_event, match_index):
    addr = (ip, port)
    fires = 0
    try:
        await asyncio.sleep(bypass_jitter(6.0, 0.8))
        while not stop_event.is_set():
            try:
                if await send_anti_afk_fire(sock, addr, udp_key_bytes, match_code, account_id):
                    fires += 1
                w = random.uniform(ANTI_AFK_MIN_INTERVAL, ANTI_AFK_MAX_INTERVAL)
                w = bypass_packet_jitter(w, 0.25)
                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=w)
                    break
                except asyncio.TimeoutError:
                    pass
            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(1.0)
    except asyncio.CancelledError:
        pass
    finally:
        if DEBUG_TEAM_PACKETS and fires > 0:
            print_info(f'[AFK] #{match_index} Fires={fires}')

def read_varint(data: bytes, offset: int) -> Tuple[int, int]:
    r, s = (0, 0)
    while True:
        if offset >= len(data):
            raise IndexError('offset out of bounds')
        b = data[offset]
        offset += 1
        r |= (b & 127) << s
        if not b & 128:
            break
        s += 7
    return (r, offset)

MSG_SYNC_SERVER_TIME = 20000
MSG_PLAYER_STATE_SYNC = 20001

_ZIGZAG_SMALL = tuple(_sync_uleb_encode(((i << 1) ^ (i >> 63)) & 18446744073709551615) for i in range(-2048, 2048))

def _sync_zigzag_encode(n):
    if -2048 <= n < 2048:
        return _ZIGZAG_SMALL[n + 2048]
    z = ((n << 1) ^ (n >> 63)) & 18446744073709551615
    return _sync_uleb_encode(z)

async def zigzag_encode(n):
    return _sync_zigzag_encode(n)

def zigzag_decode(n):
    return n >> 1 ^ -(n & 1)

def read_varints(buf):
    out = []
    off = 0
    while off < len(buf):
        v, off = read_varint(buf, off)
        out.append(v)
    return out

def float_to_u32(f):
    return struct.unpack('<I', struct.pack('<f', float(f) + 0.0))[0]

AUTO_MOVE_SPAWN_TIMEOUT = 15.0
AUTO_MOVE_TICK_INTERVAL = 0.16
AUTO_MOVE_DEFAULT_RTT = 45
AUTO_MOVE_MSG_KEYS = [100, 101, 102, 103, 104, 105, 106, 107, 108, 109]
AUTO_MOVE_RUN_SPEED = 450.0
AUTO_MOVE_TURN_PER_TICK = 18.0
AUTO_MOVE_RADIUS = 2500.0
ENABLE_LEGACY_ANTI_AFK_FIRE = False

class MoveState:

    def __init__(self):
        self.session_start = time.time()
        self.slot = None
        self.server_pos = None
        self.server_physx_state = None
        self.server_vel_y = 0
        self.server_update_seq = 0
        self.pending_ack = None
        self.rtt_ms = None
        self.ping_sent = {}
        self.cmd_counts = collections.Counter()
        self.undecoded = 0
        self.last_2001_head = None
        self.owner_uid = None
        self.last_parse_at = 0.0
        self.sync_time_cmd = MSG_SYNC_SERVER_TIME
        self.sync_move_cmd = MSG_PLAYER_STATE_SYNC

    def diagnostics(self):
        top = ', '.join((f'{c}x{n}' for c, n in self.cmd_counts.most_common(10))) or 'none'
        return f'cmds[{top}] | undecoded {self.undecoded} | 2001 seq {self.server_update_seq} | slot {self.slot}'

    def on_server_frame(self, frame):
        self.cmd_counts[frame['cmd']] += 1
        if frame.get('kind') == 'RUDP' and frame.get('orderId') is not None:
            oid = frame['orderId']
            if frame['cmd'] == 130 or self.pending_ack is None or (oid - self.pending_ack & 65535 < 32768):
                self.pending_ack = oid
        if frame['cmd'] in (MSG_PLAYER_STATE_SYNC, 2001, 20001) and not (frame.get('flags', 0) & 17):
            self._on_own_state(frame['content'] or b'')
        elif frame['cmd'] == 3:
            c = frame['content'] or b''
            if len(c) >= 4:
                sent = self.ping_sent.pop(struct.unpack_from('<I', c, 0)[0], None)
                if sent is not None:
                    self.rtt_ms = int((time.time() - sent) * 1000)

    def _on_own_state(self, content):
        if not content or len(content) < 16 or content[0] != 0 or content[1] != 2:
            return
        if self.slot is not None and self.server_pos is not None:
            now_p = time.monotonic()
            if now_p - self.last_parse_at < 1.5:
                return
            self.last_parse_at = now_p
        else:
            self.last_parse_at = time.monotonic()
        try:
            v = read_varints(content)
        except Exception:
            self.last_2001_head = f'unparseable {content[:12].hex()}'
            return
        self.last_2001_head = v[:4]
        if len(v) < 16 or v[0] != 0 or v[1] != 2:
            return
        self.slot = v[2]
        self.server_pos = (zigzag_decode(v[3]), zigzag_decode(v[4]), zigzag_decode(v[5]))
        self.server_vel_y = zigzag_decode(v[12])
        self.server_physx_state = v[14]
        self.server_update_seq += 1

_LIVE_UDP_GAMES = 0
_GLOBAL_SHARD_LIVE = 0
_UDP_NEEDED_CMDS = frozenset((1, 2, 3, 100, 101, 130, 1900, 1901, MSG_SYNC_SERVER_TIME, MSG_PLAYER_STATE_SYNC, 20011, 20012, 20038, 2000, 2001, 2012, 2038))
_UDP_ZONE_CAPTURE_CMDS = _UDP_NEEDED_CMDS | frozenset((117, 330, 790, 877, 1267))
_UDP_ZONE_INSPECT_CMDS = frozenset((117, 330, 790, 877, 1267))
CAPTURE_SAFEZONE_PACKETS = False
_ZONE_CAP_LOGGED = 0
_UDP_MATCH_END_CMDS = frozenset((4, 5, 103, 407, 3500))
_UDP_GAME_ACTIVITY_CMDS = frozenset((130, 101, 1900, 1901, MSG_SYNC_SERVER_TIME, MSG_PLAYER_STATE_SYNC, 20011, 20012, 20038, 20003, 20005, 20010, 2001, 2012, 2038, 2003, 2005, 2010))

def _adaptive_live_count() -> int:
    return max(_LIVE_UDP_GAMES, _GLOBAL_SHARD_LIVE)

def _sync_build_ack_tick(key_bytes, nr_mask, ack_order, tick_val=60, cmd_id=None):
    body = _sync_uleb_encode(tick_val)
    k = key_bytes[0]
    v80 = (k << 8 | k) & 65535
    hdr = bytearray([random.choice(AUTO_MOVE_MSG_KEYS) & 255, 0])
    hdr += _sync_encode_header(nr_mask, 0, int(cmd_id or MSG_SYNC_SERVER_TIME), None, 4, len(body), k, v80)
    a = ((int(ack_order) & 65535) ^ v80) & 65535
    hdr += bytes([a & 255, a >> 8, k])
    pkt = bytearray(hdr) + body
    pkt[1] = _sync_crc7_buff(0, memoryview(pkt)[2:]) & 127
    return bytes(pkt)

def _adaptive_move_interval() -> float:
    n = _adaptive_live_count()
    if _IS_LOW_CORE_ENV:
        if n <= 14:
            return AUTO_MOVE_TICK_INTERVAL
        return min(0.90, AUTO_MOVE_TICK_INTERVAL + (n - 14) * 0.0011)
    if n <= 24:
        return AUTO_MOVE_TICK_INTERVAL
    return min(0.85, AUTO_MOVE_TICK_INTERVAL + (n - 24) * 0.0010)

def _adaptive_tick_interval() -> float:
    n = _adaptive_live_count()
    if n <= 24:
        return 1.85
    return min(3.4, 1.85 + (n - 24) * 0.0020)

def _adaptive_ping_interval() -> float:
    n = _adaptive_live_count()
    if n <= 24:
        return 3.0
    return min(5.8, 3.0 + (n - 24) * 0.0036)

def _sync_build_player_state_sync_2001(key_bytes, mask, msg_key, slot, pos, stick, move_input, vel, physx_state, physx_pose, facing, net_tick, counter_ms, ack_order=None, cmd_id=None):
    body = bytearray()
    body += _sync_uleb_encode((5 << 24) | int(slot))
    for value in (*pos, *stick, *move_input, *vel):
        body += _sync_zigzag_encode(int(round(value)))
    body += _sync_uleb_encode(int(physx_state))
    body += _sync_uleb_encode(int(physx_pose))
    body += struct.pack('<I', float_to_u32(facing[0]))
    body += struct.pack('<I', float_to_u32(facing[2]))
    body += _sync_uleb_encode(int(net_tick))
    body += b'\x00\x00\x00'
    body += _sync_uleb_encode(int(counter_ms))
    k = key_bytes[0]
    v80 = (k << 8 | k) & 65535
    flags = 4 if ack_order is not None else 0
    nr = _sync_layouts_from_mask(mask)[1]
    hdr = bytearray([msg_key & 255, 0])
    hdr += _sync_encode_header(nr, 0, int(cmd_id or MSG_PLAYER_STATE_SYNC), None, flags, len(body), k, v80)
    if ack_order is not None:
        a = ((int(ack_order) & 65535) ^ v80) & 65535
        hdr += bytes([a & 255, a >> 8, k])
    packet = bytearray(hdr) + body
    packet[1] = _sync_crc7_buff(0, memoryview(packet)[2:]) & 127
    return bytes(packet)

async def build_player_state_sync_2001(key_bytes, mask, msg_key, slot, pos, stick, move_input, vel, physx_state, physx_pose, facing, net_tick, counter_ms, ack_order=None):
    return _sync_build_player_state_sync_2001(key_bytes, mask, msg_key, slot, pos, stick, move_input, vel, physx_state, physx_pose, facing, net_tick, counter_ms, ack_order=ack_order)

async def phase_tick_2000_worker(sock, ip, port, key_bytes, mask, state, stop_event):
    loop = asyncio.get_running_loop()
    nr = _sync_layouts_from_mask(mask)[1]
    tick_val = 60
    prev_physx = None
    try:
        while not stop_event.is_set():
            if state.slot is not None:
                cur_px = state.server_physx_state
                if prev_physx is not None and prev_physx != cur_px and (cur_px in (3, 4)):
                    tick_val = 60
                prev_physx = cur_px
                tick_val += 60
                body = _sync_uleb_encode(tick_val)
                ack_ord = None
                if state.pending_ack is not None:
                    ack_ord, state.pending_ack = (state.pending_ack, None)
                flags = 4 if ack_ord is not None else 0
                k = key_bytes[0]
                v80 = (k << 8 | k) & 65535
                hdr = bytearray([random.choice(AUTO_MOVE_MSG_KEYS) & 255, 0])
                hdr += _sync_encode_header(nr, 0, int(getattr(state, 'sync_time_cmd', MSG_SYNC_SERVER_TIME)), None, flags, len(body), k, v80)
                if ack_ord is not None:
                    a = ((int(ack_ord) & 65535) ^ v80) & 65535
                    hdr += bytes([a & 255, a >> 8, k])
                pkt = bytearray(hdr) + body
                pkt[1] = _sync_crc7_buff(0, memoryview(pkt)[2:]) & 127
                try:
                    res = _udp_send(loop, sock, bytes(pkt), (ip, port))
                    if res is not None:
                        await res
                except Exception:
                    pass
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=bypass_packet_jitter(_adaptive_tick_interval(), 0.15))
                return
            except asyncio.TimeoutError:
                pass
    except asyncio.CancelledError:
        pass

async def auto_move_loop(sock, ip, port, key_bytes, mask, state, stop_event, label=''):
    loop = asyncio.get_running_loop()

    async def wait(seconds):
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=seconds)
            return True
        except asyncio.TimeoutError:
            return False
    next_report = time.time() + AUTO_MOVE_SPAWN_TIMEOUT
    while state.slot is None or state.server_pos is None:
        if time.time() > next_report and DEBUG_TEAM_PACKETS:
            print_warning(f'[MOVE]{label} waiting own-state: {state.diagnostics()}')
            next_report = time.time() + AUTO_MOVE_SPAWN_TIMEOUT
        if await wait(0.15):
            return
    pos = list(state.server_pos)
    seen_seq = state.server_update_seq
    heading = random.uniform(-math.pi, math.pi)
    anchor = list(pos)
    target = None
    target_set_at = 0.0
    last_send = time.time()
    while not stop_event.is_set():
        now = time.time()
        dt_ms = max(10.0, (now - last_send) * 1000.0)
        last_send = now
        if state.server_update_seq != seen_seq and state.server_pos:
            seen_seq = state.server_update_seq
            sx, sy, sz = state.server_pos
            if (state.server_physx_state or 0) != 0 or math.hypot(sx - pos[0], sz - pos[2]) > 800.0 or abs(sy - pos[1]) > 300.0:
                pos = [sx, sy, sz]
                if (state.server_physx_state or 0) == 0:
                    anchor = list(pos)
        px_state = int(state.server_physx_state or 0)
        ux, uz = (math.sin(heading), math.cos(heading))
        stick = (round(ux * 100), 0.0, round(uz * 100))
        if px_state != 0:
            move_input = (-71, 71) if px_state in (2, 4) else (0, 0)
            vel = (0, int(state.server_vel_y or 0), 0)
            pose = 5 if px_state == 4 else 0
            heading += random.uniform(-0.08, 0.08)
        else:
            if target is None or now - target_set_at > 8.0:
                ang = random.uniform(-math.pi, math.pi)
                dist = random.uniform(400.0, AUTO_MOVE_RADIUS)
                target = (anchor[0] + math.sin(ang) * dist, pos[1], anchor[2] + math.cos(ang) * dist)
                target_set_at = now
            dx = target[0] - pos[0]
            dz = target[2] - pos[2]
            if math.hypot(dx, dz) < 120.0:
                target = None
                move_input = (0, 0)
                vel = (0, 0, 0)
                pose = 0
            else:
                want = math.atan2(dx, dz)
                diff = (want - heading + math.pi) % (2 * math.pi) - math.pi
                max_turn = math.radians(AUTO_MOVE_TURN_PER_TICK)
                heading += max(-max_turn, min(max_turn, diff))
                ux, uz = (math.sin(heading), math.cos(heading))
                stick = (ux * 100, 0.0, uz * 100)
                move_input = (stick[0], stick[2])
                speed = AUTO_MOVE_RUN_SPEED * random.uniform(0.85, 1.05)
                step = speed * dt_ms / 100.0
                vel = (ux * speed, 0, uz * speed)
                pose = 2
                pos[0] += ux * step
                pos[2] += uz * step
        facing = (math.sin(heading), 0.0, math.cos(heading))
        rtt = state.rtt_ms if state.rtt_ms is not None else AUTO_MOVE_DEFAULT_RTT
        ack = None
        if state.pending_ack is not None:
            ack, state.pending_ack = (state.pending_ack, None)
        try:
            pkt = _sync_build_player_state_sync_2001(key_bytes, mask, random.choice(AUTO_MOVE_MSG_KEYS), state.slot, pos, stick, move_input, vel, px_state, pose, facing, max(10, min(1000, rtt)), int((now - state.session_start) * 1000), ack_order=ack, cmd_id=getattr(state, 'sync_move_cmd', MSG_PLAYER_STATE_SYNC))
            res = _udp_send(loop, sock, pkt, (ip, port))
            if res is not None:
                await res
        except Exception as e:
            if DEBUG_TEAM_PACKETS:
                print_warning(f'[MOVE]{label} send err: {e}')
        if await wait(bypass_packet_jitter(_adaptive_move_interval(), 0.2)):
            return

class _MatchUDPProtocol(asyncio.DatagramProtocol):
    def __init__(self, on_pkt, on_err):
        self.on_pkt = on_pkt
        self.on_err = on_err
        self.transport = None

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        self.on_pkt(data, addr)

    def error_received(self, exc):
        self.on_err(exc)

async def play_game(server_ip_port, thunder, sharma, udp_key, match_code, account_id, player_region, client_version, key, iv, match_index, on_match_complete=None, bot_uid=None, sharded_worker=False):
    global _LIVE_UDP_GAMES
    _LIVE_UDP_GAMES += 1
    t0 = time.time()
    ping_task = anti_task = move_task = tick_task = None
    transport = None
    ping_stop = asyncio.Event()
    anti_stop = asyncio.Event()
    move_stop = asyncio.Event()
    wake_event = asyncio.Event()
    uid_str = str(account_id)
    stat_uid = str(bot_uid or account_id)
    move_state = MoveState()
    move_state.owner_uid = uid_str
    _cv_is_ob56 = str(client_version or '').startswith('1.135')
    move_state.sync_time_cmd = 20000 if _cv_is_ob56 else 2000
    move_state.sync_move_cmd = 20001 if _cv_is_ob56 else 2001
    completed = False
    try:
        ip, port = server_ip_port.split(':')
        port = int(port)
        rip = await resolve_host_cloudflare(ip)
        loop = asyncio.get_running_loop()
        udp_key_bytes = bytes.fromhex(udp_key)
        _, nr_mask = _sync_layouts_from_mask(match_code)
        ack_state = 'waiting_for_hello_reply'
        thunder_sent = False
        hello_acked = False
        hello_acked_at = 0.0
        join_match_rcv = False
        rudp_highest_oid = -1
        local_closed = False
        send_lock = asyncio.Lock()
        anti_started = False
        last_activity = time.time()
        last_game_activity = 0.0
        has_seen_game_sync = False
        consecutive_resets = 0
        thunder_frames = [bytes.fromhex(x) for x in str(thunder).split('|') if x.strip()]
        sharma_bytes = bytes.fromhex(sharma)

        def _on_datagram(resp, saddr):
            nonlocal last_activity, last_game_activity, has_seen_game_sync, consecutive_resets, ack_state, hello_acked, hello_acked_at, join_match_rcv, rudp_highest_oid, completed, local_closed
            global _ZONE_CAP_LOGGED
            if local_closed or not resp:
                return
            _want_cmds = _UDP_ZONE_CAPTURE_CMDS if (CAPTURE_SAFEZONE_PACKETS and match_index == 1 and _ZONE_CAP_LOGGED < 12) else _UDP_NEEDED_CMDS
            frame = _sync_decode_packet(resp, udp_key_bytes, match_code, needed_cmds=_want_cmds)
            if not frame:
                return
            now_pkt = time.time()
            last_activity = now_pkt
            consecutive_resets = 0
            try:
                move_state.on_server_frame(frame)
            except Exception:
                pass
            cmd = frame['cmd']
            if cmd in (20000, 20001, 20011, 20038):
                move_state.sync_time_cmd = 20000
                move_state.sync_move_cmd = 20001
            if cmd in _UDP_ZONE_INSPECT_CMDS and CAPTURE_SAFEZONE_PACKETS and _ZONE_CAP_LOGGED < 12:
                _zbody = frame.get('content') or b''
                if _zbody:
                    _ZONE_CAP_LOGGED += 1
                    _zname = MESSAGE_ID_TO_NAME.get(cmd, str(cmd))
                    print_info(f'[ZONE-CAP] m#{match_index} cmd={cmd} ({_zname}) pos={move_state.server_pos} hex={_zbody[:120].hex()}')
            if cmd != 3:
                last_game_activity = now_pkt
                if cmd in _UDP_GAME_ACTIVITY_CMDS:
                    has_seen_game_sync = True
            if cmd in _UDP_MATCH_END_CMDS:
                if frame.get('kind') == 'RUDP' and frame.get('orderId') is not None and transport is not None:
                    try:
                        end_ack = _sync_build_ack_tick(udp_key_bytes, nr_mask, frame['orderId'], cmd_id=move_state.sync_time_cmd)
                        transport.sendto(end_ack, saddr)
                    except Exception:
                        pass
                was_in_match = (ack_state == 'thunder_sharma_sent')
                cname = MESSAGE_ID_TO_NAME.get(cmd, str(cmd))
                if was_in_match:
                    print_success(f'[MATCH #{match_index}] END cmd={cmd} ({cname}) at {int(now_pkt - t0)}s')
                    completed = True
                else:
                    print_warning(f'[MATCH #{match_index}] Server closed before start cmd={cmd} ({cname})')
                    completed = False
                local_closed = True
                anti_stop.set()
                move_stop.set()
                ping_stop.set()
                if transport is not None:
                    try:
                        transport.close()
                    except Exception:
                        pass
                wake_event.set()
                return
            if cmd == 130 and frame.get('kind') == 'RUDP' and frame.get('orderId') is not None and move_state.slot is None and transport is not None:
                try:
                    ack130 = _sync_build_ack_tick(udp_key_bytes, nr_mask, frame['orderId'], cmd_id=move_state.sync_time_cmd)
                    transport.sendto(ack130, saddr)
                except Exception:
                    pass
            if cmd == 101:
                try:
                    a = _sync_build_packet(104, nr_mask, 0, 2, None, 1, b'\x01\x00', udp_key_bytes)
                    if transport is not None:
                        transport.sendto(a, saddr)
                except Exception:
                    pass
                return
            pt = _sync_classify(frame)
            if pt in ('ACK', 'PING', 'HELLO', 'JOIN_MATCH'):
                if pt == 'HELLO':
                    if not hello_acked:
                        _, r = _sync_reply_for(frame, udp_key_bytes, match_code, ack_style='short')
                        if r and transport is not None:
                            transport.sendto(r, saddr)
                        hello_acked = True
                        hello_acked_at = time.time()
                    if ack_state == 'waiting_for_hello_reply':
                        ack_state = 'ack_sent_waiting'
                        wake_event.set()
                elif pt == 'ACK':
                    if ack_state == 'waiting_for_hello_reply':
                        _, r = _sync_reply_for(frame, udp_key_bytes, match_code)
                        if r and transport is not None:
                            transport.sendto(r, saddr)
                        ack_state = 'ready_to_send_thunder'
                        wake_event.set()
                    elif ack_state == 'ack_sent_waiting':
                        ack_state = 'ready_to_send_thunder'
                        wake_event.set()
                    else:
                        _, r = _sync_reply_for(frame, udp_key_bytes, match_code)
                        if r and transport is not None:
                            transport.sendto(r, saddr)
                elif pt == 'PING':
                    pass
                elif pt == 'JOIN_MATCH':
                    oid = frame.get('orderId')
                    if oid is None or int(oid) >= rudp_highest_oid or (not join_match_rcv):
                        if oid is not None:
                            rudp_highest_oid = max(rudp_highest_oid, int(oid))
                        _, r = _sync_reply_for(frame, udp_key_bytes, match_code)
                        if r and transport is not None:
                            transport.sendto(r, saddr)
                        join_match_rcv = True
            elif frame.get('kind') == 'RUDP' and frame.get('orderId') is not None and move_state.slot is None and transport is not None:
                try:
                    oid = int(frame['orderId'])
                    if oid >= rudp_highest_oid:
                        rudp_highest_oid = oid
                    _nr_l = _sync_layouts_from_mask(match_code)[1]
                    _ack_p = _sync_build_packet(104, _nr_l, 0, 2, None, 1, struct.pack('<H', (rudp_highest_oid + 1) & 0xFFFF), udp_key_bytes)
                    transport.sendto(_ack_p, saddr)
                except Exception:
                    pass

        def _on_udp_err(exc):
            nonlocal consecutive_resets
            is_reset = isinstance(exc, ConnectionResetError) or getattr(exc, 'winerror', 0) in (10054, 10053, 10052) or getattr(exc, 'errno', 0) in (111, 104)
            if is_reset:
                consecutive_resets += 1
                if ack_state == 'thunder_sharma_sent' and consecutive_resets >= 5 and (time.time() - t0 >= 45.0):
                    wake_event.set()
                elif consecutive_resets >= 6 and (time.time() - t0 >= 20.0):
                    wake_event.set()

        transport, _ = await loop.create_datagram_endpoint(lambda: _MatchUDPProtocol(_on_datagram, _on_udp_err), local_addr=('0.0.0.0', 0))
        raw_udp_sock = transport.get_extra_info('socket')
        if raw_udp_sock:
            optimize_udp_socket(raw_udp_sock)

        await asyncio.sleep(bypass_hello_delay())
        hello_tag = f'{account_id}_{random.randint(1000, 9999)}'
        hello = _sync_build_hello_packet(hello_tag, udp_key_bytes, match_code)
        transport.sendto(bytes.fromhex(hello), (rip, port))
        ping_task = asyncio.create_task(keepalive_ping(transport, rip, port, udp_key_bytes, match_code, ping_stop))
        last_activity = time.time()
        last_hello_retry = last_activity
        print_info(f'[MATCH #{match_index}] UDP Handshake -> {server_ip_port}')

        async def start_workers():
            nonlocal anti_task, move_task, tick_task, anti_started
            if anti_started:
                return
            anti_started = True
            tick_task = asyncio.create_task(phase_tick_2000_worker(transport, rip, port, udp_key_bytes, match_code, move_state, move_stop))
            move_task = asyncio.create_task(auto_move_loop(transport, rip, port, udp_key_bytes, match_code, move_state, move_stop, label=f' #{match_index}'))
            if ENABLE_LEGACY_ANTI_AFK_FIRE:
                anti_task = asyncio.create_task(anti_afk_worker(transport, rip, port, udp_key_bytes, match_code, account_id, anti_stop, match_index))
                if DEBUG_TEAM_PACKETS:
                    print_success(f'[AFK] Worker #{match_index}')

        async def send_startup():
            nonlocal ack_state, thunder_sent
            if thunder_sent:
                return
            async with send_lock:
                if thunder_sent:
                    return
                try:
                    for _ti, _tbytes in enumerate(thunder_frames):
                        transport.sendto(_tbytes, (rip, port))
                        if _ti + 1 < len(thunder_frames):
                            await asyncio.sleep(bypass_jitter(0.015, 0.005))
                    thunder_sent = True
                    await asyncio.sleep(bypass_jitter(0.02, 0.01))
                    ack = _sync_build_packet(104, nr_mask, 0, 2, None, 1, b'\x01\x00', udp_key_bytes)
                    transport.sendto(ack, (rip, port))
                    await asyncio.sleep(bypass_jitter(0.04, 0.01))
                    transport.sendto(sharma_bytes, (rip, port))
                    ack_state = 'thunder_sharma_sent'
                    print_success(f'[MATCH #{match_index}] Startup delivered')
                    await start_workers()
                except Exception as e:
                    print_error(f'[MATCH #{match_index}] startup: {e}')

        while not local_closed:
            now = time.time()
            if now - t0 > 3600 or (now - t0 > MAX_MATCH_DURATION and (last_game_activity == 0.0 or now - last_game_activity > 45.0)):
                print_warning(f'[MATCH #{match_index}] Safety cap reached at {int(now - t0)}s')
                if ack_state == 'thunder_sharma_sent' and has_seen_game_sync:
                    completed = True
                break
            if bot_state.is_paused(stat_uid):
                break
            if ack_state == 'ack_sent_waiting' and (not thunder_sent) and hello_acked and (now - hello_acked_at) >= 0.4:
                ack_state = 'ready_to_send_thunder'
            if ack_state == 'ready_to_send_thunder' and (not thunder_sent):

                await start_startup_safe(send_startup)
            elif ack_state in ('waiting_for_hello_reply', 'ack_sent_waiting'):
                if not hello_acked and (now - last_hello_retry > 4.0):
                    try:
                        hp = _sync_build_hello_packet(hello_tag, udp_key_bytes, match_code)
                        transport.sendto(bytes.fromhex(hp), (rip, port))
                    except Exception:
                        pass
                    last_hello_retry = now
                if now - t0 > 25.0:
                    print_warning(f'[MATCH #{match_index}] Handshake timeout ({ack_state})')
                    break
            elif ack_state == 'thunder_sharma_sent':
                udp_dead = (now - last_activity > MATCH_IDLE_TIMEOUT) and (now - t0 >= MATCH_IDLE_TIMEOUT)
                game_dead = has_seen_game_sync and last_game_activity > 0.0 and (now - last_game_activity > MATCH_GAME_IDLE_TIMEOUT)
                reset_dead = (consecutive_resets >= 5) and (now - t0 >= 45.0)
                no_sync_dead = (not has_seen_game_sync) and (now - t0 >= 90.0)
                if reset_dead or udp_dead or game_dead or no_sync_dead:
                    reason = (
                        f'UDP closed {int(now - t0)}s' if reset_dead
                        else (f'Game sync idle {int(now - t0)}s' if game_dead
                              else (f'No game sync {int(now - t0)}s' if no_sync_dead else f'UDP silence {int(now - t0)}s'))
                    )
                    if has_seen_game_sync or (now - t0 >= 120.0):
                        print_success(f'[MATCH #{match_index}] Finished naturally ({reason})')
                        completed = True
                    else:
                        print_warning(f'[MATCH #{match_index}] Ended early without sync ({reason})')
                        completed = False
                    break
            elif consecutive_resets >= 6 and (now - t0 >= 20.0):
                break

            wake_event.clear()
            if local_closed:
                break
            if ack_state == 'ready_to_send_thunder' and (not thunder_sent):
                continue
            try:
                await asyncio.wait_for(wake_event.wait(), timeout=1.0)
            except asyncio.TimeoutError:
                pass

        if sharded_worker:
            return bool(completed)
        if completed:
            try:
                await add_glory(1)
            except Exception:
                pass
        return f'match #{match_index} finished'
    except Exception as e:
        print_error(f'[MATCH #{match_index}] {e}')
        if sharded_worker:
            return False
        return f'match #{match_index} error'
    finally:
        _LIVE_UDP_GAMES = max(0, _LIVE_UDP_GAMES - 1)
        if completed and (not sharded_worker):
            try:
                bot_state.increment_match(stat_uid)
            except Exception:
                pass
            if on_match_complete:
                try:
                    asyncio.create_task(on_match_complete())
                except Exception:
                    pass
        if transport is not None:
            try:
                transport.close()
            except Exception:
                pass
        anti_stop.set()
        move_stop.set()
        ping_stop.set()
        _to_cancel = [t for t in (anti_task, move_task, tick_task, ping_task) if t and not t.done()]
        for t in _to_cancel:
            t.cancel()
        if _to_cancel:
            try:
                await asyncio.gather(*_to_cancel, return_exceptions=True)
            except Exception:
                pass
        if not sharded_worker:
            rem = await _dec_match(stat_uid)
            _cap_txt = f'{rem}/{MAX_CONCURRENT_MATCHES}' if MAX_CONCURRENT_MATCHES > 0 else f'{rem} live'
            if completed:
                print_success(f'[MATCH #{match_index}] Complete | UID: {stat_uid} | Active: {_cap_txt} · Next slot ready')
            else:
                total = await _get_total_match_count()
                print_success(f'[MATCH #{match_index}] Match Closed | Active: {_cap_txt} | Total Live: {total}')
            try:
                bot_state.update_status(stat_uid, 'IN_MATCH' if rem > 0 else 'ONLINE', rem)
            except Exception:
                pass

class _ShardBotState(_StubState):
    _is_shard_state = True

    def __init__(self, evt_q=None, shard_id: int = 0):
        super().__init__()
        self._evt_q = evt_q
        self._shard_id = shard_id
        self._paused_uids = set()

    def set_paused(self, targets, is_paused: bool):
        for u in targets:
            s = str(u)
            if is_paused:
                self._paused_uids.add(s)
            else:
                self._paused_uids.discard(s)

    def is_paused(self, uid=None, *a):
        if uid is None:
            return False
        return str(uid) in self._paused_uids

    def log(self, msg, level='info', *a, **k):
        if self._evt_q is not None:
            try:
                self._evt_q.put_nowait(('LOG', self._shard_id, str(msg), str(level)))
            except Exception:
                pass

def _q_get_timeout(q, timeout: float = 0.15):
    try:
        return q.get(True, timeout)
    except queue.Empty:
        return None
    except Exception:
        return ('__ERR__',)

def _udp_shard_process_main(shard_id: int, cmd_q, evt_q):
    global bot_state, _LIVE_UDP_GAMES, _GLOBAL_SHARD_LIVE
    shard_state = _ShardBotState(evt_q=evt_q, shard_id=shard_id)
    bot_state = shard_state
    _LIVE_UDP_GAMES = 0
    _GLOBAL_SHARD_LIVE = 0

    async def _shard_loop():
        global _GLOBAL_SHARD_LIVE
        loop = asyncio.get_running_loop()
        tasks = {}
        uid_tasks = {}
        stop_flag = False

        def _on_job_done(job_id, stat_uid, uid_str, task):
            uid_tasks.get(stat_uid, set()).discard(job_id)
            uid_tasks.get(uid_str, set()).discard(job_id)
            tasks.pop(job_id, None)
            completed = False
            cancelled = task.cancelled()
            if not cancelled:
                try:
                    completed = bool(task.result())
                except asyncio.CancelledError:
                    cancelled = True
                except Exception:
                    completed = False
            try:
                evt_q.put_nowait(('DONE', job_id, shard_id, completed, cancelled))
            except Exception:
                pass

        def _handle_cmd(cmd):
            nonlocal stop_flag
            global _GLOBAL_SHARD_LIVE
            if not cmd:
                return
            op = cmd[0]
            if op == 'STOP' or op == '__ERR__':
                stop_flag = True
                return
            if op == 'START':
                _, job_id, payload = cmd
                (
                    server_ip_port, thunder, sharma, udp_key, match_code,
                    account_id, player_region, client_version, key, iv,
                    match_index, uid_str, stat_uid, global_live
                ) = payload
                _GLOBAL_SHARD_LIVE = int(global_live or 0)
                t = asyncio.create_task(
                    play_game(
                        server_ip_port, thunder, sharma, udp_key, match_code,
                        account_id, player_region, client_version, key, iv,
                        match_index=match_index, on_match_complete=None,
                        bot_uid=stat_uid, sharded_worker=True,
                    )
                )
                tasks[job_id] = t
                uid_tasks.setdefault(str(stat_uid), set()).add(job_id)
                uid_tasks.setdefault(str(uid_str), set()).add(job_id)
                t.add_done_callback(
                    lambda fut, jid=job_id, su=str(stat_uid), us=str(uid_str): _on_job_done(jid, su, us, fut)
                )
            elif op == 'CANCEL_JOB':
                t = tasks.get(cmd[1])
                if t and not t.done():
                    t.cancel()
            elif op == 'CANCEL_UID':
                for jid in list(uid_tasks.get(str(cmd[1]), ())):
                    t = tasks.get(jid)
                    if t and not t.done():
                        t.cancel()
            elif op == 'PAUSE':
                shard_state.set_paused(cmd[1], bool(cmd[2]))
            elif op == 'LOAD':
                _GLOBAL_SHARD_LIVE = int(cmd[1] or 0)

        while not stop_flag:
            handled = 0
            while handled < 64 and not stop_flag:
                try:
                    c = cmd_q.get_nowait()
                except queue.Empty:
                    break
                except Exception:
                    stop_flag = True
                    break
                handled += 1
                _handle_cmd(c)
            if stop_flag:
                break
            if not cmd_q.empty():
                await asyncio.sleep(0)
                continue
            nxt = await loop.run_in_executor(None, _q_get_timeout, cmd_q, 0.15)
            if nxt is not None:
                _handle_cmd(nxt)

        pending = [t for t in tasks.values() if t and not t.done()]
        for t in pending:
            t.cancel()
        if pending:
            try:
                await asyncio.gather(*pending, return_exceptions=True)
            except Exception:
                pass

    try:
        asyncio.run(_shard_loop())
    except Exception:
        pass

class _UDPShardCoordinator:

    def __init__(self, num_workers: int = UDP_SHARD_WORKERS):
        self.num_workers = max(1, int(num_workers))
        self._ctx = multiprocessing.get_context('spawn')
        self._shards = []
        self._evt_q = None
        self._started = False
        self._start_lock = threading.Lock()
        self._loop = None
        self._pump_task = None
        self._seq = itertools.count(1)
        self._jobs = {}
        self._paused_uids = set()

    def ensure_started(self, loop: asyncio.AbstractEventLoop):
        with self._start_lock:
            alive = [s for s in self._shards if s['proc'].is_alive()]
            if not self._started or not alive:
                self._shutdown_unlocked()
                self._evt_q = self._ctx.Queue()
                self._shards = []
                for sid in range(self.num_workers):
                    cq = self._ctx.Queue()
                    p = self._ctx.Process(
                        target=_udp_shard_process_main,
                        args=(sid, cq, self._evt_q),
                        name=f'ARAFATH-UDP-Shard-{sid}',
                        daemon=True,
                    )
                    p.start()
                    if self._paused_uids:
                        try:
                            cq.put(('PAUSE', list(self._paused_uids), True))
                        except Exception:
                            pass
                    self._shards.append({'id': sid, 'proc': p, 'cmd_q': cq, 'load': 0})
                self._started = True
                print_info(f'[SHARD] Started {len(self._shards)} UDP worker processes')
            else:
                for idx, s in enumerate(self._shards):
                    if not s['proc'].is_alive():
                        cq = self._ctx.Queue()
                        p = self._ctx.Process(
                            target=_udp_shard_process_main,
                            args=(idx, cq, self._evt_q),
                            name=f'ARAFATH-UDP-Shard-{idx}',
                            daemon=True,
                        )
                        p.start()
                        if self._paused_uids:
                            try:
                                cq.put(('PAUSE', list(self._paused_uids), True))
                            except Exception:
                                pass
                        self._shards[idx] = {'id': idx, 'proc': p, 'cmd_q': cq, 'load': 0}
                        for jid, info in list(self._jobs.items()):
                            if info['shard_id'] == idx:
                                self._resolve_job(jid, False, False)

            if self._loop is not loop or self._pump_task is None or self._pump_task.done():
                if self._pump_task is not None and not self._pump_task.done():
                    try:
                        self._pump_task.cancel()
                    except Exception:
                        pass
                self._loop = loop
                self._pump_task = loop.create_task(self._pump_events(loop))

    def _resolve_job(self, jid: int, completed: bool, cancelled: bool = False):
        global _GLOBAL_SHARD_LIVE
        info = self._jobs.pop(jid, None)
        if not info:
            return
        sid = info['shard_id']
        if 0 <= sid < len(self._shards):
            self._shards[sid]['load'] = max(0, self._shards[sid]['load'] - 1)
        _GLOBAL_SHARD_LIVE = len(self._jobs)
        fut = info['fut']
        if not fut.done():
            fut_loop = info['loop']
            try:
                if cancelled:
                    fut_loop.call_soon_threadsafe(fut.cancel)
                else:
                    fut_loop.call_soon_threadsafe(fut.set_result, bool(completed))
            except Exception:
                pass

    def _handle_evt(self, evt):
        if not evt:
            return False
        kind = evt[0]
        if kind == '__ERR__':
            return False
        if kind == 'DONE':
            _, job_id, _sid, completed, cancelled = evt
            self._resolve_job(job_id, bool(completed), bool(cancelled))
        elif kind == 'LOG':
            _, sid, msg, lvl = evt
            txt = f'[S{sid}] {msg}'
            if lvl == 'success':
                print_success(txt)
            elif lvl == 'warning':
                print_warning(txt)
            elif lvl == 'error':
                print_error(txt)
            else:
                print_info(txt)
        return True

    async def _pump_events(self, loop: asyncio.AbstractEventLoop):
        try:
            while self._started and self._loop is loop and self._evt_q is not None:
                drained = 0
                while drained < 128:
                    try:
                        ev = self._evt_q.get_nowait()
                    except queue.Empty:
                        break
                    except Exception:
                        return
                    drained += 1
                    self._handle_evt(ev)
                if not self._started or self._loop is loop:
                    break
                if self._evt_q is not None and not self._evt_q.empty():
                    await asyncio.sleep(0)
                    continue
                nxt = await loop.run_in_executor(None, _q_get_timeout, self._evt_q, 0.15)
                if nxt is not None:
                    self._handle_evt(nxt)
        except asyncio.CancelledError:
            pass
        except Exception:
            pass

    def sync_pause(self, targets, is_paused: bool):
        items = [str(x) for x in targets if x]
        if not items:
            return
        for s in items:
            if is_paused:
                self._paused_uids.add(s)
            else:
                self._paused_uids.discard(s)
        for sh in list(self._shards):
            if sh['proc'].is_alive():
                try:
                    sh['cmd_q'].put(('PAUSE', items, bool(is_paused)))
                except Exception:
                    pass

    def cancel_uid(self, uid_key: str):
        u = str(uid_key)
        if not self._started:
            return
        for sh in list(self._shards):
            if sh['proc'].is_alive():
                try:
                    sh['cmd_q'].put(('CANCEL_UID', u))
                except Exception:
                    pass

    def _shutdown_unlocked(self):
        global _GLOBAL_SHARD_LIVE
        if self._pump_task is not None and not self._pump_task.done():
            try:
                if self._loop and not self._loop.is_closed():
                    self._loop.call_soon_threadsafe(self._pump_task.cancel)
            except Exception:
                pass
        self._pump_task = None
        for sh in self._shards:
            if sh['proc'].is_alive():
                try:
                    sh['cmd_q'].put(('STOP',))
                except Exception:
                    pass
        for sh in self._shards:
            try:
                sh['proc'].join(timeout=1.5)
                if sh['proc'].is_alive():
                    sh['proc'].terminate()
                    sh['proc'].join(timeout=0.5)
            except Exception:
                pass
        self._shards = []
        for jid in list(self._jobs.keys()):
            self._resolve_job(jid, False, True)
        self._jobs.clear()
        _GLOBAL_SHARD_LIVE = 0
        self._evt_q = None
        self._started = False
        self._loop = None

    def shutdown(self):
        with self._start_lock:
            self._shutdown_unlocked()

    async def run_match(self, server_ip_port, thunder, sharma, udp_key, match_code, account_id, player_region, client_version, key, iv, match_index, on_match_complete=None, bot_uid=None):
        global _GLOBAL_SHARD_LIVE
        loop = asyncio.get_running_loop()
        try:
            self.ensure_started(loop)
        except Exception as _shard_err:
            print_warning(f'[SHARD] Fallback to local UDP task ({_shard_err})')
            return await play_game(server_ip_port, thunder, sharma, udp_key, match_code, account_id, player_region, client_version, key, iv, match_index=match_index, on_match_complete=on_match_complete, bot_uid=bot_uid, sharded_worker=False)
        uid_str = str(account_id)
        stat_uid = str(bot_uid or account_id)
        shard = min(self._shards, key=lambda s: (s['load'], s['id']))
        sid = shard['id']
        job_id = next(self._seq)
        fut = loop.create_future()
        shard['load'] += 1
        self._jobs[job_id] = {'fut': fut, 'shard_id': sid, 'uids': (stat_uid, uid_str), 'loop': loop}
        _GLOBAL_SHARD_LIVE = len(self._jobs)
        payload = (
            server_ip_port, thunder, sharma, udp_key, match_code,
            account_id, player_region, client_version, key, iv,
            match_index, uid_str, stat_uid, _GLOBAL_SHARD_LIVE,
        )
        completed = False
        try:
            shard['cmd_q'].put(('START', job_id, payload))
            completed = bool(await fut)
            if completed:
                try:
                    await add_glory(1)
                except Exception:
                    pass
            return f'match #{match_index} finished'
        except asyncio.CancelledError:
            try:
                shard['cmd_q'].put(('CANCEL_JOB', job_id))
            except Exception:
                pass
            raise
        except Exception as e:
            print_error(f'[MATCH #{match_index}] {e}')
            return f'match #{match_index} error'
        finally:
            if job_id in self._jobs:
                self._jobs.pop(job_id, None)
                shard['load'] = max(0, shard['load'] - 1)
                _GLOBAL_SHARD_LIVE = len(self._jobs)
            if completed:
                try:
                    bot_state.increment_match(stat_uid)
                except Exception:
                    pass
                if on_match_complete:
                    try:
                        asyncio.create_task(on_match_complete())
                    except Exception:
                        pass
            rem = await _dec_match(stat_uid)
            _cap_txt = f'{rem}/{MAX_CONCURRENT_MATCHES}' if MAX_CONCURRENT_MATCHES > 0 else f'{rem} live'
            if completed:
                print_success(f'[MATCH #{match_index}] Complete (Shard #{sid}) | UID: {stat_uid} | Active: {_cap_txt} · Next slot ready')
            else:
                total = await _get_total_match_count()
                print_success(f'[MATCH #{match_index}] Match Closed (Shard #{sid}) | Active: {_cap_txt} | Total Live: {total}')
            try:
                bot_state.update_status(stat_uid, 'IN_MATCH' if rem > 0 else 'ONLINE', rem)
            except Exception:
                pass

udp_shard_pool = _UDPShardCoordinator()

def sync_uid_pause(targets, is_paused: bool):
    try:
        udp_shard_pool.sync_pause(targets, is_paused)
    except Exception:
        pass

def shutdown_udp_shards():
    try:
        udp_shard_pool.shutdown()
    except Exception:
        pass

atexit.register(shutdown_udp_shards)

async def start_startup_safe(fn):
    try:
        await fn()
    except Exception:
        pass

def _get_region_from_jwt(jwt_token):
    try:
        p = jwt_token.split('.')[1]
        p += '=' * (-len(p) % 4)
        d = json.loads(base64.urlsafe_b64decode(p))
        return (d.get('lock_region') or d.get('noti_region') or 'ID').upper()
    except Exception:
        return 'ID'

def _get_region_url(region):
    r = _canonical_region(region)
    if r == 'IND':
        return 'https://clientbp.freefireind.in'
    if r in ('BR', 'US', 'NA', 'SAC'):
        return 'https://client.us.freefiremobile.com'
    return 'https://clientbp.ppmainecoonghj.com'

def _normalize_server_url(url, region=''):
    r = _canonical_region(region)
    u = str(url or '').strip().rstrip('/')
    if r == 'IND':
        if not u or 'client.ind.freefiremobile.com' in u or 'ppmainecoonghj.com' in u:
            return 'https://clientbp.freefireind.in'
    elif r in ('BR', 'US', 'NA', 'SAC'):
        if not u or 'ppmainecoonghj.com' in u:
            return 'https://client.us.freefiremobile.com'
    return u or _get_region_url(r)

def _create_clan_payload(clan_id):
    try:
        raw = encode_varint(8) + encode_varint(int(clan_id)) + encode_varint(16) + encode_varint(1)
        return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw, AES.block_size))
    except Exception:
        return None

async def join_clan(jwt_token, clan_id, region_hint=None, server_url=None, release_version=None):
    try:
        region = (str(region_hint or '').strip() or _get_region_from_jwt(jwt_token)).upper()
        base_url = _normalize_server_url(server_url or _get_region_url(region), region)
        payload = _create_clan_payload(clan_id)
        if not payload:
            return (False, 'payload build failed')
        _chost = base_url.replace('https://', '').split('/')[0]
        _pref_rel = 'OB56'
        r = None
        for rver in _http_rel_candidates(_pref_rel, _chost):
            hdrs = {'Authorization': f'Bearer {jwt_token}', 'X-Unity-Version': '2018.4.12f1', 'X-GA': 'v1 1', 'X-GA-SV': str(int(time.time())), 'ReleaseVersion': rver, 'Content-Type': 'application/x-www-form-urlencoded', 'User-Agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)', 'Host': _chost, 'Accept': '*/*', 'Accept-Encoding': 'deflate, gzip'}
            r = await client.post(base_url.rstrip('/') + '/RequestJoinClan', headers=hdrs, content=payload, timeout=15.0)
            if r.status_code == 200:
                _HTTP_REL_OVERRIDE[_chost] = rver
                break
            if r.status_code not in (401, 500) and 'PROTOCOL_NOT_AVAILABLE' not in (r.text or ''):
                break
        _cmsg = (r.text.strip()[:80] if r is not None and r.status_code != 200 else '')
        print_info(f"[CLAN] Join status: {getattr(r, 'status_code', '?')}{f' ({_cmsg})' if _cmsg else ''} | Region: {region} | Host: {base_url}")
        if r is not None and r.status_code == 200:
            print_success(f'[CLAN] Join request sent for clan {clan_id}')
            return (True, '')
        return (False, r.text.strip()[:120])
    except Exception as e:
        print_error(f'[CLAN] Join error: {e}')
        return (False, str(e))

async def _process_social_packet(raw_bytes, account_data, tag='MAIN'):
    try:
        hex_data = raw_bytes.hex()
        candidates = []
        if len(raw_bytes) >= 6:
            plen = raw_bytes[4]
            if 0 < plen <= len(raw_bytes) - 5:
                try:
                    inner = bytes(raw_bytes[5:5 + plen])
                    d0 = decode_protobuf_dict_safe(inner) or _wrap_manual(inner)
                    if d0:
                        candidates.append((5, d0))
                except Exception:
                    pass
        for off in [5, 6, 10, 8, 12, 4, 0]:
            if off >= len(hex_data):
                continue
            try:
                inner = bytes.fromhex(hex_data[off:])
            except Exception:
                continue
            decoded = decode_protobuf_dict_safe(inner) or _wrap_manual(inner)
            if decoded:
                candidates.append((off, decoded))
        if not candidates:
            return
        candidates.sort(key=lambda x: len(x[1]) if isinstance(x[1], dict) else 0, reverse=True)
        best_off, decoded = candidates[0]

        def _v(c, k):
            if not isinstance(c, dict):
                return None
            v = c.get(k) if k in c else c.get(str(k))
            if isinstance(v, dict) and 'data' in v:
                return v['data']
            return v
        f5w = decoded.get('5') or decoded.get(5) if isinstance(decoded, dict) else None
        f5 = f5w['data'] if isinstance(f5w, dict) and 'data' in f5w else f5w
        target = None
        if isinstance(f5, dict):
            for fk in [1, 2, 3, 4, 6]:
                c = _v(f5, fk)
                if c and str(c).isdigit() and (6 <= len(str(c)) <= 15):
                    target = str(c)
                    break
        if not target:
            return
        own = str(account_data.get('account_id', '')) if account_data else ''
        if own and target == own:
            return
        if not _accept_friend_request or not account_data:
            return
        jwt = account_data.get('token')
        srv = account_data.get('server_url')
        rel = account_data.get('release_version')
        own_id = account_data.get('account_id')
        if not (jwt and srv and rel and own_id):
            return
        url = f"{srv.rstrip('/')}/ConfirmFriendRequest"
        fields = {'1': int(target), '2': int(own_id)}
        try:
            payload = bytes.fromhex(encrypt_api(create_proto(fields).hex()))
            hdrs = {'authorization': f'Bearer {jwt}', 'host': srv.replace('https://', '').replace('http://', '').split('/')[0], 'x-ga': 'v1 1', 'content-type': 'application/x-www-form-urlencoded', 'accept-encoding': 'deflate, gzip', 'releaseversion': f'{rel}', 'user-agent': 'UnityPlayer/2022.3.47f1', 'accept': '*/*', 'x-unity-version': '2022.3.47f1'}
            r = await client.post(url, headers=hdrs, content=payload, timeout=8.0)
            if r.status_code == 200 and len(r.content) > 0:
                print_success(f'[FRIEND-{tag}]  {target}')
        except Exception:
            pass
    except Exception:
        pass

def _wrap_manual(inner):
    try:
        alt = _decode_proto_manual(inner)
        if alt and len(alt) > 0:
            return {str(k): {'data': v} for k, v in alt.items()}
    except Exception:
        pass
    return None

def _raw_fields_multi(data: bytes) -> dict:
    out = {}
    offset = 0
    data_len = len(data)
    while offset < data_len:
        header = 0
        shift = 0
        while offset < data_len:
            b = data[offset]
            offset += 1
            header |= (b & 127) << shift
            if not b & 128:
                break
            shift += 7
            if shift > 28:
                break
        if header == 0:
            break
        fn = header >> 3
        wt = header & 7
        if wt == 0:
            v = 0
            shift = 0
            while offset < data_len:
                b = data[offset]
                offset += 1
                v |= (b & 127) << shift
                if not b & 128:
                    break
                shift += 7
        elif wt == 2:
            ln = 0
            shift = 0
            while offset < data_len:
                b = data[offset]
                offset += 1
                ln |= (b & 127) << shift
                if not b & 128:
                    break
                shift += 7
            if ln > data_len - offset:
                break
            v = bytes(data[offset:offset + ln])
            offset += ln
        elif wt == 5:
            v = bytes(data[offset:offset + 4])
            offset += 4
        elif wt == 1:
            v = bytes(data[offset:offset + 8])
            offset += 8
        else:
            break
        out.setdefault(fn, []).append(v)
    return out

def _parse_team_roster(inner: bytes):
    team_code = None
    uids = set()
    try:
        top = _raw_fields_multi(inner)
        subcmd = top.get(4, [None])[0]
        team_objs = []
        for f5 in top.get(5, []):
            if not isinstance(f5, (bytes, bytearray)):
                continue
            mf = _raw_fields_multi(bytes(f5))
            team_objs.append(mf)
            for f1 in mf.get(1, []):
                if isinstance(f1, (bytes, bytearray)):
                    sub_f1 = _raw_fields_multi(bytes(f1))
                    if subcmd == 12:
                        for v in sub_f1.get(1, []):
                            if isinstance(v, int) and v > 100000:
                                uids.add(str(v))
                    else:
                        team_objs.append(sub_f1)
        for obj in team_objs:
            for code_b in obj.get(11, []):
                if isinstance(code_b, (bytes, bytearray)):
                    s = bytes(code_b).decode('utf-8', 'ignore').strip()
                    if s.isdigit() and len(s) == 7:
                        team_code = s
            for m in obj.get(6, []):
                if isinstance(m, (bytes, bytearray)):
                    mm = _raw_fields_multi(bytes(m))
                    for v in mm.get(1, []):
                        if isinstance(v, int) and v > 100000:
                            uids.add(str(v))
                            break
    except Exception:
        pass
    return (team_code, uids)

async def _handle_team_invite(hex_data, pl, uid_str, current_account_data, current_key, current_iv, writer, ts=None, expected_epoch=None):
    ts = ts or _team_state
    try:
        if expected_epoch is not None and int(ts.get('epoch', 0)) != int(expected_epoch):
            return False
        if DEBUG_TEAM_PACKETS:
            print_info(f'[TEAM-IN {uid_str}] len={pl} hex={hex_data[:80]}')
        _own_reg = str(current_account_data.get('region', 'BD')) if isinstance(current_account_data, dict) else 'BD'
        _own_id = current_account_data.get('account_id', uid_str) if isinstance(current_account_data, dict) else uid_str
        _hdr_rf = {}
        for _hoff in (10, 8, 6):
            if len(hex_data) > _hoff + 4:
                try:
                    _hdr_rf = _raw_fields_multi(bytes.fromhex(hex_data[_hoff:]))
                    if _hdr_rf:
                        break
                except Exception:
                    pass
        _sub_cmd = _hdr_rf.get(4, [None])[0]
        _err_code = _hdr_rf.get(3, [None])[0]
        async with ts['lock']:
            cur_tc = ts.get('team_code')
            is_creating = bool(ts.get('team_creating'))
            ldr_uid = ts.get('leader_uid')
            inv_sent = bool(ts.get('invites_sent', False))
        if _err_code in (1, 2, 7, 9) and (not _hdr_rf.get(5)):
            if _err_code == 9 and uid_str == ldr_uid:
                if MAX_CONCURRENT_MATCHES > 0:
                    async with ts['lock']:
                        ts['server_in_match_hold'] = True
                        ts['searching'] = False
                        ts['search_started_at'] = None
                    _qaev = ts.get('queue_ack_event')
                    if _qaev is not None:
                        _qaev.set()
                else:
                    async with ts['lock']:
                        _now_qcd = time.time()
                        ts['queue_acked'] = False
                        ts['queue_cooldown_at'] = _now_qcd
                        ts['last_cooldown_rx_at'] = _now_qcd
                        ts['queue_cooldown_seen'] = True
                return False
            if _err_code == 1 and uid_str == ldr_uid and is_creating:
                try:
                    if writer and (not writer.is_closing()):
                        writer.write(leave_team(int(_own_id), current_key, current_iv, region=_own_reg))
                        await writer.drain()
                except Exception:
                    pass
                _cfev = ts.get('create_failed_event')
                if _cfev is not None:
                    _cfev.set()
            elif _err_code == 2 and uid_str == ldr_uid:
                if ts.get('searching') or cur_tc:
                    await _trigger_squad_restart(ts, 'Server rejected squad (051802) -> rebuilding team', rotate_leader=True)
            elif _err_code in (2, 7) and uid_str != ldr_uid:
                async with ts['members_lock']:
                    _already_conf = uid_str in ts.get('confirmed_members', set())
                if _already_conf:
                    return False
                try:
                    if writer and (not writer.is_closing()):
                        writer.write(leave_team(int(_own_id), current_key, current_iv, region=_own_reg))
                        await writer.drain()
                except Exception:
                    pass
                async with ts['lock']:
                    _lm = ts.get('last_accept') or {}
                    for _lk in [k for k in _lm if isinstance(k, tuple) and k[0] == uid_str]:
                        _lm.pop(_lk, None)
                await _team_member_leave(uid_str, ts=ts)
            return False
        if _sub_cmd == 13:
            left_any = False
            try:
                for _f5 in _hdr_rf.get(5, []):
                    if isinstance(_f5, (bytes, bytearray)):
                        _lf = _raw_fields_multi(bytes(_f5))
                        for _lu in _lf.get(1, []):
                            if isinstance(_lu, int) and _lu > 100000 and str(_lu) != ldr_uid:
                                await _team_member_leave(str(_lu), ts=ts)
                                left_any = True
            except Exception:
                pass
            if left_any and uid_str == ldr_uid and ts.get('searching'):
                await _trigger_squad_restart(ts, 'Member left during search (05200d) -> rebuilding team')
            return False
        if _sub_cmd == 9 and _err_code in (None, 0) and TEAM_MODE:
            async with ts['lock']:
                ts['queue_acked'] = True
                ts['queue_cooldown_at'] = 0.0
                ts['queue_cooldown_seen'] = False
            _qaev9 = ts.get('queue_ack_event')
            if _qaev9 is not None:
                _qaev9.set()
            return False
        if _sub_cmd is not None and _sub_cmd not in (1, 3, 6, 12):
            return False
        roster_rejected = False
        try:
            for _roff in (10, 8, 6):
                if len(hex_data) <= _roff + 8:
                    continue
                try:
                    _tc, _uids = _parse_team_roster(bytes.fromhex(hex_data[_roff:]))
                except Exception:
                    continue
                if not (_tc or _uids):
                    continue
                if is_creating:
                    if ldr_uid and uid_str != ldr_uid:
                        roster_rejected = True
                        break
                    if _tc:
                        async with ts['lock']:
                            ts['team_code'] = _tc
                            ts['team_creating'] = False
                            cur_tc = _tc
                        _tcev = ts.get('team_code_event')
                        if _tcev is not None:
                            _tcev.set()
                elif _tc:
                    async with ts['lock']:
                        cur_tc = ts.get('team_code')
                        if not cur_tc:
                            ts['team_code'] = _tc
                            cur_tc = _tc
                        elif _tc != cur_tc:
                            roster_rejected = True
                    if not roster_rejected:
                        _tcev = ts.get('team_code_event')
                        if _tcev is not None:
                            _tcev.set()
                    if roster_rejected:
                        break
                if _tc and cur_tc and _tc != cur_tc:
                    roster_rejected = True
                    break
                for _u in _uids:
                    if not inv_sent and ldr_uid and str(_u) != ldr_uid and not _tc:
                        continue
                    if not inv_sent and ldr_uid and str(_u) != ldr_uid and cur_tc and _tc != cur_tc:
                        continue
                    await _team_member_join(_u, ts=ts, confirmed=True)
                break
        except Exception:
            pass
        if roster_rejected:
            return False
        candidates = []
        for off in [10, 8, 6, 12, 14, 4, 16, 0, 20, 2]:
            if off >= len(hex_data) or len(hex_data) - off < 4:
                continue
            try:
                inner = bytes.fromhex(hex_data[off:])
            except Exception:
                continue
            alt = _decode_proto_manual(inner)
            if alt and len(alt) >= 2:
                candidates.append((off, 'manual', {str(k): {'data': v} for k, v in alt.items()}))
                break
            dec = decode_protobuf_dict_safe(inner)
            if dec and isinstance(dec, dict) and (len(dec) > 0):
                candidates.append((off, 'parser', dec))
                if len(dec) >= 2:
                    break
        if not candidates:
            return False
        candidates.sort(key=lambda x: len(x[2]) if isinstance(x[2], dict) else 0, reverse=True)
        best_off, decoder, dec = candidates[0]
        if DEBUG_TEAM_PACKETS:
            print_info(f'[TEAM-IN {uid_str}] decoded@{best_off}/{decoder} fields={list(dec.keys())[:20]}')

        def _unwrap(d, keys):
            if not isinstance(d, dict):
                return None
            for k in keys:
                v = d.get(k) if k in d else d.get(str(k))
                if isinstance(v, dict) and 'data' in v:
                    return v['data']
                if isinstance(v, dict):
                    return v
            return None
        target_dict = None
        for kp in [['5'], ['4'], ['6'], ['2'], ['1']]:
            u = _unwrap(dec, kp)
            if isinstance(u, dict) and len(u) >= 3:
                target_dict = u
                if DEBUG_TEAM_PACKETS:
                    print_info(f'[TEAM-IN {uid_str}] nested@{kp[0]}')
                break
        if target_dict is None:
            target_dict = dec

        def _g(d, k):
            if not isinstance(d, dict):
                return None
            v = d.get(k) if k in d else d.get(str(k))
            if isinstance(v, dict) and 'data' in v:
                return v['data']
            if isinstance(v, dict):
                for kk in ['1', '2', '3', '4', '5', '6', '7', '8']:
                    vv = v.get(kk) if kk in v else v.get(int(kk))
                    if isinstance(vv, dict) and 'data' in vv:
                        return vv['data']
            return v
        async with ts['members_lock']:
            confirmed_in_team = uid_str in ts.get('confirmed_members', set())

        def _is_valid_group_id(val):
            if not isinstance(val, str):
                return False
            s = val.strip()
            if not 16 <= len(s) <= 48:
                return False
            if s.startswith(('a_', 'http', 'OB', 'IDC', 'com.')):
                return False
            return True
        group_id = None
        for k in list(target_dict.keys()):
            c = _g(target_dict, k)
            if _is_valid_group_id(c):
                group_id = c
                if DEBUG_TEAM_PACKETS or not confirmed_in_team:
                    print_success(f'[TEAM-IN {uid_str}]  group_id@f{k}: {c[:24]}...')
                break
        if not group_id:
            for k in list(dec.keys()):
                c = _g(dec, k)
                if _is_valid_group_id(c):
                    group_id = c
                    if DEBUG_TEAM_PACKETS or not confirmed_in_team:
                        print_success(f'[TEAM-IN {uid_str}]  group_id@root.f{k}: {c[:24]}...')
                    break
        all_f = list(target_dict.keys()) + list(dec.keys())
        tc = None
        if _sub_cmd in (1, 3, 6):
            for k in all_f:
                c = _g(target_dict, k) or _g(dec, k)
                if c and str(c).isdigit() and (len(str(c)) == 7):
                    tc = str(c)
                    break
        if tc:
            stale_tc = False
            async with ts['lock']:
                prev_tc = ts.get('team_code')
                if ts.get('team_creating') and ts.get('leader_uid') and uid_str != ts.get('leader_uid'):
                    stale_tc = True
                elif prev_tc and tc != prev_tc:
                    stale_tc = True
                else:
                    ts['team_code'] = tc
                    if ts.get('team_creating') and (not ts.get('leader_uid') or uid_str == ts.get('leader_uid')):
                        ts['team_creating'] = False
            if stale_tc:
                return False
            _tcev2 = ts.get('team_code_event')
            if _tcev2 is not None:
                _tcev2.set()
            if prev_tc != tc or DEBUG_TEAM_PACKETS:
                print_success(f'[TEAM-IN {uid_str}]  Team Code: {tc}')
        own_acc = str(current_account_data.get('account_id')) if current_account_data else None
        async with ts['lock']:
            known_peers = set(ts.get('peers', {}).keys()) | set(ts.get('known_uids', set()))
            ldr_uid = ts.get('leader_uid')
        inviter = None
        candidates_uid = []
        for k in all_f:
            c = _g(target_dict, k) or _g(dec, k)
            cs = str(c) if c is not None else ''
            if cs.isdigit() and 8 <= len(cs) <= 15 and (cs != uid_str) and (cs != own_acc) and (cs != tc):
                candidates_uid.append(cs)
        if ldr_uid and ldr_uid in candidates_uid:
            inviter = ldr_uid
        else:
            for cs in candidates_uid:
                if cs in known_peers:
                    inviter = cs
                    break
        if not inviter and ldr_uid and (ldr_uid != uid_str):
            inviter = ldr_uid
        elif not inviter and candidates_uid:
            inviter = candidates_uid[0]
        is_member = ldr_uid != uid_str
        if inviter and group_id and is_member and _sub_cmd in (None, 3):
            if confirmed_in_team:
                return True
            cur_ep = int(ts.get('epoch', 0))
            last_map = ts.setdefault('last_accept', {})
            prev_ts = last_map.get((uid_str, cur_ep, group_id), 0.0)
            if time.time() - prev_ts < 1.0:
                return True
            last_map[uid_str, cur_ep, group_id] = time.time()
            print_success(f'[TEAM-IN {uid_str}]  ACCEPT: inviter={inviter} group={group_id[:16]}...')
            accepted = False
            _reg = str(current_account_data.get('region', 'BD')) if isinstance(current_account_data, dict) else 'BD'
            _gv = str(current_account_data.get('client_version', '1.135.3')) if isinstance(current_account_data, dict) else '1.135.3'
            for attempt in range(3):
                try:
                    acc = accept_team_invite(int(inviter), group_id, current_key, current_iv, region=_reg, game_version=_gv)
                    if writer and (not writer.is_closing()):
                        writer.write(acc)
                        await writer.drain()
                        print_success(f'[SQUAD] {uid_str} accepted invite')
                        accepted = True
                        break
                except Exception as e:
                    print_warning(f'[SQUAD] {uid_str} accept err #{attempt + 1}: {e}')
                await asyncio.sleep(0.1)
            if accepted:
                await _team_member_join(uid_str, ts=ts, confirmed=False)
            return True
        return False
    except Exception as e:
        print_warning(f'[TEAM-IN {uid_str}] error: {e}')
        return False

async def _close_writer_fast(writer):
    if not writer:
        return
    try:
        writer.close()

        async def _drain_close(w):
            try:
                await asyncio.wait_for(w.wait_closed(), timeout=0.35)
            except Exception:
                pass
        asyncio.create_task(_drain_close(writer))
    except Exception:
        pass

async def functional_battle_royale(addrs, starter_packet, account_region, client_version, key, iv, account_id='', account_data=None, account_level=2, max_reconnects=10, group_id=None):
    ts = _get_team_state(group_id)
    _grp_lbl = str(group_id or 'default')
    reconnects = 0
    if not addrs or ':' not in str(addrs):
        addrs = '202.81.106.94:39699'
    ip, port = addrs.split(':')
    play_matches: List[asyncio.Task] = []
    no_response_count = 0
    search_attempts = 0
    last_start_time = 0.0
    uid_str = str(account_id)
    current_level = int(account_level or 2)
    consecutive_parse_failures = 0
    current_token = starter_packet
    current_key = key
    current_iv = iv
    current_account_data = account_data
    reconnect_count_total = 0
    region_index = 0
    current_search_region = str(account_region or 'BD').upper()
    _writer_ref = {'w': None}
    _search_started_at = {'t': None}
    session_loaded_at = time.time()
    instant_drops = 0
    conn_opened_at = 0.0
    _tcp_pkt_cache = None
    _tcp_pkt_bytes = bytes.fromhex(current_token) if current_token else b''

    _last_pm_refresh = {'t': 0.0}

    async def trigger_post_match_refresh():
        try:
            now_r = time.time()
            if now_r - _last_pm_refresh['t'] < 15.0:
                return
            _last_pm_refresh['t'] = now_r
            await asyncio.sleep(4.0)
            cd = bot_state.account_credentials.get(uid_str)
            if cd:
                await refresh_account_profile(cd)
            cb = getattr(bot_state, 'on_match_complete_cb', None)
            if cb:
                try:
                    await cb(uid_str)
                except Exception:
                    pass
        except Exception:
            pass

    async def _team_coordinator(my_epoch: int, _team_active: dict = None):
        if _team_active is None:
            _team_active = {'flag': True}
        req_bots = _resolve_req_bots(ts)
        req_sz = _resolve_req_team_size(ts)
        try:
            wait_log_at = time.time() - 12.0
            ldr_missing_since = None
            while _team_active['flag']:
                if bot_state.is_paused(uid_str) or ts.get('epoch') != my_epoch:
                    return
                async with ts['lock']:
                    peers_ev = ts.get('peers_event')
                    if peers_ev is None:
                        peers_ev = asyncio.Event()
                        ts['peers_event'] = peers_ev
                    online_peers = [p for p in ts['peers'].keys() if not bot_state.is_paused(p)]
                    cur_ldr = ts.get('leader_uid')
                    if online_peers and (cur_ldr not in online_peers):
                        now_chk = time.time()
                        if cur_ldr is None or (ldr_missing_since is not None and now_chk - ldr_missing_since >= 1.5):
                            promoted = min(online_peers)
                            ts['leader_uid'] = promoted
                            if len(online_peers) >= req_bots:
                                ts['fixed_leader'] = promoted
                            ldr_missing_since = None
                            if promoted == uid_str:
                                print_info(f'[SQUAD] Leader failover -> promoted {promoted}')
                        elif ldr_missing_since is None:
                            ldr_missing_since = now_chk
                    else:
                        ldr_missing_since = None
                    n = len(online_peers)
                    is_leader = ts['leader_uid'] == uid_str
                if is_leader and n >= req_bots:
                    if MAX_CONCURRENT_MATCHES > 0:
                        hold_logged = False
                        while MAX_CONCURRENT_MATCHES > 0 and _team_active['flag'] and (ts.get('epoch') == my_epoch):
                            if bot_state.is_paused(uid_str):
                                return
                            async with ts['lock']:
                                is_leader = ts['leader_uid'] == uid_str
                            if not is_leader:
                                break
                            _am = await _get_match_count(uid_str)
                            if _am < MAX_CONCURRENT_MATCHES:
                                sync_wait_end = time.time() + 4.0
                                while _team_active['flag'] and ts.get('epoch') == my_epoch and (time.time() < sync_wait_end):
                                    async with ts['lock']:
                                        peer_ids = [p for p in ts['peers'].keys() if p != uid_str]
                                    if not peer_ids:
                                        break
                                    all_peers_ready = True
                                    for _p in peer_ids:
                                        if await _get_match_count(_p) >= MAX_CONCURRENT_MATCHES:
                                            all_peers_ready = False
                                            break
                                    if all_peers_ready:
                                        break
                                    await asyncio.sleep(0.4)
                                break
                            if not hold_logged:
                                print_info(f'[SQUAD] {uid_str} holding at {_am}/{MAX_CONCURRENT_MATCHES} live matches')
                                hold_logged = True
                            await asyncio.sleep(2.0)
                        if not _team_active['flag'] or ts.get('epoch') != my_epoch:
                            return
                    async with ts['lock']:
                        n = len([p for p in ts['peers'].keys() if not bot_state.is_paused(p)])
                        still_leader = ts['leader_uid'] == uid_str
                    if still_leader and n >= req_bots:
                        break
                    continue
                elif is_leader and time.time() - wait_log_at >= 10.0:
                    print_info(f'[SQUAD] Waiting for full squad ({n}/{req_bots} online) before creating team...')
                    wait_log_at = time.time()
                if not is_leader or peers_ev.is_set():
                    await asyncio.sleep(0.25 if not is_leader else 0.04)
                else:
                    try:
                        await asyncio.wait_for(peers_ev.wait(), timeout=0.04 if is_leader else 0.08)
                    except asyncio.TimeoutError:
                        pass
            if not _team_active['flag'] or ts.get('epoch') != my_epoch:
                return
            await asyncio.sleep(TEAM_READY_DELAY)
            print_info(f'[SQUAD] Forming team ({n}/{req_bots} online) · Leader: {uid_str}')
            own_id_num = None
            if current_account_data:
                own_id_num = current_account_data.get('account_id')
            if not own_id_num:
                try:
                    own_id_num = int(uid_str)
                except Exception:
                    own_id_num = 0
            created_ok = False
            for _ct_try in range(3):
                if not _team_active['flag'] or ts.get('epoch') != my_epoch or bot_state.is_paused(uid_str):
                    return
                tc_ev = asyncio.Event()
                cf_ev = asyncio.Event()
                async with ts['lock']:
                    ts['team_code'] = None
                    ts['team_creating'] = True
                    ts['invites_sent'] = False
                    ts['confirmed_event'] = asyncio.Event()
                    ts['all_ready_event'] = asyncio.Event()
                    ts['queue_acked'] = False
                    ts['queue_cooldown_at'] = 0.0
                    ts['last_cooldown_rx_at'] = 0.0
                    ts['queue_cooldown_seen'] = False
                    ts['server_in_match_hold'] = False
                    ts['queue_ack_event'] = asyncio.Event()
                    ts['ready_seq'] = 0
                    ts['ready_seq_event'] = asyncio.Event()
                    ts['resent_sm_epoch'] = -1
                    ts['team_code_event'] = tc_ev
                    ts['create_failed_event'] = cf_ev
                    ts['pk_code'] = None
                    ts['searching'] = False
                    ts['search_started_at'] = None
                    ts['last_accept'] = {}
                await _team_member_reset(keep_leader=False, ts=ts)
                try:
                    pkt = create_team(current_key, current_iv, region=account_region, game_version=client_version)
                    if _writer_ref['w'] and (not _writer_ref['w'].is_closing()):
                        _writer_ref['w'].write(pkt)
                        await _writer_ref['w'].drain()
                except Exception as e:
                    print_error(f'[SQUAD] create_team error: {e}')
                if not ts.get('team_code'):
                    t_tc = asyncio.create_task(tc_ev.wait())
                    t_cf = asyncio.create_task(cf_ev.wait())
                    pend_w = set()
                    try:
                        done_w, pend_w = await asyncio.wait({t_tc, t_cf}, timeout=1.2, return_when=asyncio.FIRST_COMPLETED)
                        for _pw in pend_w:
                            _pw.cancel()
                        if pend_w:
                            await asyncio.gather(*pend_w, return_exceptions=True)
                    except Exception:
                        pass
                if ts.get('team_code') and (not cf_ev.is_set()):
                    async with ts['lock']:
                        ts['team_creating'] = False
                    await _team_member_join(uid_str, ts=ts, confirmed=True)
                    created_ok = True
                    break
                try:
                    if _writer_ref['w'] and (not _writer_ref['w'].is_closing()):
                        _writer_ref['w'].write(leave_team(int(own_id_num), current_key, current_iv, region=account_region))
                        await _writer_ref['w'].drain()
                except Exception:
                    pass
                await asyncio.sleep(0.25)
            async with ts['lock']:
                ts['team_creating'] = False
            if not created_ok:
                if _team_active['flag'] and ts.get('epoch') == my_epoch:
                    await _trigger_squad_restart(ts, 'create_team failed -> auto-rebuilding team', rotate_leader=True)
                return
            heartbeat_stop = asyncio.Event()
            ready_ev = asyncio.Event()
            ts['ready_event'] = ready_ev

            async def heartbeat_loop():
                while not heartbeat_stop.is_set():
                    try:
                        if _writer_ref['w'] and (not _writer_ref['w'].is_closing()):
                            pkt = team_fresh(int(own_id_num), current_key, current_iv, region=account_region)
                            _writer_ref['w'].write(pkt)
                            await _writer_ref['w'].drain()
                    except Exception:
                        pass
                    try:
                        await asyncio.wait_for(heartbeat_stop.wait(), timeout=TEAM_HEARTBEAT_INTERVAL)
                    except asyncio.TimeoutError:
                        pass
            hb_task = asyncio.create_task(heartbeat_loop())
            try:
                invite_start = time.time()
                cycle = 0
                last_invited_at = {}
                inv_attempts = {}
                _max_inv_wait = min(float(TEAM_INVITE_MAX_TIME), 12.0)
                while time.time() - invite_start < _max_inv_wait:
                    if not _team_active['flag'] or ts.get('epoch') != my_epoch or bot_state.is_paused(uid_str):
                        break
                    cnt = await _team_member_count(ts=ts)
                    if cnt >= req_sz:
                        print_success(f'[SQUAD] Full team ({cnt}/{req_sz}) ready!')
                        break
                    if cnt <= 1 and (time.time() - invite_start) >= 4.5:
                        break
                    async with ts['lock']:
                        live_peers = dict(ts['peers'])
                    invite_targets = []
                    for peer_uid, info in live_peers.items():
                        if peer_uid == uid_str:
                            continue
                        pa = None
                        try:
                            pa = info['data'].get('account_id')
                        except Exception:
                            pass
                        invite_targets.append(int(pa or peer_uid))
                    if USER_GAME_UID:
                        invite_targets.append(int(USER_GAME_UID))
                    cycle += 1
                    sent_any = False
                    invite_batch = []
                    now_inv = time.time()
                    for tuid in invite_targets:
                        att = inv_attempts.get(tuid, 0)
                        min_gap = 0.35 if att <= 1 else 1.5
                        async with ts['members_lock']:
                            joined = str(tuid) in ts.get('confirmed_members', set()) or (str(tuid) in ts['members'] and now_inv - last_invited_at.get(tuid, 0.0) < 1.5)
                        if joined or (att > 0 and now_inv - last_invited_at.get(tuid, 0.0) < min_gap):
                            continue
                        try:
                            inv = invite_player_in_team(tuid, current_key, current_iv, region=account_region)
                            if inv:
                                invite_batch.append(inv)
                                last_invited_at[tuid] = now_inv
                                inv_attempts[tuid] = att + 1
                        except Exception as e:
                            if DEBUG_TEAM_PACKETS:
                                print_warning(f'[SQUAD] invite err: {e}')
                    if invite_batch and _writer_ref['w'] and (not _writer_ref['w'].is_closing()):
                        try:
                            _writer_ref['w'].write(b''.join(invite_batch))
                            await _writer_ref['w'].drain()
                            sent_any = True
                            ts['invites_sent'] = True
                        except Exception as e:
                            if DEBUG_TEAM_PACKETS:
                                print_warning(f'[SQUAD] invite flush err: {e}')
                    if sent_any and (cycle == 1 or cycle % 4 == 0):
                        print_info(f'[SQUAD] Sent invites -> {cnt}/{req_sz} joined (cycle #{cycle})')
                    if ready_ev.is_set():
                        ready_ev.clear()
                    try:
                        await asyncio.wait_for(ready_ev.wait(), timeout=TEAM_INVITE_CYCLE_WAIT)
                    except asyncio.TimeoutError:
                        pass
                    if heartbeat_stop.is_set():
                        break
                final_cnt = await _team_member_count(ts=ts)
            finally:
                heartbeat_stop.set()
                if not hb_task.done():
                    hb_task.cancel()
            if final_cnt < req_sz:
                if _team_active['flag'] and ts.get('epoch') == my_epoch:
                    await _trigger_squad_restart(ts, f'Incomplete squad ({final_cnt}/{req_sz}) -> auto-rebuilding team', rotate_leader=True)
                return
            conf_ev = ts.get('confirmed_event')
            async with ts['members_lock']:
                conf_cnt = len(ts.get('confirmed_members', set()))
            if conf_cnt < req_sz and conf_ev is not None:
                try:
                    await asyncio.wait_for(conf_ev.wait(), timeout=1.5)
                except asyncio.TimeoutError:
                    pass
                async with ts['members_lock']:
                    conf_set = set(ts.get('confirmed_members', set()))
                    conf_cnt = len(conf_set)
                    if conf_cnt < req_sz:
                        ts['members'] = set(conf_set)
                if conf_cnt < req_sz:
                    if _team_active['flag'] and ts.get('epoch') == my_epoch:
                        await _trigger_squad_restart(ts, f'Unconfirmed squad ({conf_cnt}/{req_sz}) -> auto-rebuilding team', rotate_leader=True)
                    return
            search_logged = False
            incomplete_since = None
            last_start_sent_at = 0.0
            cd_retries = 0

            async def _sync_reready_and_start(oid_val):
                async with ts['members_lock']:
                    ts.setdefault('ready_members', set()).clear()
                async with ts['lock']:
                    ts['all_ready_event'] = asyncio.Event()
                    ts['ready_seq'] = int(ts.get('ready_seq', 0)) + 1
                    old_rsev = ts.get('ready_seq_event')
                    ts['ready_seq_event'] = asyncio.Event()
                    if old_rsev is not None:
                        old_rsev.set()
                    ts['queue_cooldown_at'] = 0.0
                    ts['pk_code'] = None
                try:
                    if _writer_ref['w'] and (not _writer_ref['w'].is_closing()):
                        _writer_ref['w'].write(ready_for_game(int(oid_val), current_key, current_iv, region=account_region))
                        await _writer_ref['w'].drain()
                        await _team_member_mark_ready(uid_str, ts=ts)
                except Exception as e:
                    if DEBUG_TEAM_PACKETS:
                        print_warning(f'[SQUAD] ready err: {e}')
                _arev_r = ts.get('all_ready_event')
                if _arev_r is not None and (not _arev_r.is_set()):
                    try:
                        await asyncio.wait_for(_arev_r.wait(), timeout=0.45)
                    except asyncio.TimeoutError:
                        pass
                await asyncio.sleep(0.03)
                if _writer_ref['w'] and (not _writer_ref['w'].is_closing()):
                    _writer_ref['w'].write(start_match_team(int(oid_val), current_key, current_iv, region=account_region))
                    await _writer_ref['w'].drain()

            while _team_active['flag'] and ts.get('epoch') == my_epoch:
                try:
                    if bot_state.is_paused(uid_str):
                        break
                    if MAX_CONCURRENT_MATCHES > 0 and await _get_match_count(uid_str) >= MAX_CONCURRENT_MATCHES:
                        _search_started_at['t'] = None
                        search_logged = False
                        last_start_sent_at = 0.0
                        await asyncio.sleep(1.0)
                        continue
                    async with ts['lock']:
                        if ts['leader_uid'] != uid_str:
                            break
                    _tcnt = await _team_member_count(ts=ts)
                    if _tcnt < req_sz:
                        if incomplete_since is None:
                            incomplete_since = time.time()
                        elif time.time() - incomplete_since >= 2.0:
                            await _trigger_squad_restart(ts, f'Member dropped ({_tcnt}/{req_sz}) -> auto-rebuilding team')
                            break
                        await asyncio.sleep(0.5)
                        continue
                    incomplete_since = None
                    now_t = time.time()
                    if not ts.get('searching'):
                        cd_retries = 0
                        oid = current_account_data.get('account_id', own_id_num) if current_account_data else own_id_num
                        try:
                            rdy = ready_for_game(int(oid), current_key, current_iv, region=account_region)
                            if _writer_ref['w'] and (not _writer_ref['w'].is_closing()):
                                _writer_ref['w'].write(rdy)
                                await _writer_ref['w'].drain()
                                await _team_member_mark_ready(uid_str, ts=ts)
                        except Exception as e:
                            if DEBUG_TEAM_PACKETS:
                                print_warning(f'[SQUAD] ready err: {e}')
                        _arev = ts.get('all_ready_event')
                        if _arev is not None and (not _arev.is_set()):
                            try:
                                await asyncio.wait_for(_arev.wait(), timeout=0.4)
                            except asyncio.TimeoutError:
                                pass
                        await asyncio.sleep(0.05)
                        if await _team_member_count(ts=ts) < req_sz:
                            continue
                        async with ts['lock']:
                            ts['queue_acked'] = False
                            ts['queue_ack_event'] = asyncio.Event()
                            ts['pk_code'] = None
                        sm = start_match_team(int(oid), current_key, current_iv, region=account_region)
                        if _writer_ref['w'] and (not _writer_ref['w'].is_closing()):
                            _writer_ref['w'].write(sm)
                            await _writer_ref['w'].drain()
                            last_start_sent_at = time.time()
                            now_s = asyncio.get_running_loop().time()
                            if _search_started_at['t'] is None:
                                _search_started_at['t'] = now_s
                            async with ts['lock']:
                                ts['searching'] = True
                                if ts.get('search_started_at') is None:
                                    ts['search_started_at'] = now_s
                            if not search_logged:
                                print_info(f'[SEARCH] [{_grp_lbl}] Searching BR Ranked match ({current_search_region}, {req_sz}/{req_sz} squad, {int(MATCH_SEARCH_TIMEOUT)}s timeout)...')
                                search_logged = True
                            try:
                                for _puid in list(ts['peers'].keys()):
                                    _pam = await _get_match_count(_puid)
                                    if MAX_CONCURRENT_MATCHES <= 0 or _pam < MAX_CONCURRENT_MATCHES:
                                        bot_state.update_status(_puid, 'SEARCHING', _pam)
                            except Exception:
                                pass
                    elif MAX_CONCURRENT_MATCHES > 0 and ts.get('server_in_match_hold') and not ts.get('pk_code'):
                        _am_hold = await _get_match_count(uid_str)
                        _search_started_at['t'] = None
                        async with ts['lock']:
                            ts['searching'] = False
                            ts['search_started_at'] = None
                        print_info(f'[SQUAD] Server reports active match (051809) -> holding cleanly ({_am_hold} live) until match finishes')
                        _saw_live = _am_hold > 0
                        while _team_active['flag'] and ts.get('epoch') == my_epoch and not bot_state.is_paused(uid_str):
                            await asyncio.sleep(1.0 if _saw_live else 2.0)
                            async with ts['lock']:
                                _pids_h = list(ts['peers'].keys()) or [uid_str]
                            _any_live = False
                            for _pu in _pids_h:
                                if await _get_match_count(_pu) > 0:
                                    _any_live = True
                                    break
                            if _any_live:
                                _saw_live = True
                                continue
                            break
                        async with ts['lock']:
                            ts['server_in_match_hold'] = False
                            ts['queue_acked'] = False
                            ts['queue_cooldown_at'] = 0.0
                            ts['last_cooldown_rx_at'] = 0.0
                            ts['queue_cooldown_seen'] = False
                            ts['resent_sm_epoch'] = -1
                        if not _team_active['flag'] or ts.get('epoch') != my_epoch or bot_state.is_paused(uid_str):
                            break
                        oid = current_account_data.get('account_id', own_id_num) if current_account_data else own_id_num
                        try:
                            await _sync_reready_and_start(oid)
                            last_start_sent_at = time.time()
                            now_s2 = asyncio.get_running_loop().time()
                            _search_started_at['t'] = now_s2
                            async with ts['lock']:
                                ts['searching'] = True
                                ts['search_started_at'] = now_s2
                            print_info(f'[SEARCH] [{_grp_lbl}] Active match ended -> searching next BR Ranked match ({current_search_region}, 4/4 squad)...')
                        except Exception:
                            pass
                    elif not ts.get('queue_acked') and not ts.get('pk_code') and last_start_sent_at > 0.0:
                        _cd_at = float(ts.get('queue_cooldown_at', 0.0) or 0.0)
                        _q_age = time.time() - last_start_sent_at
                        if _cd_at > 0.0:
                            _any_live_cd = await _get_match_count(uid_str) > 0
                            if not _any_live_cd:
                                async with ts['lock']:
                                    _pids_cd = list(ts['peers'].keys())
                                for _pcd in _pids_cd:
                                    if await _get_match_count(_pcd) > 0:
                                        _any_live_cd = True
                                        break
                            if _any_live_cd:
                                _am_cd = await _get_match_count(uid_str)
                                _search_started_at['t'] = None
                                async with ts['lock']:
                                    ts['server_in_match_hold'] = True
                                    ts['searching'] = False
                                    ts['search_started_at'] = None
                                    ts['queue_cooldown_at'] = 0.0
                                    _mdev = ts.get('match_done_event')
                                    if _mdev is None:
                                        _mdev = asyncio.Event()
                                        ts['match_done_event'] = _mdev
                                    _mdev.clear()
                                print_info(f'[SQUAD] Server returned 051809 (active match {_am_cd} live) -> holding 4/4 squad cleanly & probing until slot opens')
                                _last_probe = time.time()
                                while _team_active['flag'] and ts.get('epoch') == my_epoch and not bot_state.is_paused(uid_str):
                                    _mdev_w = ts.get('match_done_event')
                                    if _mdev_w is not None:
                                        try:
                                            await asyncio.wait_for(_mdev_w.wait(), timeout=1.5)
                                            _mdev_w.clear()
                                        except asyncio.TimeoutError:
                                            pass
                                    else:
                                        await asyncio.sleep(1.5)
                                    async with ts['lock']:
                                        _pids_chk = list(ts['peers'].keys()) or [uid_str]
                                    _still_live = False
                                    for _pu_c in _pids_chk:
                                        if await _get_match_count(_pu_c) > 0:
                                            _still_live = True
                                            break
                                    if not _still_live:
                                        break
                                    if time.time() - _last_probe >= 12.0:
                                        _last_probe = time.time()
                                        oid_p = current_account_data.get('account_id', own_id_num) if current_account_data else own_id_num
                                        async with ts['lock']:
                                            ts['queue_acked'] = False
                                            ts['queue_cooldown_at'] = 0.0
                                        try:
                                            await _sync_reready_and_start(oid_p)
                                        except Exception:
                                            pass
                                        await asyncio.sleep(1.0)
                                        if ts.get('queue_acked') or ts.get('pk_code') or not ts.get('server_in_match_hold'):
                                            break
                                async with ts['lock']:
                                    _already_q = bool(ts.get('queue_acked'))
                                    _already_pk = bool(ts.get('pk_code'))
                                    ts['server_in_match_hold'] = False
                                    ts['queue_cooldown_at'] = 0.0
                                    ts['last_cooldown_rx_at'] = 0.0
                                    ts['queue_cooldown_seen'] = False
                                    if not _already_q:
                                        ts['queue_acked'] = False
                                cd_retries = 0
                                if not _team_active['flag'] or ts.get('epoch') != my_epoch or bot_state.is_paused(uid_str):
                                    break
                                if _already_pk:
                                    continue
                                if _already_q:
                                    last_start_sent_at = time.time()
                                    now_s3 = asyncio.get_running_loop().time()
                                    _search_started_at['t'] = now_s3
                                    async with ts['lock']:
                                        ts['searching'] = True
                                        ts['search_started_at'] = now_s3
                                    print_info(f'[SEARCH] [{_grp_lbl}] Slot opened -> searching next BR Ranked match ({current_search_region}, {req_sz}/{req_sz} squad)...')
                                    continue
                                oid = current_account_data.get('account_id', own_id_num) if current_account_data else own_id_num
                                try:
                                    await _sync_reready_and_start(oid)
                                    last_start_sent_at = time.time()
                                    now_s3 = asyncio.get_running_loop().time()
                                    _search_started_at['t'] = now_s3
                                    async with ts['lock']:
                                        ts['searching'] = True
                                        ts['search_started_at'] = now_s3
                                    print_info(f'[SEARCH] [{_grp_lbl}] Slot ready -> searching next BR Ranked match ({current_search_region}, {req_sz}/{req_sz} squad)...')
                                except Exception:
                                    pass
                            elif _q_age >= 3.0:
                                cd_retries += 1
                                if cd_retries >= 4:
                                    await _trigger_squad_restart(ts, 'Queue cooldown (051809) persisted -> rebuilding team', rotate_leader=True)
                                    break
                                oid = current_account_data.get('account_id', own_id_num) if current_account_data else own_id_num
                                try:
                                    await _sync_reready_and_start(oid)
                                except Exception:
                                    pass
                                now_cd = asyncio.get_running_loop().time()
                                _search_started_at['t'] = now_cd
                                async with ts['lock']:
                                    ts['search_started_at'] = now_cd
                                last_start_sent_at = time.time()
                        elif _q_age >= 10.0:
                            oid = current_account_data.get('account_id', own_id_num) if current_account_data else own_id_num
                            try:
                                await _sync_reready_and_start(oid)
                            except Exception:
                                pass
                            last_start_sent_at = time.time()
                except Exception as e:
                    if DEBUG_TEAM_PACKETS:
                        print_warning(f'[SQUAD] start err: {e}')
                await asyncio.sleep(0.2)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print_error(f'[SQUAD] coordinator error: {e}')

    async def _member_match_trigger(my_epoch: int, _team_active: dict = None):
        if _team_active is None:
            _team_active = {'flag': True}
        req_sz = _resolve_req_team_size(ts)
        try:
            while _team_active['flag'] and ts.get('epoch') == my_epoch:
                async with ts['lock']:
                    is_ldr = ts['leader_uid'] == uid_str
                _am = await _get_match_count(uid_str)
                if not is_ldr and (MAX_CONCURRENT_MATCHES <= 0 or _am < MAX_CONCURRENT_MATCHES):
                    break
                await asyncio.sleep(0.15 if is_ldr else 0.2)
            if not _team_active['flag'] or ts.get('epoch') != my_epoch:
                return
            my_id = current_account_data.get('account_id', uid_str) if current_account_data else uid_str
            last_ready_sent_at = 0.0
            last_ready_seq = -1
            while _team_active['flag'] and ts.get('epoch') == my_epoch:
                try:
                    if bot_state.is_paused(uid_str):
                        break
                    async with ts['lock']:
                        if ts['leader_uid'] == uid_str:
                            await asyncio.sleep(0.5)
                            continue
                    if MAX_CONCURRENT_MATCHES > 0 and await _get_match_count(uid_str) >= MAX_CONCURRENT_MATCHES:
                        _search_started_at['t'] = None
                        last_ready_sent_at = 0.0
                        await asyncio.sleep(0.5)
                        continue
                    async with ts['members_lock']:
                        _conf_cnt = len(ts.get('confirmed_members', set()))
                    if _conf_cnt < req_sz:
                        last_ready_sent_at = 0.0
                        _cev = ts.get('confirmed_event')
                        if _cev is not None and (not _cev.is_set()):
                            try:
                                await asyncio.wait_for(_cev.wait(), timeout=0.2)
                            except asyncio.TimeoutError:
                                pass
                        else:
                            await asyncio.sleep(0.1)
                        continue
                    now_m = time.time()
                    cur_rseq = int(ts.get('ready_seq', 0))
                    if last_ready_sent_at == 0.0 or cur_rseq != last_ready_seq:
                        if _writer_ref['w'] and (not _writer_ref['w'].is_closing()):
                            try:
                                rdy = ready_for_game(int(my_id), current_key, current_iv, region=account_region)
                                _writer_ref['w'].write(rdy)
                                await _writer_ref['w'].drain()
                                last_ready_sent_at = now_m
                                last_ready_seq = cur_rseq
                                await _team_member_mark_ready(uid_str, ts=ts)
                                if ts.get('searching') and ts.get('search_started_at'):
                                    _search_started_at['t'] = ts.get('search_started_at')
                                try:
                                    bot_state.update_status(uid_str, 'SEARCHING', await _get_match_count(uid_str))
                                except Exception:
                                    pass
                            except Exception as e:
                                if DEBUG_TEAM_PACKETS:
                                    print_warning(f'[SQUAD] member ready err: {e}')
                except Exception:
                    pass
                _rsev = ts.get('ready_seq_event')
                if _rsev is not None and (not _rsev.is_set()) and int(ts.get('ready_seq', 0)) == last_ready_seq:
                    try:
                        await asyncio.wait_for(_rsev.wait(), timeout=0.25)
                    except asyncio.TimeoutError:
                        pass
                elif int(ts.get('ready_seq', 0)) == last_ready_seq:
                    await asyncio.sleep(0.1)
        except asyncio.CancelledError:
            raise
        except Exception:
            pass
    try:
        while True:
            writer = None
            gateway_ping_task = None
            team_coord_task = None
            member_trigger_task = None
            conn_team_active = {'flag': True}
            _req_bots = _resolve_req_bots(ts)
            _req_sz = _resolve_req_team_size(ts)
            _use_squad = TEAM_MODE and _req_sz > 1
            try:
                if bot_state.is_paused(uid_str) or ts.get('search_stopped'):
                    try:
                        bot_state.update_status(uid_str, 'PAUSED', await _get_match_count(uid_str))
                    except Exception:
                        pass
                    await asyncio.sleep(2.0)
                    continue
                if current_account_data:
                    fresh = None
                    lookup_uid = str(current_account_data.get('auth_uid') or current_account_data.get('uid') or '')
                    if lookup_uid:
                        fresh = cache_get(lookup_uid)
                    if not fresh and current_account_data.get('auth_token'):
                        fresh = cache_get(f"tok_{current_account_data['auth_token'][:20]}")
                    if not fresh and current_account_data.get('account_id'):
                        fresh = cache_get(str(current_account_data['account_id']))
                    if fresh:
                        if time.time() - session_loaded_at >= TOKEN_CACHE_TTL:
                            print_warning(f'[FUNC] Session age >{TOKEN_CACHE_TTL}s for {uid_str} -> forcing fresh MajorLogin')
                            try:
                                if current_account_data.get('auth_uid'):
                                    cache_invalidate(str(current_account_data['auth_uid']))
                                if current_account_data.get('auth_token'):
                                    cache_invalidate(f"tok_{current_account_data['auth_token'][:20]}")
                                if current_account_data.get('account_id'):
                                    cache_invalidate(str(current_account_data['account_id']))
                            except Exception:
                                pass
                            raise ConnectionError('Cache expired')
                        current_account_data = fresh
                        if fresh.get('functional_addrs') and ':' in str(fresh['functional_addrs']):
                            ip, port = str(fresh['functional_addrs']).split(':', 1)
                        current_key = fresh['aes_ak']
                        current_iv = fresh['iv_i']
                        _pkt_k = (str(fresh['account_id']), str(fresh['token']), int(fresh['server_time']), bytes(current_key), bytes(current_iv), str(fresh.get('region', account_region)))
                        if _tcp_pkt_cache and _tcp_pkt_cache[0] == _pkt_k:
                            current_token = _tcp_pkt_cache[1]
                            _tcp_pkt_bytes = _tcp_pkt_cache[2]
                        else:
                            current_token = await build_tcp_startup_packet(fresh['account_id'], fresh['token'], fresh['server_time'], current_key, current_iv, region=fresh.get('region', account_region), typ='OnLine')
                            _tcp_pkt_bytes = bytes.fromhex(current_token)
                            _tcp_pkt_cache = (_pkt_k, current_token, _tcp_pkt_bytes)
                        session_loaded_at = time.time()
                        if reconnect_count_total > 0 and NEW_MATCH_DELAY > 0:
                            print_info(f'[TOKEN] {uid_str}: token reloaded (cached) -> reconnecting for next match')
                        try:
                            lv = int(fresh.get('level', current_level) or current_level)
                            if lv != current_level:
                                current_level = lv
                        except Exception:
                            pass
                    elif not current_token or (reconnect_count_total > 0 and time.time() - session_loaded_at >= TOKEN_CACHE_TTL):
                        print_warning(f'[FUNC] Cache miss/expired {uid_str} -> re-login')
                        try:
                            if current_account_data.get('auth_uid'):
                                cache_invalidate(str(current_account_data['auth_uid']))
                            if current_account_data.get('auth_token'):
                                cache_invalidate(f"tok_{current_account_data['auth_token'][:20]}")
                        except Exception:
                            pass
                        raise ConnectionError('Cache expired')
                try:
                    if uid_str in bot_state.accounts:
                        ll = int(bot_state.accounts[uid_str].get('level', current_level) or current_level)
                        if ll != current_level:
                            print_info(f'[LEVEL] {uid_str}: {current_level} -> {ll}')
                            current_level = ll
                except Exception:
                    pass
                rip = await resolve_host_cloudflare(ip, fallback_tcp=True)
                reader, writer = await asyncio.wait_for(asyncio.open_connection(rip, int(port), family=socket.AF_INET), timeout=8.0)
                conn_opened_at = time.time()
                _writer_ref['w'] = writer
                raw_sock = writer.get_extra_info('socket')
                if raw_sock:
                    optimize_tcp_socket(raw_sock)
                await asyncio.sleep(bypass_hello_delay())
                writer.write(_tcp_pkt_bytes or bytes.fromhex(current_token))
                await writer.drain()
                try:
                    ka = await send_keep_alive(account_region)
                    if ka and (not writer.is_closing()):
                        writer.write(ka)
                        await asyncio.wait_for(writer.drain(), timeout=3)
                except Exception:
                    pass

                async def func_gateway_keepalive():
                    ka_bytes = await send_keep_alive(account_region)
                    while True:
                        await asyncio.sleep(bypass_ka_jitter(3.0))
                        try:
                            if writer and (not writer.is_closing()):
                                writer.write(ka_bytes)
                                await writer.drain()
                        except Exception:
                            break
                gateway_ping_task = asyncio.create_task(func_gateway_keepalive())
                sent_reconnect_leave = False
                if _use_squad and reconnect_count_total > 0:
                    try:
                        _oid_pre = current_account_data.get('account_id', uid_str) if current_account_data else uid_str
                        writer.write(leave_team(int(_oid_pre), current_key, current_iv, region=account_region))
                        await asyncio.wait_for(writer.drain(), timeout=2.0)
                        sent_reconnect_leave = True
                        await asyncio.sleep(0.25)
                    except Exception:
                        pass
                connection_start_time = asyncio.get_running_loop().time()
                last_watchdog_check = connection_start_time
                _search_started_at['t'] = None
                search_attempts = 0
                if account_region:
                    current_search_region = str(account_region).upper()
                elif reconnect_count_total > 0 and reconnect_count_total % REGION_ROTATE_EVERY_N == 0:
                    region_index = (region_index + 1) % len(REGION_ROTATION_LIST)
                    current_search_region = REGION_ROTATION_LIST[region_index]
                    print_warning(f'[REGION ROTATE] {uid_str} -> {current_search_region}')
                else:
                    current_search_region = REGION_ROTATION_LIST[region_index]
                _conn_id = id(writer)
                async with ts['lock']:
                    my_epoch = int(ts.get('epoch', 0))
                    ts['peers'][uid_str] = {'conn_id': _conn_id, 'epoch': my_epoch, 'writer': writer, 'data': current_account_data, 'key': current_key, 'iv': current_iv}
                    if len(ts['peers']) >= _req_bots:
                        _pev = ts.get('peers_event')
                        if _pev is not None:
                            _pev.set()
                    ts.setdefault('known_uids', set()).add(uid_str)
                    _fl = ts.get('fixed_leader')
                    if _fl and _fl in ts['peers']:
                        ts['leader_uid'] = _fl
                    elif len(ts['known_uids']) >= _req_bots and (not _fl or _fl not in ts['peers']):
                        _online_k = [u for u in ts['known_uids'] if u in ts['peers']]
                        ts['fixed_leader'] = min(_online_k or ts['known_uids'])
                        ts['leader_uid'] = ts['fixed_leader']
                    elif ts['leader_uid'] is None or str(ts['leader_uid']) not in ts['peers'] or uid_str < str(ts['leader_uid']):
                        ts['leader_uid'] = uid_str
                print_success(f'[ONLINE] {uid_str} connected (Lv.{current_level} · {current_search_region})')
                if _use_squad:
                    team_coord_task = asyncio.create_task(_team_coordinator(my_epoch, conn_team_active))
                    member_trigger_task = asyncio.create_task(_member_match_trigger(my_epoch, conn_team_active))
                else:
                    await start_game_battle_royale(current_search_region, client_version, writer, current_key, current_iv)
                    _search_started_at['t'] = asyncio.get_running_loop().time()
                    print_info(f'[SEARCH] Solo BR Ranked searching ({current_search_region})...')
                recv_buf = bytearray()

                async def _read_next_frame():
                    while True:
                        if len(recv_buf) >= 5:
                            if recv_buf[1] == 0:
                                flen = int.from_bytes(recv_buf[2:5], 'big')
                                total_len = 5 + flen
                                if 0 < flen <= 65536:
                                    while len(recv_buf) < total_len:
                                        more = await asyncio.wait_for(reader.read(8192), timeout=2.0)
                                        if not more:
                                            raise ConnectionError('closed')
                                        recv_buf.extend(more)
                                    frame = bytes(recv_buf[:total_len])
                                    del recv_buf[:total_len]
                                    return frame
                            frame = bytes(recv_buf)
                            recv_buf.clear()
                            return frame
                        if recv_buf:
                            try:
                                more = await asyncio.wait_for(reader.read(8192), timeout=0.15)
                                if getattr(asyncio.current_task(), 'cancelling', lambda: 0)() > 0:
                                    raise asyncio.CancelledError()
                                if not more:
                                    raise ConnectionError('closed')
                                recv_buf.extend(more)
                                continue
                            except asyncio.TimeoutError:
                                if getattr(asyncio.current_task(), 'cancelling', lambda: 0)() > 0:
                                    raise asyncio.CancelledError()
                                frame = bytes(recv_buf)
                                recv_buf.clear()
                                return frame
                        chunk = await asyncio.wait_for(reader.read(8192), timeout=1.0)
                        if getattr(asyncio.current_task(), 'cancelling', lambda: 0)() > 0:
                            raise asyncio.CancelledError()
                        if not chunk:
                            raise ConnectionError('closed')
                        recv_buf.extend(chunk)
                while True:
                    if getattr(asyncio.current_task(), 'cancelling', lambda: 0)() > 0:
                        raise asyncio.CancelledError()
                    if ts.get('search_stopped'):
                        raise ConnectionError('Search stopped restart')
                    if _use_squad and int(ts.get('epoch', 0)) != my_epoch:
                        raise ConnectionError('Squad cycle restart')
                    play_matches[:] = [m for m in play_matches if not m.done()]
                    active = await _get_match_count(uid_str)
                    if bot_state.is_paused(uid_str):
                        try:
                            bot_state.update_status(uid_str, 'PAUSED', active)
                        except Exception:
                            pass
                        await asyncio.sleep(1.0)
                        last_watchdog_check = asyncio.get_running_loop().time()
                        no_response_count = 0
                        continue
                    holding_max = MAX_CONCURRENT_MATCHES > 0 and active >= MAX_CONCURRENT_MATCHES
                    forming_team = _use_squad and await _team_member_count(ts=ts) < _req_sz
                    if _use_squad and (not forming_team) and ts.get('searching') and (_search_started_at['t'] is None):
                        _search_started_at['t'] = ts.get('search_started_at') or asyncio.get_running_loop().time()
                    if holding_max:
                        st_label = 'IN_MATCH'
                    elif _search_started_at['t'] is not None or (_use_squad and ts.get('searching') and (not forming_team)):
                        st_label = 'SEARCHING'
                    elif active > 0:
                        st_label = 'IN_MATCH'
                    elif _use_squad and forming_team:
                        st_label = 'IN_TEAM'
                    else:
                        st_label = 'ONLINE'
                    try:
                        bot_state.update_status(uid_str, st_label, active)
                    except Exception:
                        pass
                    now = asyncio.get_running_loop().time()
                    any_peer_holding = False
                    if MAX_CONCURRENT_MATCHES > 0 and _use_squad and (forming_team or _search_started_at['t'] is None) and (not holding_max):
                        try:
                            async with ts['lock']:
                                _pids = list(ts['peers'].keys())
                            for _pid in _pids:
                                if await _get_match_count(_pid) >= MAX_CONCURRENT_MATCHES:
                                    any_peer_holding = True
                                    break
                        except Exception:
                            pass
                    waiting_peers = _use_squad and len(ts['peers']) < _req_bots
                    if holding_max or any_peer_holding or waiting_peers or (_use_squad and ts.get('server_in_match_hold')):
                        connection_start_time = now
                        last_watchdog_check = now
                        no_response_count = 0
                    elif forming_team or _search_started_at['t'] is None:
                        no_response_count = 0
                        if now - connection_start_time >= MATCH_SEARCH_TIMEOUT + 30.0:
                            await _trigger_squad_restart(ts, f'Team wait >{int(MATCH_SEARCH_TIMEOUT + 30)}s -> restarting squad', rotate_leader=True)
                            raise ConnectionError('Team wait restart')
                    elif now - last_watchdog_check >= MATCH_WATCHDOG_CHECK:
                        last_watchdog_check = now
                        search_attempts += 1
                        s_start = ts.get('search_started_at') if _use_squad and ts.get('searching') else _search_started_at['t']
                        sd = now - s_start if s_start is not None else 0.0
                        is_leader_now = not _use_squad or ts.get('leader_uid') == uid_str
                        if sd >= MATCH_SEARCH_TIMEOUT and is_leader_now:
                            print_info(f'[SEARCH] Still searching {int(sd)}s / {int(MATCH_SEARCH_TIMEOUT)}s...')
                        if is_leader_now and (sd >= MATCH_SEARCH_TIMEOUT or search_attempts >= MAX_SEARCH_ATTEMPTS) or (not is_leader_now and sd >= MATCH_SEARCH_TIMEOUT + 15.0):
                            rotate_cycle = False
                            do_refresh = False
                            should_count = True
                            async with ts['lock']:
                                if _use_squad and int(ts.get('last_timeout_epoch', -1)) == my_epoch:
                                    should_count = False
                                else:
                                    ts['last_timeout_epoch'] = my_epoch
                                    ts['consecutive_search_timeouts'] = int(ts.get('consecutive_search_timeouts', 0)) + 1
                                c_timeouts = int(ts.get('consecutive_search_timeouts', 0))
                                r_cycles = int(ts.get('search_refresh_cycles', 0))
                                if should_count and c_timeouts >= 2:
                                    if r_cycles >= 1:
                                        rotate_cycle = True
                                        ts['search_refresh_cycles'] = 0
                                        ts['consecutive_search_timeouts'] = 0
                                        ts['search_stopped'] = False
                                    else:
                                        do_refresh = True
                                        ts['search_refresh_cycles'] = 1
                                        ts['consecutive_search_timeouts'] = 0
                            if not should_count:
                                if ts.get('search_stopped') or (TEAM_MODE and int(ts.get('epoch', 0)) != my_epoch):
                                    raise ConnectionError('Search stopped restart' if ts.get('search_stopped') else 'Squad cycle restart')
                                continue
                            if rotate_cycle:
                                print_warning(f'[SEARCH] {c_timeouts}x search cycle reset -> rotating leader & rebuilding squad')
                                await _trigger_squad_restart(ts, f'Search cycle reset ({int(MATCH_SEARCH_TIMEOUT)}s) -> rotating leader', rotate_leader=True)
                                raise ConnectionError('Search timeout rotate restart')
                            if do_refresh:
                                print_warning(f'[SEARCH] {c_timeouts}x search timeouts -> refreshing login session for squad')
                                async with ts['lock']:
                                    for _pinfo in ts['peers'].values():
                                        _pd = _pinfo.get('data') or {}
                                        for _ck in (_pd.get('auth_uid'), _pd.get('account_id')):
                                            if _ck:
                                                cache_invalidate(str(_ck))
                                if current_account_data:
                                    for _ck in (current_account_data.get('auth_uid'), current_account_data.get('account_id')):
                                        if _ck:
                                            cache_invalidate(str(_ck))
                                await _trigger_squad_restart(ts, f'No match in {int(MATCH_SEARCH_TIMEOUT)}s x{c_timeouts} -> refreshing session', rotate_leader=True)
                                raise ConnectionError('Cache expired')
                            await _trigger_squad_restart(ts, f'No match in {int(MATCH_SEARCH_TIMEOUT)}s -> restarting search', rotate_leader=True)
                            raise ConnectionError('Search timeout 90s - restart')
                    try:
                        data = await _read_next_frame()
                    except asyncio.TimeoutError:
                        if getattr(asyncio.current_task(), 'cancelling', lambda: 0)() > 0:
                            raise asyncio.CancelledError()
                        if not holding_max and (not forming_team) and (_search_started_at['t'] is not None):
                            no_response_count += 1
                            if _use_squad:
                                if no_response_count > max(30, int(TEAM_IDLE_ITERS_TEAM * 0.3)):
                                    raise ConnectionError('Team idle timeout')
                            elif no_response_count > 36:
                                raise ConnectionError('idle')
                        continue
                    if not data:
                        raise ConnectionError('closed')
                    hex_data = data.hex()
                    pl = len(data)
                    no_response_count = 0
                    if DEBUG_TEAM_PACKETS and (not hex_data.startswith('0300')) and (not hex_data.startswith('0600')):
                        print_info(f'[RAW-IN {uid_str}] len={pl} prefix={hex_data[:24]}')
                    if hex_data.startswith('0b00') and pl >= 6:
                        try:
                            _d0b = decode_protobuf_dict_safe(hex_data[10:]) if len(hex_data) > 10 else {}
                            _kcode = _d0b.get('2', {}).get('data') if isinstance(_d0b, dict) else None
                            if _kcode == 11:
                                print_warning(f'[KICK] {uid_str}: server kick (0b00 code=11) -> invalidating cache & re-checking')
                                if current_account_data:
                                    for _ck in (current_account_data.get('auth_uid'), current_account_data.get('account_id')):
                                        if _ck:
                                            cache_invalidate(str(_ck))
                                raise ConnectionError('Cache expired')
                        except ConnectionError:
                            raise
                        except Exception:
                            pass
                        continue
                    if hex_data.startswith('0600') and pl > 20:
                        await _process_social_packet(data, current_account_data, tag='MAIN')
                        continue
                    if hex_data.startswith('1100') and pl > 40:
                        if _use_squad and (not sent_reconnect_leave) and (not ts.get('team_code')) and (not ts.get('team_creating')) and (not ts.get('invites_sent')):
                            try:
                                _oid17 = current_account_data.get('account_id', uid_str) if current_account_data else uid_str
                                if writer and (not writer.is_closing()):
                                    writer.write(leave_team(int(_oid17), current_key, current_iv, region=account_region))
                                    await writer.drain()
                                    sent_reconnect_leave = True
                                    if DEBUG_TEAM_PACKETS:
                                        print_info(f'[TEAM-CLEAN {uid_str}] Left stale server team on cmd=17')
                            except Exception:
                                pass
                        continue
                    if hex_data.startswith('05') and pl > 10:
                        await _handle_team_invite(hex_data, pl, uid_str, current_account_data, current_key, current_iv, writer, ts=ts, expected_epoch=my_epoch)
                        continue
                    if hex_data.startswith('0300') and 5 < pl < 150:
                        try:
                            _d03 = {}
                            for _qoff in (10, 8, 6, 12, 4, 0):
                                if _qoff >= len(hex_data):
                                    continue
                                _cand03 = decode_protobuf_dict_safe(hex_data[_qoff:])
                                if isinstance(_cand03, dict) and any(k in _cand03 for k in ('3', '4', '5')):
                                    _d03 = _cand03
                                    break
                            _f3 = _d03.get('3', {}).get('data') if isinstance(_d03, dict) else None
                            _f4 = _d03.get('4', {}).get('data') if isinstance(_d03, dict) else None
                            _f3_ok = _f3 is not None and str(_f3).isdigit() and int(_f3) == 0
                            if _use_squad:
                                if isinstance(_d03, dict) and ('4' in _d03 or '5' in _d03 or _f3_ok):
                                    ts['queue_acked'] = True
                                    ts['queue_cooldown_at'] = 0.0
                                    ts['queue_cooldown_seen'] = False
                                    _qaev = ts.get('queue_ack_event')
                                    if _qaev is not None:
                                        _qaev.set()
                                elif _f3 is not None and _f4 is None:
                                    _now_qcd2 = time.time()
                                    ts['queue_cooldown_at'] = _now_qcd2
                                    ts['last_cooldown_rx_at'] = _now_qcd2
                                    ts['queue_cooldown_seen'] = True
                            elif _f3 is not None and not _f3_ok and _f4 is None:
                                await asyncio.sleep(0.8)
                                if writer and (not writer.is_closing()):
                                    await start_game_battle_royale(current_search_region, client_version, writer, current_key, current_iv)
                                    _search_started_at['t'] = asyncio.get_running_loop().time()
                        except Exception:
                            pass
                        continue
                    if hex_data.startswith('0300') and pl >= 150:
                        try:
                            res = {}
                            try:
                                res = decode_protobuf_dict_safe(hex_data[10:])
                            except Exception:
                                res = {}
                            if not isinstance(res, dict) or ('5' not in res and '42' not in res):
                                for _moff in (10, 8, 6, 12, 4, 0):
                                    if _moff >= len(hex_data):
                                        continue
                                    try:
                                        _cand = decode_protobuf_dict_safe(hex_data[_moff:])
                                        if not (isinstance(_cand, dict) and ('5' in _cand or '42' in _cand)):
                                            _cand = _recursive_dict(Parser().parse(hex_data[_moff:]))
                                        if isinstance(_cand, dict) and ('5' in _cand or '42' in _cand):
                                            res = _cand
                                            break
                                    except Exception:
                                        pass
                            token = udp_key = match_code = server_ip_port = None
                            match_account_id = block_val = None
                            if '42' in res and 'data' in res['42']:
                                match_code = res['42']['data']
                            if '5' in res and 'data' in res['5']:
                                r5 = res['5']['data']
                                server_ip_port = r5.get('2', {}).get('data')
                                udp_key = r5.get('3', {}).get('data')
                                token = r5.get('4', {}).get('data')
                                if '42' in r5:
                                    match_code = r5['42']['data']
                            if '1' in res and 'data' in res['1']:
                                match_account_id = res['1']['data']
                            if '5' in res and 'data' in res['5']:
                                block_val = res['5']['data'].get('1', {}).get('data')
                            effective = match_account_id or account_id or 'BD_BOT'
                            if token and udp_key and match_code and server_ip_port:
                                print_success(f'[MATCH FOUND] [{_grp_lbl}] {uid_str} ({current_search_region}) -> connecting UDP...')
                                async with ts['lock']:
                                    ts['searching'] = False
                                    ts['search_started_at'] = None
                                    ts['consecutive_search_timeouts'] = 0
                                    ts['search_refresh_cycles'] = 0
                                    ts['last_timeout_epoch'] = -1
                                    ts['queue_cooldown_at'] = 0.0
                                    ts['last_cooldown_rx_at'] = 0.0
                                    ts['queue_cooldown_seen'] = False
                                    if int(ts.get('epoch', 0)) == my_epoch:
                                        ts['pk_code'] = str(match_code)
                                _search_started_at['t'] = None
                                for tk in (team_coord_task, member_trigger_task):
                                    if tk and (not tk.done()):
                                        tk.cancel()
                                team_coord_task = None
                                member_trigger_task = None
                                conn_team_active['flag'] = False
                                if DEBUG_TEAM_PACKETS:
                                    print_colored(f'[PK] Room={match_code} Server={server_ip_port} Key={udp_key}', Colors.MAGENTA)
                                acc_tok = current_account_data.get('access_token', '') if current_account_data else ''
                                mid, mp = (BR_MODE_ID, BR_MAP_ID)
                                tag = 'BATTLE_ROYALE'
                                _prof = _get_region_profile(account_region)
                                _cvc = str((current_account_data or {}).get('client_version_code') or _prof.get('client_version_code') or '2019121489')
                                thunder, sharma = await build_match_startup_packets(token, udp_key, match_code, effective, block_val or 0, server_ip=server_ip_port, region=account_region, client_version=client_version, client_version_code=_cvc, access_token=acc_tok, mode_id=mid, map_id=mp)
                                match_index = await _inc_match(uid_str)
                                try:
                                    bot_state.increment_match_started()
                                except Exception:
                                    pass
                                if ENABLE_UDP_SHARDING:
                                    new_match = asyncio.create_task(udp_shard_pool.run_match(server_ip_port, thunder, sharma, udp_key, match_code, effective, current_search_region, client_version, current_key, current_iv, match_index=match_index, on_match_complete=trigger_post_match_refresh, bot_uid=uid_str))
                                else:
                                    new_match = asyncio.create_task(play_game(server_ip_port, thunder, sharma, udp_key, match_code, effective, current_search_region, client_version, current_key, current_iv, match_index=match_index, on_match_complete=trigger_post_match_refresh, bot_uid=uid_str))
                                def _on_match_task_done(_fut, _ts=ts):
                                    _ts['search_stopped'] = False
                                    _ts['consecutive_search_timeouts'] = 0
                                    _ts['search_refresh_cycles'] = 0
                                    _ts['last_timeout_epoch'] = -1
                                    _ts['queue_cooldown_at'] = 0.0
                                    _ts['last_cooldown_rx_at'] = 0.0
                                    _ts['queue_cooldown_seen'] = False
                                    _ts['server_in_match_hold'] = False
                                    _mdev_d = _ts.get('match_done_event')
                                    if _mdev_d is not None:
                                        _mdev_d.set()
                                new_match.add_done_callback(_on_match_task_done)
                                register_match_task(uid_str, new_match)
                                if current_account_data and current_account_data.get('auth_uid'):
                                    register_match_task(str(current_account_data['auth_uid']), new_match)
                                play_matches.append(new_match)
                                consecutive_parse_failures = 0
                                active_now = match_index
                                try:
                                    bot_state.update_status(uid_str, 'IN_MATCH', active_now)
                                except Exception:
                                    pass
                                _mcap = f'{active_now}/{MAX_CONCURRENT_MATCHES}' if MAX_CONCURRENT_MATCHES > 0 else f'{active_now} live'
                                _tot_live = await _get_total_match_count()
                                _delay_s = max(0.0, float(NEW_MATCH_DELAY or 0))
                                _reconn_lbl = f'Next match in {_delay_s:g}s' if _delay_s > 0 else 'Instant reconnect'
                                print_success(f'[MATCH FOUND] [{_grp_lbl}] {uid_str} ({current_search_region}) -> {server_ip_port} | Bot #{match_index} ({_mcap}) | Live Total: {_tot_live} · {_reconn_lbl}')
                                async with ts['lock']:
                                    if (ts['peers'].get(uid_str) or {}).get('conn_id') == _conn_id:
                                        ts['peers'].pop(uid_str, None)
                                await _team_member_leave(uid_str, ts=ts)
                                if writer:
                                    try:
                                        writer.close()
                                        await asyncio.wait_for(writer.wait_closed(), timeout=0.6)
                                    except Exception:
                                        pass
                                if _delay_s > 0:
                                    print_info(f'[OFFLINE] {uid_str}: offline {_delay_s:g}s -> reload token -> next parallel match')
                                    await asyncio.sleep(_delay_s)
                                reconnects = 0
                                reconnect_count_total += 1
                                break
                            else:
                                consecutive_parse_failures += 1
                                print_warning(f'[FUNC] Non-match big pkt #{consecutive_parse_failures}')
                                if consecutive_parse_failures >= MAX_CONSECUTIVE_PARSE_FAILURES:
                                    consecutive_parse_failures = 0
                                await _close_writer_fast(writer)
                                await asyncio.sleep(NON_MATCH_RECONNECT_DELAY)
                                break
                        except Exception as e:
                            print_error(f'[FUNC] Match parse: {e}')
                            consecutive_parse_failures += 1
                            await _close_writer_fast(writer)
                            await asyncio.sleep(NON_MATCH_RECONNECT_DELAY)
                            break
                    if 30 <= pl <= 40:
                        continue
            except asyncio.CancelledError:
                print_warning(f'[FUNC] Cancelled — cancel {len(play_matches)} UDP')
                conn_team_active['flag'] = False
                for tk in (team_coord_task, member_trigger_task, gateway_ping_task):
                    if tk and (not tk.done()):
                        tk.cancel()
                for m in play_matches:
                    if not m.done():
                        m.cancel()
                if play_matches:
                    await asyncio.gather(*play_matches, return_exceptions=True)
                play_matches.clear()
                raise
            except Exception as e:
                if gateway_ping_task:
                    gateway_ping_task.cancel()
                err_s = str(e)
                is_clean_restart = 'restart' in err_s.lower() or 'search timeout' in err_s.lower()
                if not is_clean_restart:
                    print_warning(f'[RECONNECT] {uid_str}: {err_s}')
                play_matches[:] = [m for m in play_matches if not m.done()]
                await _close_writer_fast(writer)
                if 'Cache expired' in err_s:
                    print_warning(f'[LOGIN] Refreshing session for {uid_str}')
                    break
                if conn_opened_at and time.time() - conn_opened_at < 4.0 and (not is_clean_restart):
                    instant_drops += 1
                    if instant_drops >= 3:
                        print_warning(f'[LOGIN] {uid_str} dropped immediately {instant_drops}x -> invalidating cache & re-logging in')
                        try:
                            if current_account_data:
                                for ck in (current_account_data.get('auth_uid'), current_account_data.get('account_id')):
                                    if ck:
                                        cache_invalidate(str(ck))
                        except Exception:
                            pass
                        break
                elif conn_opened_at and time.time() - conn_opened_at >= 10.0:
                    instant_drops = 0
                if is_clean_restart:
                    reconnects = 0
                    await asyncio.sleep(0.1)
                    continue
                reconnect_count_total += 1
                reconnects += 1
                if reconnects > max_reconnects:
                    reconnects = 0
                    await asyncio.sleep(0.5)
                    continue
                await asyncio.sleep(bypass_human_reconnect_delay(reconnects))
            finally:
                conn_team_active['flag'] = False
                for tk in (team_coord_task, member_trigger_task, gateway_ping_task):
                    if tk and (not tk.done()):
                        tk.cancel()
                await _close_writer_fast(writer)
                async with ts['lock']:
                    if (ts['peers'].get(uid_str) or {}).get('conn_id') == id(writer):
                        ts['peers'].pop(uid_str, None)
                    if len(ts['peers']) < _resolve_req_bots(ts):
                        _pev_clr = ts.get('peers_event')
                        if _pev_clr is not None and _pev_clr.is_set():
                            _pev_clr.clear()
                    if ts['leader_uid'] == uid_str:
                        ts['leader_uid'] = min(ts['peers'].keys()) if ts['peers'] else None
                        if DEBUG_TEAM_PACKETS and ts['leader_uid']:
                            print_info(f"[TEAM] new leader: {ts['leader_uid']}")
                await _team_member_leave(uid_str, ts=ts)
    except asyncio.CancelledError:
        for m in play_matches:
            if not m.done():
                m.cancel()
        if play_matches:
            await asyncio.gather(*play_matches, return_exceptions=True)
        play_matches.clear()
        raise

async def informational(addrs, starter_packet, key, iv, region='ID', max_reconnects=3):
    reconnects = 0
    if not addrs or ':' not in str(addrs):
        return
    ip, port = addrs.split(':')
    if str(port) == '39699':
        return
    while True:
        writer = None
        ping_task = None
        try:
            rip = await resolve_host_cloudflare(ip, fallback_tcp=True)
            reader, writer = await asyncio.wait_for(asyncio.open_connection(rip, int(port), family=socket.AF_INET), timeout=8.0)
            rs = writer.get_extra_info('socket')
            if rs:
                optimize_tcp_socket(rs)
            writer.write(bytes.fromhex(starter_packet))
            await writer.drain()
            reconnects = 0
            try:
                ka = await send_keep_alive(region)
                if ka and (not writer.is_closing()):
                    writer.write(ka)
                    await asyncio.wait_for(writer.drain(), timeout=3)
            except Exception:
                pass

            async def info_ka():
                ka = await send_keep_alive(region)
                while True:
                    await asyncio.sleep(bypass_ka_jitter(8.0))
                    try:
                        if writer and (not writer.is_closing()):
                            writer.write(ka)
                            await writer.drain()
                    except Exception:
                        break
            ping_task = asyncio.create_task(info_ka())
            while True:
                data = await reader.read(8192)
                if not data:
                    raise ConnectionError('closed')
        except asyncio.CancelledError:
            if ping_task:
                ping_task.cancel()
            if writer:
                try:
                    writer.close()
                    await writer.wait_closed()
                except Exception:
                    pass
            raise
        except Exception:
            if ping_task:
                ping_task.cancel()
            if writer:
                try:
                    writer.close()
                    await writer.wait_closed()
                except Exception:
                    pass
            reconnects += 1
            if reconnects > max_reconnects:
                await asyncio.sleep(3)
                reconnects = 0
            else:
                await asyncio.sleep(1)

def _register_credentials(ad):
    try:
        acc_id = str(ad['account_id'])
        bot_state.account_credentials[acc_id] = ad
        if ad.get('auth_uid'):
            bot_state.account_credentials[str(ad['auth_uid'])] = ad
        if ad.get('auth_token'):
            bot_state.account_credentials[f"tok_{ad['auth_token'][:20]}"] = ad
    except Exception:
        pass

async def refresh_account_profile(ad_or_uid):
    try:
        if isinstance(ad_or_uid, str):
            uid = str(ad_or_uid)
            ad = bot_state.account_credentials.get(uid)
        else:
            ad = ad_or_uid
            uid = str(ad.get('account_id')) if ad else '?'
        if not ad:
            return
        url = ad.get('server_url')
        token = ad.get('token')
        rel = ad.get('release_version')
        payload = ad.get('login_payload_data')
        if not (url and token and rel and payload):
            return
        res = await send_getlogin(payload, url, token, rel)
        if not res:
            return
        rp, dd = res

        def _si(v, d):
            try:
                if v is None or v == '':
                    return d
                return int(v)
            except Exception:
                return d
        level = _si(get_proto_field(dd, 6, None), None)
        exp = _si(get_proto_field(dd, 7, None), None)
        likes = _si(get_proto_field(dd, 8, None), None)
        try:
            nick = rp.nickname or get_proto_field(dd, 4, '') or ''
        except Exception:
            nick = ''
        if level is None and exp is None:
            return
        level = level if level is not None else 1
        exp = exp if exp is not None else 0
        likes = likes if likes is not None else 0
        acc_id = str(ad['account_id'])
        old_lv = 0
        old_ex = 0
        try:
            if acc_id in bot_state.accounts:
                old_lv = int(bot_state.accounts[acc_id].get('level', 0) or 0)
                old_ex = int(bot_state.accounts[acc_id].get('exp', 0) or 0)
        except Exception:
            pass
        try:
            bot_state.update_exp(acc_id, exp, level)
        except Exception:
            pass
        if likes > 0 and acc_id in bot_state.accounts:
            bot_state.accounts[acc_id]['likes'] = likes
        if nick and acc_id in bot_state.accounts:
            bot_state.accounts[acc_id]['nickname'] = nick
        _update_cache_profile(ad, level, exp)
        ad['level'] = level
        ad['exp'] = exp
        if likes > 0:
            ad['likes'] = likes
        if nick:
            ad['nickname'] = nick
        pass
    except Exception:
        pass

async def process_account_uid_pass(uid, password, region_hint=None):
    cached = cache_get(uid)
    if cached and cached.get('token') and cached.get('access_token'):
        if DEBUG_TEAM_PACKETS:
            print_success(f'[CACHE] {uid} loaded')
        acc_id = str(cached['account_id'])
        bot_state.register_account(uid=acc_id, nickname=cached.get('nickname', f'Player_{acc_id}'), region=cached.get('region', 'BD'), level=cached.get('level', 1), exp=cached.get('exp', 0), likes=cached.get('likes', 0), token=cached.get('token'), auth_uid=str(uid))
        _register_credentials(cached)
        return cached
    print_info(f'[LOGIN] UID {uid}...')
    try:
        region_hint = _canonical_region(region_hint)
        lang_hint = REGION_LANG.get(region_hint, 'en')
        vc = await version_config(region_hint)
        if not vc:
            return None
        rel, cv, su, _gop_1, _app_ver = vc
        eff_rel = rel or 'OB56'
        eff_cv = '1.135.3'
        eff_cvc = _get_region_profile(region_hint)['client_version_code']
        tg = await get_access_token(uid, password)
        if tg == 'BANNED':
            return 'BANNED'
        if not tg:
            return None
        oid, at, pf = tg
        dev = get_device_for_account(uid, region=region_hint)
        lpd_gl = None
        try:
            ml_payload, gl_payload = await get_payload(at, oid, str(pf), eff_cv, lang_code=lang_hint, region=region_hint, uid_hint=uid, client_version_code=eff_cvc)
            lpd = ml_payload
            lpd_gl = gl_payload
        except Exception:
            lpd = await build_majorlogin_payload(oid, at, pf, eff_cv, dev, region=region_hint, client_version_code=eff_cvc)
        if not lpd:
            return None
        mresp = await send_majorlogin(lpd, eff_rel, su)
        if mresp == 'BANNED':
            return 'BANNED'
        if mresp is None:
            return None
        eff_region = mresp.region or region_hint or get_proto_field(None, 3, 'ID')
        eff_srv_url = _normalize_server_url(mresp.url, eff_region)
        gl = await send_getlogin(lpd_gl or lpd, eff_srv_url, mresp.token, eff_rel)
        if gl is None:
            return None
        rp, dd = gl
        acc_id = str(mresp.account_id)
        level = int(get_proto_field(dd, 6, 1) or 1)
        exp = int(get_proto_field(dd, 7, 0) or 0)
        likes = int(get_proto_field(dd, 8, 0) or 0)
        nick = rp.nickname or get_proto_field(dd, 4, f'Player_{acc_id}')
        region = mresp.region or get_proto_field(dd, 3, 'ID')
        eff_srv_url = _normalize_server_url(eff_srv_url, region)
        bot_state.register_account(uid=acc_id, nickname=nick, region=region, level=level, exp=exp, likes=likes, token=mresp.token, auth_uid=str(uid))
        print_success(f'[OK] {acc_id} | {nick} | Lvl{level} | BATTLE ROYALE')
        _eff_http_rel = _HTTP_REL_OVERRIDE.get(eff_srv_url.replace('https://', '').replace('http://', '').split('/')[0]) or eff_rel
        ad = {'account_id': mresp.account_id, 'nickname': nick, 'region': region, 'level': level, 'exp': exp, 'likes': likes, 'open_id': oid, 'access_token': at, 'platform': str(pf), 'token': mresp.token, 'server_time': mresp.server_time, 'aes_ak': mresp.aes_ak, 'iv_i': mresp.iv_i, 'functional_addrs': rp.functional_addrs or get_proto_field(dd, 14), 'informational_addrs': rp.informational_addrs or get_proto_field(dd, 32), 'release_version': _eff_http_rel, 'client_version': eff_cv, 'client_version_code': eff_cvc, 'server_url': eff_srv_url, 'login_host': str(su), 'login_payload_data': lpd_gl or lpd, 'auth_type': 'guest', 'auth_uid': uid, 'auth_password': password}
        _register_credentials(ad)
        cache_set(uid, ad)
        return ad
    except Exception as e:
        print_error(f'process_account_uid_pass: {e}')
        traceback.print_exc()
        return None

async def process_account_token(access_token):
    cache_key = f'tok_{access_token[:20]}'
    cached = cache_get(cache_key)
    if cached:
        acc_id = str(cached['account_id'])
        bot_state.register_account(uid=acc_id, nickname=cached.get('nickname', f'Player_{acc_id}'), region=cached.get('region', 'ID'), level=cached.get('level', 1), exp=cached.get('exp', 0), likes=cached.get('likes', 0))
        _register_credentials(cached)
        return cached
    print_info('[LOGIN] Token...')
    try:
        vc = await version_config()
        if not vc:
            return None
        rel, cv, su, _gop_1, _app_ver = vc
        import requests
        url = f'https://100067.connect.garena.com/oauth/token/inspect?token={access_token}'
        hdrs = {'User-Agent': 'GarenaMSDK/4.0.19P4(G011A ;Android 9;en;US;)'}
        resp = await asyncio.to_thread(requests.get, url, headers=hdrs, timeout=10)
        d = resp.json()
        if 'error' in d:
            return None
        oid = d.get('open_id')
        pf = d.get('platform', 4)
        if not oid:
            return None
        dev = get_device_for_account(oid, region='ID')
        lpd, lpd_gl = await get_payload(access_token, oid, str(pf), cv, region='ID', uid_hint=oid)
        if not lpd:
            return None
        mresp = await send_majorlogin(lpd, rel, su)
        if mresp == 'BANNED':
            return 'BANNED'
        if mresp is None:
            return None
        gl = await send_getlogin(lpd_gl or lpd, mresp.url, mresp.token, rel)
        if gl is None:
            return None
        rp, dd = gl
        acc_id = str(mresp.account_id)
        level = int(get_proto_field(dd, 6, 1) or 1)
        exp = int(get_proto_field(dd, 7, 0) or 0)
        likes = int(get_proto_field(dd, 8, 0) or 0)
        nick = rp.nickname or get_proto_field(dd, 4, f'Player_{acc_id}')
        region = mresp.region or get_proto_field(dd, 3, 'ID')
        bot_state.register_account(uid=acc_id, nickname=nick, region=region, level=level, exp=exp, likes=likes, token=mresp.token)
        ad = {'account_id': mresp.account_id, 'nickname': nick, 'region': region, 'level': level, 'exp': exp, 'likes': likes, 'open_id': oid, 'access_token': access_token, 'platform': str(pf), 'token': mresp.token, 'server_time': mresp.server_time, 'aes_ak': mresp.aes_ak, 'iv_i': mresp.iv_i, 'functional_addrs': rp.functional_addrs or get_proto_field(dd, 14), 'informational_addrs': rp.informational_addrs or get_proto_field(dd, 32), 'release_version': rel, 'client_version': cv, 'server_url': mresp.url, 'login_payload_data': lpd, 'auth_type': 'token', 'auth_token': access_token}
        _register_credentials(ad)
        cache_set(cache_key, ad)
        return ad
    except Exception as e:
        print_error(f'process_account_token: {e}')
        return None

async def run_account_worker(ad, label, group_id=None, clan_id=None):
    acc_id = str(ad['account_id'])
    info_task = None
    exp_task = None
    ping_task = None
    cap_task = None
    if not ad.get('token'):
        print_warning(f'[CACHE] {label} missing JWT token -> re-login')
        cache_invalidate(str(ad.get('auth_uid') or label))
        return
    try:
        reg = ad.get('region', 'ID')
        ad['server_url'] = _normalize_server_url(ad.get('server_url'), reg)
        _target_clan = str(clan_id or CLAN_ID or '').strip()
        if (AUTO_JOIN_CLAN or bool(clan_id)) and _target_clan:
            _auid = str(ad.get('auth_uid') or acc_id)
            with _clan_file_lock:
                _done = set()
                if os.path.exists(CLAN_STATE_FILE):
                    try:
                        with open(CLAN_STATE_FILE, 'r', encoding='utf-8') as _cf:
                            _done = set(json.load(_cf))
                    except Exception:
                        _done = set()
            if _auid in _done:
                print_info(f'[CLAN] {_auid} already in clan (saved) - skip')
            else:
                _okj = False
                for _ct in range(2):
                    try:
                        await asyncio.sleep(0.3 if _ct == 0 else 8.0)
                        _okj, _errj = await join_clan(ad['token'], _target_clan, region_hint=reg, server_url=ad.get('server_url'), release_version=ad.get('release_version'))
                        if _okj:
                            break
                        if 'ALREADY_IN' in str(_errj).upper():
                            print_info(f'[CLAN] {_auid} already in a clan - done')
                            _okj = True
                            break
                        if 'PROTOCOL_NOT_AVAILABLE' in str(_errj).upper() or 'CLAN_IS_FULL' in str(_errj).upper():
                            break
                    except Exception as _ce:
                        print_warning(f'[CLAN] {_ce}')
                if _okj:
                    with _clan_file_lock:
                        _done2 = set()
                        if os.path.exists(CLAN_STATE_FILE):
                            try:
                                with open(CLAN_STATE_FILE, 'r', encoding='utf-8') as _cf:
                                    _done2 = set(json.load(_cf))
                            except Exception:
                                _done2 = set()
                        _done2.add(_auid)
                        try:
                            with open(CLAN_STATE_FILE, 'w', encoding='utf-8') as _cf:
                                json.dump(sorted(_done2), _cf)
                        except Exception:
                            pass
        tcp_online = await build_tcp_startup_packet(ad['account_id'], ad['token'], ad['server_time'], ad['aes_ak'], ad['iv_i'], region=reg, typ='OnLine')
        tcp_chat = await build_tcp_startup_packet(ad['account_id'], ad['token'], ad['server_time'], ad['aes_ak'], ad['iv_i'], region=reg, typ='ChaT')
        if USER_GAME_UID:

            async def _cap_friend_loop():
                while True:
                    await asyncio.sleep(20)
                    try:
                        _url = f"{ad['server_url'].rstrip('/')}/ConfirmFriendRequest"
                        _pl = bytes.fromhex(encrypt_api(create_proto({'1': int(USER_GAME_UID), '2': int(acc_id)}).hex()))
                        _hd = {'authorization': f"Bearer {ad['token']}", 'host': ad['server_url'].replace('https://', '').split('/')[0], 'x-ga': 'v1 1', 'content-type': 'application/x-www-form-urlencoded', 'accept-encoding': 'deflate, gzip', 'releaseversion': str(ad.get('release_version', 'OB56')), 'user-agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)', 'accept': '*/*', 'x-unity-version': '2018.4.12f1'}
                        await client.post(_url, headers=_hd, content=_pl, timeout=8.0)
                    except Exception:
                        pass
            cap_task = asyncio.create_task(_cap_friend_loop())
        info_task = None
        if ad.get('informational_addrs') and ad['informational_addrs'] != ad.get('functional_addrs'):
            try:
                info_task = asyncio.create_task(informational(ad['informational_addrs'], tcp_chat, ad['aes_ak'], ad['iv_i'], region=reg))
            except Exception:
                info_task = None
        if ENABLE_HTTP_PING:
            _phost = str(ad.get('login_host') or PING_URL).rstrip('/')
            _purl = _phost if _phost.endswith('/Ping') else _phost + '/Ping'
            ping_task = asyncio.create_task(ping_worker(acc_id, ad['token'], ad.get('release_version', 'OB56'), region=reg, ping_url=_purl))
            if DEBUG_TEAM_PACKETS:
                print_success(f'[PING] Started {acc_id}')

        async def exp_refresher():
            try:
                f = bot_state.account_credentials.get(acc_id)
                if f:
                    await refresh_account_profile(f)
            except Exception:
                pass
            while True:
                await asyncio.sleep(EXP_REFRESH_INTERVAL + random.uniform(-3.0, 3.0))
                try:
                    f = bot_state.account_credentials.get(acc_id)
                    if f:
                        await refresh_account_profile(f)
                except Exception:
                    pass
        exp_task = asyncio.create_task(exp_refresher())
        await functional_battle_royale(ad['functional_addrs'], tcp_online, ad.get('region', 'BD'), ad.get('client_version', '1.135.3'), ad['aes_ak'], ad['iv_i'], account_id=acc_id, account_data=ad, account_level=int(ad.get('level', 2) or 2), group_id=group_id)
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print_error(f'run_account_worker {label}: {e}')
    finally:
        _bg_tasks = [t for t in (info_task, exp_task, ping_task, cap_task) if t]
        for t in _bg_tasks:
            if not t.done():
                t.cancel()
        if _bg_tasks:
            await asyncio.gather(*_bg_tasks, return_exceptions=True)

async def account_loop_guest(uid, password, region_override=None, clan_override=None, group_id=None):
    while True:
        try:
            print_info(f'[LOGIN] Guest {uid}...')
            try:
                bot_state.update_status(str(uid), 'CONNECTING', None)
            except Exception:
                pass
            ad = await process_account_uid_pass(uid, password, region_hint=region_override)
            if ad == 'BANNED':
                print_error(f'[BANNED] Account {uid} permanently banned — stopping worker')
                try:
                    bot_state.update_status(str(uid), 'ERROR')
                except Exception:
                    pass
                break
            if not ad:
                print_error(f'Login failed {uid}, retry 2s')
                try:
                    bot_state.update_status(str(uid), 'ERROR')
                except Exception:
                    pass
                await asyncio.sleep(2)
                continue
            if region_override:
                ad['region'] = region_override
            if ad.get('account_id'):
                bot_state.register_account(uid=str(ad['account_id']), nickname=ad.get('nickname', f"Player_{ad['account_id']}"), region=ad.get('region', 'BD'), level=ad.get('level', 1), exp=ad.get('exp', 0), likes=ad.get('likes', 0), token=ad.get('token'), auth_uid=str(uid))
            await run_account_worker(ad, uid, group_id=group_id, clan_id=clan_override)
            print_warning(f'Session end {uid}, reconnect 0.15s')
            await asyncio.sleep(0.15)
        except asyncio.CancelledError:
            print_warning(f'Worker {uid} stopped')
            cancel_matches_for_uid(uid, force=False)
            try:
                bot_state.update_status(str(uid), 'OFFLINE', 0)
            except Exception:
                pass
            break
        except Exception as e:
            print_error(f'Error {uid}: {e}, retry 1.5s')
            await asyncio.sleep(1.5)

async def account_loop_token(token):
    label = token[:10]
    while True:
        try:
            ad = await process_account_token(token)
            if not ad:
                print_error('Login token fail, retry 2s')
                await asyncio.sleep(2)
                continue
            acc_id = str(ad['account_id'])
            await run_account_worker(ad, acc_id)
            await asyncio.sleep(0.15)
        except asyncio.CancelledError:
            print_warning(f'Token {label} stopped')
            break
        except Exception as e:
            print_error(f'Token error: {e}, retry 1.5s')
            await asyncio.sleep(1.5)

def load_accounts():
    accounts = []
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    accounts = data
        except Exception as e:
            print_error(f'load: {e}')
    if not accounts and FALLBACK_UID and FALLBACK_PASSWORD:
        accounts.append({'uid': FALLBACK_UID, 'password': FALLBACK_PASSWORD})
    return accounts

async def main():
    global TEAM_BOTS, USER_GAME_UID, CLAN_ID, AUTO_JOIN_CLAN, GEN_NAME_PREFIX
    print_colored('OB56 ARAFATH GLORY BOT — by Dev Arafath')
    loop = asyncio.get_running_loop()

    async def _ask(prompt: str) -> str:
        return (await loop.run_in_executor(None, input, prompt)).strip()
    print_info('1) Mere saath khelo   (3 bots + tum - friend request + invite)')
    print_info('2) Normal             (4 bots aapas mein khelenge)')
    _mode = (await _ask('Option chuno (1/2): ')).lower()
    if _mode.startswith('1') or 'mere' in _mode or 'me' == _mode:
        TEAM_BOTS = 3
        USER_GAME_UID = await _ask('Apna game UID do: ')
        if not USER_GAME_UID.isdigit():
            print_warning('UID sahi nahi - normal mode (4 bots)')
            TEAM_BOTS, USER_GAME_UID = (4, '')
        else:
            print_success(f'[MODE] 3 bots + captain {USER_GAME_UID}')
            print_info('[i] 3 bots ko friend request bhejo - wo auto-accept karenge')
    else:
        TEAM_BOTS = 4
        print_success('[MODE] normal - 4 bots')
    _clan = await _ask('Clan UID (khali = skip): ')
    if _clan.isdigit():
        CLAN_ID, AUTO_JOIN_CLAN = (_clan, True)
        print_success(f'[CLAN] clan {_clan} set - sab bots join karenge')
    print_info(f'Match interval: {START_MATCH_INTERVAL}s | Offline: {NEW_MATCH_DELAY}s')
    print_info('Mode: BATTLE ROYALE ONLY')
    print_info(f'GLORY counter resumed: {GLORY_COUNT}')
    _accs = load_accounts()
    if len(_accs) < TEAM_BOTS:
        _need = TEAM_BOTS - len(_accs)
        _pfx = await _ask('Bot naam prefix (khali = ARAFATH_): ')
        if _pfx:
            GEN_NAME_PREFIX = _pfx if _pfx.endswith('_') else _pfx + '_'
        print_info(f'[GEN] accounts {len(_accs)}/{TEAM_BOTS} - {_need} naye {GEN_NAME_PREFIX}xxxx accounts ban rahe...')
        try:
            _gen = await auto_generate_accounts(_need)
            print_success(f'[GEN] {_gen}/{_need} accounts save hue')
        except Exception as _ge:
            print_warning(f'[GEN] fail: {_ge}')
    _accs = load_accounts()[:TEAM_BOTS]

    async def on_account_added(data):
        if 'token' in data and data['token']:
            t = str(data['token']).strip()
            task = asyncio.create_task(account_loop_token(t))
            bot_state.account_workers[t[:10]] = task
        elif 'uid' in data and 'password' in data:
            u = str(data['uid']).strip()
            p = str(data['password']).strip()
            task = asyncio.create_task(account_loop_guest(u, p))
            bot_state.account_workers[u] = task

    async def on_refresh_account(uid):
        await refresh_account_profile(uid)
    try:
        bot_state.refresh_callbacks['on_account_added'] = on_account_added
        bot_state.refresh_callbacks['on_refresh_account'] = on_refresh_account
    except Exception:
        pass
    if not _accs:
        print_warning(f'No accounts in {ACCOUNTS_FILE}.')
    for acc in _accs:
        if acc.get('token'):
            t = asyncio.create_task(account_loop_token(acc['token']))
            bot_state.account_workers[acc['token'][:10]] = t
        elif acc.get('uid') and acc.get('password'):
            u = str(acc['uid'])
            t = asyncio.create_task(account_loop_guest(u, acc['password']))
            bot_state.account_workers[u] = t
    try:
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, asyncio.CancelledError):
        print_warning('Shutting down...')
        for t in list(bot_state.account_workers.values()):
            t.cancel()
        await asyncio.gather(*bot_state.account_workers.values(), return_exceptions=True)
        print_success('Closed.')

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_warning('stopped')