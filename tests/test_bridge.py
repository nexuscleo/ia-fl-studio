"""Testes da ponte JSON + loopMIDI com FL Studio simulado (Fase 1)."""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from fl_agent_music.bridge import (  # noqa: E402
    BridgeError,
    FLBridgeClient,
    PianoRollIPCClient,
    build_command,
    read_json_safe,
    write_json_atomic,
)
from fl_agent_music.config import is_fl_version_supported, parse_fl_version  # noqa: E402


def _start_mock_fl(ipc_dir: Path, stop_event: threading.Event) -> threading.Thread:
    """Simula o loop do script de controlador dentro do FL Studio 2026."""
    cmd_file = ipc_dir / "command.json"
    resp_file = ipc_dir / "response.json"
    hb_file = ipc_dir / "heartbeat.json"
    state = {"mixer_volumes": {0: 0.8, 1: 0.8, 2: 0.5}}
    last_id = None

    write_json_atomic(
        hb_file,
        {
            "alive": True,
            "timestamp": time.time(),
            "source": "OnInit",
            "fl_version": "26.2.3.5893",
            "api_version": 35,
            "on_idle_calls": 0,
            "on_midi_calls": 1,
            "on_refresh_calls": 0,
        },
    )

    def worker() -> None:
        nonlocal last_id
        while not stop_event.is_set():
            cmd = read_json_safe(cmd_file)
            if cmd and cmd.get("id") and cmd.get("id") != last_id:
                last_id = cmd["id"]
                op = cmd.get("op")
                args = cmd.get("args") or {}
                if op == "ping":
                    resp = {
                        "id": last_id,
                        "ok": True,
                        "data": {"fl_version": "26.2.3.5893", "protocol": 1},
                        "source": "OnMidiMsg",
                    }
                elif op == "project.get_state":
                    resp = {
                        "id": last_id,
                        "ok": True,
                        "data": {"mixer_track_count": 127, "pattern_count": 1},
                        "source": "OnMidiMsg",
                    }
                elif op == "mixer.get_track":
                    idx = int(args.get("index", 1))
                    resp = {
                        "id": last_id,
                        "ok": True,
                        "data": {"index": idx, "volume": state["mixer_volumes"].get(idx, 0.8)},
                        "source": "OnMidiMsg",
                    }
                elif op == "mixer.set_volume":
                    idx = int(args["index"])
                    val = float(args["value"])
                    before = state["mixer_volumes"].get(idx, 0.8)
                    state["mixer_volumes"][idx] = val
                    after = state["mixer_volumes"][idx]
                    resp = {
                        "id": last_id,
                        "ok": True,
                        "data": {
                            "index": idx,
                            "before": before,
                            "requested": val,
                            "after": after,
                            "confirmed": abs(after - val) < 0.01,
                        },
                        "source": "OnMidiMsg",
                    }
                else:
                    resp = {"id": last_id, "ok": False, "error": "operation_not_allowed"}
                write_json_atomic(resp_file, resp)
            time.sleep(0.02)

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    return t


def test_version_guard_requires_fl_26_2() -> None:
    assert parse_fl_version("26.2.3.5893") == (26, 2)
    assert is_fl_version_supported("26.2.1.5875") is True
    assert is_fl_version_supported("26.2.3.5893") is True
    assert is_fl_version_supported("26.1.0.9999") is False
    assert is_fl_version_supported("21.2.2.3914") is False
    assert is_fl_version_supported(None) is False


def test_allowlist_blocks_unknown_operation() -> None:
    with pytest.raises(ValueError, match="allowlist"):
        build_command("system.exec_python", {"code": "print(1)"})


def test_bridge_ping_state_and_confirmed_mixer_write(tmp_path: Path) -> None:
    stop = threading.Event()
    _start_mock_fl(tmp_path, stop)
    client = FLBridgeClient(ipc_dir=tmp_path, timeout_s=1.5, wakeup_fn=lambda: True)
    try:
        hb = client.read_heartbeat()
        assert hb is not None
        assert hb.alive is True
        assert hb.fl_version == "26.2.3.5893"

        ping = client.ping()
        assert ping.ok is True
        assert client.is_connected is True

        state = client.get_project_state()
        assert state.ok is True
        assert state.data["mixer_track_count"] == 127

        res = client.set_mixer_volume(1, 0.42)
        assert res.ok is True
        assert res.data["confirmed"] is True
        assert res.data["after"] == pytest.approx(0.42)

        readback = client.get_mixer_track(1)
        assert readback.ok is True
        assert readback.data["volume"] == pytest.approx(0.42)
    finally:
        stop.set()
        client.close()


def test_bridge_timeout_when_fl_closed(tmp_path: Path) -> None:
    client = FLBridgeClient(ipc_dir=tmp_path, timeout_s=0.25, wakeup_fn=lambda: False)
    with pytest.raises(BridgeError, match="Sem resposta do FL Studio"):
        client.ping()
    assert client.is_connected is False


def test_bridge_rejects_invalid_volume(tmp_path: Path) -> None:
    client = FLBridgeClient(ipc_dir=tmp_path, timeout_s=0.25, wakeup_fn=lambda: False)
    with pytest.raises(ValueError, match="Volume fora do intervalo"):
        client.set_mixer_volume(1, 1.5)


def test_pianoroll_ipc_validation_and_queue(tmp_path: Path) -> None:
    pr = PianoRollIPCClient(ipc_dir=tmp_path)
    cmd_id = pr.queue_write_notes(
        [{"number": 57, "time": 0, "length": 384, "velocity": 0.8}],
        clear_all=False,
    )
    payload = read_json_safe(pr.cmd_file)
    assert payload is not None
    assert payload["id"] == cmd_id
    assert payload["op"] == "write_notes"
    assert payload["clear_all"] is False

    with pytest.raises(ValueError, match="Nota MIDI fora do intervalo"):
        pr.queue_write_notes([{"number": 200, "time": 0, "length": 96}])
