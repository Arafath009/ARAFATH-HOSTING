# -*- coding: utf-8 -*-
# ==============================================================================
#  OB56 ARAFATH GLORY BOT — Guest Account Generator
#  Developer & Owner: Arafath (Dev Arafath)
#
#  [WARNING / সতর্কবার্তা]
#  This software and source code are exclusively developed & owned by Dev Arafath.
#  Unauthorized copying, stealing, or rebranding under another name/credit
#  is strictly prohibited. Strict legal & technical action will be taken
#  against anyone caught stealing or misusing these files.
# ==============================================================================

import hmac
import hashlib
import re
import httpx
import requests
import string
import random
import json
import time
import os
import sys
import uuid
import threading
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, Optional, List, Any, Tuple

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import urllib3
import socket

_IS_TERMUX = ("com.termux" in os.environ.get("PREFIX", "")) or os.path.exists("/data/data/com.termux") or hasattr(sys, "getandroidapilevel")

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
try:
    import urllib3.util.connection as _u3_conn
    _u3_conn.allowed_gai_family = lambda: socket.AF_INET
except Exception:
    pass

# ==================== CONFIG ====================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "accounts.json")


class Config:
    ACCOUNTS_FILE = ACCOUNTS_FILE
    API_HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
    API_SECRET_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

    AES_KEY = b"4>!?DMF*4U+:T$.4"
    AES_IV = b"tru1*eN!tIC.b}j~"

    CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
    APP_ID = 100067
    RELEASE_VER = "OB56"
    GAME_VERSION = "1.135.3"
    GAME_VERSION_CODE = "2019121489"
    GA_SV = "1794926872"
    UNITY_VERSION = "2018.4.12f1"

    URL_GUEST_REGISTER = "https://100067.connect.garena.com/api/v2/oauth/guest:register"
    URL_TOKEN_GRANT = "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant"
    URL_MAJOR_LOGIN = "https://loginbp.ppmainecoonghj.com/MajorLogin"
    URL_MAJOR_REGISTER = "https://loginbp.ppmainecoonghj.com/MajorRegister"
    URL_NEWBIE_CHOICE = "https://loginbp.ppmainecoonghj.com/ChooseNewbieChoice"
    URL_GETLOGIN_IND = "https://clientbp.freefireind.in/GetLoginData"

    REGION_LANG = {
        "BD": "bn", "IND": "hi", "PK": "ur", "SG": "en", "ID": "id",
        "ME": "ar", "CIS": "ru", "TH": "th", "EU": "de", "EUROPE": "de",
        "US": "es", "SAC": "es", "LK": "en", "VN": "vi", "BR": "pt", "NA": "es"
    }

    BRAND = "ARAFATH"
    PASSWORD_PREFIX = "ARAFATH"
    NICK_PREFIX = "ARAFATH-"


def _make_httpx_client() -> httpx.Client:
    try:
        if not _IS_TERMUX:
            tr = httpx.HTTPTransport(verify=False, local_address="0.0.0.0", retries=1)
            return httpx.Client(verify=False, follow_redirects=True, transport=tr)
    except Exception:
        pass
    return httpx.Client(verify=False, follow_redirects=True)


def canonical_region(region: str) -> str:
    reg = str(region or "BD").strip().upper()
    if reg == "EU":
        return "EUROPE"
    return reg or "BD"


def registration_lang(region: str) -> str:
    reg = canonical_region(region)
    return {
        "NA": "es",
        "US": "es",
        "SAC": "es",
        "BR": "pt",
        "EUROPE": "de",
    }.get(reg, Config.REGION_LANG.get(reg, "en"))


REGIONAL_IPS = {
    "BD": ["103.145.210.140", "103.191.178.178", "103.191.179.228", "103.205.180.12", "103.108.144.50"],
    "IND": ["103.212.144.10", "49.36.128.45", "106.51.72.18", "117.211.89.20"],
    "ME": ["178.130.120.15", "82.167.12.33", "212.100.220.14", "185.125.190.22"],
    "SG": ["103.252.112.5", "118.189.15.22", "165.225.112.44"],
    "ID": ["103.10.66.12", "180.252.88.19", "114.124.200.55"],
    "PK": ["110.37.224.15", "182.185.120.25", "39.42.110.18", "119.155.88.42"],
    "VN": ["113.161.72.18", "14.161.24.55", "171.244.18.90"],
    "TH": ["110.168.42.19", "171.96.178.44", "58.11.45.80"],
    "TW": ["114.32.45.18", "61.220.112.40"],
    "LK": ["112.134.88.15", "124.43.12.77"],
    "BR": ["177.67.80.12", "187.115.44.90", "200.147.67.142", "191.252.110.18"],
    "NA": ["172.56.21.44", "104.192.80.15", "74.125.140.22", "99.180.42.11"],
    "US": ["172.56.21.44", "104.192.80.15", "74.125.140.22", "99.180.42.11"],
    "SAC": ["181.46.120.15", "190.192.88.40", "200.75.112.18"],
    "EUROPE": ["185.60.112.15", "88.198.24.110", "195.82.146.22", "176.59.40.18"],
    "EU": ["185.60.112.15", "88.198.24.110", "195.82.146.22"],
    "CIS": ["95.165.40.18", "178.176.72.44"],
    "RU": ["95.165.40.18", "178.176.72.44"],
}

REGIONAL_AREAS = {
    "BD": [("Dhaka", "A"), ("Chittagong", "B"), ("Rajshahi", "C"), ("Sylhet", "E"), ("Khulna", "D")],
    "IND": [("Mumbai", "A"), ("Delhi", "B"), ("Bangalore", "C"), ("Kolkata", "D")],
    "ME": [("Riyadh", "A"), ("Dubai", "B"), ("Jeddah", "C"), ("Cairo", "D")],
    "SG": [("Singapore", "A")],
    "ID": [("Jakarta", "A"), ("Surabaya", "B"), ("Bandung", "C")],
    "PK": [("Karachi", "A"), ("Lahore", "B"), ("Islamabad", "C")],
    "VN": [("Hanoi", "A"), ("Ho Chi Minh", "B")],
    "TH": [("Bangkok", "A"), ("Chiang Mai", "B")],
    "TW": [("Taipei", "A")],
    "LK": [("Colombo", "A")],
    "BR": [("Sao Paulo", "SP"), ("Rio de Janeiro", "RJ")],
    "NA": [("New York", "NY"), ("Dallas", "TX"), ("Los Angeles", "CA")],
    "US": [("New York", "NY"), ("Dallas", "TX"), ("Los Angeles", "CA")],
    "SAC": [("Buenos Aires", "BA"), ("Santiago", "RM")],
    "EUROPE": [("Frankfurt", "HE"), ("Amsterdam", "NH"), ("Paris", "IDF")],
    "EU": [("Frankfurt", "HE"), ("Amsterdam", "NH")],
    "CIS": [("Moscow", "MOW")],
    "RU": [("Moscow", "MOW")],
}

DEVICES = [
    ("samsung SM-E135F", "Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)", "Mali-G52", "OpenGL ES 3.2 v1.r38p1-01bet0-mbs2v41_0.6d20ec041e51b2f2d25dfc265586ebe8"),
]

USER_AGENTS = [
    "GarenaMSDK/4.0.44(samsung SM-E135F;Android 14;bn;BD;app 1.135.3 2019121489;)",
    "GarenaMSDK/4.0.44(Samsung SM-E135F;Android 14;en;BD;app 1.135.3 2019121489;)",
]


def _msdk_ua_for_region(region: str) -> str:
    reg = canonical_region(region)
    cc_map = {
        "BD": "BD", "IND": "IN", "PK": "PK", "ME": "SA", "SG": "SG", "ID": "ID",
        "VN": "VN", "TH": "TH", "TW": "TW", "LK": "LK", "BR": "BR",
        "NA": "US", "US": "US", "SAC": "AR", "EUROPE": "DE", "CIS": "RU", "RU": "RU",
    }
    lang = registration_lang(reg)
    cc = cc_map.get(reg, "US")
    return f"GarenaMSDK/4.0.44(samsung SM-E135F;Android 14;{lang};{cc};app 1.135.3 2019121489;)"


FIELD_22 = bytes.fromhex(
    "474752450101010074020000a1c032da9739fca9d42675b36ae2d8bb1eb62363db9e9aacf5e31b69bba429f196af2a8d"
    "07fc613241718f7b614109fa3ad737f74ed07d8102719606abe4a08b9535b4edebc820f32a71b5ec6c13691b95ff26dc"
    "3fc04c7b56961743ba398580cc82fe653005f417a05814f4d9a724a4b0c88954c141c765de7ee4833cf72db56cb65b04"
    "1440fbc85cb901eb6a8c391989645e18233d40eb488411d71cda9af027b9746d05a8d4eafa737db9dd4a876eee8ccb5a"
    "7d76ae9ac3c786a2e601bc0ebd50696a34b3b0e0e6ba74b4608cd73b3a513acda9eddc05d23dad74b4840d99e1c7abb7"
    "d880c1519806124ba63aeda42a5658e45b7311d5a7d0e1d1e17c95bb83c9f23c6d5ffa32ef2aa1314084727fff95704f"
    "5194e2f79cd02c5dd5407a31fade65f53246d7f1f2672ebad8ecbd5cef2f55358f20307b80642f2b694bb34bb51a3eeb"
    "f615f9e0dc8157f15adea4fb1187daeaf11141c5f4299bdfebf5da802ffcaa2d2c1dcda0ecba2af2fb95a03a93a60189"
    "508f1d55a3e8759fc12f1589a40be776f941250127a3a4c50cfb3c5272201181c615a479ff73b269f4d0ad427ec9579fe"
    "c714ce46821db1285f3aa6c4ac08c18d209dd1db665c497f24926fb63ffc299236bc12b8b0a8eec7b02fa1bd2a0d163b"
    "52520706a96aeda5b715144ad6f43760ac1b8e64d5513c4eb0a7beb8f1fc45acc92a8f7cee77fee3e3411a94fb81921a"
    "b347a61284d2031899677a0efe11a4fa40a46e53ff3d9e1e333de215eeaab16d8f16885c45f1a11cf28d4fe3d08f58d3"
    "4a0a326bb9bc4374fc5ebf3f8df781630b04d106791397c26a37f891aeb1722b72c3c21789f0753d63d508b2705d62a4b"
    "5671aefae8e902c041dea04bdbf71523a85bbbb3798e162133017d4751665cd1f6f3959dd5d48d7873541b8c0ade5731"
    "e94b8177f6b089"
)
KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30
])

_VERSION_CONFIG_CACHE: Dict[str, Tuple[str, str, str, str, str]] = {}
_VERCFG_SIGN_CACHE: Dict[str, str] = {"IND": "1.763c4ba554933976", "BD": "1.d730388340c30660"}
DEFAULT_VERCFG_SIGN = "1.d730388340c30660"
_HTTP_REL_OVERRIDE: Dict[str, str] = {}

_REG_LOCK = threading.Lock()
_LAST_REG_AT = 0.0
_REG_MIN_GAP = 1.6
_REG_COOLDOWN_UNTIL = 0.0


def _rel_candidates(release_v: str, host: str = "default") -> List[str]:
    rv = str(release_v or "OB56").strip() or "OB56"
    if rv == "OB55":
        rv = "OB56"
    return [rv]


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def encode_varint(n: int) -> bytes:
    if n < 0:
        return b""
    res = bytearray()
    while True:
        towrite = n & 0x7F
        n >>= 7
        if n:
            res.append(towrite | 0x80)
        else:
            res.append(towrite)
            break
    return bytes(res)


def decode_varint(data: bytes, offset: int) -> Tuple[Optional[int], int]:
    result = 0
    shift = 0
    while offset < len(data):
        b = data[offset]
        offset += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, offset
        shift += 7
        if shift > 64:
            return None, offset
    return None, offset


def decode_protobuf_dict(data: bytes) -> dict:
    result: Dict[str, Any] = {}
    offset = 0
    while offset < len(data):
        tag, offset = decode_varint(data, offset)
        if tag is None:
            break
        wire_type = tag & 0x07
        field_num = str(tag >> 3)
        if wire_type == 0:
            val, offset = decode_varint(data, offset)
            result[field_num] = {"type": "int", "data": val}
        elif wire_type == 2:
            length, offset = decode_varint(data, offset)
            if length is None or offset + length > len(data):
                break
            val_bytes = data[offset:offset + length]
            offset += length
            try:
                result[field_num] = {"type": "str", "data": val_bytes.decode("utf-8")}
            except Exception:
                result[field_num] = {"type": "bytes", "data": val_bytes}
        elif wire_type == 1:
            if offset + 8 > len(data):
                break
            offset += 8
        elif wire_type == 5:
            if offset + 4 > len(data):
                break
            offset += 4
        else:
            break
    return result


def create_proto(fields: Dict[Any, Any]) -> bytes:
    buf = bytearray()
    for fn in sorted(int(k) for k in fields.keys()):
        value = fields[fn] if fn in fields else fields.get(str(fn))
        if value is None:
            continue
        if isinstance(value, bool):
            buf.extend(encode_varint((fn << 3) | 0))
            buf.extend(encode_varint(int(value)))
        elif isinstance(value, int):
            buf.extend(encode_varint((fn << 3) | 0))
            buf.extend(encode_varint(value))
        elif isinstance(value, str):
            enc = value.encode("utf-8")
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(enc)))
            buf.extend(enc)
        elif isinstance(value, (bytes, bytearray)):
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(value)))
            buf.extend(value)
        elif isinstance(value, dict):
            sub = create_proto(value)
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(sub)))
            buf.extend(sub)
    return bytes(buf)


_FIELD_102_BYTES = bytes.fromhex("4a521717585a5f0848530e170e58110d173a5d0508545c730914076a1507525b436b5a0162")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")
_FILE_LOCK = threading.Lock()


def _save_device_entry(uid_key: str, device_id: str, client_ip: str, dev_tuple: Optional[Tuple[str, str, str, str]] = None) -> None:
    model, sys_sw, gpu_r, gpu_v = dev_tuple or random.choice(DEVICES)
    brand = model.split()[0] if model else "Samsung"
    with _FILE_LOCK:
        try:
            devs = {}
            if os.path.exists(DEVICES_FILE):
                with open(DEVICES_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        devs = d
            devs[str(uid_key)] = {
                "unique_device_id": device_id,
                "client_ip": client_ip,
                "brand": brand,
                "model": model,
                "gpu_renderer": gpu_r,
                "gpu_version": gpu_v,
                "system_software": sys_sw,
            }
            tmp = DEVICES_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(devs, f, indent=2)
            os.replace(tmp, DEVICES_FILE)
        except Exception:
            pass


def generate_random_name(prefix: str = "ARAFATH") -> str:
    clean_pfx = (prefix or "ARAFATH").strip().rstrip("_")
    chars = string.ascii_uppercase + string.digits
    suffix = "".join(random.choices(chars, k=5))
    return f"{clean_pfx}_{suffix}"


def generate_password() -> str:
    return hashlib.sha256((str(uuid.uuid4()) + str(time.time())).encode()).hexdigest().upper()


def fetch_version_config(region: str = "BD", session: Optional[requests.Session] = None) -> Tuple[str, str, str, str, str]:
    reg = region.upper()
    if reg in _VERSION_CONFIG_CACHE:
        return _VERSION_CONFIG_CACHE[reg]

    app_version = "1.135.1"
    s = session or requests.Session()
    _ps_pkg = "com.garena.game.ffi" if reg == "IND" else "com.dts.freefireth"
    try:
        ps = s.get(
            f"https://play.google.com/store/apps/details?id={_ps_pkg}&hl=en&gl=US",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=3,
            verify=False,
        )
        if ps.status_code == 200:
            matches = re.findall(r'\[\[\["(\d+\.\d+\.\d+)"\]\]', ps.text)
            if matches:
                best = max(matches, key=lambda v: tuple(int(x) for x in v.split(".")))
                if tuple(int(x) for x in best.split(".")) >= (1, 135, 1):
                    app_version = best
    except Exception:
        pass

    lang = Config.REGION_LANG.get(reg, "en")
    url = (
        f"https://version.ggwhitehawk.com/live/ver.php?version={app_version}"
        f"&lang={lang}&device=android&channel=android&appstore=googleplay"
        f"&region={reg}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
    )
    res = ("OB56", "1.135.3", "https://loginbp.ppmainecoonghj.com/", "https://ffmconnect.ppmainecoonghj.com", app_version)
    try:
        r = s.get(url, timeout=5, verify=False)
        if r.status_code == 200:
            j = r.json()
            server_url = j.get("server_url") or "https://loginbp.ppmainecoonghj.com/"
            remote_version = j.get("remote_version") or "1.135.3"
            latest_release = j.get("latest_release_version") or "OB56"
            gops = [u.strip() for u in j.get("gop_url", "").split(";") if u.strip()]
            gop_1 = gops[0] if gops else "https://ffmconnect.ppmainecoonghj.com"
            res = (latest_release, remote_version, server_url, gop_1, app_version)
    except Exception:
        pass

    _VERSION_CONFIG_CACHE[reg] = res
    return res


_REAL_CLIENT_PROFILE = {
    8:  "Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)",
    9:  "Handheld",
    10: "airtel",
    12: 1672,
    13: 750,
    14: "338",
    15: "ARMv7 VFPv3 NEON | 2002 | 8",
    16: 3702,
    17: "Mali-G52",
    18: "OpenGL ES 3.2 v1.r38p1-01bet0-mbs2v41_0.6d20ec041e51b2f2d25dfc265586ebe8",
    24: "Handheld",
    25: "samsung SM-E135F",
    41: "airtel",
    57: "7428b253defc164018c604a1ebbfebdf",
    60: 52037,
    61: 5355,
    62: 3723,
    63: 3,
    64: 5483,
    65: 52037,
    66: 5483,
    67: 52037,
    74: "/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/lib/arm64",
    77: "2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/base.apk",
    94: "KqsHT3Yeqo3RLRl8efNiL3aL/1SHwlSrtK0DwNAqdkNBQz70TeVy+icaIwuR3UK4b65Uf3IG5xBFEv0uu+jQZI+rOYCmNCsXjJT4QcZaYgoaaUGG",
    96: '{"cur_rate":null,"support_etc2":false}',
    104: 53792,
    105: 1,
    106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685",
    107: DEFAULT_VERCFG_SIGN,
    108: FIELD_22,
}


def build_login_and_data_payloads(
    access_token: str, open_id: str, platform: Any, game_version: str,
    lang_code: str = "en", region: str = "BD", client_ip: Optional[str] = None,
    device_id: Optional[str] = None, device_profile: Optional[Dict[str, Any]] = None,
    client_version_code: Optional[str] = None,
) -> Tuple[bytes, bytes]:
    device_id = device_id or f"Google|{uuid.uuid4()}"
    plat_str = str(platform)
    plat_int = int(platform) if str(platform).isdigit() else 4
    now_str_val = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    reg_upper = canonical_region(region)
    if not client_ip or client_ip == "direct":
        ip_pool = REGIONAL_IPS.get(reg_upper, REGIONAL_IPS["BD"])
        client_ip = random.choice(ip_pool)

    area_pool = REGIONAL_AREAS.get(reg_upper, REGIONAL_AREAS["BD"])
    city_name, state_code = area_pool[abs(hash(device_id)) % len(area_pool)]

    major_login = dict(_REAL_CLIENT_PROFILE)
    major_login[107] = _VERCFG_SIGN_CACHE.get(reg_upper, DEFAULT_VERCFG_SIGN)
    major_login.update({
        3:   now_str_val,
        4:   "free fire",
        5:   1 if plat_str in ("1", "4") else plat_int,
        7:   Config.GAME_VERSION,
        11:  "CarrierDataNetwork",
        19:  device_id,
        20:  client_ip,
        21:  lang_code,
        22:  str(open_id),
        23:  plat_str,
        26:  reg_upper,
        29:  str(access_token),
        30:  1,
        42:  "Cellular",
        73:  1,
        76:  1,
        78:  3,
        79:  2,
        81:  "64",
        83:  str(client_version_code or Config.GAME_VERSION_CODE),
        85:  3,
        86:  "OpenGLES2",
        87:  8191,
        88:  plat_int,
        90:  city_name,
        91:  state_code,
        92:  random.randint(8000, 18000),
        93:  "android",
        95:  111107,
        97:  1,
        98:  1,
        99:  plat_str,
        100: plat_str,
        102: _FIELD_102_BYTES,
        108: FIELD_22,
    })
    if reg_upper == "IND":
        major_login[57] = "dd9d4c174e0472d34b7fd34bd5924bc9"
        major_login[73] = 3
        major_login[74] = "/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/lib/arm64"
        major_login[76] = 3
        major_login[77] = "dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/base.apk"
        major_login[106] = "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87"
        major_login[107] = DEFAULT_VERCFG_SIGN

    get_login_data = dict(major_login)
    get_login_data[99] = "0"
    get_login_data[103] = 1

    cipher1 = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV)
    enc_ml = cipher1.encrypt(pad(create_proto(major_login), AES.block_size))

    cipher2 = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV)
    enc_ld = cipher2.encrypt(pad(create_proto(get_login_data), AES.block_size))

    return enc_ml, enc_ld


class GarenaClient:
    def __init__(self, session: Optional[requests.Session] = None):
        self.session = session or requests.Session()
        self.last_error = ""

    @staticmethod
    def _unity_headers(host_hdr: str, rver: str, auth_token: str = "") -> Dict[str, str]:
        hdrs = {
            "Host": host_hdr,
            "Accept": "*/*",
            "Accept-Encoding": "deflate, gzip",
            "Content-Type": "application/x-www-form-urlencoded",
            "ReleaseVersion": rver,
            "User-Agent": f"UnityPlayer/{Config.UNITY_VERSION} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "X-GA": "v1 1",
            "X-GA-SV": str(int(time.time())),
            "X-Unity-Version": Config.UNITY_VERSION,
        }
        if auth_token:
            hdrs["Authorization"] = f"Bearer {auth_token}"
        return hdrs

    def register_account(self, password: str, gop_url: str, app_version: str, retries: int = 3, status_cb=None, region: str = "BD") -> Optional[int]:
        global _LAST_REG_AT, _REG_COOLDOWN_UNTIL
        url = Config.URL_GUEST_REGISTER
        body = {
            "app_id": Config.APP_ID,
            "client_type": 2,
            "password": password,
            "source": 2,
        }
        data_str = json.dumps(body, separators=(",", ":"))
        sig = hmac.new(Config.API_SECRET_KEY.encode(), data_str.encode(), hashlib.sha256).hexdigest()

        for att in range(retries):
            with _REG_LOCK:
                now = time.time()
                wait_until = max(_LAST_REG_AT + _REG_MIN_GAP + random.uniform(0.1, 0.5), _REG_COOLDOWN_UNTIL)
                if wait_until > now:
                    gap = wait_until - now
                    if gap > 2.0 and status_cb:
                        status_cb(f"[RATE LIMIT] Waiting {gap:.1f}s before next guest registration...")
                    time.sleep(gap)
                _LAST_REG_AT = time.time()

            headers = {
                "Host": "100067.connect.garena.com",
                "Accept": "application/json",
                "Accept-Encoding": "gzip",
                "Connection": "Keep-Alive",
                "Content-Type": "application/json; charset=utf-8",
                "User-Agent": _msdk_ua_for_region(region),
                "Authorization": f"Signature {sig}",
            }
            try:
                resp = self.session.post(url, headers=headers, data=data_str, verify=False, timeout=10)
                if resp.status_code == 200:
                    rj = resp.json()
                    uid = rj.get("data", {}).get("uid") or rj.get("uid")
                    if uid:
                        self.last_error = ""
                        return int(uid)
                    self.last_error = f"guest:register missing uid: {rj}"
                elif resp.status_code == 429 or "too_many_requests" in resp.text:
                    ra = resp.headers.get("Retry-After")
                    try:
                        wait_s = max(6.0, min(60.0, float(ra))) if ra else min(22.0, 6.0 * (att + 1))
                    except Exception:
                        wait_s = 8.0 * (att + 1)
                    with _REG_LOCK:
                        _REG_COOLDOWN_UNTIL = max(_REG_COOLDOWN_UNTIL, time.time() + wait_s)
                    self.last_error = f"429 error_too_many_requests (cooldown {wait_s:.0f}s)"
                    if status_cb:
                        status_cb(f"[429 RATE LIMIT] Garena temporary limit, backing off {wait_s:.0f}s...")
                    time.sleep(wait_s)
                    continue
                else:
                    self.last_error = f"guest:register HTTP {resp.status_code}: {resp.text[:120]}"
            except Exception as e:
                self.last_error = f"guest:register err: {e}"
            time.sleep(0.5 * (att + 1))
        return None

    def grant_token(self, uid: int, password: str, gop_url: str, app_version: str, retries: int = 3, region: str = "BD") -> Optional[Dict[str, Any]]:
        url = Config.URL_TOKEN_GRANT
        body = {
            "uid": uid,
            "password": password,
            "client_id": Config.APP_ID,
            "client_secret": Config.CLIENT_SECRET,
            "client_type": 2,
            "response_type": "token",
        }
        for att in range(retries):
            headers = {
                "Host": "100067.connect.garena.com",
                "Accept": "application/json",
                "Accept-Encoding": "gzip",
                "Connection": "Keep-Alive",
                "Content-Type": "application/json; charset=utf-8",
                "User-Agent": _msdk_ua_for_region(region),
            }
            try:
                resp = self.session.post(url, headers=headers, json=body, verify=False, timeout=10)
                if resp.status_code == 200:
                    rj = resp.json()
                    data = rj.get("data", {})
                    if "open_id" in data and "access_token" in data:
                        return data
                    self.last_error = f"token:grant bad body: {rj}"
                elif resp.status_code == 429:
                    time.sleep(3.0 * (att + 1))
                    continue
                else:
                    self.last_error = f"token:grant HTTP {resp.status_code}: {resp.text[:120]}"
            except Exception as e:
                self.last_error = f"token:grant err: {e}"
            time.sleep(0.3 * (att + 1))
        return None

    def major_register(self, release_v: str, access_token: str, open_id: str, name: str, game_version: str, login_url: str, lang: str = "en", prefix: str = "ARAFATH") -> Optional[str]:
        base = login_url.rstrip("/")
        url = f"{base}/MajorRegister"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0] or "loginbp.ppmainecoonghj.com"
        field14 = bytes(ord(c) ^ KEYSTREAM[i % 32] for i, c in enumerate(open_id))
        tag = (prefix or "ARAFATH").strip().rstrip("_")
        candidates = [
            name,
            f"{tag}{''.join(random.choices(string.ascii_uppercase + string.digits, k=5))}",
            f"AB_{''.join(random.choices(string.ascii_uppercase + string.digits, k=5))}",
        ]
        for cand in candidates:
            fields = {
                1: cand,
                2: access_token,
                3: open_id,
                5: 102000007,
                6: 4,
                7: 1,
                13: 1,
                14: field14,
                15: lang,
                16: 2,
                20: game_version,
                21: 1,
                22: FIELD_22,
            }
            proto = create_proto(fields)
            cipher = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV)
            payload = cipher.encrypt(pad(proto, AES.block_size))
            rel_list = _rel_candidates(release_v, host_hdr)
            dirty_name = False
            for rver in rel_list:
                hdrs = self._unity_headers(host_hdr, rver)
                for _ in range(2):
                    try:
                        with _make_httpx_client() as hx:
                            resp = hx.post(url, headers=hdrs, content=payload, timeout=10.0)
                        if resp.status_code == 200:
                            _HTTP_REL_OVERRIDE[host_hdr] = rver
                            return cand
                        body_low = resp.text.lower()
                        self.last_error = f"MajorRegister HTTP {resp.status_code}: {resp.text[:100]}"
                        if "dirty" in body_low or "exist" in body_low or "invalid" in body_low:
                            dirty_name = True
                            break
                        if resp.status_code in (401, 500):
                            break
                    except Exception as e:
                        self.last_error = f"MajorRegister err: {e}"
                    time.sleep(0.2)
                if dirty_name:
                    break
        return None

    def major_login(self, payload: bytes, login_url: str, release_version: str, retries: int = 3) -> Optional[Dict[str, Any]]:
        base = login_url.rstrip("/")
        url = f"{base}/MajorLogin"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0] or "loginbp.ppmainecoonghj.com"
        for _ in range(retries):
            for rver in _rel_candidates(release_version, host_hdr):
                hdrs = self._unity_headers(host_hdr, rver)
                try:
                    with _make_httpx_client() as hx:
                        resp = hx.post(url, headers=hdrs, content=payload, timeout=8.0)
                    if resp.status_code in (401, 500):
                        self.last_error = f"MajorLogin HTTP {resp.status_code}: {resp.text[:100]}"
                        continue
                    if resp.status_code != 200 or len(resp.content) < 40:
                        self.last_error = f"MajorLogin HTTP {resp.status_code}: {resp.text[:100]}"
                        break
                    if b"Protection Bypass" in resp.content or b"account banned" in resp.content.lower() or b"modifiers" in resp.content.lower():
                        return None
                    best = None
                    best_score = -1
                    best_off = 0
                    for offset in [0, 64, 48, 32, 80, 16, 128, 8, 96, 60, 56, 40, 24, 20, 12, 4]:
                        if offset >= len(resp.content):
                            continue
                        cb = resp.content[offset:]
                        cand = decode_protobuf_dict(cb)
                        if not cand:
                            continue
                        keys = set(cand.keys())
                        has_jwt = ("8" in keys) or (8 in keys)
                        has_url = ("10" in keys) or (10 in keys)
                        score = len(cand) + (100 if has_jwt else 0) + (50 if has_url else 0)
                        if score > best_score:
                            best = cand
                            best_score = score
                            best_off = offset
                        if has_jwt and has_url:
                            break
                    if best and (("8" in best) or (8 in best)):
                        _HTTP_REL_OVERRIDE[host_hdr] = rver
                        best["__RAW_HEX__"] = resp.content.hex()
                        best["__OFFSET__"] = best_off
                        return best
                except Exception:
                    time.sleep(0.05)
        return None

    def choose_region(self, region: str, jwt_token: str, login_url: str, release_version: str) -> bool:
        region_code = region.upper()
        base = login_url.rstrip("/")
        url = f"{base}/ChooseRegion"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0] or "loginbp.ppmainecoonghj.com"
        proto = create_proto({1: region_code})
        cipher = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV)
        payload = cipher.encrypt(pad(proto, AES.block_size))
        for rver in _rel_candidates(release_version, host_hdr):
            hdrs = self._unity_headers(host_hdr, rver, jwt_token)
            try:
                with _make_httpx_client() as hx:
                    r = hx.post(url, headers=hdrs, content=payload, timeout=6.0)
                if r.status_code == 200:
                    _HTTP_REL_OVERRIDE[host_hdr] = rver
                    return True
                if r.status_code not in (401, 500):
                    return False
            except Exception:
                return False
        return False

    def choose_newbie_choice(self, access_token: str, jwt_token: str, login_url: str, release_version: str) -> bool:
        auth_token = jwt_token or access_token
        proto = create_proto({1: 1, 2: 1, 3: 1})
        cipher = AES.new(Config.AES_KEY, AES.MODE_CBC, Config.AES_IV)
        payload = cipher.encrypt(pad(proto, AES.block_size))
        base = login_url.rstrip("/")
        url = f"{base}/ChooseNewbieChoice"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0] or "loginbp.ppmainecoonghj.com"
        for rver in _rel_candidates(release_version, host_hdr):
            hdrs = self._unity_headers(host_hdr, rver, auth_token)
            try:
                with _make_httpx_client() as hx:
                    r = hx.post(url, headers=hdrs, content=payload, timeout=6.0)
                if r.status_code == 200:
                    _HTTP_REL_OVERRIDE[host_hdr] = rver
                    return True
                if r.status_code not in (401, 500):
                    return False
            except Exception:
                return False
        return False

    def get_login_data(self, payload: bytes, jwt_token: str, server_url: str, release_version: str) -> Optional[Dict[str, Any]]:
        base = server_url.rstrip("/")
        url = f"{base}/GetLoginData"
        host_hdr = base.replace("https://", "").replace("http://", "").split("/")[0]
        for rver in _rel_candidates(release_version, host_hdr):
            hdrs = self._unity_headers(host_hdr, rver, jwt_token)
            try:
                with _make_httpx_client() as hx:
                    resp = hx.post(url, headers=hdrs, content=payload, timeout=10.0)
                if resp.status_code in (401, 500):
                    continue
                if resp.status_code != 200 or len(resp.content) < 20:
                    return None
                for off in [0, 64, 48, 32, 16, 8, 4]:
                    if off >= len(resp.content):
                        continue
                    cand = decode_protobuf_dict(resp.content[off:])
                    if cand and any((k in cand or int(k) in cand) for k in ("6", "7", "14", "4", "1")):
                        _HTTP_REL_OVERRIDE[host_hdr] = rver
                        return cand
                return None
            except Exception:
                return None
        return None


def _save_account_record(data: Dict[str, Any], output_filename: Optional[str] = None) -> None:
    filename = output_filename or Config.ACCOUNTS_FILE
    with _FILE_LOCK:
        existing = []
        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    content = json.load(f)
                    if isinstance(content, list):
                        existing = content
            except Exception:
                existing = []
        for acc in existing:
            if str(acc.get("uid")) == str(data.get("uid")):
                return
        existing.append(data)
        try:
            tmp = filename + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(existing, f, indent=2)
            os.replace(tmp, filename)
        except Exception:
            pass


class AccountGenerator:
    @classmethod
    def create_one(
        cls,
        region: str = "BD",
        prefix: str = "ARAFATH",
        session: Optional[requests.Session] = None,
        custom_password: Optional[str] = None,
        output_filename: Optional[str] = None,
        active_mode: bool = True,
        callback=None,
    ) -> Optional[Dict[str, Any]]:
        api = GarenaClient(session)

        def _gd(rj, k):
            if not rj:
                return None
            v = rj.get(str(k))
            if isinstance(v, dict) and "data" in v:
                return v["data"]
            if k in rj and not isinstance(rj[k], dict):
                return rj[k]
            if isinstance(v, dict):
                return v.get("data")
            return None

        eff_region = canonical_region(region)
        release_v, game_version, login_url, gop_url, app_version = fetch_version_config(eff_region, api.session)
        lang = registration_lang(eff_region)

        for _attempt in range(2):
            try:
                password = custom_password or generate_password()

                uid = api.register_account(password, gop_url, app_version, status_cb=callback, region=eff_region)
                if not uid:
                    if callback and api.last_error:
                        callback(f"[WARN] {api.last_error}")
                    if "429" in api.last_error:
                        break
                    continue

                tok = api.grant_token(uid, password, gop_url, app_version, region=eff_region)
                if not tok:
                    if callback and api.last_error:
                        callback(f"[WARN] {api.last_error}")
                    continue

                open_id = tok["open_id"]
                access_token = tok["access_token"]
                platform = tok.get("platform", 4)
                client_ip = random.choice(REGIONAL_IPS.get(eff_region, REGIONAL_IPS["BD"]))
                device_id = f"Google|{uuid.uuid4()}"
                dev_tuple = random.choice(DEVICES)
                _save_device_entry(str(uid), device_id, client_ip, dev_tuple)
                dev_prof = {
                    "model": dev_tuple[0],
                    "system_software": dev_tuple[1],
                    "gpu_renderer": dev_tuple[2],
                    "gpu_version": dev_tuple[3],
                }

                nick = generate_random_name(prefix)
                mreg_nick = api.major_register(release_v, access_token, open_id, nick, Config.GAME_VERSION, login_url, lang, prefix=prefix)
                if not mreg_nick:
                    if callback and api.last_error:
                        callback(f"[WARN] {api.last_error}")
                    continue
                nick = mreg_nick

                eff_rel = release_v or "OB56"
                eff_gv = Config.GAME_VERSION
                eff_cvc = Config.GAME_VERSION_CODE

                major_payload, login_payload = build_login_and_data_payloads(
                    access_token, open_id, platform, eff_gv, lang, eff_region, client_ip,
                    device_id=device_id, device_profile=dev_prof, client_version_code=eff_cvc
                )

                res_json = None
                for _login_att in range(3):
                    mp, lp = build_login_and_data_payloads(
                        access_token, open_id, platform, eff_gv, lang, eff_region, client_ip,
                        device_id=device_id, device_profile=dev_prof, client_version_code=eff_cvc
                    )
                    res_json = api.major_login(mp, login_url, eff_rel)
                    if res_json and (("8" in res_json) or (8 in res_json)):
                        major_payload = mp
                        login_payload = lp
                        break
                    time.sleep(0.01)

                if not res_json:
                    if callback and api.last_error:
                        callback(f"[WARN] {api.last_error}")
                    continue

                jwt_token = _gd(res_json, 8)
                server_url_raw = _gd(res_json, 10)
                account_id = _gd(res_json, 1)

                if not jwt_token:
                    continue

                if not server_url_raw:
                    api.choose_region(eff_region, jwt_token, login_url, eff_rel)
                    for _login_att2 in range(3):
                        mp2, lp2 = build_login_and_data_payloads(
                            access_token, open_id, platform, eff_gv, lang, eff_region, client_ip,
                            device_id=device_id, device_profile=dev_prof, client_version_code=eff_cvc
                        )
                        res_json2 = api.major_login(mp2, login_url, eff_rel)
                        if res_json2 and (("10" in res_json2) or (10 in res_json2)):
                            res_json = res_json2
                            login_payload = lp2
                            break
                        time.sleep(0.01)

                    jwt_token = _gd(res_json, 8) or jwt_token
                    server_url_raw = _gd(res_json, 10)
                    account_id = _gd(res_json, 1) or account_id

                if not account_id and jwt_token:
                    try:
                        import base64 as _b64
                        _jp = jwt_token.split(".")[1]
                        _jp += "=" * (-len(_jp) % 4)
                        account_id = json.loads(_b64.urlsafe_b64decode(_jp)).get("account_id")
                    except Exception:
                        pass

                if not server_url_raw:
                    continue
                if eff_region == "IND" and ("client.ind.freefiremobile.com" in str(server_url_raw) or "ppmainecoonghj.com" in str(server_url_raw)):
                    server_url_raw = "https://clientbp.freefireind.in"
                elif eff_region in ("BR", "US", "NA", "SAC") and "ppmainecoonghj.com" in str(server_url_raw):
                    server_url_raw = "https://client.us.freefiremobile.com"

                server_time = _gd(res_json, 21)
                aes_ak = _gd(res_json, 22)
                iv_i = _gd(res_json, 23)
                if "__RAW_HEX__" in res_json and "__OFFSET__" in res_json:
                    try:
                        _raw = bytes.fromhex(res_json["__RAW_HEX__"])[int(res_json["__OFFSET__"]):]
                        _off = 0
                        _rf = {}
                        while _off < len(_raw):
                            _tag, _off = decode_varint(_raw, _off)
                            if _tag is None:
                                break
                            _fn, _wt = _tag >> 3, _tag & 7
                            if _wt == 0:
                                _, _off = decode_varint(_raw, _off)
                            elif _wt == 2:
                                _ln, _off = decode_varint(_raw, _off)
                                if _ln is None or _off + _ln > len(_raw):
                                    break
                                _rf[_fn] = _raw[_off:_off + _ln]
                                _off += _ln
                            elif _wt == 1:
                                _off += 8
                            elif _wt == 5:
                                _off += 4
                            else:
                                break
                        if isinstance(_rf.get(22), (bytes, bytearray)) and len(_rf[22]) == 16:
                            aes_ak = _rf[22]
                        if isinstance(_rf.get(23), (bytes, bytearray)) and len(_rf[23]) == 16:
                            iv_i = _rf[23]
                    except Exception:
                        pass
                ak_hex = (aes_ak.hex() if isinstance(aes_ak, (bytes, bytearray)) else (str(aes_ak).encode("latin1").hex() if isinstance(aes_ak, str) and len(aes_ak) == 16 else (str(aes_ak) if aes_ak else "")))
                iv_hex = (iv_i.hex() if isinstance(iv_i, (bytes, bytearray)) else (str(iv_i).encode("latin1").hex() if isinstance(iv_i, str) and len(iv_i) == 16 else (str(iv_i) if iv_i else "")))
                st_val = int(server_time) if (server_time and str(server_time).isdigit()) else int(time.time())

                level = 1
                exp = 0
                func_addrs = "" if eff_region == "IND" else "202.81.106.94:39699"
                info_addrs = "" if eff_region == "IND" else "202.81.106.13:39801"

                if active_mode:
                    try:
                        ld_data = api.get_login_data(login_payload, jwt_token, server_url_raw, eff_rel)
                        if ld_data:
                            def _gf(f, d=None):
                                v = ld_data.get(str(f), {}).get("data")
                                return v if v is not None else d
                            level = int(_gf(6, 2) or 2)
                            exp = int(_gf(7, 48) or 48)
                            nick = _gf(4, nick) or nick
                            func_addrs = _gf(14, func_addrs) or func_addrs
                            info_addrs = _gf(32, info_addrs) or info_addrs
                            acc_id_ld = _gf(1)
                            if acc_id_ld:
                                account_id = acc_id_ld
                        else:
                            level = 2
                            exp = 48
                    except Exception:
                        level = 2
                        exp = 48

                    try:
                        api.choose_newbie_choice(access_token, jwt_token, login_url, eff_rel)
                    except Exception:
                        pass

                    record = {
                        "uid": str(uid),
                        "password": password,
                        "account_id": str(account_id or ""),
                        "name": nick,
                        "region": eff_region,
                        "date_created": now_str(),
                        "jwt_token": jwt_token,
                        "server_url": server_url_raw,
                        "functional_addrs": func_addrs,
                        "informational_addrs": info_addrs,
                        "open_id": open_id,
                        "platform": str(platform),
                        "access_token": access_token,
                        "server_time": st_val,
                        "aes_ak": ak_hex,
                        "iv_i": iv_hex,
                        "release_version": eff_rel,
                        "client_version": eff_gv,
                        "client_version_code": eff_cvc,
                        "activation": True,
                        "activated": True,
                        "status": "ACTIVE",
                        "password_source": "custom" if custom_password else "generated",
                        "level": level,
                        "exp": exp,
                        "bio": None,
                        "bio_status": False,
                    }
                else:
                    record = {
                        "uid": str(uid),
                        "password": password,
                        "account_id": str(account_id or ""),
                        "name": nick,
                        "region": eff_region,
                        "date_created": now_str(),
                        "jwt_token": jwt_token,
                        "server_url": server_url_raw,
                        "functional_addrs": func_addrs,
                        "informational_addrs": info_addrs,
                        "open_id": open_id,
                        "platform": str(platform),
                        "access_token": access_token,
                        "server_time": st_val,
                        "aes_ak": ak_hex,
                        "iv_i": iv_hex,
                        "release_version": eff_rel,
                        "client_version": eff_gv,
                        "client_version_code": eff_cvc,
                        "activation": False,
                        "activated": False,
                        "status": "NON-ACTIVE",
                        "password_source": "custom" if custom_password else "generated",
                        "level": 1,
                        "exp": 0,
                        "bio": None,
                        "bio_status": False,
                    }

                _save_account_record(record, output_filename)
                return record

            except Exception:
                time.sleep(0.1)

        return None

    @classmethod
    def generate_batch(
        cls,
        count: int = 4,
        region: str = "BD",
        prefix: str = "ARAFATH",
        active_mode: bool = True,
        callback=None,
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        cb_lock = threading.Lock()

        def _emit(msg: str):
            if callback:
                with cb_lock:
                    callback(msg)

        mode_label = "Active" if active_mode else "Non-Active"
        _emit(f"[Dev Arafath] Initializing {mode_label} Guest Generation ({count} accounts, Region: {region})...")

        def _worker(idx: int) -> Optional[Dict[str, Any]]:
            _emit(f"[Account {idx}/{count}] Generating guest credentials ({prefix}_)...")
            acc = cls.create_one(region=region, prefix=prefix, active_mode=active_mode, callback=_emit)
            if acc:
                _emit(f"[OK] [Account {idx}/{count}] Created: {acc.get('name')} | UID: {acc.get('uid')} | Status: {acc.get('status')}")
                return acc
            _emit(f"[WARN] [Account {idx}/{count}] Generation failed, retrying...")
            retry_acc = cls.create_one(region=region, prefix=prefix, active_mode=active_mode, callback=_emit)
            if retry_acc:
                _emit(f"[OK] [Account {idx}/{count}] Created: {retry_acc.get('name')} | UID: {retry_acc.get('uid')}")
                return retry_acc
            return None

        max_workers = min(max(1, count), 4)
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = [pool.submit(_worker, idx) for idx in range(1, count + 1)]
            for fut in as_completed(futures):
                try:
                    acc = fut.result()
                    if acc:
                        results.append(acc)
                except Exception:
                    pass

        _emit(f"Generated {len(results)}/{count} ARAFATH accounts successfully.")
        return results


if __name__ == "__main__":
    print("=" * 64)
    print("  OB56 ARAFATH GLORY BOT — GUEST ACCOUNT GENERATOR (Dev Arafath)")
    print("  [WARNING] Unauthorized stealing/rebranding is prohibited!")
    print("=" * 64)
    res = AccountGenerator.generate_batch(count=4, region="BD", prefix="ARAFATH", callback=lambda m: print(f"[*] {m}"))
    print(f"\nCompleted! Generated {len(res)} accounts.")
    for r in res:
        print(f"UID: {r['uid']} | Password: {r['password']} | Name: {r['name']}")