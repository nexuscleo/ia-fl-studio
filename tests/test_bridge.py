"""Testes da ponte SysEx via loopMIDI com FL Studio simulado (Fase 1)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from fl_agent_music.bridge import BridgeError, FLBridgeClient, PianoRollIPCClient, build_command  # noqa: E402
from fl_agent_music.bridge.protocol import read_json_safe  # noqa: E402
from fl_agent_music.bridge.sysex import (  # noqa: E402
    DIR_REQUEST,
    DIR_RESPONSE,
    decode_sysex_data,
    encode_sysex_data,
    encode_sysex_frame,
)
from fl_agent_music.config import is_fl_version_supported, parse_fl_version  # noqa: E402


def _make_mock_sysex_transport():
    state = {"mixer_volumes": {0: 0.8, 1: 0.8, 2: 0.5}}

    def transport(payload: dict[str, Any], _timeout: float) -> dict[str, Any] | None:
        # Testa ida e volta real de codificacao/decodificacao SysEx 7-bit ASCII
        req_data = encode_sysex_data(payload, direction=DIR_REQUEST)
        assert all(0 <= b < 0x80 for b in req_data)
        decoded_req = decode_sysex_data(req_data, expected_direction=DIR_REQUEST)
        assert decoded_req is not None

        cmd_id = decoded_req["id"]
        op = decoded_req["op"]
        args = decoded_req.get("args") or {}

        if op == "ping":
            resp = {"id": cmd_id, "ok": True, "data": {"fl_version": "26.2.3.5893", "transport": "sysex"}}
        elif op == "project.get_state":
            resp = {"id": cmd_id, "ok": True, "data": {"mixer_track_count": 127, "pattern_count": 1}}
        elif op == "mixer.get_track":
            idx = int(args.get("index", 1))
            resp = {"id": cmd_id, "ok": True, "data": {"index": idx, "volume": state["mixer_volumes"].get(idx, 0.8)}}
        elif op == "mixer.set_volume":
            idx = int(args["index"])
            val = float(args["value"])
            before = state["mixer_volumes"].get(idx, 0.8)
            state["mixer_volumes"][idx] = val
            after = state["mixer_volumes"][idx]
            resp = {
                "id": cmd_id,
                "ok": True,
                "data": {
                    "index": idx,
                    "before": before,
                    "requested": val,
                    "after": after,
                    "confirmed": abs(after - val) < 0.01,
                },
            }
        else:
            resp = {"id": cmd_id, "ok": False, "error": "operation_not_allowed"}

        resp_frame = encode_sysex_frame(resp, direction=DIR_RESPONSE)
        return decode_sysex_data(resp_frame, expected_direction=DIR_RESPONSE)

    return transport


def test_version_guard_requires_fl_26_2() -> None:
    assert parse_fl_version("26.2.3.5893") == (26, 2)
    assert is_fl_version_supported("26.2.1.5875") is True
    assert is_fl_version_supported("26.2.3.5893") is True
    assert is_fl_version_supported("26.1.0.9999") is False
    assert is_fl_version_supported("21.2.2.3914") is False
    assert is_fl_version_supported(None) is False


def test_sysex_direction_prevents_echo_loop() -> None:
    payload = {"id": "abc", "op": "ping"}
    req_data = encode_sysex_data(payload, direction=DIR_REQUEST)
    assert decode_sysex_data(req_data, expected_direction=DIR_RESPONSE) is None
    assert decode_sysex_data(req_data, expected_direction=DIR_REQUEST) == payload


def test_allowlist_blocks_unknown_operation() -> None:
    with pytest.raises(ValueError, match="allowlist"):
        build_command("system.exec_python", {"code": "print(1)"})


def test_bridge_sysex_ping_state_and_confirmed_mixer_write() -> None:
    client = FLBridgeClient(transport_fn=_make_mock_sysex_transport(), timeout_s=1.0)
    ping = client.ping()
    assert ping.ok is True
    assert ping.data["transport"] == "sysex"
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


def test_bridge_timeout_when_fl_closed() -> None:
    client = FLBridgeClient(transport_fn=lambda _p, _t: None, timeout_s=0.2)
    with pytest.raises(BridgeError, match="Sem resposta SysEx do FL Studio"):
        client.ping()
    assert client.is_connected is False


def test_bridge_rejects_invalid_volume() -> None:
    client = FLBridgeClient(transport_fn=_make_mock_sysex_transport(), timeout_s=0.2)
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
