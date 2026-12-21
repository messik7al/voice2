import asyncio
import os
import shutil
import sys
import struct
import time
from utils import HELLXload_accounts, HELLXdefault_headers, HELLXlog
from arabiic_port import (
    HELLXrandom_color, HELLXload_like_admins, HELLXsave_like_admins,
    HELLXsend_friend_request, HELLXremove_friend, HELLXcheck_banned,
    HELLXget_player_info, HELLXget_player_status, HELLXfetch_likes,
    HELLXformat_player_info, HELLXformat_check_result, HELLXformat_player_status,
    HELLXbuild_spam_sq, HELLXbuild_room_spam, HELLXbuild_ban_packet, HELLXbuild_lag_packet,
    HELLXcreate_squad_and_invite, HELLXemote_packet, HELLXleave_squad_real, HELLXjoin_squad_by_code,
)

# Help text requested by the user, adapted from bot_arabiic's own /help (same wording,
# mapped onto this project's actual commands - "!" works, and "/" is auto-converted to "!").
# !mq/!mk/!visit/!ping/!clan/!pass are listed because bot_arabiic's /help mentions them,
# but bot_arabiic.zip's own main.py never actually implemented those six - there was no
# code to port, so typing them just replies that they are not available.
_HELP_AR_TEMPLATES = [
    (
        "[b][c]{c}فتح فريق\n[b][c][FFFFFF]!5\n[b][c][FFFFFF]!6\n\n"
        "[b][c]{c}وضع بوت في سبام حجز\n[b][c][FFFFFF]!spam <uid>\n\n"
        "[b][c]{c}الغاء سبام حجز\n[b][c][FFFFFF]!stop <uid>\n\n"
        "[b][c]{c}إرسال إيموت\n[b][c][FFFFFF]!e <uid> <رقم أو اسم الرقصة>\n\n"
        "[b][c]{c}جلب معلومات\n[b][c][FFFFFF]!info <uid>\n\n"
        "[b][c]{c}سبام رسائل في الفريق\n[b][c][FFFFFF]!msg <team_code> <الرسالة>\n\n"
        "[b][c]{c}معلومات التواصل مع المالك\n[b][c][FFFFFF]!admin"
    ),
    (
        "[b][c]{c}اوامر الادمين\n\n"
        "[b][c]{c}معرفة من في سكواد الاعب\n[b][c][FFFFFF]!status <uid>\n\n"
        "[b][c]{c}إضافة لايكات\n[b][c][FFFFFF]!like <uid>\n\n"
        "[b][c]{c}لاغ\n[b][c][FFFFFF]!lag\n\n"
        "[b][c]{c}اضافه الاعب الى المقبره\n[b][c][FFFFFF]!mq <uid> [غير متوفر]\n\n"
        "[b][c]{c}ازاله الاعب من المقبره\n[b][c][FFFFFF]!mk <uid> [غير متوفر]\n\n"
        "[b][c]{c}لتشغيل الاغاني\n[b][c][FFFFFF]!play <name/link>"
    ),
    (
        "[b][c]{c}ارسال اشباح للفريق\n[b][c][FFFFFF]!ghost <team_code> <message>\n\n"
        "[b][c]{c}مقبره الزوار\n[b][c][FFFFFF]!visit <uid> [غير متوفر]\n\n"
        "[b][c]{c}سبام الغرفة\n[b][c][FFFFFF]!room <uid> <room_id>\n\n"
        "[b][c]{c}جعل البنق عالي\n[b][c][FFFFFF]!ping <room_id> [غير متوفر]\n\n"
        "[b][c]{c}جلب زعماء الكلان\n[b][c][FFFFFF]!clan <uid_clan> [غير متوفر]\n\n"
        "[b][c]{c}جلب ايدي وباسوورد الروم\n[b][c][FFFFFF]!pass <uid> [غير متوفر]\n\n"
        "[b][c]{c}بند شات\n[b][c][FFFFFF]!ban <uid>"
    ),
]


def HELLXhelp_messages():
    return [m.format(c=HELLXrandom_color()) for m in _HELP_AR_TEMPLATES]
from auth import (
    HELLXgenerate_access,
    HELLXbuild_major_login,
    HELLXmajor_login,
    HELLXget_login_data,
    HELLXdecode_major_login,
    HELLXdecode_login_data,
    HELLXbuild_auth_startup,
    HELLXbuild_chat_startup_ob55,
    HELLXbuild_online_auth_ob55,
    HELLXbuild_post_auth_packets,
    HELLXbuild_ping_packet,
    HELLXbuild_accept_invite,
    HELLXbuild_accept_squad_invite,
    HELLXbuild_voice_step1,
    HELLXbuild_voice_auth,
    HELLXbuild_voice_auth_device,
    HELLXbuild_voice_ping,
    HELLXbuild_voice_stat_report,
    HELLXbuild_voice_broadcast_sub,
    HELLXbuild_voice_join,
    HELLXbuild_voice_custom,
    HELLXparse_voice_custom_response,
    HELLXbuild_voice_redirect,
    HELLXbuild_chat_auth,
    HELLXbuild_chat_global_auth,
    HELLXbuild_chat_message,
    HELLXbuild_leave_team,
    HELLXbuild_chat_close,
    HELLXfetch_version,
    HELLXfetch_city,
    _VOICE_BASE_HEX,
    HELLXbuild_emote,
    HELLXbuild_create_squad,
    HELLXbuild_change_squad_size,
    HELLXbuild_squad_info_request,
    HELLXbuild_ghost_msg,
    HELLXbuild_dm_message,
    HELLXbuild_join_sq,
    HELLXequip_emote,
)
from network import HELLXconnect_online, HELLXping_loop, HELLXread_loop
from voice import HELLXextract_garena_voice_data, HELLXextract_voice_from_tcp
from proto import HELLXdecode_proto

def _cookies_path():
    """cookies.txt next to main.py. If missing, it is created from env YT_COOKIES (Railway Variable)."""
    here = os.path.dirname(os.path.abspath(__file__))
    ck = os.path.join(here, "cookies.txt")
    env = os.environ.get("YT_COOKIES", "")
    if env.strip() and not os.path.isfile(ck):
        try:
            with open(ck, "w", encoding="utf-8", newline="\n") as f:
                f.write(env.replace("\\t", "\t"))
        except Exception:
            pass
    return ck if os.path.isfile(ck) else None

def _yt_dlp_command():
    cmd = [sys.executable, "-m", "yt_dlp"]
    ck = _cookies_path()
    if ck:
        cmd += ["--cookies", ck]
    return cmd

def _run_checked(cmd, what):
    """Run a command; on failure raise an Exception with the REAL reason (last ERROR line of stderr),
    not the useless 'Command [...] returned non-zero exit status'."""
    import subprocess
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip()
        try:
            HELLXlog("ERROR", f"{what} failed (exit {r.returncode}):\n{err[-1500:]}")
        except Exception:
            print(f"{what} failed (exit {r.returncode}):\n{err[-1500:]}")
        lines = [l for l in err.splitlines() if l.strip()]
        errlines = [l for l in lines if "ERROR" in l]
        reason = (errlines or lines or [f"exit code {r.returncode}"])[-1]
        reason = reason.replace("ERROR:", "").strip()
        raise Exception(f"{what}: {reason}")
    return r

def _yt_dlp_extra_args():
    """Extra yt-dlp options: retries, and cookies.txt (next to main.py) if present."""
    args = ["--retries", "5", "--no-warnings", "--no-check-certificates", "--force-ipv4"]
    # recent YouTube needs a JS runtime (node/deno) to solve the signature/n challenge, otherwise: HTTP 403
    _node = shutil.which("deno") or shutil.which("node") or shutil.which("bun")
    if not _node:
        try:  # pip package nodejs-wheel-binaries ships a node binary (no apt/nix needed on Railway)
            import nodejs_wheel
            _cand = os.path.join(os.path.dirname(nodejs_wheel.__file__), "bin", "node")
            if os.path.isfile(_cand):
                _node = _cand
        except Exception:
            pass
    if _node:
        _name = "deno" if "deno" in _node else ("bun" if "bun" in _node else "node")
        args += ["--js-runtimes", f"{_name}:{_node}"]
    return args

def _ffmpeg_executable():
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise FileNotFoundError(
            "ffmpeg is not installed. Install imageio-ffmpeg or add ffmpeg to PATH."
        ) from exc

def _opusenc_executable():
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, "opus", "opusenc.exe"),
        os.path.join(here, "..", "opus", "opusenc.exe"),
        os.path.join(here, "opus", "opusenc"),
        os.path.join(here, "..", "opus", "opusenc"),
    ]
    for c in candidates:
        if c.endswith(".exe") and os.name != "nt":
            continue
        if os.path.isfile(c):
            return os.path.abspath(c)
    found = shutil.which("opusenc")
    if found:
        return found
    raise FileNotFoundError("opusenc not found. Put opusenc.exe in an 'opus' folder next to this project.")

def _ogg_opus_frames(stream):
    buf = b''
    while True:
        chunk = stream.read(4096)
        if not chunk:
            break
        buf += chunk
        buf, frames = _parse_ogg_buf(buf)
        yield from frames
def _ogg_opus_frames_bytes(data: bytes):
    _, frames = _parse_ogg_buf(data, drain_all=True)
    yield from frames
def _parse_ogg_buf(buf: bytes, drain_all=False):

    frames = []
    while True:
        pos = buf.find(b'OggS')
        if pos == -1:
            buf = buf[-3:] if len(buf) >= 3 else buf
            break
        if len(buf) < pos + 27:
            break
        n_segs = buf[pos + 26]
        header_end = pos + 27 + n_segs
        if len(buf) < header_end:
            break
        seg_table = buf[pos + 27: header_end]
        page_size = sum(seg_table)
        if len(buf) < header_end + page_size:
            break
        page_data = buf[header_end: header_end + page_size]
        buf = buf[header_end + page_size:]
        if page_data[:8] in (b'OpusHead', b'OpusTags'):
            continue
        off = 0
        for s in seg_table:
            frame = page_data[off: off + s]
            off += s
            if len(frame) >= 4:
                frames.append(frame)
    return buf, frames
class HELLXBot:
    def __init__(self, uid, password):
        self.uid = uid
        self.password = password
        self.key = b'Yg&tc%DEuh6%Zc^8'
        self.iv = b'6oyZDr22E3ychjM%'
        self.token = None
        self.access_token = None
        self._ban_targets = set()
        self._ban_task = None
        self._spam_targets = set()
        self._spam_task = None
        self.login_url = None
        self.timestamp = None
        self.online_ip = "98.98.162.30"
        self.online_port = 39699
        self.chat_ip = None
        self.chat_port = None
        self.voice_ip = None
        self.voice_port = None
        self.voice_region_id = None   
        self.voice_secret = None      
        self.voice_chat_key = None
        self.chat_region_id = None
        self.team_owner_uid = None
        self.region_prefix = "ME"
        self.ext_region = "ME"
        self._sdk_verify_domain = "ff.rtc.grtc.garenanow.com"
        self._validate_ips = ["47.254.135.114", "47.91.95.237"]
        self._leave_after_join = False
        self._leave_delay = 0.3
        self.writer = None
        self._voice_writer = None
        self._voice_reader = None
        self._voice_ping_task = None
        self._voice_connect_task = None
        self._processed_invite_code = None
        self._processed_join_request = None
        self._dm_reply_target = None
        self.voice_candidates = []
        self._capture_count = 0
        self._capture_limit = 0
        self._chat_writer = None
        self._chat_reader = None
        self._chat_buffer = bytearray()
        self.opus_bitrate = 18000
        self.opus_samplerate = 16000
        self.opus_channels = 1
        self.voice_ssrc = b'\x0c\x43\x03\x3e'
        self._voice_f5 = 0
        self._voice_f3 = 0x13e6
        self._voice_heartbeat_interval = 5.0
        self._voice_ip = None
        self._voice_port = None
        self._udp_task = None
        self._current_url = None
        self._current_ogg = None
        self._search_results = []
        self._search_query = ""
        self._search_page = 0
        self._voice_ssrc_refresh = False
        self._track_title = ""
        self._track_channel = ""
        self._track_total_frames = 0
        self._track_current_frame = 0
        self._progress_task = None
        self._stopped_frame = 0
        self._volume = 100
        self._lyrics_enabled = False
        self._lyrics_data = []      
        self._lyrics_task = None
    async def _handle_tcp_data(self, data):
        buffer = bytearray(data)
        pos = 0
        while pos < len(buffer) - 5:
            opcode = buffer[pos]
            length = struct.unpack('>I', buffer[pos+1:pos+5])[0]
            if 0 < length < 200000 and pos + 5 + length <= len(buffer):
                payload = bytes(buffer[pos+5:pos+5+length])
                try:
                    proto_data = HELLXdecode_proto(payload)
                    if not proto_data:
                        pos += 5 + length
                        continue
                    field5 = proto_data.get('5')
                    if isinstance(field5, dict):
                        code = field5.get('8')
                        owner_uid = field5.get('1', self.uid)
                        if code and isinstance(code, str) and '_' in code:
                            if code != self._processed_invite_code:
                                self._processed_invite_code = code
                                accept_pkt = HELLXbuild_accept_invite(owner_uid, code, self.key, self.iv)
                                if self.writer:
                                    self.writer.write(accept_pkt)
                                    await self.writer.drain()
                                    HELLXlog("TEAM", f"Invitation accepted. code={code}")
                    # New-format direct join-request packet (opcode 38 reply) - ported from
                    # bot_arabiic's accept_squad_invite(). Server sends field2==5, field4==34
                    # with the joiner's uid/invitee_type in field5 and the squad id either at
                    # top level (field1) or nested in field5's field2.
                    try:
                        f2_top = proto_data.get('2')
                        f4_top = proto_data.get('4')
                        if f2_top == 5 and f4_top == 34 and isinstance(field5, dict):
                            joiner_uid = field5.get('1')
                            invitee_type = field5.get('10')
                            squad_id = proto_data.get('1')
                            if not squad_id:
                                nested_squad = field5.get('2')
                                if isinstance(nested_squad, dict):
                                    squad_id = nested_squad.get('1')
                            if joiner_uid and squad_id and invitee_type is not None:
                                joiner_uid = int(joiner_uid)
                                squad_id = int(squad_id)
                                invitee_type = int(invitee_type)
                                _join_key = f"{squad_id}:{joiner_uid}"
                                if _join_key != getattr(self, '_processed_join_request', None):
                                    self._processed_join_request = _join_key
                                    accept_pkt2 = HELLXbuild_accept_squad_invite(
                                        squad_id, joiner_uid, invitee_type,
                                        self.key, self.iv, self.region_prefix)
                                    if accept_pkt2 and self.writer:
                                        self.writer.write(accept_pkt2)
                                        await self.writer.drain()
                                        HELLXlog("TEAM", f"Join request accepted. squad={squad_id} joiner={joiner_uid}")
                    except Exception as _e:
                        HELLXlog("TEAM", f"join-request accept error: {_e}")
                    if not self.voice_region_id and isinstance(field5, dict):
                        region_id = field5.get('17')
                        if region_id:
                            self.voice_region_id = int(region_id)
                            self.chat_region_id = int(self.voice_region_id / 256 + 0.5) * 256
                            self.team_owner_uid = int(field5.get('1', self.uid))
                            HELLXlog("TEAM", f"region_id={self.voice_region_id} owner={self.team_owner_uid}")
                            chat_key = field5.get('31')
                            if chat_key:
                                self.voice_chat_key = str(chat_key)
                            if getattr(self, '_joining', False):
                                self._join_success = True
                            asyncio.create_task(self._connect_chat())
                            if not self._voice_connect_task or self._voice_connect_task.done():
                                self._voice_connect_task = asyncio.create_task(self._voice_connect())
                            if self._leave_after_join:
                                async def _silent_leave():
                                    await asyncio.sleep(self._leave_delay)
                                    if self.writer and not self.writer.transport.is_closing():
                                        leave_pkt = HELLXbuild_leave_team(int(self.uid), self.key, self.iv)
                                        self.writer.write(leave_pkt)
                                        await self.writer.drain()
                                        HELLXlog("TEAM", "Silent leave sent (voice stays active)")
                                asyncio.create_task(_silent_leave())
                    if isinstance(field5, dict):
                        sender_uid_online = str(field5.get('1', ''))
                        message_online = field5.get('4', '')
                        if isinstance(message_online, str) and message_online.strip() and sender_uid_online != str(self.uid):
                            HELLXlog("CHAT", f"[online][{sender_uid_online}]: {message_online}")
                    sq_target = getattr(self, '_pending_squad_target', None)
                    if sq_target:
                        sq_data = proto_data.get('5')
                        if isinstance(sq_data, dict):
                            items = sq_data if isinstance(sq_data, list) else [sq_data]
                        elif isinstance(sq_data, list):
                            items = sq_data
                        else:
                            items = []
                        for _it in items:
                            if not isinstance(_it, dict): continue
                            _entry = _it
                            if '17' not in _entry or '31' not in _entry:
                                _inner = _it.get('3', {})
                                if isinstance(_inner, dict) and '17' in _inner and '31' in _inner:
                                    _entry = _inner
                            if '17' in _entry and '31' in _entry:
                                _squad_code = str(_entry.get('31', ''))
                                if '_' in _squad_code:
                                    self._pending_squad_target = None
                                    async def _send_squad_code(_code=_squad_code, _tgt=sq_target):
                                        # _chat_writer may not be connected yet (it's opened in
                                        # parallel right after the squad is created) - retry for a
                                        # few seconds instead of dropping the code silently.
                                        for _attempt in range(20):
                                            try:
                                                if self._chat_writer and not self._chat_writer.transport.is_closing():
                                                    pkt = await HELLXbuild_dm_message(
                                                        int(self.uid), int(_tgt),
                                                        f"[27EBF5]TeAm CreAtEd , CopY cOde BeLoW :\n[5427F5]{_code}",
                                                        self.key, self.iv)
                                                    self._chat_writer.write(pkt)
                                                    await self._chat_writer.drain()
                                                    HELLXlog("TEAM", f"Squad code DM'd to {_tgt}: {_code}")
                                                    return
                                            except Exception as _e:
                                                HELLXlog("TEAM", f"Squad code DM attempt {_attempt} failed: {_e}")
                                            await asyncio.sleep(0.5)
                                        HELLXlog("TEAM", f"Could not DM squad code {_code} to {_tgt} (chat never connected)")
                                    asyncio.create_task(_send_squad_code())
                                    break
                except Exception:
                    pass
                pos += 5 + length
            else:
                pos += 1
    async def _voice_connect(self):
        if not self.voice_region_id:
            HELLXlog("VOICE", "ERROR: No region_id")
            return
        self._voice_f5 = 0
        self._voice_f3 = 0x13e6
        import re as _re
        import aiohttp as _aiohttp
        import struct as _st2

        async def _read_voice_frame(reader, timeout):
            header = await asyncio.wait_for(reader.readexactly(4), timeout)
            frame_length = _st2.unpack('>I', header)[0]
            if frame_length <= 0 or frame_length > 65536:
                raise ValueError(f"invalid voice frame length: {frame_length}")
            return await asyncio.wait_for(reader.readexactly(frame_length), timeout)

        sdk_token = None
        redirect_ip, redirect_port = None, None
        SDK_VERIFY_URL = f"https://{self._sdk_verify_domain}/sdk/sdk_verify"
        _SDK_VERIFY_PAYLOAD = bytes.fromhex(
            '0a8e010800100b180122074f6e65506c75732a013930cc80868c023a0961726d3634'
            '2d76386142004a2439313864346563382d383733332d343930622d626334362d643132'
            '666139396337383238522a464644353846423446373646363438433241354532314542'
            '4346413341414538314234433942374439375a05766f69636562064e45323231316802'
            '720471636f6d12800160ad4251d2f821e2701e5e1d8b607d2b34dcb0c512300ac3e5839'
            '6155780dc64686b20d05581c038ae28539fc3bc21ced330e31721e18e6c626972829f'
            '6878cb8ec7d95f2f7391bd25f9d7296f09f56f9bc5bccabaf10f09b58c39dc02c08995'
            'd6abe727d93bcea4123da86ad42f6500fa68e74ddc2ed2cb7af0aadd22d2ec93180120'
            '063800'
        )

        def _parse_sdk_response(data):
            nonlocal sdk_token, redirect_ip, redirect_port
            if len(data) < 4:
                return
            _vproto = HELLXdecode_proto(data)
            _f5 = _vproto.get('5')
            _candidates = _f5 if isinstance(_f5, list) else ([_f5] if _f5 else [])
            for _r in _candidates:
                if isinstance(_r, bytes):
                    _r = HELLXdecode_proto(_r)
                if isinstance(_r, dict):
                    _rip = _r.get('1')
                    _rport = _r.get('2')
                    if isinstance(_rip, str) and '.' in _rip and _rport:
                        redirect_ip = _rip
                        redirect_port = int(_rport)
                        HELLXlog("VOICE", f"SDK verify redirect: {redirect_ip}:{redirect_port}")
                        break
            import re as _re2
            if not redirect_ip:
                m_ip = _re2.search(rb'([\d]{1,3}\.[\d]{1,3}\.[\d]{1,3}\.[\d]{1,3})', data)
                m_port = _re2.search(rb'\x10([\x80-\xff]?.)', data[data.find(b'\x0a\x0d') + 15:] if b'\x0a\x0d' in data else b'')
                if m_ip:
                    redirect_ip = m_ip.group(1).decode()
                    HELLXlog("VOICE", f"SDK verify redirect (regex): {redirect_ip}")
                if not redirect_port and m_port:
                    _pb = m_port.group(1)
                    if len(_pb) == 1:
                        redirect_port = _pb[0]
                    elif len(_pb) == 2 and _pb[0] & 0x80:
                        redirect_port = (_pb[0] & 0x7f) | (_pb[1] << 7)
            m_opus = _re2.search(rb'OPUS_BITRATE[\x00-\x20]{0,8}(\d{4,6})', data)
            if m_opus:
                _brate = int(m_opus.group(1).decode())
                if 8000 <= _brate <= 64000:
                    self.opus_bitrate = _brate
                    HELLXlog("VOICE", f"OPUS_BITRATE from server: {_brate}")
            _pos = 0
            while _pos < len(data) - 2:
                if data[_pos] == 0x12:
                    _p2 = _pos + 1; _vlen = 0; _shift = 0
                    while _p2 < len(data):
                        _b = data[_p2]; _vlen |= (_b & 0x7F) << _shift; _p2 += 1; _shift += 7
                        if not (_b & 0x80): break
                    if _vlen == 128 and _p2 + 128 <= len(data):
                        sdk_token = data[_p2:_p2 + 128]
                        break
                _pos += 1
            HELLXlog("VOICE", f"SDK token: {sdk_token.hex()[:32] if sdk_token else 'None'}")

        try:
            _ssl_ctx = __import__('ssl').create_default_context()
            _ssl_ctx.check_hostname = False
            _ssl_ctx.verify_mode = __import__('ssl').CERT_NONE
            async with _aiohttp.ClientSession() as _sess:
                async with _sess.post(
                    SDK_VERIFY_URL,
                    data=_SDK_VERIFY_PAYLOAD,
                    headers={
                        "Host": self._sdk_verify_domain,
                        "Accept": "*/*",
                        "Accept-Encoding": "identity",
                        "Content-Type": "application/x-www-form-urlencoded",
                        "Content-Length": str(len(_SDK_VERIFY_PAYLOAD)),
                    },
                    ssl=_ssl_ctx,
                    timeout=_aiohttp.ClientTimeout(total=8)
                ) as _resp:
                    _rbody = await _resp.read()
                    HELLXlog("VOICE", f"SDK verify HTTPS: status={_resp.status} len={len(_rbody)}")
                    if _resp.status == 200 and len(_rbody) > 4:
                        _parse_sdk_response(_rbody)
        except Exception as e:
            HELLXlog("VOICE", f"SDK verify HTTPS failed: {e}, trying TCP fallback...")

        if not redirect_ip:
            try:
                import socket as _sock
                import struct as _st3
                _infos = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: _sock.getaddrinfo(self._sdk_verify_domain, 8012, _sock.AF_INET)
                )
                _tcp_ips = list(dict.fromkeys(info[4][0] for info in _infos))
                HELLXlog("VOICE", f"SDK verify TCP fallback: DNS={_tcp_ips}")
                _tcp_pkt = _st3.pack('>I', len(_SDK_VERIFY_PAYLOAD)) + _SDK_VERIFY_PAYLOAD
                for _tip in _tcp_ips:
                    try:
                        _tr, _tw = await asyncio.wait_for(
                            asyncio.open_connection(_tip, 8012), timeout=5.0)
                        _tw.write(_tcp_pkt)
                        await _tw.drain()
                        _tbody = b""
                        try:
                            _chunk = await asyncio.wait_for(_tr.read(65536), timeout=8.0)
                            if _chunk:
                                _tbody = _chunk
                                while True:
                                    try:
                                        _more = await asyncio.wait_for(_tr.read(65536), timeout=2.0)
                                        if not _more: break
                                        _tbody += _more
                                    except asyncio.TimeoutError:
                                        break
                        except asyncio.TimeoutError:
                            pass
                        try:
                            _tw.close()
                        except Exception:
                            pass
                        if _tbody:
                            HELLXlog("VOICE", f"SDK verify TCP: {_tip}:8012 RX {len(_tbody)}B")
                            _parse_sdk_response(_tbody[4:] if len(_tbody) > 4 else _tbody)
                            if redirect_ip:
                                break
                    except Exception as _te:
                        HELLXlog("VOICE", f"SDK verify TCP {_tip} failed: {_te}")
            except Exception as e:
                HELLXlog("VOICE", f"SDK verify TCP fallback failed: {e}")

        if not redirect_ip or not redirect_port:
            HELLXlog("VOICE", "ERROR: No redirect from SDK verify")
            return
        HELLXlog("VOICE", f"Step2: {redirect_ip}:{redirect_port}")
        try:
            r2, w2 = await asyncio.wait_for(
                asyncio.open_connection(redirect_ip, redirect_port), timeout=5.0)
        except Exception as e:
            HELLXlog("VOICE", f"Step2 failed: {e}")
            return
        redir_pkt = HELLXbuild_voice_redirect(self.uid, self.voice_region_id, self.region_prefix, self.ext_region)
        HELLXlog("VOICE", f"Step2 TCP CONNECT: {redirect_ip}:{redirect_port}")
        HELLXlog("VOICE", f"Step2 REQUEST ({len(redir_pkt)}B): {redir_pkt.hex()}")
        w2.write(redir_pkt)
        await w2.drain()
        HELLXlog("VOICE", "Step2: TX sent")
        voice_ip, voice_port = None, None
        try:
            header2 = await asyncio.wait_for(r2.readexactly(4), timeout=5.0)
            response_length = struct.unpack('>I', header2)[0]
            if response_length <= 0 or response_length > 65536:
                raise ValueError(f"invalid Step2 response length: {response_length}")
            resp2 = header2 + await asyncio.wait_for(
                r2.readexactly(response_length), timeout=5.0
            )
            if resp2:
                HELLXlog("VOICE", f"Step2 RESPONSE ({len(resp2)}B): {resp2.hex()}")
                data = resp2[4:]
                proto = HELLXdecode_proto(data)
                ip_val = proto.get('1')
                port_val = proto.get('2')
                if isinstance(ip_val, str) and '.' in ip_val:
                    voice_ip = ip_val
                if isinstance(port_val, int):
                    voice_port = port_val
                HELLXlog("VOICE", f"UDP VOICE TARGET: {voice_ip}:{voice_port} (audio UDP port={voice_port + 2 if voice_port else None})")
        except asyncio.TimeoutError:
            HELLXlog("VOICE", "Step2: timeout")
        w2.close()
        if not voice_ip or not voice_port:
            HELLXlog("VOICE", "ERROR: No voice IP from redirect")
            return
        HELLXlog("VOICE", f"Step3: {voice_ip}:{voice_port}")
        try:
            r3, w3 = await asyncio.wait_for(
                asyncio.open_connection(voice_ip, voice_port), timeout=5.0)
        except Exception as e:
            HELLXlog("VOICE", f"Step3 failed: {e}")
            return
        self._voice_writer = w3
        self._voice_reader = r3
        auth3 = HELLXbuild_voice_auth(self.uid, self.voice_region_id, voice_port, self.region_prefix)
        w3.write(auth3[:4])
        await w3.drain()
        w3.write(auth3[4:])
        await w3.drain()
        HELLXlog("VOICE", "Step3: TX auth type=7")
        try:
            resp3 = await _read_voice_frame(r3, 3.0)
            if resp3:
                _p = HELLXdecode_proto(resp3)
                HELLXlog("VOICE", f"Step3 resp: {_p}")
                self._voice_f3 = int(_p.get('3', 0x13e6))
                f5_value = _p.get('5', _p.get('13', 0))
                if isinstance(f5_value, dict):
                    f5_value = f5_value.get('1', 0)
                if isinstance(f5_value, list):
                    f5_value = f5_value[0] if f5_value else 0
                self._voice_f5 = int(f5_value) & 0xFFFFFFFF
                HELLXlog("VOICE", f"f5=0x{self._voice_f5:08x} f3=0x{self._voice_f3:04x}")
        except (asyncio.TimeoutError, TypeError, ValueError):
            pass
        if self._voice_f5 == 0:
            HELLXlog("VOICE", "f5=0 detected, wrong MCU session. Sending warning to chat...")
            asyncio.create_task(self._send_chat_message(
                "[F52727]Wrong IPs detected, please wait, i will handle!\n"
                "[A627F5]If voice still not coming, please contact:\n"
                "[27EBF5]Make bot leave and create a new team -> invite it.\n"
                "[F227F5]Leave command => !leave or /help"
            ))
            try:
                w3.close()
                await w3.wait_closed()
            except Exception:
                pass
            self._voice_writer = None
            self._voice_reader = None
            await asyncio.sleep(3)
            self._voice_connect_task = asyncio.create_task(self._voice_connect())
            return
        custom = HELLXbuild_voice_custom(self.uid, self.voice_region_id, mcu_ip=voice_ip, region_prefix=self.region_prefix)
        w3.write(custom[:4])
        await w3.drain()
        w3.write(custom[4:])
        await w3.drain()
        HELLXlog("VOICE", "Step3: TX custom binary")
        try:
            resp4 = await _read_voice_frame(r3, 3.0)
            if resp4:
                HELLXlog("VOICE", f"Custom resp: {resp4.hex()[:80]}")
                raw = resp4[4:] if resp4[:4] != b'\xfe\xff\xff\x7f' else resp4
                idx = raw.find(b'\xfe\xff\xff\x7f')
                if idx != -1:
                    ts_idx = raw.find(b'\x17\x76', idx)
                    if ts_idx != -1 and ts_idx + 6 <= len(raw):
                        self.voice_session_ts = raw[ts_idx+2:ts_idx+6]
                        HELLXlog("VOICE", f"session_ts: {self.voice_session_ts.hex()}")
        except asyncio.TimeoutError:
            pass
        if self._voice_ping_task:
            self._voice_ping_task.cancel()
        self._voice_ping_task = asyncio.create_task(
            self._voice_ping_loop(w3, r3)
        )
        self._voice_ip = voice_ip
        self._voice_port = voice_port
        async def _voice_tcp_reader():
            try:
                while True:
                    try:
                        data = await _read_voice_frame(r3, 30.0)
                    except (asyncio.IncompleteReadError, ConnectionError):
                        HELLXlog("VOICE", "TCP: Server closed connection!")
                        if self._udp_task and not self._udp_task.done():
                            self._udp_task.cancel()
                        break
                    HELLXlog("VOICE", f"TCP RX: {len(data)}B hex={data.hex()}")
                    try:
                        p = HELLXdecode_proto(data)
                        inner = p.get('1', {})
                        pkt_type = inner.get('1', 0) if isinstance(inner, dict) else 0
                        field2 = p.get('2', 0)
                        if pkt_type == 0x0b and field2:
                            HELLXlog("VOICE", f"TCP: 0x0b received, re-sending auth type=7")
                            self._voice_ssrc_refresh = True
                            async def _do_reauth():
                                auth3 = HELLXbuild_voice_auth(self.uid, self.voice_region_id, voice_port, self.region_prefix)
                                w3.write(auth3[:4]); await w3.drain()
                                w3.write(auth3[4:]); await w3.drain()
                                custom = HELLXbuild_voice_custom(self.uid, self.voice_region_id, mcu_ip=voice_ip, region_prefix=self.region_prefix)
                                w3.write(custom[:4]); await w3.drain()
                                w3.write(custom[4:]); await w3.drain()
                                HELLXlog("VOICE", "TCP: Re-auth sent")
                            asyncio.create_task(_do_reauth())
                    except Exception:
                        pass
            except Exception as e:
                HELLXlog("VOICE", f"TCP reader error: {e}")
        asyncio.create_task(_voice_tcp_reader())
        HELLXlog("VOICE", f"Step3: Done. Streaming to {voice_ip}:{voice_port+2}")
    async def _leave_team(self):
        HELLXlog("TEAM", "Leaving team...")
        if self.writer:
            leave_pkt = HELLXbuild_leave_team(int(self.uid), self.key, self.iv)
            self.writer.write(leave_pkt)
            await self.writer.drain()
        if self._chat_writer:
            try:
                close_pkt = HELLXbuild_chat_close(int(self.uid), self.key, self.iv)
                self._chat_writer.write(close_pkt)
                await self._chat_writer.drain()
            except Exception:
                pass
        if self._udp_task and not self._udp_task.done():
            self._udp_task.cancel()
        if self._progress_task and not self._progress_task.done():
            self._progress_task.cancel()
        if self._voice_ping_task and not self._voice_ping_task.done():
            self._voice_ping_task.cancel()
        if self._voice_connect_task and not self._voice_connect_task.done():
            self._voice_connect_task.cancel()
        self.voice_region_id = None
        self.chat_region_id = None
        self.team_owner_uid = None
        self.voice_chat_key = None
        self._processed_invite_code = None
        self._processed_join_request = None
        self._voice_ip = None
        self._voice_port = None
        self._voice_writer = None
        self._voice_reader = None
        self._current_ogg = None
        self._current_url = None
        self._track_title = ""
        self._track_channel = ""
        self._track_total_frames = 0
        self._track_current_frame = 0
        self._stopped_frame = 0
        self._search_results = []
        self._search_query = ""
        self._search_page = 0
        HELLXlog("TEAM", "Left team. Waiting for new invite...")
    async def _connect_chat(self):
        if not self._chat_writer or self._chat_writer.transport.is_closing():
            HELLXlog("CHAT", "No chat connection!")
            return
        if not self.voice_region_id:
            return
        try:
            w = self._chat_writer
            owner = self.team_owner_uid if self.team_owner_uid else int(self.uid)
            auth_pkt = HELLXbuild_chat_auth(owner, str(self.chat_region_id), self.key, self.iv)
            w.write(auth_pkt)
            await w.drain()
            HELLXlog("CHAT", f"Auth sent (owner={owner} region={self.chat_region_id})")
        except Exception as e:
            HELLXlog("CHAT", f"Chat auth failed: {e}")
    async def _handle_dm(self, message: str, sender_name: str, sender_uid: str):
        try:
            msg = message.strip()
            if msg.startswith('/') and not msg.startswith('//'):
                msg = '!' + msg[1:]
            cmd = msg.lower().split()[0] if msg else ""
            args = msg.split()[1:] if len(msg.split()) > 1 else []
            HELLXlog("CMD", f"DM cmd={repr(cmd)} from={sender_uid}")
            reply_target = int(sender_uid)
            async def _dm_reply(text):
                try:
                    import time as _t
                    pkt = await HELLXbuild_dm_message(int(self.uid), reply_target, text, self.key, self.iv)
                    if self._chat_writer and not self._chat_writer.transport.is_closing():
                        self._chat_writer.write(pkt)
                        await self._chat_writer.drain()
                except Exception:
                    pass
            if cmd == "!help":
                for _hm in HELLXhelp_messages():
                    await _dm_reply(_hm)
            else:
                # Route this command's replies back as a DM too (it arrived as a DM) -
                # instead of all replies always going to the squad/team chat.
                async def _run_in_dm():
                    self._dm_reply_target = reply_target
                    try:
                        await self._handle_command(message.strip(), sender_name, sender_uid)
                    finally:
                        self._dm_reply_target = None
                asyncio.create_task(_run_in_dm())
        except Exception as e:
            HELLXlog("CMD", f"DM error: {e}")
    async def _handle_command(self, message: str, sender_name: str, sender_uid: str):
        try:
            msg = message.strip()
            if msg.startswith('/') and not msg.startswith('//'):
                msg = '!' + msg[1:]
            cmd = msg.lower().split()[0] if msg else ""
            args = msg.split()[1:] if len(msg.split()) > 1 else []
            HELLXlog("CMD", f"recv cmd={repr(cmd)} args={args} from={sender_uid}")
            if cmd == "!help":
                for _hm in HELLXhelp_messages():
                    await self._send_chat_message(_hm)
                    await asyncio.sleep(0.3)
            elif cmd == "!play":
                if not args:
                    await self._send_chat_message("[F52727]Usage: !play [url or keywords] [on/off]")
                    return
                lyrics = False
                play_args = args[:]
                if play_args and play_args[-1].lower() in ('on', 'off'):
                    lyrics = play_args.pop().lower() == 'on'
                query = " ".join(play_args)
                if query.startswith("http"):
                    await self._send_chat_message("[27EBF5]Downloading, please wait...")
                    asyncio.create_task(self._play_yt(query, lyrics=lyrics))
                else:
                    await self._send_chat_message(f"[27EBF5]Searching: {query}")
                    asyncio.create_task(self._search_and_play(query, 0, lyrics=lyrics))
            elif cmd == "!search":
                if not args:
                    await self._send_chat_message("[F52727]Usage: !search [keywords]")
                    return
                query = " ".join(args)
                self._search_query = query
                self._search_page = 0
                await self._do_search(query, 0)
            elif cmd == "!next":
                if not self._search_results:
                    await self._send_chat_message("[F52727]No search results. Use !search first.")
                    return
                if self._search_page >= len(self._search_results) - 1:
                    await self._send_chat_message("[27EBF5]Loading more results...")
                    await self._do_search(self._search_query, 0, offset=len(self._search_results))
                    return
                self._search_page += 1
                await self._show_search_page()
            elif cmd == "!previous":
                if not self._search_results:
                    await self._send_chat_message("[F52727]No search results. Use !search first.")
                    return
                if self._search_page <= 0:
                    await self._send_chat_message("[F52727][Off] Already at first result.")
                    return
                self._search_page -= 1
                await self._show_search_page()
            elif cmd == "!select":
                if not args or not args[0].isdigit():
                    await self._send_chat_message("[F52727]Usage: !select [number]")
                    return
                idx = int(args[0]) - 1
                if not self._search_results or idx < 0 or idx >= len(self._search_results):
                    await self._send_chat_message("[F52727]Invalid selection.")
                    return
                r = self._search_results[idx]
                self._track_title = r['title']
                self._track_channel = r.get('channel', '')
                await self._send_chat_message(f"[27EBF5]Loading: {r['title'][:50]}")
                asyncio.create_task(self._play_yt(r['url']))
            elif cmd == "!sound":
                if not args or not args[0].isdigit():
                    await self._send_chat_message("[F52727]Usage: !sound [1-200]")
                    return
                vol = int(args[0])
                if vol < 1 or vol > 200:
                    await self._send_chat_message("[F52727]Volume must be between 1 and 200.")
                    return
                self._volume = vol
                await self._send_chat_message(f"[27EBF5]Volume set to {vol}%\n[A627F5]Takes effect on next song.")
            elif cmd in ("!stop", "stop") and args and args[0].isdigit():
                # bot_arabiic's /stp <uid> (listed in its /help as "/stop <uid>") - cancel the fake-squad spam for that uid
                if args[0] in self._spam_targets:
                    self._spam_targets.discard(args[0])
                    if not self._spam_targets and self._spam_task and not self._spam_task.done():
                        self._spam_task.cancel()
                    await self._send_chat_message(f"{HELLXrandom_color()}تم ايقاف السبام لـ {args[0]}")
                else:
                    await self._send_chat_message(f"[F52727]No active spam for {args[0]}")
            elif cmd in ("!stop", "stop"):
                if self._udp_task and not self._udp_task.done():
                    self._udp_task.cancel()
                    if self._progress_task and not self._progress_task.done():
                        self._progress_task.cancel()
                    if self._lyrics_task and not self._lyrics_task.done():
                        self._lyrics_task.cancel()
                    self._stopped_frame = self._track_current_frame
                    elapsed_s = int(self._stopped_frame * 0.02)
                    total_s = int(self._track_total_frames * 0.02)
                    await self._send_chat_message(
                        f"[F52727]Stopped at {elapsed_s//60}:{elapsed_s%60:02d} / {total_s//60}:{total_s%60:02d}\n"
                        f"[A627F5]{self._track_title}\n"
                        f"[F227F5]Use !resume to continue."
                    )
                else:
                    await self._send_chat_message("[F52727]Nothing is playing.")
            elif cmd in ("!resume", "resume"):
                if self._current_ogg and self._voice_ip:
                    sf = getattr(self, '_stopped_frame', 0)
                    await self._send_chat_message(f"[27EBF5]Resuming: {self._track_title}")
                    self._udp_task = asyncio.create_task(
                        self._voice_udp_loop(self._voice_ip, self._voice_port, ogg_data=self._current_ogg, start_frame=sf)
                    )
                    if self._progress_task and not self._progress_task.done():
                        self._progress_task.cancel()
                    self._progress_task = asyncio.create_task(self._auto_progress_loop())
                else:
                    await self._send_chat_message("[F52727]Nothing to resume.")
            elif cmd == "!info" and args and args[0].isdigit():
                # bot_arabiic's /info <uid> - player info lookup (yahyainfo.vercel.app)
                _tuid = args[0]
                async def _do_pinfo(_t=_tuid, _sid=sender_uid):
                    await self._reply_dm(_sid, f"{HELLXrandom_color()}جاري جلب معلومات اللاعب {_t}...")
                    ok, data = await HELLXget_player_info(_t)
                    if ok:
                        await self._reply_dm(_sid, HELLXformat_player_info(data))
                    else:
                        await self._reply_dm(_sid, f"[F52727]ERROR: {data}")
                asyncio.create_task(_do_pinfo())
            elif cmd == "!info":
                if not args:
                    await self._send_chat_message("[F52727]Usage: !info [youtube_url]")
                    return
                asyncio.create_task(self._yt_info(args[0]))
            elif cmd == "!dev":
                await self._send_chat_message(
                    "[5427F5]Developer: @HeLlx_Hex\n"
                    "[27EBF5]HELLX Voice Bot - Free Fire Music Bot"
                )
            elif cmd == "!status" and args and args[0].isdigit():
                # bot_arabiic's /status <uid> - squad presence lookup (38.45.67.92:55555/status)
                _tuid = args[0]
                async def _do_pstatus(_t=_tuid, _sid=sender_uid):
                    await self._reply_dm(_sid, f"{HELLXrandom_color()}جاري فحص حالة اللاعب {_t}...")
                    ok, data = await HELLXget_player_status(_t)
                    if ok:
                        await self._reply_dm(_sid, HELLXformat_player_status(data))
                    else:
                        await self._reply_dm(_sid, f"[F52727]STATUS ERROR: {data}")
                asyncio.create_task(_do_pstatus())
            elif cmd == "!status":
                if self._track_title and self._track_total_frames > 0:
                    frame = self._track_current_frame
                    total = self._track_total_frames
                    elapsed_s = int(frame * 0.02)
                    total_s = int(total * 0.02)
                    pct = min(frame / total, 1.0)
                    bar_len = 18
                    filled = int(bar_len * pct)
                    bar = "[27EBF5]" + "▓" * filled + "[5427F5]" + "░" * (bar_len - filled)
                    elapsed_str = f"{elapsed_s//60}:{elapsed_s%60:02d}"
                    total_str = f"{total_s//60}:{total_s%60:02d}"
                    playing = self._udp_task and not self._udp_task.done()
                    disc = ["◐","◓","◑","◒"][int(time.time()) % 4]
                    status = "[27EBF5]▶" if playing else "[F52727]⏸"
                    await self._send_chat_message(
                        f"{status} {disc} [5427F5]{self._track_title}\n"
                        f"[A627F5]{self._track_channel}\n"
                        f"{bar}\n"
                        f"[27EBF5]{elapsed_str} [F227F5]/ [27EBF5]{total_str}"
                    )
                else:
                    await self._send_chat_message("[A627F5]No music playing. Try !play [song name]")
            elif cmd in ("/leave", "!leave"):
                await self._leave_team()
            elif cmd == "!dance":
                if len(args) < 1:
                    await self._send_chat_message("[F52727]UsAgE => !dance {emote_name or id} [target_id]")
                    return
                _EVO_MAP = {
                    "scarlet":909039011,"tiger":909042008,"woodpecker":909042008,
                    "dreamland":909051003,"m60":909051003,"xm8":909000085,
                    "devil":909000090,"famas":909000090,"booyahday":909000098,"ump":909000098,
                    "m4a1":909033001,"m4":909033001,"mp40":909040010,"100lvl":909042007,
                    "throne":909000014,"heart":909000045,"love":909000045,
                    "laugh":909000002,"lol":909000002,"ak":909000063,"mp5":909033002,
                    "p90":909049010,"groza":909041005,"an94":909035012,"scar":909000068,
                    "m1887":909035007,"g18":909038012,"thompson":909038010,
                    "parafal":909045001,"namdam":909037011,
                }
                _ename = args[0].lower()
                _tid = args[1] if len(args) > 1 and args[1].isdigit() else self.uid
                _eid = _EVO_MAP.get(_ename)
                if _eid is None:
                    if _ename.isdigit():
                        _eid = int(_ename)
                    else:
                        await self._send_chat_message(f"[F52727]UnKnOwN EvO => {args[0]}\n[A627F5]tYpE !evo_list tO sEe AlL")
                        return
                async def _do_dance(_tid=_tid, _eid=_eid):
                    try:
                        await HELLXequip_emote(self.token, self.login_url)
                        if self.writer and not self.writer.transport.is_closing():
                            # bot_arabiic's real Emote_k() (xC4.py) - the hand-rewritten
                            # version of this packet had the uid/emote-id in the wrong
                            # protobuf fields, so it sent but never actually played.
                            pkt = await HELLXemote_packet(int(_tid), _eid, self.key, self.iv, self.region_prefix, bot_uid=self.uid)
                            self.writer.write(pkt); await self.writer.drain()
                            await self._send_chat_message(
                                "[27EBF5]EvO dAncE SenT ,\n[A627F5]iF noT sEIng , chEck EmOtEs AlL dOWNloaded .")
                    except Exception:
                        await self._send_chat_message("[F52727]AN erR , TrY aGaIn , If sTiLL cOntaCt owner .")
                asyncio.create_task(_do_dance())
            elif cmd == "!evo_list":
                await self._send_chat_message(
                    "[5427F5]» EVO EmOtEs «\n"
                    "[F227F5]scarlet => 909039011\n"
                    "[F227F5]tiger , woodpecker => 909042008\n"
                    "[F227F5]dreamland , m60 => 909051003\n"
                    "[F227F5]xm8 => 909000085\n"
                    "[F227F5]devil , famas => 909000090\n"
                    "[F227F5]booyahday , ump => 909000098\n"
                    "[F227F5]m4a1 , m4 => 909033001\n"
                    "[F227F5]mp40 => 909040010\n"
                    "[F227F5]100lvl => 909042007 , throne => 909000014\n"
                    "[F227F5]heart , love => 909000045\n"
                    "[F227F5]laugh , lol => 909000002\n"
                    "[A627F5]!dance {uid} {name or id}"
                )
            elif cmd in ("!3", "!5", "!6"):
                _size = int(cmd[1:])
                if self.voice_region_id:
                    await self._send_chat_message("[F52727]ThE bOt AlrEadY iN teAm !")
                    return
                async def _make_squad(_sz=_size, _sender=sender_uid):
                    try:
                        if not self.writer or self.writer.transport.is_closing():
                            return
                        _region = self.region_prefix
                        # bot_arabiic's real CreateNewSquad/ChangeSquadTo5/SendInvite (xC4.py).
                        # SendInvite directly asks the server to invite `_sender` into the
                        # squad - this replaces the old mechanism of sniffing the squad code
                        # out of a later packet and DM'ing it (which needed chat already
                        # connected, and silently did nothing if it wasn't).
                        pkt1, pkt2, pkt3 = await HELLXcreate_squad_and_invite(_sender, self.key, self.iv, _region)
                        self.writer.write(pkt1); await self.writer.drain()
                        await asyncio.sleep(0.5)
                        self.writer.write(pkt2); await self.writer.drain()
                        await asyncio.sleep(0.5)
                        self.writer.write(pkt3); await self.writer.drain()
                        self._pending_squad_target = str(_sender)
                        await self._reply_dm(_sender, f"{HELLXrandom_color()}تم إنشاء الفريق وإرسال الدعوة إليك ✅")
                        # user asked: after sending the invite, the bot should leave the
                        # squad itself a few seconds later so the invited player ends up
                        # alone in it, instead of the bot staying in forever.
                        await asyncio.sleep(3.0)
                        try:
                            if self.writer and not self.writer.transport.is_closing():
                                self.writer.write(await HELLXleave_squad_real(self.uid, self.key, self.iv))
                                await self.writer.drain()
                                self.voice_region_id = None
                                HELLXlog("TEAM", f"!{_sz}: auto-left squad after invite")
                        except Exception as _le:
                            HELLXlog("TEAM", f"!{_sz} auto-leave error: {_le}")
                    except Exception as e:
                        HELLXlog("TEAM", f"!{_sz} squad error: {e}")
                        await self._reply_dm(_sender, "[F52727]BroO sOmetHING weNt WroNg , if U arE oNtaCt owneR")
                asyncio.create_task(_make_squad())
            elif cmd == "!ghost":
                if len(args) < 2:
                    await self._send_chat_message("[F52727]UsAgE => !ghost {team_code} {message}")
                    return
                _gc = args[0]
                _gm = " ".join(args[1:])
                async def _do_ghost(_code=_gc, _msg=_gm):
                    try:
                        if not self.writer or self.writer.transport.is_closing():
                            return
                        self.writer.write(HELLXbuild_join_sq(int(self.uid), _code, self.key, self.iv))
                        await self.writer.drain()
                        await asyncio.sleep(1.0)
                        self.writer.write(HELLXbuild_leave_team(int(self.uid), self.key, self.iv))
                        await self.writer.drain()
                        await asyncio.sleep(0.3)
                        for _ in range(5):
                            self.writer.write(HELLXbuild_ghost_msg(int(self.uid), int(self.uid), _code, _msg, self.key, self.iv))
                            await self.writer.drain()
                            await asyncio.sleep(0.15)
                        await self._send_chat_message("[27EBF5]gHosts SENt !")
                    except Exception:
                        await self._send_chat_message("[F52727]Smthng WnT wronG !")
                asyncio.create_task(_do_ghost())
            # ── ported from bot_arabiic.zip ────────────────────────────────────
            elif cmd == "!friend":
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !friend {uid}")
                    return
                _tuid = args[0]
                async def _do_friend(_t=_tuid, _sid=sender_uid):
                    ok, msg = await HELLXsend_friend_request(_t, self.access_token)
                    await self._reply_dm(_sid, f"{HELLXrandom_color()}{msg}")
                asyncio.create_task(_do_friend())
            elif cmd == "!unfriend":
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !unfriend {uid}")
                    return
                _tuid = args[0]
                async def _do_unfriend(_t=_tuid, _sid=sender_uid):
                    ok, msg = await HELLXremove_friend(self.uid, _t, self.access_token)
                    await self._reply_dm(_sid, f"{HELLXrandom_color()}{msg}")
                asyncio.create_task(_do_unfriend())
            elif cmd == "!addlike":
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !addlike {uid}")
                    return
                admins = HELLXload_like_admins()
                admins.add(args[0])
                HELLXsave_like_admins(admins)
                await self._reply_dm(sender_uid, f"[00FF00]تمت إضافة صلاحية اللايكات للاعب: {args[0]}")
            elif cmd == "!removelike":
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !removelike {uid}")
                    return
                admins = HELLXload_like_admins()
                admins.discard(args[0])
                HELLXsave_like_admins(admins)
                await self._reply_dm(sender_uid, f"[00FF00]تم حذف صلاحية اللايكات للاعب: {args[0]}")
            elif cmd == "!like":
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !like {uid}")
                    return
                _tuid = args[0]
                async def _do_like(_t=_tuid, _sid=sender_uid):
                    await self._reply_dm(_sid, f"{HELLXrandom_color()}جاري إرسال اللايكات...")
                    status, data = await HELLXfetch_likes(_t)
                    if status == 200 and isinstance(data, dict) and "LikesBefore" in data:
                        added = data.get("LikesGivenByAPI", 0)
                        await self._reply_dm(_sid, f"[00FF00]تمت إضافة اللايكات بنجاح\nعدد اللايكات: {added}")
                    else:
                        await self._reply_dm(_sid, f"[F52727]تعذر الحصول على نتيجة الإعجابات: {data}")
                asyncio.create_task(_do_like())
            elif cmd == "!check":
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !check {uid}")
                    return
                _tuid = args[0]
                async def _do_check(_t=_tuid, _sid=sender_uid):
                    ok, data = await HELLXcheck_banned(_t)
                    if ok:
                        await self._reply_dm(_sid, HELLXformat_check_result(data))
                    else:
                        await self._reply_dm(_sid, f"[F52727]ERROR: {data}")
                asyncio.create_task(_do_check())
            elif cmd == "!pinfo":
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !pinfo {uid}")
                    return
                _tuid = args[0]
                async def _do_pinfo(_t=_tuid, _sid=sender_uid):
                    await self._reply_dm(_sid, f"{HELLXrandom_color()}جاري جلب معلومات اللاعب {_t}...")
                    ok, data = await HELLXget_player_info(_t)
                    if ok:
                        await self._reply_dm(_sid, HELLXformat_player_info(data))
                    else:
                        await self._reply_dm(_sid, f"[F52727]ERROR: {data}")
                asyncio.create_task(_do_pinfo())
            elif cmd == "!pstatus":
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !pstatus {uid}")
                    return
                _tuid = args[0]
                async def _do_pstatus(_t=_tuid, _sid=sender_uid):
                    await self._reply_dm(_sid, f"{HELLXrandom_color()}جاري فحص حالة اللاعب {_t}...")
                    ok, data = await HELLXget_player_status(_t)
                    if ok:
                        await self._reply_dm(_sid, HELLXformat_player_status(data))
                    else:
                        await self._reply_dm(_sid, f"[F52727]STATUS ERROR: {data}")
                asyncio.create_task(_do_pstatus())
            elif cmd == "!lag":
                try:
                    if self.writer and not self.writer.transport.is_closing():
                        self.writer.write(HELLXbuild_lag_packet(self.key, self.iv))
                        await self.writer.drain()
                        await self._reply_dm(sender_uid, f"{HELLXrandom_color()}lag packet sent")
                except Exception:
                    await self._reply_dm(sender_uid, "[F52727]error")
            elif cmd == "!room":
                # bot_arabiic's real /room needs <uid> AND <room_id>, but that room_id
                # is just an arbitrary number baked into the packet - it isn't checked
                # against any real room, so there's no need to make the user go find
                # one. !room {uid} alone now works and reuses the target's own uid as
                # the room_id; !room {uid} {room_id} still works if someone wants to
                # pick a specific one. Floods ~3000x fast (not once), like bot_arabiic.
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !room {uid} [room_id]")
                    return
                _r_uid = args[0]
                _r_rid = args[1] if len(args) > 1 and args[1].isdigit() else _r_uid
                async def _do_room(_u=_r_uid, _r=_r_rid, _sid=sender_uid):
                    try:
                        pkt = HELLXbuild_room_spam(_u, _r, self.region_prefix, self.key, self.iv)
                        await self._reply_dm(_sid, f"{HELLXrandom_color()}room spam started (3000x)...")
                        _sent = 0
                        for _ in range(3000):
                            if not self.writer or self.writer.transport.is_closing():
                                break
                            self.writer.write(pkt)
                            await self.writer.drain()
                            _sent += 1
                            await asyncio.sleep(0.03)
                        await self._reply_dm(_sid, f"{HELLXrandom_color()}room spam done ({_sent}/3000 sent)")
                    except Exception as e:
                        HELLXlog("CMD", f"!room error: {e}")
                        await self._reply_dm(_sid, f"[F52727]error: {e}")
                asyncio.create_task(_do_room())
            elif cmd == "!e":
                # bot_arabiic's /e <uid> <number|name>  or  /e <number|name>
                if not args:
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !e {uid?} {emote_name_or_id}")
                    return
                _E_MAP = {
                    "scarlet": 909039011, "tiger": 909042008, "woodpecker": 909042008,
                    "dreamland": 909051003, "m60": 909051003, "xm8": 909000085,
                    "devil": 909000090, "famas": 909000090, "booyahday": 909000098, "ump": 909000098,
                    "m4a1": 909033001, "m4": 909033001, "mp40": 909040010, "100lvl": 909042007,
                    "throne": 909000014, "heart": 909000045, "love": 909000045,
                    "laugh": 909000002, "lol": 909000002, "ak": 909000063, "mp5": 909033002,
                }
                _last = args[-1].lower()
                _tid = args[0] if len(args) > 1 and args[0].isdigit() else self.uid
                _eid = int(_last) if _last.isdigit() else _E_MAP.get(_last)
                if _eid is None:
                    await self._reply_dm(sender_uid, f"[F52727]Emote '{_last}' not found\n[A627F5]tYpE !evo_list tO sEe AlL")
                    return
                async def _do_e(_tid=_tid, _eid=_eid, _sid=sender_uid):
                    try:
                        await HELLXequip_emote(self.token, self.login_url)
                        if self.writer and not self.writer.transport.is_closing():
                            pkt = await HELLXemote_packet(int(_tid), _eid, self.key, self.iv, self.region_prefix, bot_uid=self.uid)
                            self.writer.write(pkt); await self.writer.drain()
                            await self._reply_dm(_sid, f"{HELLXrandom_color()}تم إرسال الرقصة")
                    except Exception as _ex:
                        HELLXlog("CMD", f"!e error: {_ex}")
                        await self._reply_dm(_sid, "[F52727]error")
                asyncio.create_task(_do_e())
            elif cmd == "!msg":
                # bot_arabiic's /msg <team_code> <message...> - join the squad, blast the
                # message a few times in its chat, then leave. Uses bot_arabiic's real
                # join-by-code packet (xC4/main.py's JoinSq_original) and ExiT() to leave,
                # instead of this project's own join/leave (which are for music-team use).
                if len(args) < 2:
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !msg {team_code} {message}")
                    return
                _code = args[0]
                _text = " ".join(args[1:])
                async def _do_msg(_code=_code, _text=_text, _sid=sender_uid):
                    try:
                        if not self.writer or self.writer.transport.is_closing():
                            return
                        self.writer.write(await HELLXjoin_squad_by_code(_code, self.key, self.iv))
                        await self.writer.drain()
                        await asyncio.sleep(1.0)
                        # this one DOES go to squad/team chat on purpose - the whole point
                        # of !msg is to blast the message INSIDE the joined squad's chat,
                        # not back to the sender in DM.
                        for _ in range(10):
                            await self._send_chat_message(_text)
                            await asyncio.sleep(0.3)
                        await asyncio.sleep(0.3)
                        self.writer.write(await HELLXleave_squad_real(self.uid, self.key, self.iv))
                        await self.writer.drain()
                        await self._reply_dm(_sid, f"{HELLXrandom_color()}تم إرسال الرسالة وخروج البوت من الفريق ✅")
                    except Exception as _ex:
                        HELLXlog("CMD", f"!msg error: {_ex}")
                        await self._reply_dm(_sid, "[F52727]error")
                asyncio.create_task(_do_msg())
            elif cmd == "!admin":
                await self._reply_dm(
                    sender_uid,
                    f"{HELLXrandom_color()}معلومات التواصل مع مالك البوت\n[FFFFFF]Dev => @ILYASS"
                )
            elif cmd in ("!mq", "!mk", "!visit", "!ping", "!clan", "!pass"):
                await self._reply_dm(
                    sender_uid,
                    f"[F52727]الأمر {cmd} مذكور ف /help دياله غير أنه ما كانش الكود ديالو ف bot_arabiic.zip، "
                    "راه ما قدرتش ندمجو حيت ما كاينش."
                )
            elif cmd == "!spam":
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !spam {uid} (!stopspam to stop)")
                    return
                self._spam_targets.add(args[0])
                async def _spam_loop():
                    try:
                        while self._spam_targets:
                            for _u in list(self._spam_targets):
                                try:
                                    if self.writer and not self.writer.transport.is_closing():
                                        self.writer.write(HELLXbuild_spam_sq(_u, self.key, self.iv))
                                        await self.writer.drain()
                                except Exception:
                                    pass
                            await asyncio.sleep(2.0)
                    except asyncio.CancelledError:
                        pass
                if not self._spam_task or self._spam_task.done():
                    self._spam_task = asyncio.create_task(_spam_loop())
                await self._reply_dm(sender_uid, f"{HELLXrandom_color()}spam target added: {args[0]}")
            elif cmd == "!stopspam":
                if args and args[0] in self._spam_targets:
                    self._spam_targets.discard(args[0])
                else:
                    self._spam_targets.clear()
                if self._spam_task and not self._spam_task.done():
                    self._spam_task.cancel()
                await self._reply_dm(sender_uid, f"{HELLXrandom_color()}spam stopped")
            elif cmd == "!ban":
                if not args or not args[0].isdigit():
                    await self._reply_dm(sender_uid, "[F52727]UsAgE => !ban {uid} (!stopban to stop)")
                    return
                self._ban_targets.add(args[0])
                async def _ban_loop():
                    try:
                        while self._ban_targets:
                            for _u in list(self._ban_targets):
                                try:
                                    if self.writer and not self.writer.transport.is_closing():
                                        self.writer.write(HELLXbuild_ban_packet(_u, self.key, self.iv))
                                        await self.writer.drain()
                                except Exception:
                                    pass
                            await asyncio.sleep(2.0)
                    except asyncio.CancelledError:
                        pass
                if not self._ban_task or self._ban_task.done():
                    self._ban_task = asyncio.create_task(_ban_loop())
                await self._reply_dm(sender_uid, f"{HELLXrandom_color()}ban target added: {args[0]}")
            elif cmd == "!stopban":
                if args and args[0] in self._ban_targets:
                    self._ban_targets.discard(args[0])
                else:
                    self._ban_targets.clear()
                if self._ban_task and not self._ban_task.done():
                    self._ban_task.cancel()
                await self._reply_dm(sender_uid, f"{HELLXrandom_color()}ban stopped")
        except Exception as e:
            import traceback
            HELLXlog("CHAT", f"Command error [{message[:20]}]: {e} | {traceback.format_exc()[-200:]}")
    async def _show_search_page(self):
        if not self._search_results:
            return
        r = self._search_results[self._search_page]
        closed = "[F52727][kapalı]" if self._search_page == 0 else ""
        msg = (
            f"[27EBF5]\u300e Result {self._search_page + 1}/{len(self._search_results)} \u300f {closed}\n"
            f"[5427F5]{r['title']} [{r.get('duration','?')}]\n"
            f"[A627F5]\u2514 {r['channel']}\n"
            f"[F227F5]!previous | !next | !select {self._search_page + 1}"
        )
        await self._send_chat_message(msg)
    async def _do_search(self, query: str, page: int, offset: int = 0):
        import subprocess, json as _json
        try:
            count = 5
            loop = asyncio.get_event_loop()
            def _run():
                return subprocess.run(
                    _yt_dlp_command() + [f"ytsearch{offset + count}:{query}", "--dump-json", "--flat-playlist", "--no-playlist"],
                    capture_output=True, text=True, timeout=20
                )
            result = await loop.run_in_executor(None, _run)
            all_results = []
            for line in result.stdout.strip().split('\n'):
                if not line:
                    continue
                try:
                    info = _json.loads(line)
                    all_results.append({
                        "title": info.get("title", "Unknown"),
                        "channel": info.get("channel", info.get("uploader", "")),
                        "url": f"https://www.youtube.com/watch?v={info.get('id', '')}",
                        "duration": info.get("duration_string", "?"),
                    })
                except Exception:
                    continue
            new_results = all_results[offset:]
            if not new_results:
                await self._send_chat_message("[F52727]No results found.")
                return
            if offset == 0:
                self._search_results = new_results
            else:
                self._search_results.extend(new_results)
            self._search_page = offset
            lines = ["[27EBF5]\u300e Search Results \u300f"]
            for i, r in enumerate(new_results):
                lines.append(f"[F227F5]{offset+i+1}. [5427F5]{r['title'][:40]}\n[A627F5]\u2514 {r['channel']} [{r['duration']}]")
            lines.append("[27EBF5]!select [num] | !next | !previous")
            await self._send_chat_message("\n".join(lines))
        except Exception as e:
            await self._send_chat_message(f"[F52727]Search failed: {e}")
    async def _search_and_play(self, query: str, index: int, lyrics: bool = False):
        import subprocess, json as _json
        try:
            loop = asyncio.get_event_loop()
            def _run():
                return subprocess.run(
                    _yt_dlp_command() + [f"ytsearch1:{query}", "--dump-json", "--flat-playlist", "--no-playlist"],
                    capture_output=True, text=True, timeout=15
                )
            result = await loop.run_in_executor(None, _run)
            for line in result.stdout.strip().split('\n'):
                if not line:
                    continue
                try:
                    info = _json.loads(line)
                    url = f"https://www.youtube.com/watch?v={info.get('id', '')}"
                    title = info.get("title", "Unknown")
                    channel = info.get("channel", info.get("uploader", ""))
                    self._track_title = title
                    self._track_channel = channel
                    await self._send_chat_message(f"[27EBF5]Found: {title[:50]}\nDownloading, please wait...")
                    await self._play_yt(url, lyrics=lyrics)
                    return
                except Exception:
                    continue
            await self._send_chat_message("[F52727]No results found.")
        except Exception as e:
            await self._send_chat_message(f"[F52727]Search failed: {e}")
    async def _yt_info(self, url: str):
        import subprocess, json as _json
        try:
            result = subprocess.run(
                _yt_dlp_command() + ["--dump-json", "--no-playlist", url],
                capture_output=True, text=True, timeout=15
            )
            info = _json.loads(result.stdout)
            title = info.get("title", "Unknown")
            channel = info.get("channel", info.get("uploader", "Unknown"))
            duration = info.get("duration_string", "?")
            views = info.get("view_count", 0)
            await self._send_chat_message(
                f"[27EBF5]Title: {title}\n"
                f"[5427F5]Channel: {channel}\n"
                f"[A627F5]Duration: {duration} | Views: {views:,}"
            )
        except Exception as e:
            await self._send_chat_message(f"[F52727]Error: {e}")
    async def _play_yt(self, url: str, lyrics: bool = False):
        import subprocess, tempfile as _tmp, os as _os
        self._current_url = url
        self._lyrics_enabled = lyrics
        if self._udp_task and not self._udp_task.done():
            self._udp_task.cancel()
            await asyncio.sleep(0.5)
        if self._lyrics_task and not self._lyrics_task.done():
            self._lyrics_task.cancel()
        if not self._voice_ip or not self._voice_port:
            await self._send_chat_message("[27EBF5]Voice connection is still starting, please wait...")
            deadline = asyncio.get_running_loop().time() + 20.0
            while (not self._voice_ip or not self._voice_port) and asyncio.get_running_loop().time() < deadline:
                await asyncio.sleep(0.25)
            if not self._voice_ip or not self._voice_port:
                await self._send_chat_message("[F52727]Voice connection failed or timed out.")
                return
        wav_path = _tmp.mktemp(suffix='.wav')
        ogg_path = _tmp.mktemp(suffix='.opus')
        volume_val = self._volume / 100.0
        def _encode():
            import glob as _glob
            raw_path = _tmp.mktemp()
            ffmpeg_path = _ffmpeg_executable()
            _attempts = [
                [],
                ["--extractor-args", "youtube:player_client=tv,web_safari"],
                ["--extractor-args", "youtube:player_client=mweb"],
                ["--extractor-args", "youtube:player_client=android_vr"],
            ]
            _last_err = None
            for _i, _extra in enumerate(_attempts):
                try:
                    _run_checked([
                        *_yt_dlp_command(), *_yt_dlp_extra_args(), *_extra, "-x",
                        "-f", "bestaudio/best",
                        "--audio-format", "wav",
                        "--audio-quality", "0",
                        "--ffmpeg-location", ffmpeg_path,
                        "-o", raw_path + ".%(ext)s",
                        "--no-playlist", url
                    ], "yt-dlp")
                    _last_err = None
                    break
                except Exception as _e:
                    _last_err = _e
                    HELLXlog("VOICE", f"yt-dlp attempt {_i+1}/{len(_attempts)} failed: {str(_e)[:100]}")
                    if "403" not in str(_e) and "Forbidden" not in str(_e) and "player" not in str(_e).lower():
                        break
            if _last_err:
                raise _last_err
            matches = _glob.glob(raw_path + ".*")
            if not matches:
                raise Exception("yt-dlp produced no output file")
            raw_file = matches[0]
            HELLXlog("VOICE", f"Downloaded: {raw_file} ({_os.path.getsize(raw_file)} bytes)")
            _run_checked([
                _ffmpeg_executable(), "-loglevel", "error", "-y",
                "-i", raw_file,
                "-ar", "16000", "-ac", "1",
                "-af", f"volume={volume_val},loudnorm=I=-16:TP=-1.5:LRA=11",
                wav_path
            ], "ffmpeg")
            HELLXlog("VOICE", f"Resampled: {wav_path} ({_os.path.getsize(wav_path)} bytes)")
            try: _os.unlink(raw_file)
            except: pass
            try:
                _oe = _opusenc_executable()
            except FileNotFoundError:
                _oe = None
            if _oe:
                _run_checked([
                    _oe,
                    "--speech", "--bitrate", str(self.opus_bitrate // 1000), "--hard-cbr",
                    "--framesize", "20", "--quiet", wav_path, ogg_path
                ], "opusenc")
            else:
                HELLXlog("VOICE", "opusenc not found -> encoding with ffmpeg libopus")
                _run_checked([
                    _ffmpeg_executable(), "-loglevel", "error", "-y", "-i", wav_path,
                    "-c:a", "libopus", "-b:a", f"{self.opus_bitrate // 1000}k", "-vbr", "off",
                    "-application", "voip", "-frame_duration", "20", "-ar", "16000", "-ac", "1",
                    "-f", "ogg", ogg_path
                ], "ffmpeg-opus")
            data = open(ogg_path, 'rb').read()
            HELLXlog("VOICE", f"Encoded: {len(data)} bytes opus")
            try: _os.unlink(wav_path)
            except: pass
            try: _os.unlink(ogg_path)
            except: pass
            return data
        def _fetch_lyrics():
            try:
                import yt_dlp, json as _json, tempfile, os, glob
                temp_dir = tempfile.mkdtemp()
                ydl_opts = {
                    'writesubtitles': True,
                    'writeautomaticsub': True,
                    'subtitleslangs': ['tr', 'en'],
                    'subtitlesformat': 'json3',
                    'skip_download': True,
                    'quiet': True,
                    'outtmpl': os.path.join(temp_dir, '%(id)s.%(ext)s'),
                }
                if _cookies_path():
                    ydl_opts['cookiefile'] = _cookies_path()
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.extract_info(url, download=True)
                sub_files = glob.glob(os.path.join(temp_dir, "*.json3"))
                if not sub_files:
                    return []
                with open(sub_files[0], "r", encoding="utf-8") as f:
                    raw = _json.load(f)
                result = []
                for event in raw.get('events', []):
                    start = event.get('tStartMs', 0)
                    dur = event.get('dDurationMs', 2000)
                    segs = event.get('segs', [])
                    text = ''.join(s.get('utf8', '') for s in segs).strip()
                    if text and text != '\n':
                        result.append((start, start + dur, text))
                for f in sub_files:
                    try: os.unlink(f)
                    except: pass
                try: os.rmdir(temp_dir)
                except: pass
                return result
            except Exception as e:
                HELLXlog("LYRICS", f"Fetch failed: {e}")
                return []
        loop = asyncio.get_event_loop()
        if lyrics:
            encode_fut = loop.run_in_executor(None, _encode)
            lyrics_fut = loop.run_in_executor(None, _fetch_lyrics)
            try:
                ogg_data = await encode_fut
            except Exception as e:
                await self._send_chat_message(f"[F52727]Download failed: {str(e)[:120]}")
                return
            self._lyrics_data = await lyrics_fut
            if self._lyrics_data:
                await self._send_chat_message(f"[27EBF5]Lyrics loaded ({len(self._lyrics_data)} lines)")
            else:
                await self._send_chat_message("[F52727]No lyrics found, playing without.")
        else:
            try:
                ogg_data = await loop.run_in_executor(None, _encode)
            except Exception as e:
                await self._send_chat_message(f"[F52727]Download failed: {str(e)[:120]}")
                return
            self._lyrics_data = []
        await self._send_chat_message(
            f"[27EBF5]Now Playing\n"
            f"[5427F5]{self._track_title[:45]}\n"
            f"[A627F5]{self._track_channel[:30]}"
        )
        self._current_ogg = ogg_data
        frames_preview = list(_ogg_opus_frames_bytes(ogg_data))
        self._track_total_frames = len(frames_preview)
        self._track_current_frame = 0
        self._udp_task = asyncio.create_task(
            self._voice_udp_loop(self._voice_ip, self._voice_port, ogg_data=ogg_data)
        )
        if self._progress_task and not self._progress_task.done():
            self._progress_task.cancel()
        self._progress_task = asyncio.create_task(self._auto_progress_loop())
        if lyrics and self._lyrics_data:
            self._lyrics_task = asyncio.create_task(self._lyrics_loop())
    async def _chat_read_loop(self, reader):
        try:
            while True:
                data = await reader.read(16384)
                if data and not getattr(self, "_chat_logged", False):
                    self._chat_logged = True
                    HELLXlog("CHAT", f"First chat server data: {len(data)} bytes: {data[:48].hex()}")
                if not data:
                    HELLXlog("CHAT", "Disconnected — reconnecting...")
                    asyncio.create_task(self._reconnect_chat())
                    break
                await self._handle_chat_data(data)
        except Exception as e:
            HELLXlog("CHAT", f"Error: {e} — reconnecting...")
            asyncio.create_task(self._reconnect_chat())
    async def _reconnect_chat(self):
        await asyncio.sleep(2)
        if not self.chat_ip or not self.chat_port:
            return
        try:
            auth_hex = HELLXbuild_chat_startup_ob55(self.uid, self.token, self.timestamp, self.key, self.iv)
            cr, cw = await asyncio.wait_for(
                asyncio.open_connection(self.chat_ip, self.chat_port), timeout=5.0)
            self._chat_reader = cr
            self._chat_writer = cw
            cw.write(bytes.fromhex(auth_hex))
            await cw.drain()
            HELLXlog("CHAT", "Reconnected")
            if self.voice_region_id and self.team_owner_uid:
                owner = self.team_owner_uid
                auth_pkt = HELLXbuild_chat_auth(owner, str(self.chat_region_id), self.key, self.iv)
                cw.write(auth_pkt)
                await cw.drain()
            asyncio.create_task(self._chat_read_loop(cr))
            asyncio.create_task(self._chat_keepalive_loop(cw))
        except Exception as e:
            HELLXlog("CHAT", f"Reconnect failed: {e}")
    async def _handle_chat_data(self, data: bytes):
        self._chat_buffer.extend(data)
        buffer = self._chat_buffer
        pos = 0
        while len(buffer) - pos >= 5:
            length = struct.unpack('>I', buffer[pos+1:pos+5])[0]
            if 0 < length < 200000 and pos + 5 + length <= len(buffer):
                payload = bytes(buffer[pos+5:pos+5+length])
                try:
                    proto_data = HELLXdecode_proto(payload)
                    if proto_data:
                        field5 = proto_data.get('5')
                        if isinstance(field5, dict):
                            sender_uid = str(field5.get('1', ''))
                            message = field5.get('4', '')
                            msg_type = field5.get('3', 0)
                            sender_name = ""
                            f9 = field5.get('9', {})
                            if isinstance(f9, dict):
                                sender_name = str(f9.get('1', ''))
                            if isinstance(message, str) and message.strip() and sender_uid != str(self.uid):
                                HELLXlog("CHAT", f"[{sender_name}|{sender_uid}]: {message}")
                                if str(msg_type) == '2':
                                    asyncio.create_task(self._handle_dm(message.strip(), sender_name, sender_uid))
                                else:
                                    asyncio.create_task(self._handle_command(message.strip(), sender_name, sender_uid))
                        self._scan_for_commands(proto_data)
                except Exception as e:
                    HELLXlog("CHAT", f"Parse error: {e}")
                pos += 5 + length
            else:
                if length <= 0 or length >= 200000:
                    pos += 1
                else:
                    break
        if pos:
            del buffer[:pos]
    def _scan_for_commands(self, obj, depth=0):
        if depth > 5:
            return
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, str) and v.strip().lower() == '/leave':
                    asyncio.create_task(self._leave_team())
                elif isinstance(v, (dict, list)):
                    self._scan_for_commands(v, depth+1)
        elif isinstance(obj, list):
            for item in obj:
                self._scan_for_commands(item, depth+1)
    async def _chat_keepalive_loop(self, writer):
        try:
            while writer and not writer.transport.is_closing():
                await asyncio.sleep(5)
                try:
                    writer.write(bytes.fromhex('0201'))
                    await writer.drain()
                except Exception:
                    break
        except asyncio.CancelledError:
            pass
    async def _send_chat_message(self, message: str):
        if not self._chat_writer:
            HELLXlog("CHAT", "No writer!")
            return
        try:
            import time as _t
            # If this reply is for a command that arrived as a DM/whisper, answer by
            # DM too, instead of always broadcasting to the squad/team chat (which is
            # where nobody but the bot itself was, if the sender never joined a team).
            if getattr(self, '_dm_reply_target', None):
                pkt = await HELLXbuild_dm_message(int(self.uid), int(self._dm_reply_target), message, self.key, self.iv)
                self._chat_writer.write(pkt)
                await self._chat_writer.drain()
                HELLXlog("CHAT", f"DM'd: {message[:60]}")
                return
            ts = int(_t.time())
            owner = self.team_owner_uid if self.team_owner_uid else int(self.uid)
            pkt = await HELLXbuild_chat_message(int(self.uid), owner, message, ts, self.key, self.iv)
            self._chat_writer.write(pkt)
            await self._chat_writer.drain()
            HELLXlog("CHAT", f"Sent: {message[:60]}")
        except Exception as e:
            import traceback
            HELLXlog("CHAT", f"Send error: {e} | {traceback.format_exc()[-200:]}")
    async def _reply_dm(self, target_uid, message: str):
        """Always answers by DM to `target_uid`, regardless of where the command came
        from. The bot_arabiic-ported utility commands (!friend, !like, !check, !pinfo,
        !pstatus, !spam, !ban, !room, !e, !msg, !admin, the digit forms of !info/!status)
        use this instead of _send_chat_message: those broadcast to the squad/team chat,
        which the sender usually isn't in (that's why the console logged "Sent" but
        nothing showed up in-game) - a DM reaches the sender no matter what."""
        if not self._chat_writer:
            HELLXlog("CHAT", "No writer!")
            return
        try:
            pkt = await HELLXbuild_dm_message(int(self.uid), int(target_uid), message, self.key, self.iv)
            self._chat_writer.write(pkt)
            await self._chat_writer.drain()
            HELLXlog("CHAT", f"DM'd: {message[:60]}")
        except Exception as e:
            import traceback
            HELLXlog("CHAT", f"DM error: {e} | {traceback.format_exc()[-200:]}")
    async def _voice_ping_loop(self, writer, reader):
        try:
            counter = 0
            while writer and not writer.transport.is_closing():
                await asyncio.sleep(5)
                try:
                    session_id = getattr(self, '_voice_f3', 0x0b)
                    ping_pkt = HELLXbuild_voice_ping(self.uid, self.voice_region_id, self.voice_port, session_id)
                    writer.write(ping_pkt)
                    await writer.drain()
                    counter += 1
                except Exception as e:
                    HELLXlog("VOICE", f"TCP ping error: {e}")
                    break
        except asyncio.CancelledError:
            pass
    async def _auto_progress_loop(self):
        try:
            await asyncio.sleep(15)
            while self._udp_task and not self._udp_task.done():
                if self._track_total_frames > 0:
                    frame = self._track_current_frame
                    total = self._track_total_frames
                    elapsed_s = int(frame * 0.02)
                    total_s = int(total * 0.02)
                    pct = min(frame / total, 1.0)
                    bar_len = 16
                    filled = int(bar_len * pct)
                    bar = "[27EBF5]" + "\u25a0" * filled + "[5427F5]" + "\u25a1" * (bar_len - filled)
                    elapsed_str = f"{elapsed_s//60}:{elapsed_s%60:02d}"
                    total_str = f"{total_s//60}:{total_s%60:02d}"
                    playing = not self._udp_task.done()
                    status = "[27EBF5]\u25b6" if playing else "[F52727]\u23f8"
                    await self._send_chat_message(
                        f"{status} [5427F5]{self._track_title[:38]}\n"
                        f"[A627F5]{self._track_channel[:30]}\n"
                        f"{bar}\n"
                        f"[27EBF5]{elapsed_str} [F227F5]/ [27EBF5]{total_str}  "
                        f"[A627F5]Vol:{self._volume}%"
                    )
                await asyncio.sleep(10)
        except asyncio.CancelledError:
            pass
    async def _lyrics_loop(self):
        try:
            if not self._lyrics_data:
                return
            start_time = asyncio.get_event_loop().time()
            sent_idx = 0
            while self._udp_task and not self._udp_task.done():
                now_ms = int((asyncio.get_event_loop().time() - start_time) * 1000)
                while sent_idx < len(self._lyrics_data):
                    s_ms, e_ms, text = self._lyrics_data[sent_idx]
                    if now_ms >= s_ms:
                        clean = text.replace('\n', ' ').strip()
                        if clean:
                            await self._send_chat_message(f"[27EBF5]\u266a {clean}")
                        sent_idx += 1
                    else:
                        break
                if sent_idx >= len(self._lyrics_data):
                    break
                next_ms = self._lyrics_data[sent_idx][0]
                wait = max(0.05, (next_ms - now_ms) / 1000.0)
                await asyncio.sleep(min(wait, 1.0))
        except asyncio.CancelledError:
            pass
    async def _voice_udp_loop(self, ip: str, port: int, encode_task=None, ogg_data: bytes = None, start_frame: int = 0):
        import socket as _sock
        import struct as _st
        import time as _time
        udp_port = port + 2
        if ogg_data is None and encode_task is not None:
            ogg_data = await encode_task
        if not ogg_data:
            HELLXlog("VOICE", "UDP: No audio data")
            return
        frames = list(_ogg_opus_frames_bytes(ogg_data))
        converted = []
        for f in frames:
            if f[0] == 0x78:
                continue
            if f[0] == 0x4b and len(f) > 2 and f[1] == 0x01:
                converted.append(bytes([0x48]) + f[2:])
            else:
                converted.append(f)
        frames = converted
        HELLXlog("VOICE", f"UDP: Streaming {len(frames)} frames from {start_frame} to {ip}:{udp_port}")
        udp = _sock.socket(_sock.AF_INET, _sock.SOCK_DGRAM)
        magic = b'\x41\x6f'
        import random as _random
        seq = _random.randint(0, 0xFFFF)
        ts = _random.randint(0, 0xFFFFFFFF)
        FRAME_SAMPLES = 0x3c0
        FRAME_DURATION = 0.020
        f3_val = getattr(self, '_voice_f3', 0x13e6)
        FIXED_2 = b'\x00\x00' + f3_val.to_bytes(2, 'big')
        mic_open = b'\x71\x5c\x35\x07\x00\x00\x00\x00\x80\x02\x00\x00\x00\x00' + f3_val.to_bytes(2, 'big')
        udp.setblocking(False)
        loop = asyncio.get_running_loop()
        udp_rx_count = 0

        async def _udp_receiver():
            nonlocal udp_rx_count
            try:
                while True:
                    packet, address = await loop.sock_recvfrom(udp, 4096)
                    udp_rx_count += 1
                    if udp_rx_count <= 5 or udp_rx_count % 100 == 0:
                        HELLXlog(
                            "VOICE",
                            f"UDP RX: #{udp_rx_count} {len(packet)}B from {address} hex={packet[:32].hex()}"
                        )
            except asyncio.CancelledError:
                pass
            except (ConnectionError, OSError) as e:
                HELLXlog("VOICE", f"UDP receiver stopped: {e}")

        udp_rx_task = asyncio.create_task(_udp_receiver())
        try:
            udp.sendto(mic_open, (ip, udp_port))
        except OSError as e:
            HELLXlog("VOICE", f"UDP: Failed to open voice stream: {e}")
        try:
            while True:
                seq_loop = seq
                ts_loop = ts
                loop_start = start_frame if seq_loop == seq else 0
                self._track_current_frame = loop_start
                next_send = _time.monotonic()
                for i in range(loop_start, len(frames)):
                    opus_frame = frames[i]
                    f5_val = getattr(self, '_voice_f5', 0)
                    FIXED_1 = f5_val.to_bytes(4, 'big')
                    header = _st.pack('>2sHI4s4s', magic, seq_loop & 0xFFFF, ts_loop & 0xFFFFFFFF, FIXED_1, FIXED_2)
                    try:
                        udp.sendto(header + opus_frame, (ip, udp_port))
                    except Exception:
                        pass
                    if i == loop_start:
                        HELLXlog("VOICE", f"UDP: Streaming started (frame {i})")
                    if i % 500 == 0 and i > loop_start:
                        HELLXlog("VOICE", f"UDP: Frame {i}/{len(frames)}")
                    self._track_current_frame = i
                    seq_loop = (seq_loop + 1) & 0xFFFF
                    ts_loop = (ts_loop + FRAME_SAMPLES) & 0xFFFFFFFF
                    next_send += FRAME_DURATION
                    sleep_time = next_send - _time.monotonic()
                    if sleep_time > 0:
                        try:
                            await asyncio.sleep(sleep_time)
                        except asyncio.CancelledError:
                            self._stopped_frame = i
                            HELLXlog("VOICE", f"UDP: Stopped at frame {i}")
                            raise
                seq = seq_loop
                ts = ts_loop
                start_frame = 0
                HELLXlog("VOICE", "UDP: Track finished, restarting...")
        except asyncio.CancelledError:
            HELLXlog("VOICE", "UDP: Stopped (cancelled)")
        except Exception as e:
            HELLXlog("VOICE", f"UDP: FATAL ERROR {type(e).__name__}: {e}")
        finally:
            udp_rx_task.cancel()
            try:
                await udp_rx_task
            except asyncio.CancelledError:
                pass
            udp.close()
    async def run(self):
        HELLXlog("AUTH", f"Logging in {self.uid}...")
        current_version, server_url, client_ip, release_version = await HELLXfetch_version()
        headers = HELLXdefault_headers(release_version)
        if not current_version:
            HELLXlog("AUTH", "WARNING: version server unreachable, using fallback version")
            current_version = "1.135.1"
        if not server_url:
            server_url = "https://loginbp.ppmainecoonghj.com/"
        if not client_ip:
            client_ip = "129.45.8.219"
        HELLXlog("AUTH", f"Version={current_version} server_url={server_url} client_ip={client_ip}")
        self._current_version = current_version
        city = await HELLXfetch_city(client_ip)
        if not city:
            city = "Oran"
        HELLXlog("AUTH", f"GeoCity={city}")
        open_id, access_token = await HELLXgenerate_access(self.uid, self.password, headers['User-Agent'])
        if not open_id:
            HELLXlog("AUTH", "OAuth Failed")
            return
        HELLXlog("AUTH", "OAuth Success. Sending MajorLogin...")
        self.access_token = access_token
        major_payload = HELLXbuild_major_login(open_id, access_token, version=current_version, client_ip=client_ip, city=city)
        major_resp = await HELLXmajor_login(major_payload, headers, server_url=server_url)
        if not major_resp:
            HELLXlog("AUTH", "MajorLogin Failed")
            return
        major_proto = HELLXdecode_major_login(major_resp)
        HELLXlog("AUTH", f"MajorLogin raw: {major_resp.hex()[:80]}")
        import auth as _auth_mod
        _raw_p = HELLXdecode_proto(major_resp[_auth_mod.MAJOR_LOGIN_OFFSET:])
        HELLXlog("AUTH", f"MajorLogin proto keys: {list(_raw_p.keys())}")
        self.token = getattr(major_proto, 'token', None) or _raw_p.get('8') or None
        self.login_url = getattr(major_proto, 'url', None) or _raw_p.get('10') or None
        proto_ts = getattr(major_proto, 'timestamp', None) or _raw_p.get('21')
        self.timestamp = int(proto_ts) if proto_ts else int(time.time())
        account_uid = getattr(major_proto, 'account_uid', None) or _raw_p.get('1')
        if account_uid:
            self.uid = str(account_uid)
        def _as_16(v):
            if isinstance(v, (bytes, bytearray)) and len(v) == 16:
                return bytes(v)
            if isinstance(v, str):
                if len(v) == 32:
                    try: return bytes.fromhex(v)
                    except Exception: pass
                if len(v.encode()) == 16:
                    return v.encode()
            return None
        new_key = _as_16(getattr(major_proto, 'key', None)) or _as_16(_raw_p.get('22'))
        new_iv = _as_16(getattr(major_proto, 'iv', None)) or _as_16(_raw_p.get('23'))
        if new_key and len(new_key) == 16:
            self.key = new_key
            HELLXlog("AUTH", f"Dynamic KEY extracted: {self.key.hex()}")
        if new_iv and len(new_iv) == 16:
            self.iv = new_iv
            HELLXlog("AUTH", f"Dynamic IV extracted: {self.iv.hex()}")
        if not self.token:
            HELLXlog("AUTH", "MajorLogin returned no token (account rejected / wrong version). Check the 'MajorLoginRes could not be parsed' line above.")
            return
        HELLXlog("AUTH", f"MajorLogin OK. uid={self.uid} url={self.login_url}")
        try:
            import base64 as _b64, json as _js
            _pl = self.token.split(".")[1]; _pl += "=" * (-len(_pl) % 4)
            _jp = _js.loads(_b64.urlsafe_b64decode(_pl))
            HELLXlog("AUTH", f"JWT: lock_region={_jp.get('lock_region')} noti_region={_jp.get('noti_region')} release={_jp.get('release_version')} client_version={_jp.get('client_version')} sent_region={__import__('auth').LOGIN_REGION}")
            HELLXlog("AUTH", f"JWT nickname_raw={_jp.get('nickname')!r} account_id={_jp.get('account_id')} reg_avatar={_jp.get('reg_avatar')} lock_region_time={_jp.get('lock_region_time')} plat_id={_jp.get('plat_id')} client_type={_jp.get('client_type')} emulator={_jp.get('is_emulator')}/{_jp.get('emulator_score')}")
            self._jwt_region = str(_jp.get('lock_region') or '').upper()
        except Exception as _e:
            self._jwt_region = ''
        if not self.login_url:
            self.login_url = "https://" + __import__('auth').GETLOGIN_HOST_OTHER
        try:
            _ps = await __import__('auth').HELLXping_login()
            HELLXlog("AUTH", f"Login /Ping -> {_ps}")
        except Exception:
            pass
        login_data_resp = await HELLXget_login_data(self.login_url, open_id, access_token, self.token, headers, version=current_version, client_ip=client_ip, city=city)
        if not login_data_resp:
            HELLXlog("AUTH", "GetLoginData Failed")
            return
        self.voice_candidates = []  
        voice_data = HELLXextract_garena_voice_data(login_data_resp)
        for entry in voice_data["idc_servers"]:
            parts = entry['ip_port'].split(':')
            ip, port = parts[0], int(parts[1])
            HELLXlog("VOICE", f"IDC Server => region={entry['region']} idc={entry['idc']} ip_port={entry['ip_port']}")
            if entry['idc'] == 'IDC2':
                self.voice_ip = ip
                self.voice_port = port
                self.voice_candidates.insert(0, (ip, port))
            else:
                self.voice_candidates.append((ip, port))
        if voice_data["webrtc"]:
            w = voice_data["webrtc"]
            HELLXlog("VOICE", f"WebRTC Fallback => domains={w['domains']} ips={w['ips']}")
            sdk_domains = w.get('domains', [])
            if sdk_domains:
                first_domain = sdk_domains[0]
                self._sdk_verify_domain = first_domain
        region_val = _raw_p.get('2') or _raw_p.get('3')
        if region_val and isinstance(region_val, str) and region_val.isalpha():
            self.region_prefix = region_val.upper()
            _region_to_ext = {
                'MENA': 'eu', 'VN': 'vn', 'SA': 'sa', 'BR': 'br',
                'ID': 'id', 'TW': 'tw', 'TH': 'th', 'SG': 'sg',
                'ME': 'me', 'IND': 'in', 'NA': 'na', 'LATAM': 'la',
            }
            _region_to_sdk_domain = {
                'MENA': 'ff.rtc.grtc.garenanow.com',
                'VN': 'ff.rtc.grtc.garenanow.com',
                'SA': 'ff.rtc.grtc.garenanow.com',
                'BR': 'ff.rtc.grtc.garenanow.com',
                'ID': 'ff.rtc.grtc.garenanow.com',
                'TW': 'ff.rtc.grtc.garenanow.com',
                'TH': 'ff.rtc.grtc.garenanow.com',
                'SG': 'ff.rtc.grtc.garenanow.com',
                'ME': 'ff.rtc.grtc.garenanow.com',
                'IND': 'ff.rtc.grtc.garenanow.com',
            }
            self.ext_region = _region_to_ext.get(self.region_prefix, self.region_prefix.lower()[:2])
            if not voice_data.get("webrtc"):
                self._sdk_verify_domain = _region_to_sdk_domain.get(self.region_prefix, 'ff.rtc.grtc.garenanow.com')
            HELLXlog("AUTH", f"Region prefix: {self.region_prefix} ext: {self.ext_region} sdk_domain: {self._sdk_verify_domain}")
        ld_proto = HELLXdecode_login_data(login_data_resp)
        try:
            HELLXlog("AUTH", f"GetLoginData: AccountName={getattr(ld_proto,'AccountName','')!r} Region={getattr(ld_proto,'Region','')!r} Clan_ID={getattr(ld_proto,'Clan_ID','')}")
        except Exception:
            pass
        try:
            import auth as _au
            _real_region = str(getattr(ld_proto, 'Region', '') or '').upper()
            if _real_region and _real_region != _au.LOGIN_REGION and not getattr(self, '_region_retry', False):
                HELLXlog("AUTH", f"Account region is {_real_region} but we logged in as {_au.LOGIN_REGION} -> redoing login with {_real_region}")
                _au.LOGIN_REGION = _real_region
                try:
                    import json as _js2
                    _c = _js2.load(open("config.json", encoding="utf-8")); _c["login_region"] = _real_region
                    _js2.dump(_c, open("config.json", "w", encoding="utf-8"), indent=2)
                except Exception:
                    pass
                self._region_retry = True
                return await self.run()
        except Exception as _e:
            HELLXlog("AUTH", f"region check failed: {_e}")
        online_port_str = getattr(ld_proto, 'Online_IP_Port', None) or getattr(ld_proto, 'online_ip_port', None)
        account_port_str = getattr(ld_proto, 'AccountIP_Port', None) or getattr(ld_proto, 'account_ip_port', None)
        if online_port_str and ':' in online_port_str:
            parts = online_port_str.split(":")
            self.online_ip = parts[0]
            self.online_port = int(parts[1])
            HELLXlog("NETWORK", f"Online Server from GetLoginData: {self.online_ip}:{self.online_port}")
        if account_port_str and ':' in account_port_str:
            parts = account_port_str.split(":")
            self.chat_ip = parts[0]
            self.chat_port = int(parts[1])
            HELLXlog("NETWORK", f"Chat Server from GetLoginData: {self.chat_ip}:{self.chat_port}")
        auth_hex = HELLXbuild_chat_startup_ob55(self.uid, self.token, self.timestamp, self.key, self.iv)
        online_auth_hex = HELLXbuild_online_auth_ob55(self.uid, self.token, self.timestamp, self.key, self.iv)
        if self.chat_ip and self.chat_port:
            try:
                cr, cw = await asyncio.wait_for(
                    asyncio.open_connection(self.chat_ip, self.chat_port), timeout=5.0)
                self._chat_reader = cr
                self._chat_writer = cw
                cw.write(bytes.fromhex(auth_hex))
                await cw.drain()
                HELLXlog("CHAT", f"Early connect + startup auth sent ({self.chat_ip}:{self.chat_port})")
                asyncio.create_task(self._chat_read_loop(cr))
                asyncio.create_task(self._chat_keepalive_loop(cw))
            except Exception as e:
                HELLXlog("CHAT", f"Early connect failed: {e}")
        try:
            _ok = await HELLXequip_emote(self.token, self.login_url, "caf683222a25c7befeb51f59544db313")
            HELLXlog("AUTH", f"ChooseEmote (session init) -> {'ok' if _ok else 'failed'}")
        except Exception:
            pass
        await asyncio.sleep(1)
        import auth as _a, json as _json
        variants = _a.HELLXbuild_online_auth_variants(self.uid, self.token, self.timestamp, self.key, self.iv)
        try:
            mode_cfg = str(_json.load(open("config.json", encoding="utf-8")).get("online_auth_mode", "auto")).lower()
        except Exception:
            mode_cfg = "auto"
        modes = [mode_cfg] if mode_cfg in variants else [x for x in ("ref", "chat_6d19", "simple", "len4", "full", "classic_0115", "chat_6d19_static", "simple_static", "len4_static") if x in variants]
        try:
            _r0, _w0 = await asyncio.open_connection(self.online_ip, self.online_port)
            try:
                _d0 = await asyncio.wait_for(_r0.read(1024), timeout=3)
                HELLXlog("NETWORK", f"SILENT probe (we send nothing): server sent {len(_d0)} bytes: {_d0[:32].hex()}")
            except asyncio.TimeoutError:
                HELLXlog("NETWORK", "SILENT probe (we send nothing): server stays quiet for 3s (it waits for our packet)")
            _w0.close()
        except Exception as _e:
            HELLXlog("NETWORK", f"silent probe failed: {_e}")
        for mode in modes:
            HELLXlog("NETWORK", f"Connecting to Online Server ({self.online_ip}:{self.online_port}) auth mode={mode}...")
            try:
                reader, writer = await asyncio.open_connection(self.online_ip, self.online_port)
                for p in variants[mode]:
                    writer.write(p)
                    await writer.drain()
                    await asyncio.sleep(0.05)
            except Exception as e:
                HELLXlog("NETWORK", f"Connection Error: {e}")
                continue
            HELLXlog("NETWORK", f"Online Connection Established ({self.online_ip}:{self.online_port}) mode={mode}")
            self.writer = writer
            ping_task = asyncio.create_task(HELLXping_loop(writer, HELLXbuild_ping_packet, self.key, self.iv))
            t0 = time.time()
            async def _alive_note(md=mode):
                await asyncio.sleep(5)
                HELLXlog("NETWORK", f"*** Online server still connected after 5s with mode={md} -> auth ACCEPTED ***")
            _note = asyncio.create_task(_alive_note())
            await HELLXread_loop(reader, self._handle_tcp_data, self.key, self.iv)
            ping_task.cancel(); _note.cancel()
            try:
                writer.close()
            except Exception:
                pass
            alive = time.time() - t0
            if alive > 10:
                HELLXlog("NETWORK", f"Online session ended after {alive:.0f}s (mode={mode})")
                try:
                    _c = _json.load(open("config.json", encoding="utf-8")); _c["online_auth_mode"] = mode
                    _json.dump(_c, open("config.json", "w", encoding="utf-8"), indent=2)
                except Exception:
                    pass
                break
            HELLXlog("NETWORK", f"Server closed after {alive:.1f}s with mode={mode} -> trying next mode")
        else:
            HELLXlog("NETWORK", "All online auth modes were rejected. Send this log to the developer.")
async def run_telegram_bot(token: str, active_bots: list):
    import aiohttp
    import asyncio
    from auth import HELLXbuild_join_sq
    offset = 0
    url = f"https://api.telegram.org/bot{token}/getUpdates"
    send_url = f"https://api.telegram.org/bot{token}/sendMessage"
    HELLXlog("TELEGRAM", "Starting Telegram bot polling...")
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(f"{url}?offset={offset}&timeout=30", timeout=35) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for result in data.get("result", []):
                            offset = result["update_id"] + 1
                            msg = result.get("message", {})
                            text = msg.get("text", "")
                            chat_id = msg.get("chat", {}).get("id")
                            if text == "/start":
                                await session.post(send_url, json={"chat_id": chat_id, "text": "Welcome to Voice Bot!\nUsage: /join [team_code]"})
                            elif text.startswith("/join") and chat_id:
                                parts = text.split()
                                if len(parts) > 1:
                                    code = parts[1]
                                    count = 0
                                    for bot in active_bots:
                                        if bot.writer and not bot.writer.transport.is_closing():
                                            if not bot.voice_region_id:
                                                try:
                                                    join_pkt = HELLXbuild_join_sq(int(bot.uid), code, bot.key, bot.iv)
                                                    bot.writer.write(join_pkt)
                                                    await bot.writer.drain()
                                                    count += 1
                                                    bot._telegram_chat_id = chat_id
                                                    bot._joining = True
                                                    async def check_join(b, c_id, team_code):
                                                        b._join_success = False
                                                        await asyncio.sleep(3)
                                                        b._joining = False
                                                        async with aiohttp.ClientSession() as s:
                                                            if b._join_success:
                                                                await s.post(send_url, json={"chat_id": c_id, "text": f"Successfully joined team {team_code}!"})
                                                            else:
                                                                await s.post(send_url, json={"chat_id": c_id, "text": f"Invalid team code: {team_code}"})
                                                    asyncio.create_task(check_join(bot, chat_id, code))
                                                    HELLXlog("TEAM", f"Telegram join sent for {bot.uid}: {code}")
                                                except Exception as ex:
                                                    HELLXlog("TEAM", f"Join failed for {bot.uid}: {ex}")
                                    if count > 0:
                                        await session.post(send_url, json={"chat_id": chat_id, "text": f"Join request sent to {count} idle bots for code: {code}"})
                                    else:
                                        await session.post(send_url, json={"chat_id": chat_id, "text": "No idle bots available."})
                                else:
                                    await session.post(send_url, json={"chat_id": chat_id, "text": "Usage: /join [team_code]"})
            except Exception as e:
                HELLXlog("TELEGRAM", f"Error: {e}")
                await asyncio.sleep(5)
async def main():
    import json
    import os
    config_path = "config.json"
    if not os.path.exists(config_path):
        with open(config_path, "w") as f:
            json.dump({"telegram_token": "YOUR_TOKEN_HERE"}, f, indent=4)
        HELLXlog("SYSTEM", "Please edit config.json with your telegram bot token.")
    with open(config_path, "r") as f:
        config = json.load(f)
    token = os.environ.get("TELEGRAM_TOKEN") or config.get("telegram_token", "")
    HELLXlog("SYSTEM", "Starting HELLX Voice Chat Bot")
    accounts = HELLXload_accounts("accs.json")
    if not accounts:
        HELLXlog("SYSTEM", "No accounts found in accs.json")
        return
    active_bots = []
    leave_after_join = config.get("leave_after_join", False)
    leave_delay = float(config.get("leave_delay", 0.3))
    for uid, pwd in accounts:
        bot = HELLXBot(uid, pwd)
        bot._leave_after_join = leave_after_join
        bot._leave_delay = leave_delay
        active_bots.append(bot)
    tasks = [bot.run() for bot in active_bots]
    if token and token != "YOUR_TOKEN_HERE":
        tasks.append(run_telegram_bot(token, active_bots))
    else:
        HELLXlog("SYSTEM", "Telegram token not configured. Telegram bot is disabled.")
    await asyncio.gather(*tasks)
if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        HELLXlog("SYSTEM", "Exiting...")
