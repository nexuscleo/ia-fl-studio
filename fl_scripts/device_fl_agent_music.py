# name=fl_agent_music
# url=https://github.com/cleomar/fl_agent_music
"""
fl_scripts/device_fl_agent_music.py
Script de controlador MIDI para FL Studio 2026 (26.2.3.5893, MIDI scripting API v46).

TRANSPORTE: MIDI SysEx puro via loopMIDI.
Motivo (evidencia real testada no FL 26.2.3.5893 / API v46):
- os.makedirs() -> SystemError('<built-in function mkdir> returned NULL without setting an exception')
- open()        -> SystemError("<class '_io.FileIO'> returned NULL without setting an exception")
Portanto, este script NAO importa `os` e NAO acessa disco.

Formato do quadro SysEx (JSON ASCII 7-bit):
  [0xF0, 0x7D, DIR, ...payload_ascii..., 0xF7]
  DIR = 0x51 ('Q') -> requisicao (externo -> FL Studio)
  DIR = 0x52 ('R') -> resposta   (FL Studio -> externo)
O byte DIR impede eco/loop mesmo usando uma unica porta loopMIDI.

ZERO eval/exec: apenas operacoes declaradas na allowlist.
"""

import json

try:
    import channels
    import device
    import general
    import mixer
    import patterns
    import playlist
    import transport
    import ui
    FL_ENV = True
except ImportError:
    FL_ENV = False


PROTOCOL_VERSION = 1
MANUFACTURER_ID = 0x7D
DIR_REQUEST = 0x51   # 'Q'
DIR_RESPONSE = 0x52  # 'R'

_on_idle_calls = 0
_on_sysex_calls = 0
_on_midi_calls = 0


def _encode_response(payload):
    text = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    raw = text.encode("ascii")
    return bytes([0xF0, MANUFACTURER_ID, DIR_RESPONSE]) + raw + bytes([0xF7])


def _send_response(payload):
    frame = _encode_response(payload)
    if FL_ENV:
        device.midiOutSysex(frame)
    return frame


def _decode_request(sysex_bytes):
    if not sysex_bytes or len(sysex_bytes) < 4:
        return None
    if sysex_bytes[0] != 0xF0 or sysex_bytes[-1] != 0xF7:
        return None
    if sysex_bytes[1] != MANUFACTURER_ID:
        return None
    if sysex_bytes[2] != DIR_REQUEST:
        # Ignora respostas (0x52) ou mensagens de outros dispositivos (sem loop)
        return None
    body = bytes(sysex_bytes[3:-1]).decode("ascii")
    data = json.loads(body)
    return data if isinstance(data, dict) else None


def _read_project_state():
    track_count = mixer.trackCount()
    tracks_summary = []
    # Resumo compacto das primeiras 8 tracks para manter o pacote SysEx enxuto
    for idx in range(min(track_count, 8)):
        tracks_summary.append(
            {
                "i": idx,
                "n": mixer.getTrackName(idx),
                "v": round(float(mixer.getTrackVolume(idx)), 4),
                "p": round(float(mixer.getTrackPan(idx)), 4),
                "m": 1 if mixer.isTrackMuted(idx) else 0,
            }
        )

    channel_count = channels.channelCount()
    return {
        "fl_version": ui.getVersion(),
        "api_version": general.getVersion(),
        "playing": bool(transport.isPlaying()),
        "recording": bool(transport.isRecording()),
        "mixer_track_count": track_count,
        "channel_count": channel_count,
        "pattern_count": patterns.patternCount(),
        "pattern_current": patterns.patternNumber(),
        "playlist_track_count": playlist.trackCount(),
        "tracks_preview": tracks_summary,
        "on_idle_calls": _on_idle_calls,
        "on_sysex_calls": _on_sysex_calls,
    }


def _handle_command(cmd):
    cmd_id = cmd.get("id")
    op = cmd.get("op")
    args = cmd.get("args") or {}

    if not FL_ENV:
        return {"id": cmd_id, "ok": False, "error": "not_in_fl_studio"}

    if op == "ping":
        return {
            "id": cmd_id,
            "ok": True,
            "data": {
                "protocol": PROTOCOL_VERSION,
                "transport": "sysex",
                "fl_version": ui.getVersion(),
                "api_version": general.getVersion(),
                "on_idle_calls": _on_idle_calls,
                "on_sysex_calls": _on_sysex_calls,
                "on_midi_calls": _on_midi_calls,
            },
        }

    if op == "project.get_state":
        return {"id": cmd_id, "ok": True, "data": _read_project_state()}

    if op == "mixer.get_track":
        idx = int(args.get("index", 1))
        if idx < 0 or idx >= mixer.trackCount():
            return {"id": cmd_id, "ok": False, "error": "mixer_track_out_of_range"}
        return {
            "id": cmd_id,
            "ok": True,
            "data": {
                "index": idx,
                "name": mixer.getTrackName(idx),
                "volume": round(float(mixer.getTrackVolume(idx)), 5),
                "pan": round(float(mixer.getTrackPan(idx)), 5),
                "muted": bool(mixer.isTrackMuted(idx)),
                "solo": bool(mixer.isTrackSolo(idx)),
            },
        }

    if op == "mixer.set_volume":
        idx = int(args.get("index", 1))
        value = float(args.get("value"))
        if idx < 0 or idx >= mixer.trackCount():
            return {"id": cmd_id, "ok": False, "error": "mixer_track_out_of_range"}
        if value < 0.0 or value > 1.0:
            return {"id": cmd_id, "ok": False, "error": "volume_out_of_range"}
        before = float(mixer.getTrackVolume(idx))
        mixer.setTrackVolume(idx, value)
        after = float(mixer.getTrackVolume(idx))
        return {
            "id": cmd_id,
            "ok": True,
            "data": {
                "index": idx,
                "before": round(before, 5),
                "requested": round(value, 5),
                "after": round(after, 5),
                "confirmed": abs(after - value) < 0.01,
            },
        }

    return {"id": cmd_id, "ok": False, "error": "operation_not_allowed", "op": op}


def OnInit():
    if FL_ENV:
        print("[fl_agent_music] Script SysEx inicializado (sem I/O de disco).")
        try:
            print("[fl_agent_music] FL version:", ui.getVersion(), "| API:", general.getVersion())
        except Exception as exc:
            print("[fl_agent_music] WARN versao:", repr(exc))


def OnDeInit():
    if FL_ENV:
        print("[fl_agent_music] Script desativado.")


def OnIdle():
    global _on_idle_calls
    _on_idle_calls += 1


def OnMidiMsg(event):
    global _on_midi_calls
    _on_midi_calls += 1


def OnSysEx(event):
    global _on_sysex_calls
    _on_sysex_calls += 1
    try:
        sysex = event.sysex
        req = _decode_request(sysex)
        if req is None:
            return
        cmd_id = req.get("id")
        try:
            resp = _handle_command(req)
        except Exception as exc:
            resp = {"id": cmd_id, "ok": False, "error": str(exc)}
            if FL_ENV:
                print("[fl_agent_music] ERRO comando:", repr(exc))
        _send_response(resp)
        if FL_ENV:
            print("[fl_agent_music] SysEx OK:", req.get("op"), "->", resp.get("ok"))
    except Exception as exc:
        if FL_ENV:
            print("[fl_agent_music] ERRO OnSysEx:", repr(exc))
