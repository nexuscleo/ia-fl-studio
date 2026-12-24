# name=fl_agent_music
# url=https://github.com/cleomar/fl_agent_music
"""
fl_scripts/device_fl_agent_music.py
Script de controlador MIDI para FL Studio 2026 (26.2 ou mais novo).

Arquitetura de ponte (Fase 0 - prova de viabilidade):
- Comunicacao via arquivos JSON em %LOCALAPPDATA%\\fl_agent_music\\ipc (fora do OneDrive).
- Despertar via mensagem MIDI recebida por porta virtual (loopMIDI) em OnMidiMsg/OnSysEx.
- Tambem verifica OnIdle (e registra em heartbeat se FL 2026.2 o invoca ou nao).
- ZERO eval/exec: apenas operacoes declaradas na allowlist.
"""

import json
import os
import time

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
LOCAL_APPDATA = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
IPC_DIR = os.path.join(LOCAL_APPDATA, "fl_agent_music", "ipc")
CMD_FILE = os.path.join(IPC_DIR, "command.json")
RESP_FILE = os.path.join(IPC_DIR, "response.json")
HEARTBEAT_FILE = os.path.join(IPC_DIR, "heartbeat.json")

_last_cmd_id = None
_on_idle_calls = 0
_on_midi_calls = 0
_on_refresh_calls = 0


def _ensure_ipc_dir():
    try:
        os.makedirs(IPC_DIR, exist_ok=True)
    except Exception:
        pass


def _write_json_atomic(path, payload):
    _ensure_ipc_dir()
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    try:
        os.replace(tmp_path, path)
    except Exception:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)


def _write_heartbeat(source="init"):
    if not FL_ENV:
        return
    try:
        fl_ver = ""
        try:
            fl_ver = ui.getVersion()
        except Exception:
            fl_ver = "unknown"
        api_ver = 0
        try:
            api_ver = general.getVersion()
        except Exception:
            api_ver = 0
        _write_json_atomic(
            HEARTBEAT_FILE,
            {
                "alive": True,
                "timestamp": time.time(),
                "source": source,
                "fl_version": fl_ver,
                "api_version": api_ver,
                "on_idle_calls": _on_idle_calls,
                "on_midi_calls": _on_midi_calls,
                "on_refresh_calls": _on_refresh_calls,
                "ipc_dir": IPC_DIR,
            },
        )
    except Exception:
        pass


def _read_project_state():
    track_count = mixer.trackCount()
    tracks_summary = []
    # Primeiras 16 tracks para diagnostico rapido da Fase 0
    for idx in range(min(track_count, 16)):
        tracks_summary.append(
            {
                "index": idx,
                "name": mixer.getTrackName(idx),
                "volume": round(float(mixer.getTrackVolume(idx)), 5),
                "pan": round(float(mixer.getTrackPan(idx)), 5),
                "muted": bool(mixer.isTrackMuted(idx)),
                "solo": bool(mixer.isTrackSolo(idx)),
            }
        )

    channel_count = channels.channelCount()
    ch_summary = []
    for idx in range(min(channel_count, 16)):
        ch_summary.append(
            {
                "index": idx,
                "name": channels.getChannelName(idx),
                "volume": round(float(channels.getChannelVolume(idx)), 5),
                "pan": round(float(channels.getChannelPan(idx)), 5),
                "muted": bool(channels.isChannelMuted(idx)),
            }
        )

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
        "channels_preview": ch_summary,
        "on_idle_calls": _on_idle_calls,
        "on_midi_calls": _on_midi_calls,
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
                "fl_version": ui.getVersion(),
                "api_version": general.getVersion(),
                "on_idle_calls": _on_idle_calls,
                "on_midi_calls": _on_midi_calls,
                "on_refresh_calls": _on_refresh_calls,
                "timestamp": time.time(),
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


def _process_pending_command(source="unknown"):
    global _last_cmd_id
    if not FL_ENV:
        return
    if not os.path.isfile(CMD_FILE):
        return
    try:
        with open(CMD_FILE, "r", encoding="utf-8") as f:
            cmd = json.load(f)
    except Exception:
        return

    cmd_id = cmd.get("id")
    if not cmd_id or cmd_id == _last_cmd_id:
        return

    _last_cmd_id = cmd_id
    try:
        resp = _handle_command(cmd)
    except Exception as exc:
        resp = {"id": cmd_id, "ok": False, "error": str(exc)}

    resp["source"] = source
    resp["timestamp"] = time.time()
    _write_json_atomic(RESP_FILE, resp)
    _write_heartbeat(source=source)


def OnInit():
    _ensure_ipc_dir()
    _write_heartbeat(source="OnInit")
    if FL_ENV:
        print("[fl_agent_music] Script inicializado. IPC:", IPC_DIR)


def OnDeInit():
    if FL_ENV:
        try:
            _write_json_atomic(
                HEARTBEAT_FILE,
                {"alive": False, "timestamp": time.time(), "source": "OnDeInit"},
            )
        except Exception:
            pass


def OnIdle():
    global _on_idle_calls
    _on_idle_calls += 1
    _process_pending_command(source="OnIdle")
    if _on_idle_calls == 1:
        _write_heartbeat(source="OnIdle_first")


def OnMidiMsg(event):
    global _on_midi_calls
    _on_midi_calls += 1
    _process_pending_command(source="OnMidiMsg")


def OnSysEx(event):
    global _on_midi_calls
    _on_midi_calls += 1
    _process_pending_command(source="OnSysEx")


def OnRefresh(flags):
    global _on_refresh_calls
    _on_refresh_calls += 1
    _process_pending_command(source="OnRefresh")
