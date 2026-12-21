import time
import os
import json
import aiohttp
import asyncio
import ssl
import random
import uuid
from datetime import datetime
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from encrypt import HELLXenc_packet
from proto import HELLXcreate_proto, HELLXgenerate_packet, HELLXgenerate_packet_plain, HELLXenc_varint
from Pb2 import MajoRLoGinrEs_pb2, MajoRLoGinrEq_pb2, PorTs_pb2


# ── OB56 update (taken from the real captured client, dumps/) ──────────────────────
# ── OB56 constants (from the user's working project) ──
AES_KEY = b'4>!?DMF*4U+:T$.4'
AES_IV  = b'tru1*eN!tIC.b}j~'
CLIENT_VERSION = "1.135.1"
RELEASE_VERSION = "OB56"
REGION_DEFAULT = "BD"
GETLOGIN_HOST_OTHER = "clientbp.ggpolarbear.com"
MAJOR_LOGIN_URL = "https://loginbp.ppmainecoonghj.com/MajorLogin"

CURRENT_RELEASE = RELEASE_VERSION  # ReleaseVersion header (updated from the version server)
VERSION_REGION = "MENA"         # region sent to the version server
_FALLBACK_APP_VERSION = CLIENT_VERSION
_VERSION_HOSTS = [
    "https://version.ffmax.purplevioleto.com",
    "https://version.ggwhitehawk.com",
    "https://version.common.redflamenco.com",
]
_DALVIK_UA = "Dalvik/2.1.0 (Linux; U; Android 12; SM-G998B Build/SP1A.210812.016)"


async def HELLXget_playstore_version():
    try:
        from google_play_scraper import app as play_scraper
    except Exception:
        return _FALLBACK_APP_VERSION
    loop = asyncio.get_event_loop()
    try:
        res = await loop.run_in_executor(
            None, lambda: play_scraper('com.dts.freefireth', lang='hi', country='id'))
        return res.get("version") or _FALLBACK_APP_VERSION
    except Exception:
        return _FALLBACK_APP_VERSION


async def HELLXfetch_version():
    """returns (client_version, server_url, client_ip, release_version)"""
    global CURRENT_RELEASE
    app_version = await HELLXget_playstore_version()
    for host in _VERSION_HOSTS:
        url = (
            f"{host}/live/ver.php?version={app_version}&lang=en&device=android"
            f"&channel=android&appstore=googleplay&region={VERSION_REGION}"
            f"&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
        )
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status != 200:
                        print(f"HELLX => [VERSION]: {host} HTTP {resp.status}")
                        continue
                    data = await resp.json(content_type=None)
                    ver = data.get("remote_version", "")
                    server_url = data.get("server_url", "")
                    release = data.get("latest_release_version", "")
                    client_ip = data.get("client_ip", "")
                    if ver and server_url:
                        if release:
                            CURRENT_RELEASE = release
                        return ver, server_url, client_ip, CURRENT_RELEASE
                    print(f"HELLX => [VERSION]: {host} returned no version/server_url: {str(data)[:120]}")
        except Exception as e:
            print(f"HELLX => [VERSION]: {host} {e}")
    return "", "", "", CURRENT_RELEASE



async def HELLXfetch_city(ip):
    try:
        url = f"http://ip-api.com/json/{ip}?fields=status,city"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=5) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    if data.get("status") == "success":
                        return data.get("city", "")
    except Exception as e:
        print(f"HELLX => [GEOIP]: {e}")
    return ""


async def HELLXgenerate_access(uid, password, user_agent=None):
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    data = {
        "uid": str(uid),
        "password": str(password),
        "response_type": "token",
        "client_type": "2",
        "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
        "client_id": "100067"
    }
    hdrs = {
        "Host": "100067.connect.garena.com",
        "User-Agent": _DALVIK_UA,
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "close"
    }
    for _ in range(3):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=hdrs, data=data) as response:
                    if response.status == 200:
                        res_data = await response.json(content_type=None)
                        if res_data.get("open_id") and res_data.get("access_token"):
                            return res_data.get("open_id"), res_data.get("access_token")
        except Exception as e:
            print(f"HELLX => [OAUTH]: {e}")
        await asyncio.sleep(0.5)
    return None, None


def _pb_varint(n):
    if n < 0:
        n = (1 << 64) + n
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


def _pb_field(f, v):
    if isinstance(v, bool):
        v = int(v)
    if isinstance(v, int):
        return _pb_varint(f << 3) + _pb_varint(v)
    if isinstance(v, str):
        v = v.encode('utf-8')
    if isinstance(v, (bytes, bytearray)):
        return _pb_varint((f << 3) | 2) + _pb_varint(len(v)) + bytes(v)
    return b""


REAL_106 = 'https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066'

# OB56 - real client build values, taken from the captured working MajorLogin (dumps/RBC_MaJoR_LoGiN.json)
APP_VERSION = CLIENT_VERSION      # fallback for field 7 (the version from the version server is used when available)
def _cfg_region():
    try:
        import json as _j, os as _o
        p = _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "config.json")
        return str(_j.load(open(p, encoding="utf-8")).get("login_region", REGION_DEFAULT)).upper()
    except Exception:
        return REGION_DEFAULT
LOGIN_REGION = _cfg_region()     # field 26: account region. Set "login_region" in config.json ("IND", "BD", "ME", "ID", "BR", "SG"...)


# Static fields of the REAL global-app client (com.dts.freefireth, signature 7428b253..., OB56), taken from the
# captured working MajorLogin / GetLoginData requests (New folder (2)/*.txt). Dynamic fields are set below.
_LOGIN_STATIC = {
    4: 'free fire',
    5: 1,
    8: 'Android OS 9 / API-28 (TP1A.220624.014/S908EXXS2BWA2)',
    9: 'Handheld',
    10: 'AT&T',
    11: 'WIFI',
    12: 1280,
    13: 720,
    14: '240',
    15: 'ARMv7 VFPv3 NEON | 2000 | 2',
    16: 2998,
    17: 'Adreno (TM) 540',
    18: 'OpenGL ES 3.2 (4.5.0 NVIDIA 560.94)',
    21: 'en',
    23: '4',
    24: 'Handheld',
    25: 'samsung SM-S908E',
    30: 1,
    41: 'AT&T',
    42: 'WIFI',
    57: '7428b253defc164018c604a1ebbfebdf',
    60: 128886,
    61: 113791,
    62: 7998,
    63: 5785,
    64: 120361,
    65: 128886,
    66: 120361,
    67: 128886,
    73: 1,
    74: '/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/lib/arm64',
    76: 1,
    77: '2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/base.apk',
    78: 3,
    79: 2,
    81: '64',
    83: '2019121489',
    85: 3,
    86: 'OpenGLES2',
    87: 4095,
    88: 4,
    92: 9622,
    93: 'android',
    94: 'KqsHT1hO1xhyQE4gOz5eq2jezkBXoumfV0v2eLvK19diMOQRnISUlcWJWKey66B09v/TlkvzDswFhx5cm+ApsbUHZxg=',
    95: 61111207,
    96: '{"cur_rate":null,"support_etc2":false}',
    97: 1,
    98: 1,
    99: '4',
    100: '4',
    102: 'JR\x17\x17XZ_\x08HS\x0e\x17\x0eX\x11\r\x17:]\x05\x08T\\s\t\x14\x07j\x15\x07R[CkZ\x01b',
    104: 66549,
    105: 1,
    106: 'https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685',
    107: '1.d730388340c30660',
}
# fields that only GetLoginData carries (and the different value of field 99)
_LOGIN_DATA_EXTRA = {
    90: 'Chāndpur',
    91: 'E',
    99: '0',
    103: 1,
}
# field 108 = "GGRE" security token of the real client (per-request, not required by the login server)
_FIELD_108_HEX = '474752450101010074020000a1c032da9739fca9d42675b36ae2d8bb1eb62363db9e9aacf5e31b69bba429f196af2a8d07fc613241718f7b614109fa3ad737f74ed07d8102719606abe4a08b9535b4edebc820f32a71b5ec6c13691b95ff26dc3fc04c7b56961743ba398580cc82fe653005f417a05814f4d9a724a4b0c88954c141c765de7ee4833cf72db56cb65b041440fbc85cb901eb6a8c391989645e18233d40eb488411d71cda9af027b9746d05a8d4eafa737db9dd4a876eee8ccb5a7d76ae9ac3c786a2e601bc0ebd50696a34b3b0e0e6ba74b4608cd73b3a513acda9eddc05d23dad74b4840d99e1c7abb7d880c1519806124ba63aeda42a5658e45b7311d5a7d0e1d1e17c95bb83c9f23c6d5ffa32ef2aa1314084727fff95704f5194e2f79cd02c5dd5407a31fade65f53246d7f1f2672ebad8ecbd5cef2f55358f20307b80642f2b694bb34bb51a3eebf615f9e0dc8157f15adea4fb1187daeaf11141c5f4299bdfebf5da802ffcaa2d2c1dcda0ecba2af2fb95a03a93a60189508f1d55a3e8759fc12f1589a40be776f941250127a3a4c50cfb3c5272201181c615a479ff73b269f4d0ad427ec9579fec714ce46821db1285f3aa6c4ac08c18d209dd1db665c497f24926fb63ffc299236bc12b8b0a8eec7b02fa1bd2a0d163b52520706a96aeda5b715144ad6f43760ac1b8e64d5513c4eb0a7beb8f1fc45acc92a8f7cee77fee3e3411a94fb81921ab347a61284d2031899677a0efe11a4fa40a46e53ff3d9e1e333de215eeaab16d8f16885c45f1a11cf28d4fe3d08f58d34a0a326bb9bc4374fc5ebf3f8df781630b04d106791397c26a37f891aeb1722b72c3c21789f0753d63d508b2705d62a4b5671aefae8e902c041dea04bdbf71523a85bbbb3798e162133017d4751665cd1f6f3959dd5d48d7873541b8c0ade5731e94b8177f6b089'


def HELLXbuild_major_login(open_id, access_token, version=None, client_ip="", city="", platform=4, login_data=False):
    """MajorLogin / GetLoginData payload = the real global client (OB56). Only the per-login fields change."""
    P = dict(_LOGIN_STATIC)
    if login_data:
        P.update(_LOGIN_DATA_EXTRA)
        if city:
            P[90] = str(city)
    P[3] = time.strftime("%Y-%m-%d %H:%M:%S")
    P[7] = str(version or APP_VERSION)
    # stable device id per account (a random one on every login looks fishy to the server)
    P[19] = "Google|" + str(uuid.uuid5(uuid.NAMESPACE_URL, "hellx-device-" + str(open_id)))
    P[20] = client_ip or "103.145.210.141"
    P[22] = str(open_id); P[26] = LOGIN_REGION; P[29] = str(access_token)
    try:
        import json as _j, os as _o
        _c = _j.load(open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "config.json"), encoding="utf-8"))
        if _c.get("send_field_108", True):
            P[108] = bytes.fromhex(_FIELD_108_HEX)
    except Exception:
        pass

    body = b"".join(_pb_field(k, P[k]) for k in sorted(P))
    cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    return cipher.encrypt(pad(body, AES.block_size))


def HELLXbuild_get_login_data_payload(open_id, access_token, version=None, client_ip="", city=""):
    # OB56: GetLoginData receives the same payload as MajorLogin
    return HELLXbuild_major_login(open_id, access_token, version, client_ip, city, login_data=True)




async def HELLXmajor_login(payload, headers, server_url=MAJOR_LOGIN_URL.rsplit("MajorLogin",1)[0]):
    if not server_url.startswith("http"):
        server_url = "https://" + server_url
    url = server_url.rstrip("/") + "/MajorLogin"
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    async with aiohttp.ClientSession() as session:
        async with session.post(url, data=payload, headers=headers, ssl=ssl_context) as response:
            body = await response.read()
            if response.status == 200 and len(body) >= 40:
                return body
            print(f"HELLX => [AUTH]: MajorLogin HTTP {response.status} len={len(body)} url={url} body={body[:120]!r}")
            try:
                import json as _j, time as _t
                dbg = {"status": response.status, "url": url, "resp_headers": dict(response.headers),
                       "resp_body_hex": body.hex(), "req_headers": {k: v for k, v in headers.items()},
                       "login_region": LOGIN_REGION}
                try:
                    from Crypto.Cipher import AES as _A
                    from Crypto.Util.Padding import unpad as _u
                    b = body[:len(body) - len(body) % 16]
                    dbg["resp_aes_try"] = _u(_A.new(AES_KEY, _A.MODE_CBC, AES_IV).decrypt(b), 16).hex()
                except Exception as _e:
                    dbg["resp_aes_try"] = "n/a: %s" % _e
                fn = "debug_majorlogin_%d.json" % int(_t.time())
                _j.dump(dbg, open(fn, "w", encoding="utf-8"), indent=2)
                print(f"HELLX => [AUTH]: debug saved to {fn} (send it, it has NO password/token)")
            except Exception as _e:
                print(f"HELLX => [AUTH]: debug dump failed: {_e}")
            return None
async def HELLXget_login_data(base_url, open_id, access_token, token, headers, version=None, client_ip="129.45.8.219", city="Oran"):
    if not base_url:
        print(f"HELLX => [AUTH]: GetLoginData FAILED - Invalid URL: '{base_url}'")
        return None
    if not base_url.startswith("http"):
        base_url = "https://" + base_url
    url = f"{base_url}/GetLoginData"
    payload = HELLXbuild_get_login_data_payload(open_id, access_token, version, client_ip, city)
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    current_headers = headers.copy()
    current_headers['Authorization'] = f"Bearer {token}"
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(url, data=payload, headers=current_headers, ssl=ssl_context, timeout=30) as response:
                if response.status == 200:
                    return await response.read()
                print(f"HELLX => [AUTH]: GetLoginData HTTP {response.status} from {url}")
                return None
        except Exception as e:
            print(f"HELLX => [AUTH]: GetLoginData Exception: {e}")
            return None
MAJOR_LOGIN_OFFSET = 0   # where the valid protobuf starts inside the response (set by the decoder)

def HELLXdecode_major_login(response_bytes):
    """OB55 responses can carry extra leading bytes -> 'Wire format was corrupt'.
    Try the whole buffer first, then scan offsets until a valid MajorLoginRes
    (with account_uid + token) is found. Never raises."""
    global MAJOR_LOGIN_OFFSET
    MAJOR_LOGIN_OFFSET = 0
    proto = MajoRLoGinrEs_pb2.MajorLoginRes()
    try:
        proto.ParseFromString(response_bytes)
        if proto.account_uid and proto.token:
            return proto
    except Exception:
        pass
    for off in range(1, min(128, len(response_bytes))):
        try:
            cand = MajoRLoGinrEs_pb2.MajorLoginRes()
            cand.ParseFromString(response_bytes[off:])
            if cand.account_uid and cand.token:
                MAJOR_LOGIN_OFFSET = off
                return cand
        except Exception:
            continue
    print(f"HELLX => [AUTH]: MajorLoginRes could not be parsed. len={len(response_bytes)} head={response_bytes[:48].hex()}")
    return MajoRLoGinrEs_pb2.MajorLoginRes()
def HELLXdecode_login_data(response_bytes):
    proto = PorTs_pb2.GetLoginData()
    proto.ParseFromString(response_bytes)
    return proto
def HELLXbuild_auth_startup(uid, token, timestamp, key, iv):
    uid_hex = hex(int(uid))[2:]
    uid_length = len(uid_hex)
    r = hex(timestamp)
    f = str(r)[2:]
    if len(f) == 1:
        f = "0" + f
    encrypted_timestamp = f
    encrypted_account_token = token.encode().hex()
    encrypted_packet = HELLXenc_packet(encrypted_account_token, key, iv)
    length_val = len(encrypted_packet) // 2
    length_hex = hex(length_val)[2:].zfill(4)
    if uid_length == 9:
        headers = '0000000'
    elif uid_length == 8:
        headers = '00000000'
    elif uid_length == 10:
        headers = '000000'
    elif uid_length == 7:
        headers = '000000000'
    else:
        headers = '0000000'
    return f"0115{headers}{uid_hex}{encrypted_timestamp}0000{length_hex}{encrypted_packet}"
def HELLXbuild_chat_startup_ob55(uid, token, timestamp, key, iv):
    """OB55 chat-server startup auth (opcode 6d19). Returns hex string."""
    K = bytes.fromhex(key) if isinstance(key, str) else key
    V = bytes.fromhex(iv) if isinstance(iv, str) else iv
    ct = AES.new(K, AES.MODE_CBC, V).encrypt(pad(token.encode('utf-8'), AES.block_size))
    header = bytes.fromhex('6d19') + int(uid).to_bytes(8, 'big') + int(timestamp).to_bytes(4, 'big') + len(ct).to_bytes(4, 'big')
    return (header + ct).hex()


def HELLXbuild_online_auth_ob55(uid, token, timestamp, key, iv):
    """OB55 online-server auth (opcode 830c). Returns hex string."""
    K = bytes.fromhex(key) if isinstance(key, str) else key
    V = bytes.fromhex(iv) if isinstance(iv, str) else iv
    enc = AES.new(K, AES.MODE_CBC, V).encrypt(pad(token.encode('utf-8'), 16))
    pkt = bytes.fromhex('830c') + int(uid).to_bytes(8, 'big') + int(timestamp).to_bytes(4, 'big') + len(enc).to_bytes(8, 'big') + enc
    return pkt.hex()




def HELLXregion_byte(region=None):
    """2nd byte of the TCP opcodes (online auth / keep-alive): BD,ID -> 19, IND -> 14, everything else (ME...) -> 15."""
    r = str(region or LOGIN_REGION or "").upper()
    return "19" if r in ("BD", "ID") else ("14" if r == "IND" else "15")


def HELLXkeepalive_bytes(region=None):
    return bytes.fromhex("02" + HELLXregion_byte(region))


def HELLXbuild_online_auth_ref(uid, token, timestamp, key, iv, region=None):
    """Online-server login packet of the working OB56 reference (tcp-vip):
       <rand 0x65..0x95><region byte> | uid(8) | timestamp(4) | 00000000 | NOW(4) | len(4) | AES(token)"""
    import random as _r
    K = bytes.fromhex(key) if isinstance(key, str) else key
    V = bytes.fromhex(iv) if isinstance(iv, str) else iv
    enc = AES.new(K, AES.MODE_CBC, V).encrypt(pad(token.encode("utf-8"), 16))
    prefix = "%02x%s" % (_r.randint(101, 149), HELLXregion_byte(region))
    return bytes.fromhex(
        prefix + f"{int(uid):016x}" + f"{int(timestamp):08x}" + "00000000" + f"{int(time.time()):08x}"
        + f"{len(enc):08x}"
    ) + enc


async def HELLXping_login(login_base=None):
    """POST <login server>/Ping with an AES-encrypted empty body (the reference does this between MajorLogin and GetLoginData)."""
    import aiohttp as _ah, ssl as _ssl
    base = (login_base or MAJOR_LOGIN_URL.rsplit("MajorLogin", 1)[0]).rstrip("/")
    ctx = _ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = _ssl.CERT_NONE
    hdrs = {
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*", "Accept-Encoding": "deflate, gzip", "Authorization": "Bearer",
        "Content-Type": "application/x-www-form-urlencoded", "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())), "ReleaseVersion": CURRENT_RELEASE, "X-Unity-Version": "2018.4.12f1",
    }
    body = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(b"", 16))
    try:
        async with _ah.ClientSession() as s:
            async with s.post(base + "/Ping", data=body, headers=hdrs, ssl=ctx, timeout=_ah.ClientTimeout(total=8)) as r:
                return r.status
    except Exception:
        return None


def HELLXbuild_online_auth_variants(uid, token, timestamp, key, iv):
    """Candidate online-server login sequences (lists of raw packets). The bot tries them in order
    (config.json "online_auth_mode": "auto" or one of the names below)."""
    K = bytes.fromhex(key) if isinstance(key, str) else key
    V = bytes.fromhex(iv) if isinstance(iv, str) else iv
    enc = AES.new(K, AES.MODE_CBC, V).encrypt(pad(token.encode('utf-8'), 16))
    uid_b = int(uid).to_bytes(8, 'big'); ts_b = int(timestamp).to_bytes(4, 'big')
    variants = {
        "ref": [HELLXbuild_online_auth_ref(uid, token, timestamp, K, V)],
        # OB55 layout used before: 830c | uid(8) | ts(4) | len(8) | enc(token)
        "simple": [bytes.fromhex('830c') + uid_b + ts_b + len(enc).to_bytes(8, 'big') + enc],
        # same but with a 4-byte length (like the 6d19 chat startup packet)
        "len4": [bytes.fromhex('830c') + uid_b + ts_b + len(enc).to_bytes(4, 'big') + enc],
    }
    # same layouts but encrypted with the static OB56 AES_KEY / AES_IV instead of the key from MajorLogin
    enc_s = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(token.encode('utf-8'), 16))
    variants["simple_static"] = [bytes.fromhex('830c') + uid_b + ts_b + len(enc_s).to_bytes(8, 'big') + enc_s]
    variants["len4_static"] = [bytes.fromhex('830c') + uid_b + ts_b + len(enc_s).to_bytes(4, 'big') + enc_s]
    # probe: random bytes. If the server answers exactly like it does to real packets, the answer is just
    # "can't parse", i.e. our packet never gets as far as being validated.
    # other opcodes that exist in this code base: the chat-server startup packet (6d19) and the classic 0115 login
    try:
        variants["chat_6d19"] = [bytes.fromhex(HELLXbuild_chat_startup_ob55(uid, token, timestamp, K, V))]
    except Exception as e:
        print(f"HELLX => [AUTH]: 6d19 variant failed: {e}")
    try:
        variants["classic_0115"] = [bytes.fromhex(HELLXbuild_auth_startup(uid, token, int(timestamp), K, V))]
    except Exception as e:
        print(f"HELLX => [AUTH]: 0115 variant failed: {e}")
    try:
        variants["chat_6d19_static"] = [bytes.fromhex(HELLXbuild_chat_startup_ob55(uid, token, timestamp, AES_KEY, AES_IV))]
    except Exception:
        pass
    variants["probe"] = [os.urandom(40)]
    try:
        variants["full"] = list(HELLXbuild_post_auth_packets(uid, token, K, V))
    except Exception as e:
        print(f"HELLX => [AUTH]: full handshake build failed: {e}")
    return variants


_PKT2_INNER_BLOB = bytes.fromhex(
    '6db490eb03aadf4f1901d5762b2a15959a10cd867a845c4105a27aed4faad29b'
    '6889119641a5e0ec13d3a25855acfc12635979c40be6d74ab1c3023b9c664eaf'
    '3e4d75d02cf7233a056713efa599142bffa45cb0e1a3b8099ec0cd50ce3a5544'
    '69559bf663164e1a3577aa6e3f019a7103ef6d153ef39d18525499628c76cf5a'
    '0cdb0ea3001a6080bd5caf27684934e656eec792ca6096a57e9f0091ed07b78b'
    '2f2dc58993c2fdad15bf0b001c26d8dfd28cd217407d7e04bac5651d75cfeb60'
    '94213583a836566fa7425881bdfd915f25c00e469de2ffcaf975d799547101bd'
    'a95b4a9b38bb5555e37cce84fc515596f03f6f513b4e6332b4283fc68543fe35'
    '96272093a1bf4989438a99272b482addabd7910dad1031efa836d3bfdfb26cb6'
    'd9a718fb7852820722507692393161f747d74e1e95874911f3334f9e5ac6bd17'
    '998d094696e736db326314b4301644717e22a280a0aa33b5a07e7609e127b9ad'
    '803afa3291407088d76e35eac163f951a0fc1349d3db022e63b0670fea37585c'
    '15151c4f032174cbcf01ffc9656d14846123ab1c37df3b4960c3c37234bb7d97'
    '0ec8085337e1c7f6dc3aa7761352c9257f7a00461a4cac9840918308084851e0'
    '0160a84494b2f1067711725f4b711f3140578e826a28ce142abe11871b9064a3'
    'eecffe4bae380a66bed4d20ec6'
)

def HELLXbuild_post_auth_packets(uid, jwt_token, key, iv):
    # uid as 8 bytes (modern uids do not fit in 4 bytes / an odd number of hex digits)
    uid_pad = hex(int(uid))[2:].zfill(16)

    jwt_bytes = jwt_token.encode()
    cipher1 = AES.new(key, AES.MODE_CBC, iv)
    enc_jwt = cipher1.encrypt(pad(jwt_bytes, AES.block_size))
    enc_len_hex = hex(len(enc_jwt))[2:].zfill(8)
    pkt1 = bytes.fromhex('830c' + enc_len_hex + uid_pad) + enc_jwt

    inner = _PKT2_INNER_BLOB
    inner_len_varint = HELLXenc_varint(len(inner))
    field1_tag = b'\x0a'
    inner_wrapped = field1_tag + inner_len_varint + inner
    field2_content = HELLXenc_varint(2) + HELLXenc_varint(len(inner_wrapped)) + inner_wrapped
    pkt2_proto = b'\x08\x02\x12' + HELLXenc_varint(len(inner_wrapped)) + inner_wrapped
    cipher2 = AES.new(key, AES.MODE_CBC, iv)
    enc2 = cipher2.encrypt(pad(pkt2_proto, AES.block_size))
    enc2_len_hex = hex(len(enc2))[2:].zfill(8)
    pkt2 = bytes.fromhex('280c' + enc2_len_hex) + enc2

    fields_pkt3 = {1: 6, 2: {1: 3, 2: "2019120816", 3: 1}}
    proto3 = HELLXcreate_proto(fields_pkt3)
    cipher3 = AES.new(key, AES.MODE_CBC, iv)
    enc3 = cipher3.encrypt(pad(proto3, AES.block_size))
    enc3_len_hex = hex(len(enc3))[2:].zfill(8)
    pkt3 = bytes.fromhex('1d0c' + enc3_len_hex) + enc3

    fields_pkt4 = {1: 7, 2: b''}
    proto4 = HELLXcreate_proto(fields_pkt4)
    cipher4 = AES.new(key, AES.MODE_CBC, iv)
    enc4 = cipher4.encrypt(pad(proto4, AES.block_size))
    enc4_len_hex = hex(len(enc4))[2:].zfill(8)
    pkt4 = bytes.fromhex('280c' + enc4_len_hex) + enc4

    return pkt1, pkt2, pkt3, pkt4
def HELLXbuild_ping_packet(key, iv):
    fields = {
        1: 15,
        2: {
            1: 804266360,
            2: 1
        }
    }
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '0515', key, iv)
def HELLXbuild_accept_invite(owner_uid, code, key, iv, region="MENA"):
    """Accept-invite packet (0515) - layout taken from MahirAccepted of bot_arabiic (OB55)."""
    uid = owner_uid
    fields = {
        1: 4,
        2: {
            1: int(owner_uid), 3: int(owner_uid),
            4: "rYUW\u0017\t\u0007NR\u000f\u0005\u0004\\W\u0002\u000fV\u0004TPQ\u0003\u000f\u0005\u0004]\u0005\u000b\u0000\u0002W\u0005\r\nVY\u0004\u0007\u0007\u0007\u0017\u0001\bNQ\fS\u0005\u000e\u0006\f\u0005\rT\u0002\r\u0000TS\u0007U\u0004X\u0006RY\u0005\u0003\u0003SW\u0000\u000eQ\u0000^\u0014\u0003\u0004JXS\u000f\u0000g{gqfePblEZJp{_xU\bmQW\f\u0007\u000f\u0015\u0007H\\U^CHXh@Ax`\u000f~\rPN~Nz\\\u001fr_ckPU\u000b\u0015\u0005\u0003Ekfp\u007fcY\u0001nWV\u0002\u0005azE~N\u0007HTg\u0007w}@\u0002{\t\u0013\u0001NeNP]DUf|]ugINs{\u0001\\rAgB_\u0004fA]\u0004\r\u001a\u0000HpOv\\\u0005|gS\u0019\\A\u007fWW\u0003\u007fTqFGi\u0004Qr\u0019dW\u0004\u0011\rD\u0002yeZ]A\u0016a\u0007Ungeg\u0007E\\P\u001b\u000b\u0004\u0005dd\ff\r\u000f\u0017\t\u000fNRyZd\u0012tZ\fe\u0007AGv\u007fw]{P\u001c\u007f\u000ff\u0005ZJK\u0004\u0005\u0014\u0001Jgq\u001frymsB\u0001\u000fd`\u001bj~[}\u0004SDZ|IxKB\u0000\n\u0011\u0002J^`tjYN\u0007WQdE[PQ\u0002_{VP`S\t\u007f\u001dP\n\u000f\u000f\u0015\u0004\u0004L{V\u0003@yP[rgJ{Hpk\u0001\u000bw\u0001Agt_\u0003HxPc\u000b\u0017\u0005E`y\ngWoy\u0006S{A\u001b``Y\u0002Xzw}dDWOKsg\t\u0013\u000eNf\u000e\\`\u0005AwJc\u0003BM\u0001^\u0000R\u0002Qoh]tbS~`G\r\u001a\u0004HibAQ\u000f^XNt~kDUWaeaNqcLQ]Py[G\u0004",
            8: 1,
            9: {1: "08FBA33CFF105FDD02030A01111100000003000100020000B687046B0D6D2083467625141101030175a63c900e748c3f6a311e04000000ff00040202cacfa16d", 2: 197, 3: "735154531406054a035305025a0e50560f5100040250020f5e0401520653000303505e0d520302501500064d705548424e1f051a001e12040a441d45677f5a56477574565e4f6274451d585849005a4f456d5b64670c1400496d017842740c670100040069536e72586c02016e657e566b524403081500044d0d515b637f757c19095c7c510b00417f565e5e066f5b584d6e02400a160e4d58496d0177400e750763605c575d0f7d5f475e5f4c407f4b60534b0b140549751e66407a4860726e44400e6103557e515c646f43577106077b60051b0f4b4e474e58457e4f615c01406000051e0361516e7b67614e040102540c1609004a0e40730f62517f446a135179507e706850547f7e7a67795553597c0a1206445b456640046265725c4d505d446d50737b7c42035970486370645e0b12034d506f5c7a1c554f574b0e765a0f0a7364505203477569456c6c420f0a1604014b647149136c186f795f5d78755e550e7842545e53747b08705f7f5d0a14004a08666b5a5b5f00045c7f5e584d72584262705f56055c61475564790515004b76514178587f52797a0f077a070953507d7f4d784f794f667b4256081b0e4a75627d4778417a06717574747c4c78557b4b7a0a697f0e714573600a", 4: "{Y_R", 6: 13, 7: "1c6f017306741513", 8: "2.126.22", 9: 2, 10: 1, 11: "036262535136784d584e38742b416456324b796f566c6537392f763672324d4773683377706379634f6b6b6f7447397934523930517432797246474c464c624c777a7747344d4d5257623146756d2b6556777a62597736743973492b787059612f55596e43465a59485235713348705830306c485a6f3632565145574e7145705866414c38734a754646575247386d376f5444566a4c484c576e714c52576f4e653236437a734c346a4144482b71694b55384d71476c5936546669544863716c487a345568463869396a365233366d49774b71746c36714f797568513854367945714b69742f45466d2b3636634b787649304f384d6c41385166454b6253467366477a2f30684e6a543873305369722f3962635a2f4679376c752f61632f366765704d415734566b442b36374f535756473665377a775a79312b797a42334b70632b7571782b577437414d39727761644439575765704570567849526d66654f5847627775787a68574b5664344c49586f415a364b387063647450627953575857455135706a542b653669365a2f6177444a3179356f774d5a534f64487262392b7877424a4d444f7848565a7a483372547a30314a316738517675466b656c3042433746473630683456427041494457487956684e794b4f5145507139467a4a6272686b316146306768766578512f6a2f484767426a5268675134645243372b477a5a687a2b77505967376454746f2b494d56363774642b54435653314234346b4148395a6d415872763758615941626477644e664f533170484875736b7336346f72463452534d3772656345417661484e61484854314c5545686e786a5a616d4d4f303d"},
            10: str(code),
            11: {1: "IDC3", 2: 84, 3: "BD"},
            13: "en", 16: "374f5219", 20: {1: 21}, 23: "a_1477547277882450725", 27: {1: 2, 2: 8}
        }
    }
    # region-specific IDC list (field 11): BD keeps the bot_arabiic value, MENA uses the MENA servers
    if str(region).upper() != "BD":
        fields[2][11] = [
            {1: "IDC1", 2: 68, 3: "MENA"},
            {1: "IDC2", 2: 25, 3: "MENA"},
        ]
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '0515', key, iv)
def HELLXbuild_accept_squad_invite(group_id, joiner_uid, invitee_type, key, iv, region="MENA"):
    """New-format squad join-request accept packet (opcode 38) - layout taken from
    accept_squad_invite() of bot_arabiic (OB55). Triggered by the server's direct
    join-request packet (field 2==5, field 4==34), as opposed to the older
    code-based invite handled by HELLXbuild_accept_invite above."""
    fields = {
        1: 38,
        2: {
            1: int(group_id),
            2: int(joiner_uid),
            8: int(invitee_type),
        },
    }


    proto_hex = HELLXcreate_proto(fields).hex()
    r = str(region).upper()
    if r == "IND":
        pkt_type = '0514'
    elif r == "BD":
        pkt_type = '0519'
    else:
        pkt_type = '0515'
    return HELLXgenerate_packet(proto_hex, pkt_type, key, iv)
def HELLXbuild_join_sq(uid: int, code: str, key: bytes, iv: bytes) -> bytes:
    _F9_RAW = bytes.fromhex(
        "0a800130383846443242384141333045453934303230313031303030303030303030433030313530303031"
        "30303038303030313136423530454636304630303030303034363736323531343030303030303030303030"
        "30303030303030303030303030303030303030303030303030303066663030303030303030636163666131"
        "366410401a8f03725e5954140204480809515703510955030d5100085601010d54070a060d000000570204"
        "01070b001708004c715a45454e1b04180818130505491a45637e585e4174755953486270441f505e480155"
        "42426d5f6565041201481c005e701c66054b780557604263751c59514b444a435566010607091708024c7b"
        "474258704b587d6b7d445f454c62515d595272746a047c1e41540e170c455e486c0e7a470e710661685a56"
        "5c007058475a5e4e48794a615c460c1401487254764444534262666006404e090745001e49795c4e674d72"
        "41790a16084b54724e436542057f07610001616c5367774d5f7b706461710470700d17060d4d5f6202716e"
        "5b456c545f557142701f6d6352754f707645057e5e5a0c13074b5e78436462015503425a5f025376187542"
        "5548577b6d1e597e7247091a054c055d0367705d655c691e48000e6c624607737075607f6d010477540e17"
        "06094d7e470254430402621f4904057b78010100751b02687f784e1c5d680a1001484f5371476f7457795c"
        "0702775e5343550374647a6c7a08457672500822047e5b5950300b3a1a140544464205000607081514607f"
        "7c63736c785d5b725851545e4208312e3132332e3135480650025ad104036262535136393676524d527541"
        "6456324b796f566c63796661584f6548564d77696639476f78355758532f77785a4a426c55334d66336b59"
        "64307a5045483571785335596f385452325453585832496f5a4a565574444f6c4c74564f73526d676f5953"
        "6f33346a66574e2b724b4a2f345973424b41525a5a66324a464a4957506153635747594f684956464c5833"
        "4b7a693965324c50516d34366e49565965657950596b794b4d7263376f684d474b59574479443650317264"
        "3636706456704d6d5238663051524737506f45546577785a715a554a502f366961597562574a612f313853"
        "2b705239546b5839747073464f31666d564b595265764c347178367362544c435a316b4555767041365073"
        "54576a4e513161352f572b776a482f2b45554b4c7446597a4a515741757451786e6c653766533132475030"
        "6667712f70442b555a78477568663845646c556f4c434969706c6333795174664d474841696b7061575a75"
        "706371536f783764425072565179344d7276444353432f543876534c566a7976537958586c335948684c49"
        "322f6855627a6c39453871563554556965656947567946625768714d6f2b5472636d777a414e776c434c37"
        "5861514f6c74684c6b2f436d664f48594b4234366b35557449373142346f6f30545376674b456349704e51"
        "4575796d46506457703051477071755279426d7a4371463150724d59586336677947416e2f4d7043436669"
        "6d78364d304a4b554f417274454557506c4278724c4f2b6741357132624f64484b61782b784478376a2b61"
        "393432672f7541735a42354e5879653974513d3d"
    )
    fields = {
        1: 4,
        2: {
            4: bytes.fromhex("01030407090a0b1216191a201d27"),
            5: str(code),
            6: 6,
            8: 1,
            9: _F9_RAW,
            11: [
                {1: "IDC1", 2: 67, 3: "MENA"},
                {1: "IDC2", 2: 24, 3: "MENA"}
            ],
            13: "tr",
            16: bytes.fromhex("374f5219"),
            20: [
                {1: 3, 2: 357},
                {1: 4, 2: 385},
                {1: 5, 2: 156},
                {1: 29, 2: 204},
                {1: 22, 2: 115},
                {1: 14, 2: 139},
                {1: 21}
            ]
        }
    }
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '0515', key, iv)
import struct as _struct
_VOICE_BASE_HEX = (
    '0a8e01'
    '0811100b180122'
    '04534f4e59'
    '2a013930cc80868c02'
    '3a0b61726d65616269'
    '2d763761'
    '4200'
    '4a2438323934386166322d313737392d346438372d613864352d356237363962376365623934'
    '522a464644353846423446373646363438433241354532314542434641334141453831423443394237443937'
    '5a05766f696365'
    '62075851'
    '2d42453432'
    '6802'
    '720471636f6d'
    '100b'
)
_STEP1_FIXED128_HEX = (
    '69839458c071310bbc7e2eede4101c55f0e8c682102c5b100c79'
    '291ae9800ad21d16f7a4e484d4c09f5960f58d00a576128a7bad'
    '036fe886b369e6e2e07ad339be2d93f40eb37e640790972809ea'
    '078b24540912ca6dd3f54183ac721db4c50cd3703941'
    '9f467a430d9429eeee04ead8b83073e54e45a51e0d33b9b273fd2942'
)
def _make_voice_packet(pkt_type: int, region_id: int, uid: str) -> bytes:
    RAW = bytearray(bytes.fromhex(_VOICE_BASE_HEX))
    RAW[4] = pkt_type
    return _struct.pack('>I', len(RAW)) + bytes(RAW)
def HELLXbuild_voice_step1(uid: str, region_id: int) -> bytes:
    base = bytearray(bytes.fromhex(_VOICE_BASE_HEX))
    base[4] = 0x00
    fixed128 = bytes.fromhex(_STEP1_FIXED128_HEX)
    payload = bytes(base) + b'\x12\x80\x01' + fixed128 + b'\x18\x01\x20\x06\x38\x01'
    return _struct.pack('>I', len(payload)) + payload
def HELLXbuild_voice_auth(uid: str, region_id: int, voice_port: int, region_prefix: str = "MENA") -> bytes:
    base = bytearray(bytes.fromhex(_VOICE_BASE_HEX))
    base[4] = 0x07
    device_id = "FFD58FB4F76F648C2A5E21EBCFA3AAE81B4C9B7D97"
    region_str = f"{region_prefix}_{region_id}"
    field2_str = (device_id + region_str).encode()
    uid_b = uid.encode()
    field2_len = len(field2_str)
    field2_len_varint = bytes([field2_len]) if field2_len < 128 else bytes([0x80 | (field2_len & 0x7F), field2_len >> 7])
    payload = (
        bytes(base) +
        b'\x12' + field2_len_varint + field2_str +
        bytes.fromhex('20052801' '30d008' '380040005001') +
        b'\x5a' + bytes([len(uid_b)]) + uid_b +
        bytes.fromhex('60007000800101')
    )
    return _struct.pack('>I', len(payload)) + payload
def HELLXbuild_voice_ping(uid: str, region_id: int, voice_port: int, session_id: int = 0x0b) -> bytes:
    base = bytearray(bytes.fromhex(_VOICE_BASE_HEX))
    base[4] = 0x09
    base_bytes = bytes(base[:-2])
    session_varint = HELLXenc_varint(session_id)
    payload = base_bytes + b'\x10' + session_varint
    return _struct.pack('>I', len(payload)) + payload
def HELLXbuild_voice_stat_report(uid: str, region_id: int, session_id: int, region_prefix: str = "MENA") -> bytes:
    base = bytearray(bytes.fromhex(_VOICE_BASE_HEX))
    base[4] = 0x38
    base_bytes = bytes(base[:-2])
    region_str = f"{region_prefix}_{region_id}".encode()
    session_varint = HELLXenc_varint(session_id)
    payload = (
        base_bytes +
        b'\x10' + session_varint +
        b'\x1a\x40' + b'FFD58FB4F76F648C2A5E21EBCFA3AAE81B4C9B7D97'.encode() +
        region_str
    )
    return _struct.pack('>I', len(payload)) + payload
def HELLXbuild_voice_broadcast_sub(uid: str, region_id: int, session_id: int, region_prefix: str = "MENA") -> bytes:
    base = bytearray(bytes.fromhex(_VOICE_BASE_HEX))
    base[4] = 0x37
    base_bytes = bytes(base[:-2])
    region_str = f"{region_prefix}_{region_id}".encode()
    session_varint = HELLXenc_varint(session_id)
    payload = (
        base_bytes +
        b'\x10' + session_varint +
        b'\x1a\x40' + b'FFD58FB4F76F648C2A5E21EBCFA3AAE81B4C9B7D97'.encode() +
        region_str +
        b'\x22\x03all'
    )
    return _struct.pack('>I', len(payload)) + payload
def HELLXbuild_voice_join(uid: str, region_id: int, counter: int, voice_secret: str, chat_key: str, region_prefix: str = "MENA") -> bytes:
    base = bytearray(bytes.fromhex(_VOICE_BASE_HEX))
    base[4] = 0x18
    device_id = "FFD58FB4F76F648C2A5E21EBCFA3AAE81B4C9B7D97"
    region_str = f"{region_prefix}_{region_id}"
    field2_str = (device_id + region_str).encode()
    uid_b = uid.encode()
    uid_last3 = uid.zfill(11)[-3:].encode()
    field2_len = len(field2_str)
    field2_len_varint = bytes([field2_len]) if field2_len < 128 else bytes([0x80 | (field2_len & 0x7F), field2_len >> 7])
    flag = b'\x01' if counter == 0 else b'\x00'
    payload = (
        bytes(base) +
        b'\x12' + field2_len_varint + field2_str +
        bytes.fromhex('20052801' '30d008' '380040005001') +
        b'\x5a' + bytes([len(uid_b)]) + uid_b +
        bytes.fromhex('60007000800101') +
        b'\x1a\x0b' + uid_last3 +
        bytes([0x20, counter & 0xFF, 0x28]) + flag
    )
    return _struct.pack('>I', len(payload)) + payload
def HELLXbuild_voice_auth_device(uid: str, region_id: int) -> bytes:
    payload = bytearray()
    payload.append(0x01)
    payload.append(0x0a)
    device_model = b"samsung"
    payload.append(len(device_model))
    payload.extend(device_model)
    payload.append(0x12)
    device_info = b"SM-S9210"
    payload.append(len(device_info))
    payload.extend(device_info)
    length = len(payload)
    return _struct.pack('>I', length) + bytes(payload)
import time as _time
_VOICE_CUSTOM_MAGIC = bytes.fromhex('feffffff04b50001')
def HELLXbuild_voice_custom(uid: str, region_id: int, uuid: str = "f687ba460e-9b6b8bc39",
                              device_id: str = "F76F648CCFA3AAE897",
                              mcu_ip: str = "0.0.0.0",
                              region_prefix: str = "MENA") -> bytes:
    uid_str = uid.zfill(11)
    uid_last3 = uid_str[-3:].encode()
    region_str = f"{region_prefix}_{region_id}".encode()
    uuid_b = uuid.encode()
    device_b = device_id.encode()
    local_ip = b"0.0.0.0"
    mcu_ip_b = mcu_ip.encode()
    ts = int(_time.time()) & 0xFFFFFFFF
    pkt = bytearray()
    pkt.extend(_VOICE_CUSTOM_MAGIC)
    pkt.extend(b'\x00\x24')
    pkt.extend(uuid_b); pkt.append(0)
    pkt.extend(b'\x00\x2a')
    pkt.extend(device_b); pkt.append(0)
    pkt.extend(b'\x00\x1a')
    pkt.extend(region_str); pkt.append(0)
    pkt.extend(b'\x00\x0b')
    pkt.extend(uid_last3); pkt.extend(b'\x00\x00\x00\x00')
    pkt.extend(b'\x28\x2e\x30\x00')
    pkt.append(0x07)
    pkt.extend(local_ip); pkt.extend(b'\x00')
    pkt.append(0x0d)
    pkt.extend(mcu_ip_b); pkt.extend(b'\x00')
    pkt.extend(b'\x17\x76')
    pkt.extend(_struct.pack('>I', ts))
    pkt.extend(b'\x00\x00\x00\x00')
    return _struct.pack('>I', len(pkt)) + bytes(pkt)
def HELLXparse_voice_custom_response(data: bytes):
    if len(data) > 4 and data[4:8] == b'\xfe\xff\xff\x7f':
        data = data[4:]
    if not data.startswith(b'\xfe\xff\xff\x7f'):
        return None
    import re
    matches = re.findall(rb'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', data)
    for m in matches:
        parts = m.split(b'.')
        if all(0 <= int(p) <= 255 for p in parts) and parts[0] not in (b'0', b'1'):
            return m.decode()
    return None
def HELLXbuild_chat_auth(uid: int, region_id, key, iv) -> bytes:
    # fields = {
    #     1: 3,
    #     2: {
    #         1: uid,
    #         3: "en",
    #         4: str(region_id),
    #     }
    # }
    fields = {1: 3, 2: {1: int(uid), 3: 'en', 4: str(region_id)}}
    print(fields)
    print("________________________________________________________________________________________________")
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '1215', key, iv)
def HELLXbuild_chat_global_auth(key, iv) -> bytes:
    fields = {
        1: 3,
        2: {
            2: 5,
            3: "en",
        }
    }
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '1215', key, iv)
async def get_randm_avatar():
    avatars = [902000068, 902000016, 902000011, 902000084, 902000085, 902000087, 902000106, 902045016]
    return random.choice(avatars)
_CHAT_STYLE_DEFAULT = {
    "name": "ILYAS BOT",
    "avatar": 902000306,
    "banner": 901048018,
    "title": 330,
    "pin": 909000014,
    "mode": "classic",     # "classic" = old 1215 layout | "sami" = OB55 squad-chat layout (opcode 1201)
    "region": "ME",
}


def _chat_style():
    """Cosmetics shown next to the bot's chat messages (avatar / banner / title / pin).
    Override any of them with an optional "chat_style" object in config.json."""
    style = dict(_CHAT_STYLE_DEFAULT)
    try:
        import json as _j, os as _o
        here = _o.path.dirname(_o.path.abspath(__file__))
        for p in (_o.path.join(here, "config.json"), "config.json"):
            if _o.path.isfile(p):
                with open(p, "r", encoding="utf-8-sig") as f:
                    style.update(_j.load(f).get("chat_style", {}) or {})
                break
    except Exception:
        pass
    return style


async def HELLXbuild_chat_message(uid: int, owner_uid: int, message: str, timestamp: int, key, iv) -> bytes:
    st = _chat_style()
    if str(st.get("mode", "classic")).lower() == "sami":
        # same layout as xSEndMsgsQ in the OB55 SAMI project (squad chat, opcode 1201)
        nm = str(st["name"])
        fields = {
            1: 1,
            2: {
                1: owner_uid, 2: owner_uid, 4: message, 5: timestamp, 8: 904990072,
                9: {
                    1: nm, 2: int(st["avatar"]), 3: 2, 4: 329, 5: 1001000001,
                    6: 66, 7: 66, 8: nm, 9: 66, 10: 66, 11: 66, 12: 66,
                    13: {1: 68, 2: 67},
                    14: {1: uid, 2: 8,
                         3: "\x10\x15\x08\x0A\x0B\x15\x0C\x0F\x11\x04\x07\x02\x03\x0D\x0E\x12\x01\x05\x06"},
                },
                10: "en",
                13: {66: 66},
                14: {11: {1: 3, 2: 7, 3: 170, 4: 999, 5: 1, 6: str(st.get("region", "ME")).upper(), 7: 2, 8: 2, 9: 2}},
            }
        }
        return HELLXgenerate_packet(HELLXcreate_proto(fields).hex(), '1201', key, iv)
    fields = {
        1: 1,
        2: {
            1: uid,
            2: owner_uid,
            4: message,
            5: timestamp,
            7: 6,
            9: {
                1: str(st["name"]),
                2: int(st["avatar"]),
                3: int(st["banner"]),
                4: int(st["title"]),
                5: int(st["pin"]),
                8: str(st["name"]),
                10: 1,
                11: 1,
                13: {1: 2, 2: 1},
                14: {
                    1: uid,
                    2: 8,
                    3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006",
                }
            },
            10: "en",
            13: {2: 1, 3: 1},
            14: "",
        }
    }
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '1215', key, iv)
def HELLXbuild_leave_team(uid: int, key, iv) -> bytes:
    fields = {
        1: 7,
        2: {1: uid}
    }
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '0515', key, iv)
def HELLXbuild_chat_close(uid: int, key, iv) -> bytes:
    fields = {
        1: 4,
        2: {
            1: uid,
            3: "en",
        }
    }


    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '1215', key, iv)
def HELLXbuild_voice_redirect(uid: str, region_id: int, region_prefix: str = "MENA", ext_region: str = "de") -> bytes:
    device_id = "FFD58FB4F76F648C2A5E21EBCFA3AAE81B4C9B7D97"
    region_str = f"{region_prefix}_{region_id}"
    field1 = (device_id + region_str).encode()
    base = bytes.fromhex(_VOICE_BASE_HEX)
    inner = bytearray(base[3:3+142])
    inner[1] = 0x11
    ext_b = ext_region.encode()
    payload = bytearray()
    payload.append(0x0a)
    payload.append(len(field1))
    payload.extend(field1)
    payload.append(0x12)
    payload.append(0x8e); payload.append(0x01)
    payload.extend(inner)
    payload.append(0x18); payload.append(0x02)
    payload.append(0x22); payload.append(len(ext_b))
    payload.extend(ext_b)
    return _struct.pack('>I', len(payload)) + bytes(payload)

def HELLXbuild_emote(bot_uid: int, target_uid: int, emote_id: int, key, iv) -> bytes:
    # field2.1/2.2 are NOT the target/emote - they are fixed system ids the real
    # client always sends (verified against bot_arabiic's working Emote_k()); the
    # actual target uid + emote id only go in the nested field 5. Earlier versions
    # of this function put target_uid/emote_id in field2.1/2.2 by mistake, which is
    # why the dance packet was accepted by the server but produced no visible emote.
    fields = {
        1: 21,
        2: {
            1: 804266360,
            2: 909000001,
            5: {
                1: int(target_uid),
                3: int(emote_id),
            },
        },
    }
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '0515', key, iv)

def HELLXbuild_create_squad(region: str, version: str, key, iv) -> bytes:
    fields = {
        1: 1,
        2: {
            2: bytes.fromhex("010304161d"),
            3: 15,
            4: 3,
            5: "en",
            8: [
                {1: "IDC1", 2: 80, 3: region},
                {1: "IDC2", 2: 53, 3: region},
                {1: "IDC3", 2: 124, 3: region},
                {1: "IDC4", 2: 233, 3: region},
            ],
            9: 1,
            10: bytes.fromhex("01030407090a0b12161920 1d27".replace(" ","")),
            11: 1,
            13: 1,
            14: {
                1: "08FFF3BE913CA75B02052F0222220000009600020094003C3A33107913D91078467625141101040ff77f2020ca3ca4f969cbc4e50000004f0e0e0801cacfa16d",
                2: 476,
                3: bytes.fromhex(
                    "7658515c16050804e550454504094c53570c0702525404025607060803"
                    "544f01055204575f5b025404131e0001485948464e1f001d011d16050a"
                    "4e1c447b5c5345707c514f6572401f5c5b40075541436b5c65640d1b03"
                    "4b1d055e771b670d4a7b024755466276195d5d404c4c4753630404000511"
                    "06054c59727272704056575b194178420d1d79735f6454686463055257"
                    "704e0a15084d5f4c6d0d774477025e6164735f5c0d775f4659505e4a"
                    "454e4c6d59440b1303464c5f5372 4d5d74554a024d6d767759 6e4a"
                    "7d5207677a59575487600d1208480d4c59464e01775f 584c4d754246"
                    "6d71655e4941514d525d595c5b435b0c1305 0d4852 7c5d7d1d6672"
                    "57025853770d5e627e7a5d564d 7c470e6763077109160744025f7c49"
                    "55024e0c7069741c656a53664657514802775f6048680008170c4e5c53"
                    "0876 4c41044d530d7e00097967006665000263 5c64717a78091b0007"
                    "4a7b417777067750 0a58657247410d5f665b624173574f6671474f59"
                    "4f0f14034c4752754c6c7954795903077e5b5643 5c04726579697e"
                    "054172 7e550a".replace(" ","")
                ),
                4: "zW\\R",
                6: 11,
                7: bytes.fromhex("14720467 6c64621613".replace(" ","")),
                8: version,
                9: 3,
                10: 2,
                11: "\x03bbSQ62iz591xAdV2KyoVlTtsUZkv08Zr7Qr3yXm7+zu4THgJA8epXNyEzy1ySZuypve2AhTz0XL1xQmE0f+gIBTN1dT5v3FFqy/GNyxyaVBm6o9+4/7rXepN29ERNRafz9Ke5spj1yt7bIV3/g/x5KKpfAQAiWKJmwgKSGHu2kOkH8koNaqLmO9m8+4LPzA9HaqzDbdLM1FZiGEIvVcZYBb5zW+lexeMkXPFPX62d1kOEBVy7/+DEKJUIIUoiyxGiPgZphr8JOpmYj65gOaIlnteZHAykqwuxeVNu8Y3UTGpjzalKkDaVY7YUBctOH8wGrrH+5WybIdXDGLrmjR5k3QzG6s3hkNGAOoeAGg1hWWQCsMMduk3dQvx1TI3nIpU77TV5WRz9Hgs5qgQr8deHPnAGdXYu3kehknt44WuRavs3PCsq+ylc2/n0IIGzeWfXfMiE5cUaQ/mqocMmUBYA9gBQGjPE+uTVcCM0h+a0OUqwQma5kCWUPoZ++ZFBGgMZYOxT8QWz2r7yvG+bghm2IjuHZRm0sh2XdkPjLrTfYRy3qdBGt8CRkmaBF55/bzmvNewX8obZtriQ0sZxnnhcDYjbx2M",
            },
            19: 324,
            21: bytes.fromhex("374f5219"),
            24: [
                {1: 3, 2: 391}, {1: 4, 2: 385}, {1: 5, 2: 192},
                {1: 29, 2: 204}, {1: 22, 2: 115}, {1: 14, 2: 175}, {1: 21},
            ],
            27: {7: 51},
        },
    }
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '0515', key, iv)

def HELLXbuild_change_squad_size(grp_to: int, key, iv) -> bytes:
    fields = {
        1: 17,
        2: {
            1: 6728454010,
            2: 1,
            3: grp_to - 1,
            4: 15,
            5: "\x01\x03\x04\x16\x1d",
            8: 1,
        },
    }
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '0515', key, iv)

def HELLXbuild_squad_info_request(bot_uid: int, key, iv) -> bytes:
    fields = {1: 15, 2: {1: int(bot_uid), 2: 1}}
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '0515', key, iv)

def HELLXbuild_ghost_msg(owner_id: int, bot_uid: int, secret_code: str, message: str, key, iv) -> bytes:
    import time as _t
    fields = {
        1: 61,
        2: {
            1: int(owner_id),
            2: {
                1: int(owner_id),
                2: int(bot_uid),
                3: message,
                5: 12,
                6: 15,
                7: 1,
                8: {2: 1, 3: 1},
                9: 3,
            },
            3: str(secret_code),
        },
    }
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '0515', key, iv)

async def HELLXbuild_dm_message(bot_uid: int, target_uid: int, message: str, key, iv) -> bytes:
    import time as _t
    fields = {
        1: 1,
        2: {
            1: int(bot_uid),
            2: int(target_uid),
            3: 2,
            4: message,
            5: int(_t.time()),
            7: 6,
            9: {
                1: "HELLX",
                2: await get_randm_avatar(),
                4: 330,
                5: 910050002,
                13: {},
                14: {1: int(bot_uid), 3: {}},
                18: {1: int(bot_uid), 3: 1, 4: {}},
            },
            10: "en",
            13: {2: 1, 3: 1},
            14: {},
        },
    }
    proto_hex = HELLXcreate_proto(fields).hex()
    return HELLXgenerate_packet(proto_hex, '1215', key, iv)

async def HELLXequip_emote(jwt_token: str, login_url: str = None, body_hex: str = "673b1ad08072c36b91c0749256091802") -> bool:
    import aiohttp as _aiohttp
    import ssl as _ssl
    base = (login_url or "https://clientbp.ppmainecoonghj.com").rstrip("/")
    url = f"{base}/ChooseEmote"
    host = base.split("//", 1)[-1].split("/", 1)[0]
    headers = {
        "Accept-Encoding": "gzip",
        "Authorization": f"Bearer {jwt_token}",
        "Connection": "Keep-Alive",
        "Content-Type": "application/x-www-form-urlencoded",
        "Expect": "100-continue",
        "Host": host,
        "ReleaseVersion": CURRENT_RELEASE,
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA": "v1 1",
        "X-Unity-Version": "2018.4.12f1",
    }
    data = bytes.fromhex(body_hex)
    ctx = _ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = _ssl.CERT_NONE
    try:
        async with _aiohttp.ClientSession() as s:
            async with s.post(url, headers=headers, data=data, ssl=ctx, timeout=8) as r:
                return r.status == 200
    except Exception:
        return False
