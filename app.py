# -*- coding: utf-8 -*-
# ==============================================================================
#  OB56 ARAFATH GLORY BOT — Master Web System & Core Server (High-Glory Fixed)
#  Developer & Owner: ARAFATH (Dev ARAFATH)
#  Mode: Battle Royale (BR Rank Glory) | Architecture: AIOHTTP Web
# ==============================================================================

import asyncio
import base64
import hashlib
import json
import os
import re
import secrets
import sys
import threading
import time
import warnings
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

_IS_TERMUX = ("com.termux" in os.environ.get("PREFIX", "")) or os.path.exists("/data/data/com.termux") or hasattr(sys, "getandroidapilevel")

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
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
            if "uvloop" not in type(asyncio.get_event_loop_policy()).__module__:
                uvloop.install()
        except Exception:
            pass

warnings.filterwarnings("ignore")
try:
    import urllib3
    urllib3.disable_warnings()
except Exception:
    pass

import aiohttp
import aiohttp.web
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import httpx

import infoClan_pb2
from guest_generator import AccountGenerator, canonical_region

# ==================== CONFIGURATION ====================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_HOST = "0.0.0.0"
WEB_PORT = int(os.environ.get("PORT", 20000))

ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "accounts.json")
TOKEN_CACHE_FILE = os.path.join(CURRENT_DIR, "token_cache.json")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")
GLORY_FILE = os.path.join(CURRENT_DIR, "glory.json")
CLAN_HISTORY_FILE = os.path.join(CURRENT_DIR, "clan_history.json")
USERS_FILE = os.path.join(CURRENT_DIR, "users.json")
COUPONS_FILE = os.path.join(CURRENT_DIR, "coupons.json")
NOTICES_FILE = os.path.join(CURRENT_DIR, "notices.json")
SETTINGS_FILE = os.path.join(CURRENT_DIR, "settings.json")
TEAMS_DIR = os.path.join(CURRENT_DIR, "teams")
TEMPLATES_DIR = os.path.join(CURRENT_DIR, "templates")
ASSETS_DIR = os.path.join(CURRENT_DIR, "assets")

os.makedirs(TEAMS_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

TOKEN_CACHE_TTL = 21600
OWNER_PASSWORD = os.environ.get("OWNER_PASSWORD", "ARAFATH12")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "ARAFATH@")

NEW_MATCH_DELAY = 0.02

AES_KEY = b"4>!?DMF*4U+:T$.4"
AES_IV = b"tru1*eN!tIC.b}j~"

REGION_CLIENT_URLS = {
    "IND": "https://clientbp.freefireind.in",
    "BR": "https://client.us.freefiremobile.com",
    "US": "https://client.us.freefiremobile.com",
    "NA": "https://client.us.freefiremobile.com",
    "SAC": "https://client.us.freefiremobile.com",
}


def _default_client_url(region: str = "BD") -> str:
    return REGION_CLIENT_URLS.get(canonical_region(region), "https://clientbp.ppmainecoonghj.com")


def _normalize_server_url(url: Optional[str], region: str = "BD") -> str:
    reg = canonical_region(region)
    u = str(url or "").strip().rstrip("/")
    if reg == "IND":
        if not u or "client.ind.freefiremobile.com" in u or "ppmainecoonghj.com" in u:
            return "https://clientbp.freefireind.in"
    elif reg in ("BR", "US", "NA", "SAC"):
        if not u or "ppmainecoonghj.com" in u:
            return "https://client.us.freefiremobile.com"
    return u or _default_client_url(reg)


_sessions: Dict[str, dict] = {}
_team_states: Dict[str, dict] = {}

_DATA_LOCK = threading.RLock()
_CLAN_HIST_LOCK = threading.RLock()
_REJOIN_COOLDOWN: Dict[str, float] = {}
_WORKER_HEAL_COOLDOWN: Dict[str, float] = {}


# ==================== TERMINAL OUTPUT & LOGGING ====================
class Colors:
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    RESET = "\033[0m"


def print_colored(text: str, color: str = Colors.WHITE):
    print(f"{color}{text}{Colors.RESET}", flush=True)


def print_success(text: str):
    print_colored(f"[ARAFATH OK] {text}", Colors.GREEN)


def print_error(text: str):
    print_colored(f"[ARAFATH ERR] {text}", Colors.RED)


def print_warning(text: str):
    print_colored(f"[ARAFATH WARN] {text}", Colors.YELLOW)


def print_info(text: str):
    print_colored(f"[ARAFATH INFO] {text}", Colors.CYAN)


# ==================== BOT STATE ====================
class BotState:
    def __init__(self):
        self.accounts: Dict[str, dict] = {}
        self.account_credentials: Dict[str, dict] = {}
        self.account_workers: Dict[str, asyncio.Task] = {}
        self.auth_to_game_id: Dict[str, str] = {}
        self.game_to_auth_id: Dict[str, str] = {}
        self.writers: Dict[str, list] = {}
        self.logs: List[dict] = []
        self.total_matches = 0
        self.matches_started = 0
        self.total_exp_gained = 0
        self.create_progress: List[str] = []
        self.creating = False
        self.create_meta: Dict[str, Any] = {
            "active": False,
            "step": 0,
            "done": 0,
            "total": 4,
            "region": "BD",
            "clan_id": "",
            "started_at": 0.0,
            "stage_text": "Idle",
        }
        self.start_time = time.time()
        self.paused: set = set()
        self.on_match_complete_cb = None

    def log(self, msg: str, level: str = "info"):
        try:
            t = datetime.now().strftime("%H:%M:%S")
            self.logs.append({"t": time.time(), "time": t, "message": str(msg), "level": level})
            if len(self.logs) > 600:
                self.logs = self.logs[-600:]
            lvl = (level or "info").lower()
            color = Colors.CYAN if lvl == "info" else (Colors.GREEN if lvl in ("success", "ok") else (Colors.RED if lvl == "error" else Colors.YELLOW))
            print_colored(f"[{t}] [ARAFATH-{lvl.upper()}] {msg}", color)
        except Exception:
            pass

    def _resolve_uid(self, uid: Any) -> str:
        s = str(uid)
        if s in self.accounts:
            return s
        mapped = self.auth_to_game_id.get(s)
        if mapped and mapped in self.accounts:
            return mapped
        mapped2 = self.game_to_auth_id.get(s)
        if mapped2 and mapped2 in self.accounts:
            return mapped2
        return mapped or s

    def get_account(self, uid: Any) -> dict:
        if not uid:
            return {}
        return self.accounts.get(self._resolve_uid(uid), {})

    def register_account(self, uid, nickname, region="BD", level=1, exp=0,
                         likes=0, token=None, auth_uid=None, group_id=None, clan_id=None):
        uid = str(uid)
        auth_s = str(auth_uid) if auth_uid else None
        existing = dict(self.accounts.get(uid, {}))
        if auth_s and auth_s != uid and auth_s in self.accounts:
            old_rec = self.accounts.pop(auth_s)
            for k, v in old_rec.items():
                existing.setdefault(k, v)
        if auth_s:
            self.auth_to_game_id[auth_s] = uid
            self.game_to_auth_id[uid] = auth_s
            if auth_s in self.paused:
                self.paused.add(uid)
        prev_status = existing.get("status")
        cur_status = prev_status if prev_status in ("PAUSED", "IN_MATCH", "SEARCHING", "IN_TEAM") else "ONLINE"
        self.accounts[uid] = {
            "uid": uid,
            "account_id": uid,
            "nickname": nickname,
            "region": region,
            "level": level,
            "exp": exp,
            "likes": likes,
            "token": token or existing.get("token"),
            "auth_uid": auth_s or existing.get("auth_uid"),
            "group_id": group_id or existing.get("group_id"),
            "clan_id": clan_id or existing.get("clan_id"),
            "status": cur_status,
            "current_exp": exp,
            "initial_exp": existing.get("initial_exp", exp),
            "gained_exp": existing.get("gained_exp", 0),
            "matches": existing.get("matches", 0),
            "matches_played": existing.get("matches", 0),
            "active_matches": existing.get("active_matches", 0),
            "last_match_time": existing.get("last_match_time", "Ready"),
            "is_paused": (cur_status == "PAUSED"),
            "updated_at": time.time(),
        }

    def update_status(self, uid, status, matches=None):
        key = self._resolve_uid(uid)
        if key in self.accounts:
            self.accounts[key]["status"] = status
            if matches is not None:
                self.accounts[key]["active_matches"] = int(matches)
            self.accounts[key]["is_paused"] = (status == "PAUSED")
            self.accounts[key]["updated_at"] = time.time()

    def update_exp(self, uid, exp, level=None):
        key = self._resolve_uid(uid)
        if key in self.accounts:
            a = self.accounts[key]
            old = a.get("current_exp", 0)
            if exp > old:
                diff = exp - old
                a["gained_exp"] = a.get("gained_exp", 0) + diff
                self.total_exp_gained += diff
            a["current_exp"] = exp
            a["exp"] = exp
            if level:
                a["level"] = level
            a["updated_at"] = time.time()

    def increment_match(self, uid):
        self.total_matches += 1
        key = self._resolve_uid(uid)
        if key in self.accounts:
            m = self.accounts[key].get("matches", 0) + 1
            self.accounts[key]["matches"] = m
            self.accounts[key]["matches_played"] = m
            self.accounts[key]["last_match_time"] = datetime.now().strftime("%H:%M:%S")
            self.accounts[key]["updated_at"] = time.time()

    def increment_match_started(self):
        self.matches_started += 1

    def is_paused(self, uid: str) -> bool:
        s = str(uid)
        key = self._resolve_uid(s)
        alt = self.game_to_auth_id.get(key)
        return (s in self.paused) or (key in self.paused) or (bool(alt) and alt in self.paused)

    def toggle_pause(self, uid: str, state: Optional[bool] = None) -> bool:
        s = str(uid)
        key = self._resolve_uid(s)
        alt = self.game_to_auth_id.get(key)
        if state is None:
            state = not self.is_paused(s)
        targets = {x for x in (s, key, alt) if x}
        if state:
            self.paused.update(targets)
            self.update_status(key, "PAUSED")
        else:
            self.paused.difference_update(targets)
            self.update_status(key, "ONLINE")
        try:
            br_engine.sync_uid_pause(targets, state)
        except Exception:
            pass
        return state

    def register_writer(self, uid, w):
        self.writers.setdefault(str(uid), []).append(w)

    def unregister_writer(self, uid, w):
        try:
            self.writers.get(str(uid), []).remove(w)
        except Exception:
            pass

    def close_writers_for_account(self, uid):
        for w in list(self.writers.get(str(uid), [])):
            try:
                w.close()
            except Exception:
                pass
        self.writers[str(uid)] = []


bot_state = BotState()

import br_engine
br_engine.set_bot_state(bot_state)


# ==================== ENGINE SETTINGS PERSISTENCE ====================
def load_settings() -> dict:
    default = {
        "max_concurrent_matches": 12,
        "match_idle_timeout": 18.0,
        "match_search_timeout": 45.0,
        "token_cache_ttl": 21600,
        "new_match_delay": 0.02,
        "fast_match_leave_seconds": 0.0,
        "enable_anti_afk_fire": True,
    }
    with _DATA_LOCK:
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        default.update(d)
            except Exception:
                pass
    return default


def save_settings(settings: dict) -> None:
    with _DATA_LOCK:
        try:
            tmp = SETTINGS_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2)
            os.replace(tmp, SETTINGS_FILE)
        except Exception:
            pass


def apply_engine_settings_from_disk() -> None:
    global TOKEN_CACHE_TTL, NEW_MATCH_DELAY
    st = load_settings()
    try:
        br_engine.MAX_CONCURRENT_MATCHES = max(0, int(st.get("max_concurrent_matches", 12)))
    except Exception:
        br_engine.MAX_CONCURRENT_MATCHES = 12
    try:
        br_engine.MATCH_IDLE_TIMEOUT = max(8.0, float(st.get("match_idle_timeout", 18.0)))
    except Exception:
        pass
    try:
        br_engine.MATCH_SEARCH_TIMEOUT = max(15.0, float(st.get("match_search_timeout", 45.0)))
    except Exception:
        pass
    try:
        ttl = max(300, int(st.get("token_cache_ttl", 21600)))
        br_engine.TOKEN_CACHE_TTL = ttl
        TOKEN_CACHE_TTL = ttl
    except Exception:
        pass
    try:
        nd = max(0.0, float(st.get("new_match_delay", 0.02)))
        br_engine.NEW_MATCH_DELAY = nd
        NEW_MATCH_DELAY = nd
    except Exception:
        pass
    try:
        br_engine.FAST_MATCH_LEAVE_SECONDS = max(0.0, float(st.get("fast_match_leave_seconds", 0.0)))
    except Exception:
        pass
    try:
        br_engine.ENABLE_LEGACY_ANTI_AFK_FIRE = bool(st.get("enable_anti_afk_fire", True))
    except Exception:
        pass


apply_engine_settings_from_disk()


# ==================== GLORY PERSISTENCE ====================
def _load_glory() -> int:
    try:
        if getattr(br_engine, "GLORY_COUNT", 0):
            return int(br_engine.GLORY_COUNT)
    except Exception:
        pass
    if os.path.exists(GLORY_FILE):
        try:
            with open(GLORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return int(data.get("glory", 0))
        except Exception:
            pass
    return 0


# ==================== USERS & COUPONS ====================
def load_users() -> dict:
    with _DATA_LOCK:
        admin_pwd_hash = hashlib.sha256(ADMIN_PASSWORD.encode()).hexdigest()
        if not os.path.exists(USERS_FILE):
            default_users = {
                "admin": {
                    "password": admin_pwd_hash,
                    "is_admin": True,
                    "credits": 999999,
                    "guilds": [],
                    "created": time.time(),
                }
            }
            save_users(default_users)
            return default_users
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    data = {}
                if "admin" not in data or data.get("admin", {}).get("password") != admin_pwd_hash:
                    data["admin"] = {
                        "password": admin_pwd_hash,
                        "is_admin": True,
                        "credits": 999999,
                        "guilds": data.get("admin", {}).get("guilds", []),
                        "created": data.get("admin", {}).get("created", time.time()),
                    }
                    save_users(data)
                return data
        except Exception:
            return {}


def save_users(users: dict):
    with _DATA_LOCK:
        tmp = USERS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(users, f, indent=2)
        os.replace(tmp, USERS_FILE)


def load_coupons() -> dict:
    with _DATA_LOCK:
        if not os.path.exists(COUPONS_FILE):
            default_coupons = {
                "ARAFATH-PRO-GLORY": {"credits": 500, "created": time.time(), "used_by": None},
                "ARAFATH-WELCOME": {"credits": 50, "created": time.time(), "used_by": None},
            }
            save_coupons(default_coupons)
            return default_coupons
        try:
            with open(COUPONS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}


def save_coupons(coupons: dict):
    with _DATA_LOCK:
        tmp = COUPONS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(coupons, f, indent=2)
        os.replace(tmp, COUPONS_FILE)


def load_notices() -> list:
    with _DATA_LOCK:
        if not os.path.exists(NOTICES_FILE):
            return []
        try:
            with open(NOTICES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []


def save_notices(notices: list):
    with _DATA_LOCK:
        tmp = NOTICES_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(notices, f, indent=2)
        os.replace(tmp, NOTICES_FILE)


def _hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def _make_session_token() -> str:
    return secrets.token_urlsafe(32)


def _current_user(request):
    token = request.cookies.get("session")
    if not token or token not in _sessions:
        return None
    return _sessions[token]


# ==================== TEAMS STORAGE ====================
def _next_unique_group_id(clan_id: str) -> str:
    base = str(clan_id).strip()
    if not os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}.json")) and not any(
        f.startswith(f"group_{base}_") and f.endswith(".json") for f in os.listdir(TEAMS_DIR)
    ):
        return base
    idx = 2 if os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}.json")) else 1
    while os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}_{idx}.json")):
        idx += 1
    return f"{base}_{idx}"


_teams_memo: Optional[list] = None
_teams_memo_time: float = 0.0
_TEAMS_MEMO_TTL = 2.5


def _invalidate_teams_memo():
    global _teams_memo, _teams_memo_time
    _teams_memo = None
    _teams_memo_time = 0.0


def save_team_file(clan_id: str, region: str, accounts: list, group_id: Optional[str] = None) -> str:
    with _DATA_LOCK:
        gid = str(group_id).strip() if group_id else _next_unique_group_id(str(clan_id))
        path = os.path.join(TEAMS_DIR, f"group_{gid}.json")
        data = {
            "clan_id": str(clan_id),
            "region": str(region).upper(),
            "group_id": gid,
            "created_at": time.time(),
            "accounts": accounts,
        }
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, path)
        _invalidate_teams_memo()
        return gid


def _update_team_clan_status(group_id: str, uid_str: str, joined: bool, msg: str = "") -> None:
    with _DATA_LOCK:
        path = os.path.join(TEAMS_DIR, f"group_{group_id}.json")
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            changed = False
            for a in data.get("accounts", []):
                if str(a.get("uid")) == str(uid_str) or str(a.get("account_id")) == str(uid_str):
                    if bool(a.get("clan_joined")) != bool(joined) or str(a.get("clan_join_msg") or "") != str(msg):
                        a["clan_joined"] = bool(joined)
                        a["clan_join_msg"] = str(msg)
                        changed = True
            if changed:
                tmp = path + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                os.replace(tmp, path)
                _invalidate_teams_memo()
        except Exception:
            pass


def load_all_team_files() -> list:
    global _teams_memo, _teams_memo_time
    now = time.time()
    if _teams_memo is not None and (now - _teams_memo_time) < _TEAMS_MEMO_TTL:
        return [dict(t) for t in _teams_memo]
    teams = []
    if not os.path.exists(TEAMS_DIR):
        return teams
    for f in os.listdir(TEAMS_DIR):
        if f.startswith("group_") and f.endswith(".json"):
            try:
                with open(os.path.join(TEAMS_DIR, f), "r", encoding="utf-8") as fp:
                    d = json.load(fp)
                    accs = d.get("accounts", [])
                    if accs:
                        d["uids"] = [str(a.get("uid")) for a in accs if a.get("uid")]
                        d["account_ids"] = [str(a.get("account_id")) for a in accs if a.get("account_id")]
                        d["count"] = len(accs)
                        teams.append(d)
            except Exception:
                pass
    _teams_memo = teams
    _teams_memo_time = now
    return [dict(t) for t in teams]


# ==================== SHARED TOKEN CACHE (SYNCED WITH br_engine) ====================
def _load_token_cache() -> dict:
    return br_engine._load_token_cache()


def _save_token_cache(cache: dict) -> None:
    br_engine._save_token_cache(cache)


def cache_get(uid: str) -> Optional[dict]:
    return br_engine.cache_get(uid)


def cache_set(uid: str, data: dict) -> None:
    br_engine.cache_set(uid, data)


def cache_invalidate(uid: str) -> None:
    br_engine.cache_invalidate(uid)


# ==================== HTTP CLIENT & PROTOBUF HELPERS ====================
_APP_HTTP_CLIENT: Optional[httpx.AsyncClient] = None


def _get_app_http_client() -> httpx.AsyncClient:
    global _APP_HTTP_CLIENT
    if _APP_HTTP_CLIENT is None:
        lim = httpx.Limits(max_connections=60, max_keepalive_connections=20)
        try:
            if _IS_TERMUX:
                tr = httpx.AsyncHTTPTransport(verify=False, retries=1)
            else:
                tr = httpx.AsyncHTTPTransport(verify=False, local_address="0.0.0.0", retries=1)
            _APP_HTTP_CLIENT = httpx.AsyncClient(timeout=8.0, verify=False, limits=lim, transport=tr)
        except Exception:
            _APP_HTTP_CLIENT = httpx.AsyncClient(timeout=8.0, verify=False, limits=lim)
    return _APP_HTTP_CLIENT


def _raw_fields_multi(buf: bytes) -> dict:
    out: Dict[int, list] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        tag = 0
        shift = 0
        while pos < n:
            b = buf[pos]
            pos += 1
            tag |= (b & 0x7F) << shift
            if not (b & 0x80):
                break
            shift += 7
            if shift > 63:
                return out
        fn = tag >> 3
        wt = tag & 7
        if fn <= 0:
            return out
        if wt == 0:
            val = 0
            shift = 0
            while pos < n:
                b = buf[pos]
                pos += 1
                val |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            out.setdefault(fn, []).append(("varint", val))
        elif wt == 1:
            if pos + 8 > n:
                return out
            pos += 8
        elif wt == 2:
            ln = 0
            shift = 0
            while pos < n:
                b = buf[pos]
                pos += 1
                ln |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            if ln < 0 or pos + ln > n:
                return out
            out.setdefault(fn, []).append(("bytes", buf[pos:pos + ln]))
            pos += ln
        elif wt == 5:
            if pos + 4 > n:
                return out
            pos += 4
        else:
            return out
    return out


def _extract_member_glory(raw_bytes: bytes) -> Dict[str, int]:
    res: Dict[str, int] = {}
    if not raw_bytes or len(raw_bytes) < 6:
        return res
    for off in (0, 64, 48, 32, 16):
        if len(raw_bytes) <= off + 4:
            continue
        chunk = raw_bytes[off:]
        try:
            pb = infoClan_pb2.GuildInfoResponse()
            pb.ParseFromString(chunk)
            if pb.members:
                for m in pb.members:
                    muid = str(getattr(m.basicInfo, "uid", 0) or 0)
                    if muid and muid != "0":
                        res[muid] = int(getattr(m, "weeklyActivity", 0) or getattr(m, "contribution", 0) or getattr(m, "totalActivity", 0) or 0)
                if res:
                    return res
        except Exception:
            pass
        try:
            top = _raw_fields_multi(chunk)
            for fn in (1, 2):
                for wt, val in top.get(fn, []):
                    if wt != "bytes":
                        continue
                    mf = _raw_fields_multi(val)
                    bi_list = [v for t, v in mf.get(1, []) if t == "bytes"]
                    if not bi_list:
                        continue
                    bi = _raw_fields_multi(bi_list[0])
                    uid_vals = [v for t, v in bi.get(1, []) if t == "varint"]
                    if not uid_vals:
                        continue
                    muid = str(uid_vals[0])
                    if not muid or muid == "0":
                        continue
                    wk = 0
                    for gfn in (10, 13, 11):
                        gvals = [v for t, v in mf.get(gfn, []) if t == "varint"]
                        if gvals and int(gvals[0]) > 0:
                            wk = int(gvals[0])
                            break
                    res[muid] = wk
            if res:
                return res
        except Exception:
            pass
    return res


def _refund_user_credits(owner_username: Optional[str], amount: int):
    if not owner_username or owner_username in ("__owner__", "__admin__") or amount <= 0:
        return
    try:
        with _DATA_LOCK:
            users = load_users()
            if owner_username in users:
                users[owner_username]["credits"] = int(users[owner_username].get("credits", 0) or 0) + int(amount)
                save_users(users)
                bot_state.log(f"[REFUND] Returned {amount} credits to @{owner_username}", "warning")
    except Exception:
        pass


async def _verify_bots_in_guild(clan_id: str, region: str, account_ids: List[str], group_id: str):
    try:
        if not clan_id or not str(clan_id).isdigit() or not account_ids:
            return
        await asyncio.sleep(3.5)
        info = await fetch_clan_info_live(str(clan_id), region=region, force=True)
        mg = (info or {}).get("member_glory") or {}
        if not mg:
            return
        matched = [aid for aid in account_ids if str(aid) in mg]
        if len(matched) == len(account_ids):
            bot_state.log(f"[CLAN CHECK] {len(matched)}/{len(account_ids)} bots inside Guild {clan_id} (#{group_id})!", "success")
        elif len(matched) == 0:
            bot_state.log(f"[CLAN WARN] 0/{len(account_ids)} bots inside Guild {clan_id}! Check Guild Auto-Accept/Level.", "error")
    except Exception:
        pass


# ==================== FOUR-ACCOUNT SQUAD CREATION ====================
async def create_four_accounts(region: str, clan_id: str, count: int = 4, password_prefix: str = "ARAFATH", owner_username: Optional[str] = None):
    bot_state.creating = True
    bot_state.create_progress = []
    bot_state.create_meta = {
        "active": True,
        "step": 1,
        "done": 0,
        "total": count,
        "region": region,
        "clan_id": str(clan_id),
        "started_at": time.time(),
        "stage_text": f"Connecting to {region} guest service...",
    }

    def _prog(s: str):
        bot_state.create_progress.append(s)
        bot_state.create_meta["stage_text"] = str(s)
        low = str(s).lower()
        if any(k in low for k in ("generated", "active guest", "account ", "saving", "token")):
            bot_state.create_meta["step"] = max(2, bot_state.create_meta.get("step", 2))
        m = re.search(r"(\d+)\s*/\s*(\d+)", str(s))
        if m:
            try:
                bot_state.create_meta["done"] = min(count, int(m.group(1)))
                bot_state.create_meta["step"] = 2
            except Exception:
                pass
        bot_state.log(s, "info")

    accounts = []
    try:
        _prog(f"[ARAFATH GENERATOR] Initializing Active Guest Generation ({count} bots, Region: {region})...")
        bot_state.create_meta["step"] = 2
        bot_state.create_meta["stage_text"] = f"Generating accounts · 0 of {count}"
        loop = asyncio.get_running_loop()

        accounts = await loop.run_in_executor(
            None,
            lambda: AccountGenerator.generate_batch(
                count=count,
                region=region,
                prefix=password_prefix or "ARAFATH",
                active_mode=True,
                callback=_prog,
            ),
        )

        if not accounts:
            _prog("[ERR] Account generation failed. Please try again.")
            _refund_user_credits(owner_username, count)
            bot_state.create_meta["active"] = False
            return []

        if len(accounts) < count:
            _refund_user_credits(owner_username, count - len(accounts))

        bot_state.create_meta["done"] = len(accounts)
        bot_state.create_meta["step"] = 3
        bot_state.create_meta["stage_text"] = f"Joining guild {clan_id} & preparing squad..."

        join_tasks, join_targets = [], []
        if str(clan_id).strip().isdigit():
            for a in accounts:
                tok_val = a.get("jwt_token") or a.get("token")
                if tok_val:
                    join_targets.append(a)
                    join_tasks.append(
                        br_engine.join_clan(
                            tok_val,
                            str(clan_id),
                            region_hint=region,
                            server_url=_normalize_server_url(a.get("server_url"), region),
                            release_version="OB56",
                        )
                    )
        if join_tasks:
            try:
                res_list = await asyncio.wait_for(asyncio.gather(*join_tasks, return_exceptions=True), timeout=10.0)
                for a_obj, jr in zip(join_targets, res_list):
                    if isinstance(jr, tuple) and jr[0]:
                        a_obj["clan_joined"] = True
                        a_obj["clan_join_msg"] = jr[1]
            except Exception:
                pass

        team_accounts = [
            {
                "uid": str(a["uid"]),
                "password": str(a["password"]),
                "account_id": str(a.get("account_id", "")),
                "nickname": str(a.get("name", "")),
                "jwt_token": str(a.get("jwt_token") or a.get("token") or ""),
                "access_token": str(a.get("access_token") or ""),
                "server_url": _normalize_server_url(a.get("server_url"), region),
                "functional_addrs": str(a.get("functional_addrs") or ""),
                "informational_addrs": str(a.get("informational_addrs") or ""),
                "server_time": int(a.get("server_time") or time.time()),
                "aes_ak": a.get("aes_ak", ""),
                "iv_i": a.get("iv_i", ""),
                "level": int(a.get("level", 2) or 2),
                "exp": int(a.get("exp", 48) or 48),
                "clan_joined": bool(a.get("clan_joined")),
                "clan_join_msg": str(a.get("clan_join_msg") or ""),
                "release_version": "OB56",
                "client_version": str(a.get("client_version") or "1.135.3"),
                "client_version_code": str(a.get("client_version_code") or "2019121489"),
            }
            for a in accounts
        ]
        gid = save_team_file(clan_id, region, team_accounts)
        br_engine.set_group_expected_bots(gid, len(accounts))
        _prog(f"[TEAM SAVED] Created Group {gid} ({len(accounts)} bots)")

        for a in accounts:
            uid_s = str(a["uid"])
            tok_val = a.get("jwt_token") or a.get("token")
            if not tok_val:
                continue
            ak_val = a.get("aes_ak")
            if isinstance(ak_val, str) and ak_val:
                try:
                    ak_val = bytes.fromhex(ak_val)
                except Exception:
                    ak_val = AES_KEY
            elif not isinstance(ak_val, (bytes, bytearray)):
                ak_val = AES_KEY

            iv_val = a.get("iv_i")
            if isinstance(iv_val, str) and iv_val:
                try:
                    iv_val = bytes.fromhex(iv_val)
                except Exception:
                    iv_val = AES_IV
            elif not isinstance(iv_val, (bytes, bytearray)):
                iv_val = AES_IV

            st_val = int(a.get("server_time") or time.time())
            entry = {
                "uid": uid_s,
                "password": str(a["password"]),
                "account_id": str(a.get("account_id") or uid_s),
                "nickname": str(a.get("name") or a.get("nickname") or f"ARAFATH_{uid_s[-4:]}"),
                "region": region,
                "level": int(a.get("level", 2) or 2),
                "exp": int(a.get("exp", 48) or 48),
                "likes": 0,
                "token": tok_val,
                "server_url": _normalize_server_url(a.get("server_url"), region),
                "functional_addrs": a.get("functional_addrs") or ("" if str(region).upper() == "IND" else "202.81.106.94:39699"),
                "informational_addrs": a.get("informational_addrs") or ("" if str(region).upper() == "IND" else "202.81.106.13:39801"),
                "access_token": a.get("access_token"),
                "auth_type": "guest",
                "auth_uid": uid_s,
                "auth_password": str(a["password"]),
                "release_version": "OB56",
                "client_version": str(a.get("client_version") or "1.135.3"),
                "client_version_code": str(a.get("client_version_code") or "2019121489"),
                "aes_ak": ak_val,
                "iv_i": iv_val,
                "server_time": st_val,
            }
            _existing_c = cache_get(uid_s)
            if not entry.get("access_token") and isinstance(_existing_c, dict) and _existing_c.get("access_token"):
                entry["access_token"] = _existing_c["access_token"]
            if entry.get("access_token"):
                cache_set(uid_s, entry)

        _prog(f"[LAUNCH] Launching {len(accounts)} ARAFATH BR Glory bot workers into lobby...")
        launched_acc_ids = []
        for i, a in enumerate(accounts):
            uid_s = str(a["uid"])
            acc_id_s = str(a.get("account_id") or uid_s)
            launched_acc_ids.append(acc_id_s)
            bot_state.register_account(
                uid=acc_id_s,
                nickname=str(a.get("name") or a.get("nickname") or f"ARAFATH_{uid_s[-4:]}"),
                region=region,
                level=int(a.get("level", 2) or 2),
                exp=int(a.get("exp", 48) or 48),
                likes=0,
                token=a.get("jwt_token") or a.get("token"),
                auth_uid=uid_s,
                group_id=gid,
                clan_id=str(clan_id),
            )
            bot_state.update_status(acc_id_s, "CONNECTING", 0)
            task = asyncio.create_task(br_engine.account_loop_guest(
                uid_s, a["password"],
                region_override=region, clan_override=clan_id,
                group_id=gid,
            ))
            bot_state.account_workers[uid_s] = task
            _prog(f"   [OK] Bot worker {i+1}/{len(accounts)} active (UID: {a['uid']})")

        asyncio.create_task(_verify_bots_in_guild(str(clan_id), region, launched_acc_ids, gid))
        bot_state.create_meta["stage_text"] = f"Group ready · {len(accounts)}/{count} bots live!"
        _prog(f"[READY] All {len(accounts)} OB56 ARAFATH GLORY bots active & matchmaking!")
        return accounts

    except Exception as e:
        _prog(f"[ERR] Error during squad creation: {e}")
        if not accounts:
            _refund_user_credits(owner_username, count)
        return []
    finally:
        bot_state.creating = False
        bot_state.create_meta["active"] = False


# ==================== WEB HANDLERS & ROUTING ====================
async def serve_index(request):
    for path in (os.path.join(TEMPLATES_DIR, "index.html"), os.path.join(CURRENT_DIR, "index.html")):
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return aiohttp.web.Response(text=f.read(), content_type="text/html")
    return aiohttp.web.Response(text="<h1>OB56 ARAFATH GLORY BOT</h1><p>index.html not found</p>", content_type="text/html")


async def api_ping(request):
    return aiohttp.web.json_response({"pong": True, "app": "OB56 ARAFATH GLORY BOT", "author": "Dev ARAFATH", "version": "OB56"})


def _resolve_weekly_baseline(ch: dict, cur_t: int, cur_w: int) -> int:
    if ch.get("weekly_baseline_locked"):
        init_w = int(ch.get("initial_weekly_glory") or 0)
        if init_w > 0:
            return init_w
    init_w = ch.get("initial_weekly_glory")
    if init_w is not None and int(init_w or 0) > 0:
        return int(init_w)
    init_t = int(ch.get("initial_total_glory") or 0)
    if cur_w <= 0:
        return 0
    if cur_t > 0 and cur_t == cur_w and 0 < init_t <= cur_w:
        return init_t
    if init_t > 0 and cur_t >= init_t:
        derived = cur_w - (cur_t - init_t)
        if derived > 0:
            return derived
    nz = [int(p.get("weekly_glory") or 0) for p in (ch.get("history") or []) if int(p.get("weekly_glory") or 0) > 0]
    if nz and nz[0] < cur_w:
        return nz[0]
    return 0


async def api_stats(request):
    accs = list(bot_state.accounts.values())
    online = sum(
        1 for a in accs
        if not a.get("is_paused")
        and any(k in str(a.get("status", "")).upper() for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING"))
    )
    active_matches = sum(int(a.get("active_matches", 0) or 0) for a in accs)
    uptime = max(1, int(time.time() - bot_state.start_time))
    uptime_h = max(0.016, uptime / 3600.0)
    clan_hist = _load_clan_history()
    teams_raw = load_all_team_files()
    clan_summaries = {}
    for cid in {str(t.get("clan_id") or "") for t in teams_raw if t.get("clan_id")}:
        ch = clan_hist.get(cid, {})
        latest = dict(_clan_info_cache.get(cid, {}).get("data") or ch.get("last_info") or {})
        if not latest:
            latest = {
                "clan_id": cid, "clan_name": f"Guild {cid}", "level": 1, "member_count": 0, "capacity": 55,
                "captain_uid": 0, "slogan": "", "total_glory": 0, "weekly_glory": 0,
                "initial_total_glory": 0, "initial_weekly_glory": 0, "weekly_baseline_locked": False,
                "total_gained": 0, "weekly_gained": 0, "history": [], "sync_ok": False, "updated_at": 0,
            }
        else:
            cur_t = int(latest.get("total_glory", 0) or 0)
            cur_w = int(latest.get("weekly_glory", 0) or 0)
            init_t = int(ch.get("initial_total_glory") or cur_t or 0)
            init_w = _resolve_weekly_baseline(ch, cur_t, cur_w)
            locked_w = bool(ch.get("weekly_baseline_locked"))
            latest["initial_total_glory"] = init_t
            latest["initial_weekly_glory"] = init_w
            latest["weekly_baseline_locked"] = locked_w
            latest["total_gained"] = max(0, cur_t - init_t) if init_t > 0 else 0
            latest["weekly_gained"] = max(0, cur_w - init_w) if (locked_w or init_w > 0 or (init_t > 0 and cur_t >= init_t)) else 0
            latest["history"] = ch.get("history", [])[-40:]
            latest["sync_ok"] = bool(latest.get("sync_ok", ch.get("last_sync_ok", False)))
            latest["updated_at"] = int(latest.get("updated_at") or ch.get("last_sync_at") or 0)
        clan_summaries[cid] = latest

    real_weekly_glory = sum(int(c.get("weekly_glory", 0) or 0) for c in clan_summaries.values())
    real_weekly_gained = sum(int(c.get("weekly_gained", 0) or 0) for c in clan_summaries.values())
    real_bots_glory = 0
    enriched_accs = []
    for a in accs:
        ac = dict(a)
        cid_a = str(ac.get("clan_id") or "")
        uid_a = str(ac.get("uid") or "")
        auid_a = str(ac.get("auth_uid") or "")
        mg_map = (clan_hist.get(cid_a, {}) or {}).get("member_glory", {})
        if not mg_map and cid_a in clan_summaries:
            mg_map = clan_summaries[cid_a].get("member_glory", {}) or {}
        if mg_map:
            b_glory = int(mg_map.get(uid_a) or mg_map.get(auid_a) or 0)
        else:
            b_glory = int(ac.get("clan_glory") or 0)
        ac["clan_glory"] = b_glory
        real_bots_glory += b_glory
        enriched_accs.append(ac)

    data = {
        "accounts": enriched_accs,
        "logs": bot_state.logs[-150:],
        "total_accounts": len(enriched_accs),
        "total_online": online,
        "total_matches": bot_state.total_matches,
        "total_matches_started": bot_state.matches_started,
        "total_active_matches": active_matches,
        "total_gained_exp": bot_state.total_exp_gained,
        "total_glory": real_weekly_glory if real_weekly_glory > 0 else real_bots_glory,
        "real_weekly_glory": real_weekly_glory,
        "real_weekly_gained": real_weekly_gained,
        "real_bots_glory": real_bots_glory,
        "uptime": uptime,
        "exp_per_hour": int(bot_state.total_exp_gained / uptime_h),
        "matches_per_hour": int(bot_state.matches_started / uptime_h),
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "create_progress": bot_state.create_progress[-30:],
        "team_size": sum(len(ts["peers"]) for ts in getattr(br_engine, "_team_states", {}).values()),
        "max_concurrent_matches": br_engine.MAX_CONCURRENT_MATCHES,
        "clans": clan_summaries,
    }
    return aiohttp.web.Response(
        text=json.dumps(data, default=str, ensure_ascii=False),
        content_type="application/json",
        charset="utf-8",
    )


async def api_state(request):
    return aiohttp.web.json_response({
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "create_progress": bot_state.create_progress[-40:],
        "accounts": list(bot_state.accounts.values()),
        "team_groups": list(getattr(br_engine, "_team_states", {}).keys()),
    })


async def api_progress(request):
    return aiohttp.web.json_response({
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "create_progress": bot_state.create_progress[-50:],
    })


async def api_logs_clear(request):
    bot_state.logs = []
    return aiohttp.web.json_response({"ok": True})


async def api_create_team(request):
    try:
        body = await request.json()
        region = str(body.get("region", "BD")).upper()
        clan_id = str(body.get("clan_id", "")).strip() or "3101807266"
        count = max(1, min(4, int(body.get("count", 4))))
        if bot_state.creating:
            return aiohttp.web.json_response({"ok": False, "error": "Creation already in progress"})
        asyncio.create_task(create_four_accounts(region, clan_id, count, "ARAFATH"))
        return aiohttp.web.json_response({"ok": True, "msg": f"Creating {count} ARAFATH bots for {region}..."})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


async def api_account_add(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        pwd = str(body.get("password", "")).strip()
        if not uid or not pwd:
            return aiohttp.web.json_response({"ok": False, "status": "error", "error": "UID and password required"}, status=400)
        if uid in bot_state.account_workers and not bot_state.account_workers[uid].done():
            return aiohttp.web.json_response({"ok": False, "status": "error", "error": "Account worker already running"}, status=400)
        task = asyncio.create_task(br_engine.account_loop_guest(uid, pwd))
        bot_state.account_workers[uid] = task
        return aiohttp.web.json_response({"ok": True, "status": "ok"})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "status": "error", "error": str(e)}, status=400)


async def api_account_delete(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        auth_uid = str(body.get("auth_uid", "")).strip()
        for k in {uid, auth_uid, bot_state.game_to_auth_id.get(uid), bot_state.auth_to_game_id.get(uid)}:
            if not k:
                continue
            try:
                br_engine.cancel_matches_for_uid(k)
            except Exception:
                pass
            if k in bot_state.account_workers:
                bot_state.account_workers[k].cancel()
                bot_state.account_workers.pop(k, None)
            bot_state.accounts.pop(k, None)
            cache_invalidate(k)
        return aiohttp.web.json_response({"ok": True, "status": "ok"})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "status": "error", "error": str(e)})


async def api_account_refresh(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        asyncio.create_task(br_engine.refresh_account_profile(bot_state._resolve_uid(uid)))
        return aiohttp.web.json_response({"ok": True, "status": "ok"})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "status": "error", "error": str(e)})


async def api_account_pause(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        new_state = bot_state.toggle_pause(uid)
        return aiohttp.web.json_response({"ok": True, "status": "ok", "is_paused": new_state})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "status": "error", "error": str(e)})


async def api_account_pause_all(request):
    try:
        accs = list(bot_state.accounts.keys())
        all_paused = all(bot_state.is_paused(u) for u in accs) if accs else False
        new_state = not all_paused
        for u in accs:
            bot_state.toggle_pause(u, new_state)
        return aiohttp.web.json_response({"ok": True, "status": "ok", "all_paused": new_state})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "status": "error", "error": str(e)})


async def api_account_restart(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        if not uid:
            return aiohttp.web.json_response({"ok": False, "error": "UID required"})
        resolved_key = bot_state._resolve_uid(uid)
        alt_auth = bot_state.game_to_auth_id.get(resolved_key) or uid
        for k in {uid, resolved_key, alt_auth}:
            if k in bot_state.account_workers:
                try:
                    bot_state.account_workers[k].cancel()
                except Exception:
                    pass
                bot_state.account_workers.pop(k, None)

        pwd = ""
        reg = None
        clan = None
        gid = "default"
        launch_uid = alt_auth
        for a in br_engine.load_accounts():
            if str(a.get("uid")) in (uid, alt_auth) or str(a.get("account_id")) in (uid, resolved_key):
                pwd = a.get("password", "")
                launch_uid = str(a.get("uid") or launch_uid)
                break
        if not pwd:
            for t in load_all_team_files():
                for a in t.get("accounts", []):
                    if str(a.get("uid")) in (uid, alt_auth) or str(a.get("account_id")) in (uid, resolved_key):
                        pwd = str(a.get("password", ""))
                        reg = t.get("region")
                        clan = t.get("clan_id")
                        gid = str(t.get("group_id") or t.get("clan_id") or "default")
                        launch_uid = str(a.get("uid") or launch_uid)
                        break
                if pwd:
                    break
        if not pwd:
            cred = bot_state.account_credentials.get(uid) or bot_state.account_credentials.get(resolved_key) or {}
            pwd = str(cred.get("auth_password") or cred.get("password") or "")
            launch_uid = str(cred.get("auth_uid") or cred.get("uid") or launch_uid)
            reg = reg or cred.get("region")
        if pwd:
            task = asyncio.create_task(br_engine.account_loop_guest(
                launch_uid, pwd, region_override=reg, clan_override=clan, group_id=gid
            ))
            bot_state.account_workers[launch_uid] = task
            bot_state.update_status(resolved_key, "CONNECTING", 0)
            bot_state.log(f"[RESTART] Restarted bot worker for UID {launch_uid}", "info")
            return aiohttp.web.json_response({"ok": True, "message": f"Worker restarted for {launch_uid}"})
        return aiohttp.web.json_response({"ok": False, "error": "Account not found"})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


# ==================== USER AUTH APIS ====================
async def api_register(request):
    body = await request.json()
    u = str(body.get("username", "")).strip().lower()
    p = str(body.get("password", "")).strip()
    if len(u) < 3 or not re.fullmatch(r"[a-z0-9_]+", u) or u in ("admin", "__owner__", "__admin__"):
        return aiohttp.web.json_response({"ok": False, "error": "Invalid username (min 3 alphanumeric chars)"})
    if len(p) < 4:
        return aiohttp.web.json_response({"ok": False, "error": "Password must be at least 4 characters"})
    with _DATA_LOCK:
        users = load_users()
        if u in users:
            return aiohttp.web.json_response({"ok": False, "error": "Username already exists"})
        users[u] = {
            "password": _hash_password(p),
            "is_admin": False,
            "credits": 20,
            "guilds": [],
            "created": time.time(),
        }
        save_users(users)
    return aiohttp.web.json_response({"ok": True})


async def api_login(request):
    body = await request.json()
    u = str(body.get("username", "")).strip().lower()
    p = str(body.get("password", "")).strip()
    users = load_users()
    user_rec = users.get(u)
    if not user_rec or user_rec.get("password") != _hash_password(p):
        return aiohttp.web.json_response({"ok": False, "error": "Invalid credentials"})
    tok = _make_session_token()
    is_adm = bool(user_rec.get("is_admin", False))
    _sessions[tok] = {"username": u, "is_admin": is_adm, "is_owner": False, "role": "admin" if is_adm else "user"}
    resp = aiohttp.web.json_response({"ok": True, "is_admin": is_adm})
    resp.set_cookie("session", tok, max_age=86400 * 7, httponly=True, samesite="Lax")
    return resp


async def api_logout(request):
    tok = request.cookies.get("session")
    if tok and tok in _sessions:
        del _sessions[tok]
    resp = aiohttp.web.json_response({"ok": True})
    resp.del_cookie("session")
    return resp


async def api_me(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not authenticated"})
    uname = s["username"]
    if uname in ("__owner__", "__admin__"):
        return aiohttp.web.json_response({
            "ok": True,
            "username": uname,
            "is_admin": True,
            "is_owner": bool(s.get("is_owner", False)),
            "role": s.get("role", "owner" if s.get("is_owner") else "admin"),
            "credits": 999999,
            "guilds": [],
        })
    users = load_users()
    user_rec = users.get(uname, {})
    return aiohttp.web.json_response({
        "ok": True,
        "username": uname,
        "is_admin": s.get("is_admin", False),
        "is_owner": s.get("is_owner", False),
        "role": s.get("role", "admin" if s.get("is_admin") else "user"),
        "credits": user_rec.get("credits", 0),
        "guilds": user_rec.get("guilds", []),
    })


async def api_redeem(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    body = await request.json()
    code = str(body.get("code", "")).strip().upper()
    with _DATA_LOCK:
        coupons = load_coupons()
        if code not in coupons or coupons[code].get("used_by"):
            return aiohttp.web.json_response({"ok": False, "error": "Invalid or expired coupon"})
        credits = coupons[code].get("credits", 0)
        coupons[code]["used_by"] = s["username"]
        coupons[code]["used_at"] = time.time()
        save_coupons(coupons)
        users = load_users()
        if s["username"] in users:
            users[s["username"]]["credits"] = users[s["username"]].get("credits", 0) + credits
            save_users(users)
            bal = users[s["username"]]["credits"]
        else:
            bal = 999999
    return aiohttp.web.json_response({"ok": True, "credits_added": credits, "new_balance": bal})


async def api_start_guild(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    body = await request.json()
    guild_id = str(body.get("clan_id") or body.get("guild_id", "")).strip()
    count = max(1, min(4, int(body.get("count", 4))))
    region = str(body.get("region", "BD")).upper()
    if not guild_id:
        return aiohttp.web.json_response({"ok": False, "error": "Guild / Clan ID is required"})
    if bot_state.creating:
        return aiohttp.web.json_response({"ok": False, "error": "Another squad launch is already in progress. Wait a moment and retry."})

    if s["username"] in ("__owner__", "__admin__"):
        asyncio.create_task(create_four_accounts(region, guild_id, count, "ARAFATH", owner_username=s["username"]))
        return aiohttp.web.json_response({"ok": True, "credits_left": 999999})

    with _DATA_LOCK:
        users = load_users()
        u = users.get(s["username"])
        if not u or u.get("credits", 0) < count:
            return aiohttp.web.json_response({"ok": False, "error": f"Insufficient credits (Need {count}, Have {u.get('credits', 0) if u else 0})"})
        u["credits"] -= count
        u.setdefault("guilds", []).append({
            "guild_id": guild_id,
            "clan_id": guild_id,
            "count": count,
            "region": region,
            "at": time.time(),
        })
        save_users(users)
        credits_left = u["credits"]
    asyncio.create_task(create_four_accounts(region, guild_id, count, "ARAFATH", owner_username=s["username"]))
    return aiohttp.web.json_response({"ok": True, "credits_left": credits_left})


async def api_teams(request):
    teams = load_all_team_files()
    hist = _load_clan_history()
    now = time.time()
    first_sync_clans = set()
    stale_clans = set()
    for t in teams:
        cid = str(t.get("clan_id") or "")
        reg = str(t.get("region") or "BD").upper()
        if not cid:
            continue
        cached_c = _clan_info_cache.get(cid)
        ch_rec_pre = hist.get(cid, {})
        if not cached_c or not ch_rec_pre.get("last_sync_ok"):
            first_sync_clans.add((cid, reg))
        elif (now - cached_c.get("ts", 0)) >= _CLAN_CACHE_TTL:
            stale_clans.add((cid, reg))

    if first_sync_clans:
        try:
            await asyncio.wait_for(
                asyncio.gather(*(fetch_clan_info_live(c, region=r) for c, r in first_sync_clans), return_exceptions=True),
                timeout=5.0,
            )
            hist = _load_clan_history()
            now = time.time()
        except Exception:
            pass

    enriched = []
    for t in teams:
        t_copy = dict(t)
        cid = str(t.get("clan_id") or "")
        reg = str(t.get("region") or "BD").upper()
        cached_c = _clan_info_cache.get(cid)
        c_data = dict((cached_c or {}).get("data") or hist.get(cid, {}).get("last_info") or {})
        ch_rec = hist.get(cid, {})
        member_glory_map = ch_rec.get("member_glory", {})
        init_member_glory_map = ch_rec.get("initial_member_glory", {})

        bots_live = []
        active_list = []
        played_list = []
        total_exp_gained = 0
        group_member_glory = 0
        group_member_gained = 0
        alive = 0
        for a in t.get("accounts", []):
            auid = str(a.get("uid", ""))
            gid = str(a.get("account_id", "") or auid)
            live = bot_state.get_account(auid) or bot_state.get_account(gid)
            st = str(live.get("status") or "CONNECTING").upper()
            paused = bool(live.get("is_paused") or st == "PAUSED")
            am = int(live.get("active_matches", 0) or 0)
            mp = int(live.get("matches_played", live.get("matches", 0)) or 0)
            gx = int(live.get("gained_exp", 0) or 0)
            in_guild = (gid in member_glory_map) or (auid in member_glory_map)
            mg = int(member_glory_map.get(gid) or member_glory_map.get(auid) or 0)
            img = int(init_member_glory_map.get(gid) or init_member_glory_map.get(auid) or 0)
            mg_gain = max(0, mg - img) if img > 0 else mg
            group_member_glory += mg
            group_member_gained += mg_gain
            if not paused and any(k in st for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING")):
                alive += 1
            active_list.append(am)
            played_list.append(mp)
            total_exp_gained += gx
            bots_live.append({
                "uid": str(live.get("uid") or gid),
                "auth_uid": auid,
                "nickname": live.get("nickname") or a.get("nickname") or f"ARAFATH_{auid[-4:]}",
                "status": st,
                "is_paused": paused,
                "active_matches": am,
                "matches_played": mp,
                "level": int(live.get("level") or a.get("level") or 2),
                "exp": int(live.get("exp") or a.get("exp") or 48),
                "gained_exp": gx,
                "clan_glory": mg,
                "gained_glory": mg_gain,
                "in_guild": in_guild,
                "last_match_time": live.get("last_match_time") or "Ready",
            })

        active_matches = max(active_list) if active_list else 0
        matches_played = max(played_list) if played_list else 0
        cur_t = int(c_data.get("total_glory", 0) or 0)
        cur_w = int(c_data.get("weekly_glory", 0) or 0)
        init_t = int(ch_rec.get("initial_total_glory") or cur_t or 0)
        init_w = _resolve_weekly_baseline(ch_rec, cur_t, cur_w)
        locked_w = bool(ch_rec.get("weekly_baseline_locked"))
        c_summary = {
            "clan_id": cid,
            "clan_name": c_data.get("clan_name") or f"Guild {cid}",
            "level": int(c_data.get("level", 1) or 1),
            "slogan": str(c_data.get("slogan") or ""),
            "captain_uid": int(c_data.get("captain_uid", 0) or 0),
            "member_count": int(c_data.get("member_count", 0) or 0),
            "capacity": int(c_data.get("capacity", 55) or 55),
            "region": str(c_data.get("region") or reg),
            "total_glory": cur_t,
            "weekly_glory": cur_w,
            "initial_total_glory": init_t,
            "initial_weekly_glory": init_w,
            "weekly_baseline_locked": locked_w,
            "total_gained": max(0, cur_t - init_t) if init_t > 0 else 0,
            "weekly_gained": max(0, cur_w - init_w) if (locked_w or init_w > 0 or (init_t > 0 and cur_t >= init_t)) else 0,
            "history": ch_rec.get("history", [])[-40:],
            "sync_ok": bool(c_data.get("sync_ok", ch_rec.get("last_sync_ok", False))),
            "updated_at": int(c_data.get("updated_at") or ch_rec.get("last_sync_at") or 0),
        }

        squad_gid = str(t.get("group_id") or cid or "default")
        matched_cnt = sum(1 for b in bots_live if b.get("in_guild"))
        t_copy["group_id"] = squad_gid
        t_copy["clan_name"] = c_summary["clan_name"]
        t_copy["clan_info"] = c_summary
        t_copy["group_glory"] = group_member_glory
        t_copy["group_glory_gained"] = group_member_gained
        t_copy["guild_members_matched"] = matched_cnt
        t_copy["bots_live"] = bots_live
        t_copy["alive_bots"] = alive
        t_copy["active_matches"] = active_matches
        t_copy["matches_played"] = matches_played
        t_copy["total_gained_exp"] = total_exp_gained
        t_copy["uptime_seconds"] = max(1, int(now - max(float(t.get("created_at") or bot_state.start_time), bot_state.start_time)))
        enriched.append(t_copy)

    for cid, reg in stale_clans:
        try:
            asyncio.create_task(fetch_clan_info_live(cid, region=reg))
        except Exception:
            pass
    return aiohttp.web.json_response({"ok": True, "teams": enriched, "max_concurrent_matches": br_engine.MAX_CONCURRENT_MATCHES})


async def api_team_delete(request):
    body = await request.json()
    group_id = str(body.get("group_id") or "").strip()
    clan_id = str(body.get("clan_id") or "").strip()
    if not group_id and not clan_id:
        return aiohttp.web.json_response({"ok": False, "error": "group_id or clan_id required"})
    paths = []
    if os.path.exists(TEAMS_DIR):
        for fname in os.listdir(TEAMS_DIR):
            if fname.startswith("group_") and fname.endswith(".json"):
                fp = os.path.join(TEAMS_DIR, fname)
                try:
                    with open(fp, "r", encoding="utf-8") as f:
                        d = json.load(f)
                    tgid = str(d.get("group_id") or d.get("clan_id") or "")
                    tcid = str(d.get("clan_id") or "")
                    if group_id:
                        if tgid == group_id or fname == f"group_{group_id}.json":
                            paths.append(fp)
                    elif clan_id and tcid == clan_id:
                        paths.append(fp)
                except Exception:
                    pass
    for path in paths:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                del_gid = str(d.get("group_id") or "")
                if del_gid:
                    _team_states.pop(del_gid, None)
                    try:
                        br_engine._team_states.pop(del_gid, None)
                    except Exception:
                        pass
                for a in d.get("accounts", []):
                    u = str(a.get("uid", ""))
                    aid = str(a.get("account_id", ""))
                    for k in {u, aid, bot_state.auth_to_game_id.get(u), bot_state.game_to_auth_id.get(aid)}:
                        if not k:
                            continue
                        try:
                            br_engine.cancel_matches_for_uid(k)
                        except Exception:
                            pass
                        if k in bot_state.account_workers:
                            try:
                                bot_state.account_workers[k].cancel()
                            except Exception:
                                pass
                            bot_state.account_workers.pop(k, None)
                        bot_state.accounts.pop(k, None)
                os.remove(path)
                _invalidate_teams_memo()
            except Exception:
                pass
    return aiohttp.web.json_response({"ok": True, "deleted": len(paths)})


def _restart_team_accounts(t: dict) -> int:
    reg = str(t.get("region") or "BD").upper()
    clan = str(t.get("clan_id") or "")
    gid = str(t.get("group_id") or clan or "default")
    try:
        br_engine.reset_team_search_state(gid)
        br_engine.set_group_expected_bots(gid, len(t.get("accounts", [])))
    except Exception:
        pass
    affected = 0
    for a in t.get("accounts", []):
        u = str(a.get("uid") or "")
        aid = str(a.get("account_id") or "")
        pwd = str(a.get("password") or "")
        resolved = bot_state._resolve_uid(u or aid)
        for k in {u, aid, resolved, bot_state.game_to_auth_id.get(resolved)}:
            if not k:
                continue
            try:
                br_engine.cancel_matches_for_uid(k)
            except Exception:
                pass
            if k in bot_state.account_workers:
                try:
                    bot_state.account_workers[k].cancel()
                except Exception:
                    pass
                bot_state.account_workers.pop(k, None)
        if u and pwd:
            task = asyncio.create_task(br_engine.account_loop_guest(
                u, pwd, region_override=reg, clan_override=clan, group_id=gid
            ))
            bot_state.account_workers[u] = task
            bot_state.update_status(resolved, "CONNECTING", 0)
            affected += 1
    bot_state.log(f"[SQUAD] Restarted squad #{gid} ({affected} bots)", "info")
    return affected


async def api_team_action(request):
    try:
        body = await request.json()
        group_id = str(body.get("group_id") or "").strip()
        clan_id = str(body.get("clan_id") or "").strip()
        action = str(body.get("action") or "").strip().lower()
        if action not in ("pause", "resume", "toggle_pause", "restart"):
            return aiohttp.web.json_response({"ok": False, "error": "Invalid action"})
        target_teams = []
        for t in load_all_team_files():
            tgid = str(t.get("group_id") or t.get("clan_id") or "")
            tcid = str(t.get("clan_id") or "")
            if group_id and tgid == group_id:
                target_teams.append(t)
            elif not group_id and clan_id and tcid == clan_id:
                target_teams.append(t)
        if not target_teams:
            return aiohttp.web.json_response({"ok": False, "error": "Squad not found"})

        affected = 0
        for t in target_teams:
            accs = t.get("accounts", [])
            if action in ("pause", "resume", "toggle_pause"):
                if action == "toggle_pause":
                    all_paused = all(
                        bot_state.is_paused(str(a.get("uid") or a.get("account_id") or ""))
                        for a in accs
                    ) if accs else False
                    new_state = not all_paused
                else:
                    new_state = (action == "pause")
                for a in accs:
                    u = str(a.get("uid") or a.get("account_id") or "")
                    if u:
                        bot_state.toggle_pause(u, new_state)
                        affected += 1
                if not new_state:
                    try:
                        tgid = str(t.get("group_id") or t.get("clan_id") or "default")
                        br_engine.reset_team_search_state(tgid)
                    except Exception:
                        pass
            elif action == "restart":
                affected += _restart_team_accounts(t)
        return aiohttp.web.json_response({"ok": True, "affected": affected})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


# ==================== ADDITIONAL USER & CLAN APIS ====================
async def api_change_password(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    body = await request.json()
    old_pw = str(body.get("old_password", "")).strip()
    new_pw = str(body.get("new_password", "")).strip()
    if not old_pw or not new_pw:
        return aiohttp.web.json_response({"ok": False, "error": "Password required"})
    if len(new_pw) < 4:
        return aiohttp.web.json_response({"ok": False, "error": "New password too short (min 4)"})
    with _DATA_LOCK:
        users = load_users()
        u = users.get(s["username"])
        if not u or u.get("password") != _hash_password(old_pw):
            return aiohttp.web.json_response({"ok": False, "error": "Incorrect current password"})
        u["password"] = _hash_password(new_pw)
        users[s["username"]] = u
        save_users(users)
    return aiohttp.web.json_response({"ok": True})


async def api_squad_info(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    clan_id = str(request.rel_url.query.get("clan_id", "")).strip()
    group_id = str(request.rel_url.query.get("group_id", "")).strip()
    if not clan_id and not group_id:
        return aiohttp.web.json_response({"ok": False, "error": "clan_id or group_id is required"})
    bots = []
    token_cache = _load_token_cache()
    for t in load_all_team_files():
        tgid = str(t.get("group_id") or t.get("clan_id") or "")
        tcid = str(t.get("clan_id") or "")
        if group_id:
            if tgid != group_id:
                continue
        elif clan_id and tcid != clan_id:
            continue
        for a in t.get("accounts", []):
            auth_uid = str(a.get("uid", "")).strip()
            account_id = str(a.get("account_id", "")).strip()
            acc_info = bot_state.get_account(auth_uid) or bot_state.get_account(account_id)
            token = acc_info.get("token") or (token_cache.get(auth_uid) or {}).get("token") or a.get("jwt_token") or a.get("token") or ""
            nickname = acc_info.get("nickname") or a.get("nickname") or f"ARAFATH_{auth_uid[-4:]}"
            bots.append({
                "nickname": nickname,
                "account_id": account_id or auth_uid,
                "auth_uid": auth_uid,
                "password": str(a.get("password", "")),
                "token": token,
                "level": int(acc_info.get("level") or a.get("level") or 2),
                "region": str(acc_info.get("region") or t.get("region") or "BD"),
            })
    return aiohttp.web.json_response({"ok": True, "clan_id": clan_id, "group_id": group_id, "bots": bots})


async def api_history(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    users = load_users()
    u = users.get(s["username"], {})
    guilds = list(u.get("guilds", []))
    guilds.sort(key=lambda g: g.get("at", 0), reverse=True)
    all_teams = load_all_team_files()
    for g in guilds:
        gid = str(g.get("clan_id") or g.get("guild_id", ""))
        g["current_bots"] = sum(len(t["accounts"]) for t in all_teams if str(t["clan_id"]) == gid)
    return aiohttp.web.json_response({"ok": True, "history": guilds})


async def api_notices(request):
    return aiohttp.web.json_response({
        "ok": True,
        "notices": [n for n in load_notices() if n.get("active", True)],
    })


_clan_info_cache: Dict[str, dict] = {}
_CLAN_CACHE_TTL = 8.0
_clan_match_refresh_ts: Dict[str, float] = {}
_CLAN_MATCH_REFRESH_COOLDOWN = 12.0
_clan_history_memo: Optional[dict] = None
_clan_history_memo_time: float = 0.0
_CLAN_HISTORY_MEMO_TTL = 5.0


async def _fast_refresh_clan_for_uid(uid: str):
    try:
        acc = bot_state.get_account(uid)
        cid = str(acc.get("clan_id") or "")
        reg = str(acc.get("region") or "BD").upper()
        if cid and cid.isdigit():
            now = time.time()
            if now - _clan_match_refresh_ts.get(cid, 0.0) < _CLAN_MATCH_REFRESH_COOLDOWN:
                return
            _clan_match_refresh_ts[cid] = now
            await fetch_clan_info_live(cid, region=reg, force=True)
    except Exception:
        pass


bot_state.on_match_complete_cb = _fast_refresh_clan_for_uid


def _load_clan_history() -> dict:
    global _clan_history_memo, _clan_history_memo_time
    with _CLAN_HIST_LOCK:
        now = time.time()
        if _clan_history_memo is not None and (now - _clan_history_memo_time) < _CLAN_HISTORY_MEMO_TTL:
            return _clan_history_memo
        if os.path.exists(CLAN_HISTORY_FILE):
            try:
                with open(CLAN_HISTORY_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        _clan_history_memo = d
                        _clan_history_memo_time = now
                        return d
            except Exception:
                pass
        return {}


def _save_clan_history(data: dict) -> None:
    global _clan_history_memo, _clan_history_memo_time
    with _CLAN_HIST_LOCK:
        _clan_history_memo = data
        _clan_history_memo_time = time.time()
        try:
            tmp = CLAN_HISTORY_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, separators=(",", ":"))
            os.replace(tmp, CLAN_HISTORY_FILE)
        except Exception:
            pass


def _jwt_is_fresh(tok: str, server_time: Any = None, cached_at: Any = None) -> Tuple[bool, str]:
    try:
        parts = str(tok).split(".")
        if len(parts) < 2:
            return False, ""
        p = parts[1] + "=" * ((4 - len(parts[1]) % 4) % 4)
        claims = json.loads(base64.urlsafe_b64decode(p))
        exp = float(claims.get("exp") or 0)
        jreg = str(claims.get("lock_region") or claims.get("noti_region") or "").upper()
        try:
            st = float(server_time or 0)
            ca = float(cached_at or 0)
            if exp and st > 0 and ca > 0:
                est_server_now = st + max(0.0, time.time() - ca)
                if exp < est_server_now + 15:
                    return False, jreg
        except Exception:
            pass
        return True, jreg
    except Exception:
        return True, ""


def _pick_clan_auth_candidates(region: str = "BD") -> List[Tuple[str, str, int]]:
    reg = str(region or "BD").upper()
    default_url = _default_client_url(reg)
    raw_items = []
    for prio, src in enumerate((
        list(bot_state.account_credentials.values()),
        list(bot_state.accounts.values()),
        list(_load_token_cache().values()),
    )):
        for item in src:
            if isinstance(item, dict):
                tok = item.get("token") or item.get("jwt_token")
                if tok:
                    raw_items.append((
                        prio,
                        str(tok),
                        str(item.get("region") or "").upper(),
                        str(item.get("server_url") or ""),
                        item.get("server_time"),
                        item.get("cached_at") or item.get("updated_at"),
                    ))
    for t in load_all_team_files():
        treg = str(t.get("region") or "").upper()
        tcat = t.get("created_at")
        for a in t.get("accounts", []):
            tok = a.get("jwt_token") or a.get("token")
            if tok:
                raw_items.append((3, str(tok), treg, str(a.get("server_url") or ""), a.get("server_time"), tcat))

    same_region = []
    fallback = []
    seen = set()
    for _prio, tok, ireg, isrv, st, ca in raw_items:
        ok, jreg = _jwt_is_fresh(tok, server_time=st, cached_at=ca)
        eff_reg = jreg or ireg or reg
        eff_url = _normalize_server_url(isrv or _default_client_url(eff_reg), eff_reg)
        key = (tok, eff_url)
        if key in seen:
            continue
        seen.add(key)
        entry = (tok, _normalize_server_url(isrv or default_url, reg) if eff_reg == reg else eff_url, int(st) if st and str(st).isdigit() else 0)
        if ok and eff_reg == reg:
            same_region.append(entry)
        else:
            fallback.append(entry)
    return same_region + fallback


def _extract_guild_main_info(raw_bytes: bytes, cid: str, default_region: str) -> Optional[Tuple[Dict[str, Any], Dict[str, int]]]:
    if not raw_bytes or len(raw_bytes) < 10:
        return None
    for off in (0, 64, 48, 32, 16):
        if len(raw_bytes) <= off + 6:
            continue
        chunk = raw_bytes[off:]
        try:
            resp_pb = infoClan_pb2.GuildInfoResponse()
            resp_pb.ParseFromString(chunk)
            gi = resp_pb.guildInfo
            if gi and (gi.clanName or gi.clanId):
                info = {
                    "clan_id": str(gi.clanId or cid),
                    "clan_name": str(gi.clanName or f"Guild {cid}"),
                    "captain_uid": int(gi.captainUid or 0),
                    "level": int(gi.clanLevel or 1),
                    "capacity": int(gi.capacity or 55),
                    "member_count": int(gi.memberNum or 0),
                    "slogan": str(gi.slogan or gi.description or ""),
                    "region": str(gi.region or default_region or "BD"),
                    "honor_points": int(gi.honorPoints or 0),
                    "total_glory": int(gi.totalActivity or 0),
                    "weekly_glory": int(gi.weeklyActivity or 0),
                    "next_reward_at": int(resp_pb.nextRewardAt or 0),
                }
                m_map: Dict[str, int] = {}
                for m in getattr(resp_pb, "members", []) or []:
                    muid = str(getattr(m.basicInfo, "uid", 0) or 0)
                    if muid and muid != "0":
                        m_map[muid] = int(getattr(m, "weeklyActivity", 0) or getattr(m, "contribution", 0) or getattr(m, "totalActivity", 0) or 0)
                return info, m_map
        except Exception:
            pass
    return None


async def fetch_clan_info_live(clan_id: str, region: str = "BD", force: bool = False) -> dict:
    cid = str(clan_id or "").strip()
    if not cid or not cid.isdigit():
        return {"ok": False, "clan_id": cid, "clan_name": f"Guild {cid}"}

    now = time.time()
    cached = _clan_info_cache.get(cid)
    if not force and cached and (now - cached.get("ts", 0)) < _CLAN_CACHE_TTL:
        return cached["data"]

    hist = _load_clan_history()
    ch = hist.setdefault(cid, {
        "initial_total_glory": None,
        "initial_weekly_glory": None,
        "started_at": now,
        "history": [],
        "last_info": {},
    })

    info_res: Dict[str, Any] = {}
    member_glory_map: Dict[str, int] = {}
    sync_ok = False
    cands = _pick_clan_auth_candidates(region)
    if cands:
        try:
            req_msg = infoClan_pb2.GuildReq()
            req_msg.guildId = int(cid)
            req_msg.garena = 1
            payload = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(req_msg.SerializeToString(), AES.block_size))
            hc = _get_app_http_client()
            for tok, base_url, srv_t in cands[:4]:
                _cl_host = base_url.replace("https://", "").replace("http://", "").split("/")[0]
                hdrs = {
                    "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
                    "Accept": "*/*",
                    "Accept-Encoding": "deflate, gzip",
                    "Authorization": f"Bearer {tok}",
                    "Content-Type": "application/x-www-form-urlencoded",
                    "X-GA": "v1 1",
                    "X-GA-SV": str(srv_t if srv_t > 0 else int(now)),
                    "ReleaseVersion": "OB56",
                    "X-Unity-Version": "2018.4.12f1",
                    "Host": _cl_host,
                }
                try:
                    r = await hc.post(f"{base_url}/GetClanMainPageInfo", headers=hdrs, content=payload)
                except Exception:
                    r = None
                try:
                    if r is not None and r.status_code == 200 and r.content and len(r.content) >= 10:
                        parsed = _extract_guild_main_info(r.content, cid, region)
                        if parsed:
                            info_res, m_map = parsed
                            member_glory_map.update(m_map)
                            sync_ok = True
                    try:
                        rm = await hc.post(f"{base_url}/GetClanMembers", headers=hdrs, content=payload)
                        if rm.status_code == 200 and rm.content and len(rm.content) >= 6:
                            extracted = _extract_member_glory(rm.content)
                            if extracted:
                                member_glory_map.update(extracted)
                                sync_ok = True
                    except Exception:
                        pass
                    if sync_ok:
                        break
                except Exception:
                    continue
        except Exception:
            pass

    if sync_ok:
        ch["last_sync_ok"] = True
        ch["last_sync_at"] = int(now)

    if not info_res:
        info_res = dict(ch.get("last_info") or {})
        info_res.setdefault("clan_id", cid)
        info_res.setdefault("clan_name", f"Guild {cid}")
        info_res.setdefault("captain_uid", 0)
        info_res.setdefault("level", 1)
        info_res.setdefault("capacity", 55)
        info_res.setdefault("member_count", 0)
        info_res.setdefault("slogan", "")
        info_res.setdefault("region", str(region or "BD").upper())
        info_res.setdefault("honor_points", 0)
        info_res.setdefault("total_glory", 0)
        info_res.setdefault("weekly_glory", 0)
        info_res.setdefault("next_reward_at", 0)

    cur_t = int(info_res.get("total_glory", 0) or 0)
    cur_w = int(info_res.get("weekly_glory", 0) or 0)

    if sync_ok and (cur_t > 0 or cur_w > 0):
        if (not ch.get("initial_total_glory")) and cur_t > 0:
            ch["initial_total_glory"] = cur_t
        prev_init_w = int(ch.get("initial_weekly_glory") or 0)
        if not ch.get("weekly_baseline_locked"):
            ch["initial_weekly_glory"] = _resolve_weekly_baseline(ch, cur_t, cur_w)
            ch["weekly_baseline_locked"] = True
        elif cur_w > 0 and prev_init_w > 0 and cur_w < prev_init_w:
            ch["initial_weekly_glory"] = cur_w

    init_t = int(ch.get("initial_total_glory") or 0)
    init_w = _resolve_weekly_baseline(ch, cur_t, cur_w)
    locked_w = bool(ch.get("weekly_baseline_locked"))
    total_gained = max(0, cur_t - init_t) if init_t > 0 else 0
    weekly_gained = max(0, cur_w - init_w) if (locked_w or init_w > 0 or (init_t > 0 and cur_t >= init_t)) else 0

    pts = list(ch.get("history") or [])
    last_pt = pts[-1] if pts else None
    should_append = (sync_ok or cur_t > 0 or cur_w > 0) and (
        last_pt is None
        or (now - float(last_pt.get("t", 0))) >= 45
        or last_pt.get("weekly_glory") != cur_w
        or last_pt.get("total_glory") != cur_t
    )
    if should_append:
        pts.append({
            "t": int(now),
            "time": datetime.now().strftime("%H:%M"),
            "total_glory": cur_t,
            "weekly_glory": cur_w,
            "weekly_gained": weekly_gained,
            "total_gained": total_gained,
        })
        if len(pts) > 40:
            pts = pts[-40:]
    ch["history"] = pts
    prev_li = ch.get("last_info") or {}
    if sync_ok or not prev_li or (cur_t > 0 or cur_w > 0):
        ch["last_info"] = info_res
    if member_glory_map:
        ch["member_glory"] = member_glory_map
        init_mg = ch.setdefault("initial_member_glory", {})
        for muid, mval in member_glory_map.items():
            if muid not in init_mg or (mval > 0 and init_mg.get(muid, 0) == 0):
                init_mg[muid] = int(mval)
    hist[cid] = ch
    _save_clan_history(hist)

    out = {
        "ok": True,
        **info_res,
        "initial_total_glory": init_t,
        "initial_weekly_glory": init_w,
        "weekly_baseline_locked": locked_w,
        "total_gained": total_gained,
        "weekly_gained": weekly_gained,
        "history": pts,
        "member_glory": ch.get("member_glory", {}),
        "sync_ok": bool(sync_ok or ch.get("last_sync_ok", False)),
        "updated_at": int(ch.get("last_sync_at") or 0),
    }
    _clan_info_cache[cid] = {"ts": now if sync_ok else (now - _CLAN_CACHE_TTL + 2.0), "data": out}
    return out


async def api_clan_info(request):
    clan_id = str(request.rel_url.query.get("clan_id", "")).strip()
    region = str(request.rel_url.query.get("region", "BD")).strip() or "BD"
    force = request.rel_url.query.get("refresh") in ("1", "true", "yes")
    return aiohttp.web.json_response(await fetch_clan_info_live(clan_id, region=region, force=force))


async def api_clan_reset_baseline(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    cid = str(body.get("clan_id") or "").strip()
    region = str(body.get("region") or "BD").strip() or "BD"
    if not cid or not cid.isdigit():
        return aiohttp.web.json_response({"ok": False, "error": "Invalid clan_id"})
    live = await fetch_clan_info_live(cid, region=region, force=True)
    hist = _load_clan_history()
    ch = hist.get(cid, {})
    cur_t = int(live.get("total_glory") or (ch.get("last_info") or {}).get("total_glory") or 0)
    cur_w = int(live.get("weekly_glory") or (ch.get("last_info") or {}).get("weekly_glory") or 0)
    ch["initial_total_glory"] = cur_t
    ch["initial_weekly_glory"] = cur_w
    ch["weekly_baseline_locked"] = True
    ch["started_at"] = time.time()
    ch["initial_member_glory"] = {k: int(v) for k, v in (ch.get("member_glory") or {}).items()}
    hist[cid] = ch
    _save_clan_history(hist)
    _clan_info_cache.pop(cid, None)
    return aiohttp.web.json_response(await fetch_clan_info_live(cid, region=region, force=False))


# ==================== ADMIN & OWNER PANEL APIS ====================
async def api_admin_login(request):
    try:
        body = await request.json()
        pw = str(body.get("password", ""))
        if pw == OWNER_PASSWORD:
            uname, role, is_owner = "__owner__", "owner", True
        elif pw == ADMIN_PASSWORD:
            uname, role, is_owner = "__admin__", "admin", False
        else:
            return aiohttp.web.json_response({"ok": False, "error": "Incorrect owner/admin password"})
        token = _make_session_token()
        _sessions[token] = {"username": uname, "is_admin": True, "is_owner": is_owner, "role": role, "created": time.time()}
        resp = aiohttp.web.json_response({"ok": True, "role": role, "is_owner": is_owner})
        resp.set_cookie("session", token, max_age=86400, httponly=True, samesite="Lax")
        return resp
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


async def api_admin_create_coupon(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    credits = max(1, int(body.get("credits", 1)))
    count = max(1, min(20, int(body.get("count", 1))))
    with _DATA_LOCK:
        coupons = load_coupons()
        codes = []
        now_t = time.time()
        for _ in range(count):
            code = "ARAFATH-" + secrets.token_hex(4).upper()
            coupons[code] = {"credits": credits, "created": now_t, "used_by": None}
            codes.append(code)
        save_coupons(coupons)
    return aiohttp.web.json_response({"ok": True, "code": codes[0], "codes": codes, "credits": credits, "count": len(codes)})


async def api_admin_coupons(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    out = [{"code": k, **v} for k, v in load_coupons().items()]
    out.sort(key=lambda x: x.get("created", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "coupons": out})


async def api_admin_users(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    out = [
        {"username": k, "credits": v.get("credits", 0), "guilds": v.get("guilds", []), "created": v.get("created", 0)}
        for k, v in load_users().items()
    ]
    out.sort(key=lambda x: x.get("created", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "users": out})


async def api_admin_add_credits(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    username = str(body.get("username", "")).strip().lower()
    amount = int(body.get("amount", 0))
    with _DATA_LOCK:
        users = load_users()
        if username not in users:
            return aiohttp.web.json_response({"ok": False, "error": "User not found"})
        users[username]["credits"] = users[username].get("credits", 0) + amount
        save_users(users)
        new_bal = users[username]["credits"]
    return aiohttp.web.json_response({"ok": True, "new_balance": new_bal})


async def api_admin_notices(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    return aiohttp.web.json_response({"ok": True, "notices": load_notices()})


async def api_admin_notice_create(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    title = str(body.get("title", "")).strip()
    msg = str(body.get("message", "")).strip()
    if not title or not msg:
        return aiohttp.web.json_response({"ok": False, "error": "Title and message required"})
    with _DATA_LOCK:
        notices = load_notices()
        notices.append({"id": secrets.token_hex(6), "title": title, "message": msg, "active": True, "created": time.time()})
        save_notices(notices)
    return aiohttp.web.json_response({"ok": True})


async def api_admin_notice_dismiss(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    nid = str(body.get("id", "")).strip()
    save_notices([n for n in load_notices() if n.get("id") != nid])
    return aiohttp.web.json_response({"ok": True})


async def api_admin_stats(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    users = load_users()
    coupons = load_coupons()
    total_spent = sum(sum(int(g.get("count", 0) or 0) for g in u.get("guilds", [])) for u in users.values())
    accs = list(bot_state.accounts.values())
    online_bots = sum(
        1 for a in accs
        if not a.get("is_paused")
        and any(k in str(a.get("status", "")).upper() for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING"))
    )
    active_matches = sum(int(a.get("active_matches", 0) or 0) for a in accs)
    clan_hist = _load_clan_history()
    live_weekly_glory = sum(int((ch.get("last_info") or {}).get("weekly_glory", 0) or 0) for ch in clan_hist.values())
    return aiohttp.web.json_response({
        "ok": True,
        "total_users": len(users),
        "total_credits": sum(int(u.get("credits", 0)) for u in users.values()),
        "total_spent": total_spent,
        "total_coupons": len(coupons),
        "total_coupon_credits": sum(int(c.get("credits", 0)) for c in coupons.values()),
        "total_glory": live_weekly_glory or _load_glory(),
        "total_matches": bot_state.total_matches,
        "online_bots": online_bots,
        "total_bots": len(accs),
        "active_matches": active_matches,
    })


async def api_admin_coupon_delete(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    mode = str(body.get("mode") or "single").strip().lower()
    code = str(body.get("code") or "").strip().upper()
    with _DATA_LOCK:
        coupons = load_coupons()
        removed = 0
        if mode == "used":
            for k in [k for k, v in coupons.items() if v.get("used_by")]:
                del coupons[k]
                removed += 1
        elif code and code in coupons:
            del coupons[code]
            removed = 1
        else:
            return aiohttp.web.json_response({"ok": False, "error": "Coupon not found"})
        save_coupons(coupons)
    return aiohttp.web.json_response({"ok": True, "removed": removed})


async def api_admin_user_action(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    username = str(body.get("username") or "").strip().lower()
    action = str(body.get("action") or "").strip().lower()
    with _DATA_LOCK:
        users = load_users()
        if action == "create_user":
            pw = str(body.get("password") or "").strip()
            cr = max(0, int(body.get("credits", 0) or 0))
            if len(username) < 3 or not re.fullmatch(r"[a-z0-9_]+", username) or username in ("__owner__", "__admin__"):
                return aiohttp.web.json_response({"ok": False, "error": "Username must be >=3 alphanumeric chars"})
            if len(pw) < 4:
                return aiohttp.web.json_response({"ok": False, "error": "Password must be at least 4 characters"})
            if username in users:
                return aiohttp.web.json_response({"ok": False, "error": "Username already exists"})
            users[username] = {"password": _hash_password(pw), "credits": cr, "created": time.time(), "guilds": [], "is_admin": False}
            save_users(users)
            return aiohttp.web.json_response({"ok": True, "username": username, "credits": cr})
        if username not in users:
            return aiohttp.web.json_response({"ok": False, "error": "User not found"})
        if action == "set_credits":
            val = max(0, int(body.get("credits", 0)))
            users[username]["credits"] = val
            save_users(users)
            return aiohttp.web.json_response({"ok": True, "new_balance": val})
        if action == "reset_password":
            pw = str(body.get("password") or "").strip()
            if len(pw) < 4:
                return aiohttp.web.json_response({"ok": False, "error": "Password must be at least 4 characters"})
            users[username]["password"] = _hash_password(pw)
            save_users(users)
            return aiohttp.web.json_response({"ok": True})
        if action == "delete_user":
            if users[username].get("is_admin"):
                return aiohttp.web.json_response({"ok": False, "error": "Cannot delete admin account"})
            del users[username]
            save_users(users)
            return aiohttp.web.json_response({"ok": True})
    return aiohttp.web.json_response({"ok": False, "error": "Invalid user action"})


async def api_admin_squads(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    return await api_teams(request)


async def api_admin_settings(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    if request.method == "POST":
        body = await request.json()
        settings = load_settings()
        if "max_concurrent_matches" in body:
            v = max(0, int(body["max_concurrent_matches"]))
            br_engine.MAX_CONCURRENT_MATCHES = v
            settings["max_concurrent_matches"] = v
        if "match_idle_timeout" in body:
            v = max(8.0, float(body["match_idle_timeout"]))
            br_engine.MATCH_IDLE_TIMEOUT = v
            settings["match_idle_timeout"] = v
        if "match_search_timeout" in body:
            v = max(15.0, float(body["match_search_timeout"]))
            br_engine.MATCH_SEARCH_TIMEOUT = v
            settings["match_search_timeout"] = v
        if "token_cache_ttl" in body:
            v = max(300, int(body["token_cache_ttl"]))
            br_engine.TOKEN_CACHE_TTL = v
            globals()["TOKEN_CACHE_TTL"] = v
            settings["token_cache_ttl"] = v
        if "new_match_delay" in body:
            nd = max(0.0, float(body["new_match_delay"]))
            br_engine.NEW_MATCH_DELAY = nd
            globals()["NEW_MATCH_DELAY"] = nd
            settings["new_match_delay"] = nd
        if "fast_match_leave_seconds" in body:
            fl = max(0.0, float(body["fast_match_leave_seconds"]))
            br_engine.FAST_MATCH_LEAVE_SECONDS = fl
            settings["fast_match_leave_seconds"] = fl
        save_settings(settings)
        bot_state.log(
            f"[ADMIN] Engine saved: MaxConc={br_engine.MAX_CONCURRENT_MATCHES}, Idle={br_engine.MATCH_IDLE_TIMEOUT}s, Search={br_engine.MATCH_SEARCH_TIMEOUT}s, Delay={br_engine.NEW_MATCH_DELAY:g}s",
            "info",
        )
    return aiohttp.web.json_response({
        "ok": True,
        "max_concurrent_matches": int(br_engine.MAX_CONCURRENT_MATCHES),
        "match_idle_timeout": float(br_engine.MATCH_IDLE_TIMEOUT),
        "match_search_timeout": float(br_engine.MATCH_SEARCH_TIMEOUT),
        "token_cache_ttl": int(br_engine.TOKEN_CACHE_TTL),
        "new_match_delay": float(br_engine.NEW_MATCH_DELAY),
        "fast_match_leave_seconds": float(getattr(br_engine, "FAST_MATCH_LEAVE_SECONDS", 0.0)),
    })


async def api_admin_bulk_action(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    action = str(body.get("action") or "").strip().lower()
    if action == "clear_logs":
        bot_state.logs = []
        return aiohttp.web.json_response({"ok": True, "message": "Logs cleared"})
    if action == "sync_guilds":
        teams = load_all_team_files()
        cids = {(str(t.get("clan_id") or ""), str(t.get("region") or "BD").upper()) for t in teams if t.get("clan_id")}
        if cids:
            await asyncio.gather(*(fetch_clan_info_live(c, region=r, force=True) for c, r in cids), return_exceptions=True)
        return aiohttp.web.json_response({"ok": True, "synced": len(cids)})
    if action in ("pause_all", "resume_all"):
        new_p = (action == "pause_all")
        for u in list(bot_state.accounts.keys()):
            bot_state.toggle_pause(u, new_p)
        return aiohttp.web.json_response({"ok": True, "paused": new_p, "affected": len(bot_state.accounts)})
    if action == "restart_all":
        teams = load_all_team_files()
        restarted = sum(_restart_team_accounts(t) for t in teams)
        return aiohttp.web.json_response({"ok": True, "restarted": restarted, "squads": len(teams)})
    return aiohttp.web.json_response({"ok": False, "error": "Invalid bulk action"})


async def api_admin_logs(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    return aiohttp.web.json_response({"ok": True, "logs": list(bot_state.logs[-150:])})


async def api_admin_history(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    users = load_users()
    rows = []
    for uname, u in users.items():
        for g in u.get("guilds", []):
            rows.append({
                "username": uname,
                "guild_id": g.get("clan_id") or g.get("guild_id"),
                "count": g.get("count"),
                "region": g.get("region", "BD"),
                "at": g.get("at", 0),
            })
    rows.sort(key=lambda x: x.get("at", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "history": rows[:500]})


# ==================== SQUAD GLORY WATCHDOG ====================
async def _squad_watchdog_loop():
    await asyncio.sleep(15)
    while True:
        try:
            teams = load_all_team_files()
            now, hist, synced_clans = time.time(), _load_clan_history(), set()
            for t in teams:
                cid = str(t.get("clan_id") or "").strip()
                reg = str(t.get("region") or "BD").upper()
                gid = str(t.get("group_id") or cid or "default")
                if cid and cid.isdigit() and (cid, reg) not in synced_clans:
                    synced_clans.add((cid, reg))
                    try:
                        await fetch_clan_info_live(cid, region=reg, force=False)
                    except Exception:
                        pass
                mg_map = (hist.get(cid, {}) or {}).get("member_glory", {})
                for a in t.get("accounts", []):
                    uid_s = str(a.get("uid") or "").strip()
                    acc_id = str(a.get("account_id") or uid_s).strip()
                    pwd = str(a.get("password") or "").strip()
                    if not uid_s or not pwd or bot_state.is_paused(uid_s) or bot_state.is_paused(acc_id):
                        continue
                    live = bot_state.get_account(acc_id) or bot_state.get_account(uid_s)
                    st = str(live.get("status") or "").upper()
                    if st == "ERROR":
                        continue
                    needs_join = (not a.get("clan_joined")) or (bool(mg_map) and acc_id not in mg_map and uid_s not in mg_map)
                    if needs_join and cid.isdigit() and (now - _REJOIN_COOLDOWN.get(uid_s, 0.0)) >= 120.0:
                        _REJOIN_COOLDOWN[uid_s] = now
                        tok = live.get("token") or (cache_get(uid_s) or {}).get("token") or a.get("jwt_token") or a.get("token")
                        if tok:
                            ok_j, msg_j = await br_engine.join_clan(
                                tok, cid, region_hint=reg,
                                server_url=_normalize_server_url(a.get("server_url"), reg),
                                release_version="OB56",
                            )
                            if ok_j:
                                _update_team_clan_status(gid, uid_s, True, msg_j)
                    w_task = bot_state.account_workers.get(uid_s)
                    upd_at = float(live.get("updated_at") or now)
                    if ((w_task is None or w_task.done()) or (st in ("OFFLINE", "CONNECTING") and (now - upd_at) > 75.0)) and (now - _WORKER_HEAL_COOLDOWN.get(uid_s, 0.0)) >= 60.0:
                        _WORKER_HEAL_COOLDOWN[uid_s] = now
                        if w_task and not w_task.done():
                            try:
                                w_task.cancel()
                            except Exception:
                                pass
                        bot_state.account_workers[uid_s] = asyncio.create_task(
                            br_engine.account_loop_guest(uid_s, pwd, region_override=reg, clan_override=cid, group_id=gid)
                        )
                        bot_state.update_status(acc_id, "CONNECTING", 0)
                        bot_state.log(f"[WATCHDOG] Auto-healed bot worker UID {uid_s} (Squad #{gid})", "warning")
            await asyncio.sleep(45)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(30)


# ==================== WEB APPLICATION INITIALIZATION ====================
def create_web_app() -> aiohttp.web.Application:
    app = aiohttp.web.Application()

    app.router.add_get("/", serve_index)
    app.router.add_get("/login", serve_index)
    app.router.add_get("/dashboard", serve_index)
    app.router.add_get("/index", serve_index)
    app.router.add_get("/admin-panel", serve_index)
    app.router.add_get("/admin-panel/", serve_index)

    if os.path.exists(ASSETS_DIR):
        app.router.add_static("/assets/", ASSETS_DIR, name="assets")

    app.router.add_get("/api/ping", api_ping)
    app.router.add_get("/api/stats", api_stats)
    app.router.add_get("/api/state", api_state)
    app.router.add_get("/api/progress", api_progress)
    app.router.add_post("/api/logs/clear", api_logs_clear)

    app.router.add_post("/api/create_team", api_create_team)
    app.router.add_post("/api/account/add", api_account_add)
    app.router.add_post("/api/account/delete", api_account_delete)
    app.router.add_post("/api/account/refresh", api_account_refresh)
    app.router.add_post("/api/account/pause", api_account_pause)
    app.router.add_post("/api/account/pause_all", api_account_pause_all)
    app.router.add_post("/api/account/restart", api_account_restart)
    app.router.add_get("/api/teams", api_teams)
    app.router.add_post("/api/team/action", api_team_action)
    app.router.add_post("/api/team/delete", api_team_delete)
    app.router.add_get("/api/clan/info", api_clan_info)
    app.router.add_post("/api/clan/reset_baseline", api_clan_reset_baseline)

    app.router.add_post("/api/auth/register", api_register)
    app.router.add_post("/api/auth/login", api_login)
    app.router.add_post("/api/auth/logout", api_logout)
    app.router.add_get("/api/auth/me", api_me)
    app.router.add_post("/api/user/redeem", api_redeem)
    app.router.add_post("/api/user/start_guild", api_start_guild)
    app.router.add_post("/api/user/change_password", api_change_password)
    app.router.add_get("/api/user/squad_info", api_squad_info)
    app.router.add_get("/api/user/history", api_history)
    app.router.add_get("/api/notices", api_notices)

    app.router.add_post("/api/admin/login", api_admin_login)
    app.router.add_post("/api/admin/coupon/create", api_admin_create_coupon)
    app.router.add_post("/api/admin/coupon/delete", api_admin_coupon_delete)
    app.router.add_get("/api/admin/coupons", api_admin_coupons)
    app.router.add_get("/api/admin/users", api_admin_users)
    app.router.add_post("/api/admin/user/action", api_admin_user_action)
    app.router.add_post("/api/admin/credits/add", api_admin_add_credits)
    app.router.add_get("/api/admin/notices", api_admin_notices)
    app.router.add_post("/api/admin/notice/create", api_admin_notice_create)
    app.router.add_post("/api/admin/notice/dismiss", api_admin_notice_dismiss)
    app.router.add_get("/api/admin/stats", api_admin_stats)
    app.router.add_get("/api/admin/history", api_admin_history)
    app.router.add_get("/api/admin/squads", api_admin_squads)
    app.router.add_get("/api/admin/settings", api_admin_settings)
    app.router.add_post("/api/admin/settings", api_admin_settings)
    app.router.add_post("/api/admin/bulk", api_admin_bulk_action)
    app.router.add_get("/api/admin/logs", api_admin_logs)

    return app


async def main():
    print_colored("================================================================", Colors.MAGENTA)
    print_colored("              OB56 ARAFATH GLORY BOT  |  by Dev ARAFATH               ", Colors.MAGENTA)
    print_colored("  [WARNING] Exclusive Property of ARAFATH (Dev ARAFATH).              ", Colors.YELLOW)
    print_colored("  Stealing or rebranding under another credit is prohibited!    ", Colors.YELLOW)
    print_colored("================================================================", Colors.MAGENTA)

    load_users()
    apply_engine_settings_from_disk()
    print_info(
        f"Engine Config -> MaxConc={br_engine.MAX_CONCURRENT_MATCHES} | "
        f"Idle={br_engine.MATCH_IDLE_TIMEOUT}s | Search={br_engine.MATCH_SEARCH_TIMEOUT}s | "
        f"Delay={br_engine.NEW_MATCH_DELAY:g}s"
    )

    app = create_web_app()
    runner = aiohttp.web.AppRunner(app)
    await runner.setup()
    site = aiohttp.web.TCPSite(runner, WEB_HOST, WEB_PORT)
    await site.start()

    print_success(f"OB56 ARAFATH GLORY BOT Online -> http://localhost:{WEB_PORT}")
    print_info(f"Unified Web Portal (All 4 Panels) : http://localhost:{WEB_PORT}/")

    watchdog_task = asyncio.create_task(_squad_watchdog_loop())

    existing_teams = load_all_team_files()
    if existing_teams:
        print_info(f"Auto-loading {len(existing_teams)} active squad teams from {TEAMS_DIR}...")
        for team in existing_teams:
            gid = team.get("group_id", "default")
            reg = team.get("region", "BD")
            clan = team.get("clan_id", "")
            br_engine.set_group_expected_bots(gid, len(team.get("accounts", [])))
            for a in team.get("accounts", []):
                uid = str(a.get("uid"))
                pwd = str(a.get("password"))
                if uid and pwd and uid not in bot_state.account_workers:
                    ak_val = a.get("aes_ak")
                    if isinstance(ak_val, str) and ak_val:
                        try:
                            ak_val = bytes.fromhex(ak_val)
                        except Exception:
                            ak_val = AES_KEY
                    elif not isinstance(ak_val, (bytes, bytearray)):
                        ak_val = AES_KEY

                    iv_val = a.get("iv_i")
                    if isinstance(iv_val, str) and iv_val:
                        try:
                            iv_val = bytes.fromhex(iv_val)
                        except Exception:
                            iv_val = AES_IV
                    elif not isinstance(iv_val, (bytes, bytearray)):
                        iv_val = AES_IV

                    st_val = int(a.get("server_time") or time.time())
                    tok_val = a.get("jwt_token") or a.get("token")

                    cached_entry = {
                        "uid": uid,
                        "password": pwd,
                        "account_id": str(a.get("account_id") or uid),
                        "nickname": str(a.get("nickname") or f"ARAFATH_{uid[-4:]}"),
                        "region": reg,
                        "level": int(a.get("level", 2) or 2),
                        "exp": int(a.get("exp", 48) or 48),
                        "likes": 0,
                        "token": tok_val,
                        "server_url": _normalize_server_url(a.get("server_url"), reg),
                        "functional_addrs": a.get("functional_addrs") or ("" if str(reg).upper() == "IND" else "202.81.106.94:39699"),
                        "informational_addrs": a.get("informational_addrs") or ("" if str(reg).upper() == "IND" else "202.81.106.13:39801"),
                        "access_token": a.get("access_token"),
                        "auth_type": "guest",
                        "auth_uid": uid,
                        "auth_password": pwd,
                        "release_version": "OB56",
                        "client_version": str(a.get("client_version") or "1.135.3"),
                        "client_version_code": str(a.get("client_version_code") or "2019121489"),
                        "aes_ak": ak_val,
                        "iv_i": iv_val,
                        "server_time": st_val,
                    }
                    _is_team_tok_fresh = (time.time() - float(team.get("created_at") or 0)) < br_engine.TOKEN_CACHE_TTL
                    _existing_c = cache_get(uid)
                    if not cached_entry.get("access_token") and isinstance(_existing_c, dict) and _existing_c.get("access_token"):
                        cached_entry["access_token"] = _existing_c["access_token"]
                    if tok_val and cached_entry.get("access_token") and _is_team_tok_fresh:
                        cache_set(uid, cached_entry)
                    bot_state.register_account(
                        uid=str(cached_entry["account_id"]),
                        nickname=cached_entry["nickname"],
                        region=reg,
                        level=cached_entry["level"],
                        exp=cached_entry["exp"],
                        likes=0,
                        token=tok_val,
                        auth_uid=uid,
                        group_id=gid,
                        clan_id=str(clan),
                    )
                    bot_state.update_status(str(cached_entry["account_id"]), "CONNECTING", 0)

                    task = asyncio.create_task(br_engine.account_loop_guest(uid, pwd, region_override=reg, clan_override=clan, group_id=gid))
                    bot_state.account_workers[uid] = task
                    print_success(f"Autoloaded squad bot UID: {uid} | Clan: {clan}")
                    await asyncio.sleep(0.05)

    try:
        while True:
            await asyncio.sleep(3600)
    finally:
        watchdog_task.cancel()
        await runner.cleanup()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_warning("OB56 ARAFATH GLORY BOT stopped.")
    finally:
        try:
            br_engine.shutdown_udp_shards()
        except Exception:
            pass