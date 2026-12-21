"""
Features ported from bot_arabiic.zip into this project.

Nothing here touches the music/voice core (main.py's FFBot class, auth.py's
login/voice packets). These are additional/optional commands requested by
the user: friend add/remove, likes, ban-check, player info/status, a fake
spam/ban packet loop, a room-spam packet and the misc "cs5"/"lag" packets
bot_arabiic had. Packet builders reuse this project's own HELLXcreate_proto /
HELLXgenerate_packet (same varint-protobuf + AES-CBC scheme bot_arabiic
used), so the bot's current key/iv work directly - no extra crypto needed.

Some of these (SPamSq / SPamSqForSpm / "cs5") contain hard-coded blobs that
were valid for bot_arabiic's own test account/session; they are ported
as-is (per request) but may not do anything useful on a different account -
Free Fire's server validates several of those inner fields server-side.
"""
import json
import os
import random
import time
import aiohttp
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

from proto import HELLXcreate_proto, HELLXgenerate_packet

try:
    import RemoveFriend_Req_pb2
except Exception:
    RemoveFriend_Req_pb2 = None

# ── the real bot_arabiic.zip files, copied in as-is (xC4.py / xHeaders.py / byte_arabiic.py) ──
# Used for squad-create/invite/leave and the emote packet: these are bot_arabiic's own,
# tested async functions, not a hand re-typed copy - this is what actually fixes commands
# that silently sent a malformed packet before (like the dance/emote one).
import xC4 as _xC4


async def HELLXcreate_squad_and_invite(sender_uid, key, iv, region="MENA"):
    """!5/!6 - bot_arabiic's real CreateNewSquad + ChangeSquadTo5 + SendInvite, straight
    from xC4.py. SendInvite is the part that was missing before: it directly asks the
    server to invite `sender_uid` into the squad the bot just made, instead of relying on
    sniffing the squad code out of a later packet (which needed chat already connected)."""
    pkt1 = await _xC4.CreateNewSquad(key, iv, region)
    pkt2 = await _xC4.ChangeSquadTo5(int(sender_uid), key, iv, region)
    pkt3 = await _xC4.SendInvite(int(sender_uid), key, iv, region)
    return pkt1, pkt2, pkt3


async def HELLXemote_packet(target_uid, emote_id, key, iv, region="MENA", bot_uid=None):
    """!dance/!e - EXACTLY the Emote_k() of the working KDOB OB56 bot (xC4.py):
    field2.1 = 804266360 and field2.2 = 909000001 are fixed ids (bot_uid is ignored on purpose:
    putting the bot's own uid there made the packet be accepted but never play).
    Packet type by region: IND=0514, BD=0519, everything else (ME...)=0515."""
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
    r = str(region).lower()
    pkt_type = "0514" if r == "ind" else "0519" if r == "bd" else "0515"
    proto_hex = (await _xC4.CrEaTe_ProTo(fields)).hex()
    return await _xC4.GeneRaTePk(proto_hex, pkt_type, key, iv)


async def HELLXleave_squad_real(uid, key, iv):
    """bot_arabiic's real ExiT(), straight from xC4.py."""
    return await _xC4.ExiT(int(uid), key, iv)


async def HELLXjoin_squad_by_code(code, key, iv):
    """!msg/!lag's squad-join-by-code - bot_arabiic main.py's JoinSq_original() (NOT
    xC4.py's JoinSquadByTeamCode, which references an undefined `code` variable and
    would crash - that one is dead/broken code in bot_arabiic itself)."""
    fields = {
        1: 4,
        2: {
            4: "\u0001\u0007\t\n\u000b\u0012\u0019 '",
            5: str(code),
            6: 6, 8: 1,
            9: {1: "08FFF3BE903F27DF0203110111110000006B0003006800169194106F13CF106E4676251411010404dfe9e8b5ca3ca4f96a3119c00000004f03060301cacfa16d", 2: 130, 3: "tY_S\u0013\b\u0001M\u0002\u0000T\u0000\u0005\u000e\b\t\u0002\u0000\u0003U\u0003\u0001V\u000fR\u000e\tRQ\u0002\u0004\u0005US\u0003XS\u0005\u0001\u0002\u0011\u0001\u0002JuTAEN\u001e\u0002\u001c\u0002\u001f\u0013\b\u0003M\u001cDbz_Q@}p_QOgsC\u001dYVI\u0004UAAj_ga\u0004\u0012\u0000K\u001d\u0007_t\u0019b\bCx\u0002UeGat\u001fTTCBLER`\u0006\u0001\r\f\u0012\u0006\u0005N^^\u0002acH~r\u0004_\u0003RO|\u000bcd_@~`Rnqrgh\n\u0015\nL\\Nh\u0000~G\u000et\u0000eb]VQ\u0006t^F[ZIGxCdZD\u000b\u0011\u0002OA~LP@\u000fcSDyATQApaT^{|wa]\\\u0001E\u000f\u0013\nJfxve}\u0004J\u0003c{YL\u0007^^yDYQf\bhe\u0005_wg\r\u0010\u0007\bEHpX@||\u0002Z\\uTGyA\u0001JP\u0005t~VkTE\u0000J\\\u000b\u0013\nMr\u0018zTzK}qE]vnvwROuheYvwduvQ\r\u001a\u0005M\u0006z\u001dfXfzvHFc~dXUz}O\u001aB\u0005t\u0002i\u001co_\u0004\u0012\u0003\u0007J\u0006b\u0003\u000eqlfvbEstgu~wB\u0001v@`yI\u0002ZPx\f\u0014\u0003NR\u0002yBZvuD_cd\u0004q]lH]\u0007bD}pCe\t\u0004t\n", 4: "w^_R", 6: 11, 7: "\u0014\u0004aqrg\u0015\u0013", 8: "1.132.1", 9: 3, 10: 2, 11: "\u0003bbSQ6wxegh9qAdV2KyoVleA17yPmYF+yTnOrl+JMknmppeUBe5ZsiHueP2mZZ4KOs6b2Ail1S9z3qIeU9hGFZ2M6PP39/zjIc/RFVPAkgDagySswMVmYaPhkzU5IqNPow2843fyQUz9xI10NdMhl1WiI4Y6wCXBotiUS9wSgujQ4j0fWXUyklCxBWo8r27hyoGSVrPdTPXFMnJJpPRRFFmWqc3fWvMg+BNfxSRJOZRSrkzG0nNvSIJ4uZB2pqAlHIPEYx7bI6zsgwUVDiLZJKTUTyuCGbOd1DegDUFfazFesTG1LJknT5WhgzCsrBIy+f2l+LeJe5DW7wEwNaHambM7ECXcJcLIhB9kJJsW0tFvXkk3HSdcQ8N1K6wjSKWhpkW0kV8Zrjj0jkhS/7AZ6T9GJRIA827YDtTorBvbx1UkXjYrqYI1nSa2GaMexGnqlurc5DE3v1R+mUBI9GqmjEPgTSYVBxyeCdQMHaMXGtspAhvkiO84ToU87sP45pylDEfFOVoc/rcmdzWeqlYPsv6txKRtIHcb0cO+MoVShoU8ZUVRDF3znbqzVrscPIfplBaa79lwvQqzRubLl9XY="},
            11: {1: "IDC4", 2: 281, 3: "ME"},
            13: "fr", 16: "7OR\u0019", 20: "\b\u0015", 27: "\bH\u0010\u0003",
        },
    }
    proto_data = await _xC4.CrEaTe_ProTo(fields)
    return await _xC4.GeneRaTePk(proto_data.hex(), "0515", key, iv)

LIKE_ADMINS_FILE = "like_admins.json"

_API_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
_API_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

_BUNNERS = [902000126, 902000154, 902000003, 902027018, 902027027, 902039014, 902040027,
            902042011, 902048021, 902048018, 902000027, 902000078, 902000013, 902000093,
            902000100, 902000117, 902000111, 902000151, 902000207, 902000203, 902033016]
_COLORS_HEX = ["32CD32", "00BFFF", "00FA9A", "90EE90", "FF4500", "FF6347", "FF69B4", "FF8C00",
               "FFD700", "FFDAB9", "F0F0F0", "F0E68C", "D3D3D3", "A9A9A9", "D2691E", "CD853F",
               "BC8F8F", "6A5ACD", "483D8B", "4682B4", "9370DB", "C71585", "FFA07A"]


def HELLXrandom_color():
    """Same palette as bot_arabiic's get_random_color(), with the [HEX] wrapper already applied."""
    return f"[{random.choice(_COLORS_HEX)}]"


def HELLXrandom_banner():
    return random.choice(_BUNNERS)


# ── like-admin allow-list (bot_arabiic's load_like_admins/save_like_admins) ──
def HELLXload_like_admins():
    try:
        with open(LIKE_ADMINS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return {str(x) for x in data if str(x).isdigit()}
    except Exception:
        pass
    return set()


def HELLXsave_like_admins(admins):
    try:
        with open(LIKE_ADMINS_FILE, "w", encoding="utf-8") as f:
            json.dump(sorted(admins), f, ensure_ascii=False, indent=4)
    except Exception:
        pass


# ── byte.py's Encrypt_ID, copied verbatim (used by the legacy RequestAddingFriend call) ──
def HELLXencrypt_id(x):
    dec = ['80', '81', '82', '83', '84', '85', '86', '87', '88', '89', '8a', '8b', '8c', '8d', '8e', '8f',
           '90', '91', '92', '93', '94', '95', '96', '97', '98', '99', '9a', '9b', '9c', '9d', '9e', '9f',
           'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7', 'a8', 'a9', 'aa', 'ab', 'ac', 'ad', 'ae', 'af',
           'b0', 'b1', 'b2', 'b3', 'b4', 'b5', 'b6', 'b7', 'b8', 'b9', 'ba', 'bb', 'bc', 'bd', 'be', 'bf',
           'c0', 'c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c7', 'c8', 'c9', 'ca', 'cb', 'cc', 'cd', 'ce', 'cf',
           'd0', 'd1', 'd2', 'd3', 'd4', 'd5', 'd6', 'd7', 'd8', 'd9', 'da', 'db', 'dc', 'dd', 'de', 'df',
           'e0', 'e1', 'e2', 'e3', 'e4', 'e5', 'e6', 'e7', 'e8', 'e9', 'ea', 'eb', 'ec', 'ed', 'ee', 'ef',
           'f0', 'f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8', 'f9', 'fa', 'fb', 'fc', 'fd', 'fe', 'ff']
    xxx = ['1', '01', '02', '03', '04', '05', '06', '07', '08', '09', '0a', '0b', '0c', '0d', '0e', '0f',
           '10', '11', '12', '13', '14', '15', '16', '17', '18', '19', '1a', '1b', '1c', '1d', '1e', '1f',
           '20', '21', '22', '23', '24', '25', '26', '27', '28', '29', '2a', '2b', '2c', '2d', '2e', '2f',
           '30', '31', '32', '33', '34', '35', '36', '37', '38', '39', '3a', '3b', '3c', '3d', '3e', '3f',
           '40', '41', '42', '43', '44', '45', '46', '47', '48', '49', '4a', '4b', '4c', '4d', '4e', '4f',
           '50', '51', '52', '53', '54', '55', '56', '57', '58', '59', '5a', '5b', '5c', '5d', '5e', '5f',
           '60', '61', '62', '63', '64', '65', '66', '67', '68', '69', '6a', '6b', '6c', '6d', '6e', '6f',
           '70', '71', '72', '73', '74', '75', '76', '77', '78', '79', '7a', '7b', '7c', '7d', '7e', '7f']
    x = int(x)
    x = x / 128
    if x > 128:
        x = x / 128
        if x > 128:
            x = x / 128
            if x > 128:
                x = x / 128
                strx = int(x)
                y = (x - int(strx)) * 128
                stry = str(int(y))
                z = (y - int(stry)) * 128
                strz = str(int(z))
                n = (z - int(strz)) * 128
                strn = str(int(n))
                m = (n - int(strn)) * 128
                return dec[int(m)] + dec[int(n)] + dec[int(z)] + dec[int(y)] + xxx[int(x)]
            else:
                strx = int(x)
                y = (x - int(strx)) * 128
                stry = str(int(y))
                z = (y - int(stry)) * 128
                strz = str(int(z))
                n = (z - int(strz)) * 128
                strn = str(int(n))
                return dec[int(n)] + dec[int(z)] + dec[int(y)] + xxx[int(x)]
    return None


# ── HTTP calls (friend add/remove, ban-check, player info/status, likes) ──
async def HELLXsend_friend_request(target_uid, access_token):
    try:
        encrypted_id = HELLXencrypt_id(target_uid)
        if not encrypted_id:
            return False, "UID too small/large for this legacy endpoint"
        payload = f"08a7c4839f1e10{encrypted_id}1801"
        plain_text = bytes.fromhex(payload)
        cipher = AES.new(_API_KEY, AES.MODE_CBC, _API_IV)
        encrypted_payload = cipher.encrypt(pad(plain_text, AES.block_size)).hex()
        url = "https://clientbp.ppmainecoonghj.com/RequestAddingFriend"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "X-Unity-Version": "2018.4.11f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB56",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "Dalvik/2.1.0 (Linux; Android 9)",
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=bytes.fromhex(encrypted_payload), ssl=False) as r:
                if r.status == 200:
                    return True, "تم إرسال طلب الصداقة"
                return False, f"فشل: {r.status}"
    except Exception as e:
        return False, f"خطأ: {e}"


async def HELLXremove_friend(author_uid, target_uid, access_token):
    try:
        if RemoveFriend_Req_pb2 is None:
            return False, "RemoveFriend_Req_pb2 غير متوفر"
        msg = RemoveFriend_Req_pb2.RemoveFriend()
        msg.AuthorUid = int(author_uid)
        msg.TargetUid = int(target_uid)
        proto_bytes = msg.SerializeToString()
        cipher = AES.new(_API_KEY, AES.MODE_CBC, _API_IV)
        encrypted_bytes = cipher.encrypt(pad(proto_bytes, AES.block_size))
        url = "https://clientbp.ppmainecoonghj.com/RemoveFriend"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "User-Agent": "Dalvik/2.1.0 (Linux; Android 9)",
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Unity-Version": "2018.4.11f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB56",
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=encrypted_bytes, headers=headers, ssl=False) as r:
                if r.status == 200:
                    return True, "تم حذف الصديق"
                return False, f"فشل: {r.status}"
    except Exception as e:
        return False, f"خطأ: {e}"


async def HELLXcheck_banned(player_id):
    try:
        url = f"https://ff.garena.com/api/antihack/check_banned?lang=en&uid={player_id}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 10)",
            "Accept": "application/json",
            "referer": "https://ff.garena.com/en/support/",
            "x-requested-with": "B6FksShzIgjfrYImLpTsadjS86sddhFH",
        }
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, ssl=False, timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 200:
                    return True, await r.json(content_type=None)
                return False, f"HTTP {r.status}"
    except Exception as e:
        return False, str(e)


async def HELLXget_player_info(player_id):
    try:
        url = f"https://yahyainfo.vercel.app/player-info?uid={player_id}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, ssl=False, timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 200:
                    return True, await r.json(content_type=None)
                return False, f"HTTP {r.status}"
    except Exception as e:
        return False, str(e)


async def HELLXget_player_status(player_id):
    """Third-party '/status' lookup (squad presence etc.) - unofficial, may go down any time."""
    try:
        url = "http://38.45.67.92:55555/status"
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
            async with session.get(url, params={"uid": player_id}) as r:
                data = await r.json(content_type=None)
                if r.status != 200 or not isinstance(data, dict) or data.get("status") != "ok":
                    return False, "Status API unavailable"
                return True, data.get("data", {})
    except Exception as e:
        return False, str(e)


async def HELLXfetch_likes(target_uid):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://dououyahya.vercel.app/like",
                params={"uid": target_uid},
                timeout=aiohttp.ClientTimeout(total=30),
            ) as r:
                return r.status, await r.json(content_type=None)
    except Exception as e:
        return 0, str(e)


# ── text formatters (bot_arabiic's format_player_info/format_check_result) ──
def HELLXformat_player_info(data):
    from datetime import datetime
    basic = data.get("basicInfo", {})
    clan = data.get("clanBasicInfo", {})
    captain = data.get("captainBasicInfo", {})
    social = data.get("socialInfo", {})
    c1, c2, c3 = HELLXrandom_color(), HELLXrandom_color(), HELLXrandom_color()

    def val(v, default="N/A"):
        return str(v) if v is not None and v != "" else default

    def fmt_date(v):
        try:
            return datetime.fromtimestamp(int(v)).strftime("%I:%M %p - %d/%m/%y")
        except Exception:
            return "غير معروف"

    return (
        f"{c1}معلومات اللاعب\n"
        f"{c1}الاسم: {val(basic.get('nickname'), 'غير معروف')}\n"
        f"{c1}UID: {val(basic.get('accountId'))}\n"
        f"{c1}اللايكات: {val(basic.get('liked', 0))}\n"
        f"{c1}المستوى: {val(basic.get('level'))}\n"
        f"{c1}السيرفر: {val(basic.get('region'))}\n"
        f"{c1}تاريخ الإنشاء: {fmt_date(basic.get('createAt'))}\n"
        f"{c1}آخر دخول: {fmt_date(basic.get('lastLoginAt'))}\n"
        f"{c2}--- القبيلة ---\n"
        f"{c3}الاسم: {val(clan.get('clanName'), 'لا يوجد')}\n"
        f"{c3}المستوى: {val(clan.get('clanLevel'))}\n"
        f"{c3}الأعضاء: {val(clan.get('currentMembers', 0))}\n"
        f"{c3}القائد: {val(captain.get('nickname'))}"
    )


def HELLXformat_check_result(data):
    try:
        is_banned = data.get("is_banned", False)
        ban_type = data.get("ban_type", "غير معروف")
        ban_duration = data.get("ban_duration", "غير معروف")
        status = "محظور ⛔" if is_banned else "سليم ✅"
        color = "[FF0000]" if is_banned else "[00FF00]"
        return f"{color}نتيجة الفحص: {status}\n[FFFFFF]نوع الحظر: {ban_type}\n[FFFFFF]مدة الحظر: {ban_duration}"
    except Exception as e:
        return f"[FF0000]خطأ: {e}"


def HELLXformat_player_status(data):
    state = str(data.get("state", "UNKNOWN")).upper()
    state_ar = {"INSQUAD": "داخل فريق", "OFFLINE": "غير متصل",
                "ONLINE": "متصل", "INLOBBY": "في الردهة"}.get(state, "غير معروف")
    group_count = data.get("group_count", 0)
    group_max = data.get("group_max", 0)
    leader = data.get("leader_uid")
    return (
        f"{HELLXrandom_color()}حالة اللاعب: {state_ar}\n"
        f"{HELLXrandom_color()}الأعضاء: {group_count}/{group_max}\n"
        f"{HELLXrandom_color()}قائد الفريق: {leader if leader else 'لا يوجد'}"
    )


# ── raw FF packets (opcode-level, built with this project's own proto/AES) ──
def HELLXbuild_spam_sq(uid, key, iv):
    """SPamSqForSpm from bot_arabiic (opcode 33) - this is the exact packet its real
    /spam <uid> command sends (via spm_loop). Several inner fields are hard-coded to
    bot_arabiic's own session/account and may be rejected or ignored server-side on
    a different account - ported as-is, per request."""
    same_value = random.choice([4096, 16384, 8192])
    fields = {
        1: 33,
        2: {
            1: int(uid), 2: "ME", 3: 1, 4: 1,
            5: bytes([1, 7, 9, 10, 11, 18, 25, 26, 32]),
            6: "iG:[C][B][FF0000] @_52u7",
            7: 330, 8: 1000, 10: "ME",
            11: bytes([49, 97, 99, 52, 98, 56, 48, 101, 99, 102, 48, 52, 55, 56,
                       97, 52, 52, 50, 48, 51, 98, 102, 56, 102, 97, 99, 54, 49, 50, 48, 102, 53]),
            12: 1, 13: int(uid),
            14: {1: 2203434355, 2: 8, 3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"},
            16: 1, 17: 1, 18: 312, 19: 46,
            23: bytes([16, 1, 24, 1]),
            24: HELLXrandom_banner(), 26: "", 28: "",
            31: {1: 1, 2: same_value}, 32: same_value,
            34: {1: int(uid), 2: 8, 3: bytes([15, 6, 21, 8, 10, 11, 19, 12, 17, 4, 14, 20, 7, 2, 1, 5, 16, 3, 13, 18])},
        },
        10: "en", 13: {2: 1, 3: 1},
    }
    return HELLXgenerate_packet(HELLXcreate_proto(fields).hex(), "0515", key, iv)


def HELLXbuild_room_spam(target_uid, room_id, region, key, iv):
    """Room_Spam from bot_arabiic (opcode 78 / packet type 0e15)."""
    fields = {
        1: 78,
        2: {
            1: int(room_id),
            2: f"[{random.choice(_COLORS_HEX)}]{region}",
            3: {2: 1, 3: 1},
            4: 330, 5: 1, 6: 201,
            10: HELLXrandom_banner(),
            11: int(target_uid),
            12: 1,
        },
    }
    return HELLXgenerate_packet(HELLXcreate_proto(fields).hex(), "0e15", key, iv)


def HELLXbuild_ban_packet(target_uid, key, iv):
    """xBaNchaTxSkInZ from bot_arabiic (opcode 3, packet type 1215)."""
    fields = {
        1: 3,
        2: {1: int(target_uid), 3: "fr", 4: f"{int(time.time())}_{random.randint(1000,9999)}qind8eeqs"},
    }
    return HELLXgenerate_packet(HELLXcreate_proto(fields).hex(), "1215", key, iv)


def HELLXbuild_lag_packet(key, iv):
    """xSKINZxLag from bot_arabiic - identical to the project's own keep-alive ping
    packet (field 1=15, field2={1:804266360, 2:1})."""
    fields = {1: 15, 2: {1: 804266360, 2: 1}}
    return HELLXgenerate_packet(HELLXcreate_proto(fields).hex(), "0515", key, iv)
