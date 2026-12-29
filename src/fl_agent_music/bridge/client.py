"""Cliente serializado da ponte FL Studio 2026 (SysEx puro via loopMIDI)."""

from __future__ import annotations

import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from .protocol import (
    BridgeResponse,
    HeartbeatStatus,
    build_command,
    read_json_safe,
    write_json_atomic,
)
from .sysex import (
    DIR_REQUEST,
    DIR_RESPONSE,
    decode_sysex_data,
    encode_sysex_data,
)


class BridgeError(RuntimeError):
    """Erro claro e acionável da ponte com o FL Studio 2026."""


class FLBridgeClient:
    """Envia comandos serializados via MIDI SysEx ao script `device_fl_agent_music.py`."""

    def __init__(
        self,
        midi_port_out: str = "fl_agent_music",
        midi_port_in: str | None = None,
        timeout_s: float = 3.0,
        stale_after_s: float = 10.0,
        poll_interval_s: float = 0.02,
        transport_fn: Callable[[dict[str, Any], float], dict[str, Any] | None] | None = None,
        ipc_dir: Path | None = None,
    ) -> None:
        self.midi_port_out = midi_port_out
        self.midi_port_in = midi_port_in or midi_port_out
        self.timeout_s = timeout_s
        self.stale_after_s = stale_after_s
        self.poll_interval_s = poll_interval_s
        self._transport_fn = transport_fn
        self.ipc_dir = Path(ipc_dir) if ipc_dir is not None else None
        self._lock = threading.Lock()
        self._out_port = None
        self._in_port = None
        self._connected = False
        self._last_error: str | None = None

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def last_error(self) -> str | None:
        return self._last_error

    def _find_port(self, names: list[str], target: str) -> str | None:
        return next((p for p in names if target.lower() in p.lower()), None)

    def _ensure_ports(self) -> None:
        if self._out_port is not None and self._in_port is not None:
            return
        try:
            import mido  # type: ignore
        except Exception as exc:
            self._last_error = f"Dependência MIDI indisponível (instale mido e python-rtmidi): {exc}"
            raise BridgeError(self._last_error) from exc

        out_names = list(mido.get_output_names())
        in_names = list(mido.get_input_names())
        out_match = self._find_port(out_names, self.midi_port_out)
        in_match = self._find_port(in_names, self.midi_port_in)

        if out_match is None or in_match is None:
            self._last_error = (
                f"Porta MIDI '{self.midi_port_out}' não encontrada. "
                f"Saídas: {out_names or 'nenhuma'} | Entradas: {in_names or 'nenhuma'}. "
                "Abra o loopMIDI e crie a porta 'fl_agent_music'."
            )
            raise BridgeError(self._last_error)

        self._in_port = mido.open_input(in_match)
        self._out_port = mido.open_output(out_match)
        self._last_error = None

    def _sysex_roundtrip(self, payload: dict[str, Any], wait_s: float) -> dict[str, Any] | None:
        import mido  # type: ignore

        self._ensure_ports()
        # Descarta respostas antigas/pendentes na fila de entrada
        for _ in self._in_port.iter_pending():
            pass

        msg = mido.Message("sysex", data=encode_sysex_data(payload, direction=DIR_REQUEST))
        self._out_port.send(msg)

        target_id = payload.get("id")
        deadline = time.time() + wait_s
        while time.time() < deadline:
            for incoming in self._in_port.iter_pending():
                if incoming.type != "sysex":
                    continue
                decoded = decode_sysex_data(incoming.data, expected_direction=DIR_RESPONSE)
                if decoded is not None and decoded.get("id") == target_id:
                    return decoded
            time.sleep(self.poll_interval_s)
        return None

    def send(
        self,
        op: str,
        args: dict[str, Any] | None = None,
        timeout_s: float | None = None,
    ) -> BridgeResponse:
        """Envia um comando serializado via SysEx e aguarda resposta pelo mesmo ID."""
        wait_s = self.timeout_s if timeout_s is None else timeout_s
        cmd = build_command(op, args=args, stale_after_s=self.stale_after_s)
        payload = cmd.to_dict()

        with self._lock:
            if self._transport_fn is not None:
                raw_resp = self._transport_fn(payload, wait_s)
            else:
                raw_resp = self._sysex_roundtrip(payload, wait_s)

            if raw_resp is None:
                self._connected = False
                self._last_error = (
                    f"Sem resposta SysEx do FL Studio em {wait_s:.1f}s para '{op}'. "
                    "Verifique se o FL Studio 2026 está aberto com 'fl_agent_music' "
                    "ativado em Input E Output (mesma porta) em Options > MIDI Settings."
                )
                raise BridgeError(self._last_error)

            resp = BridgeResponse.from_dict(raw_resp)
            self._connected = True
            self._last_error = None
            return resp

    def read_heartbeat(self) -> HeartbeatStatus | None:
        if self.ipc_dir is None:
            return None
        raw = read_json_safe(self.ipc_dir / "heartbeat.json")
        return HeartbeatStatus.from_dict(raw) if raw is not None else None

    def ping(self, timeout_s: float | None = None) -> BridgeResponse:
        return self.send("ping", timeout_s=timeout_s)

    def reconnect(self, retries: int = 3, delay_s: float = 0.5) -> bool:
        self.close()
        for attempt in range(max(1, retries)):
            try:
                resp = self.ping(timeout_s=min(self.timeout_s, 1.5))
                if resp.ok:
                    return True
            except BridgeError:
                pass
            if attempt + 1 < retries:
                time.sleep(delay_s)
        self._connected = False
        return False

    def get_project_state(self) -> BridgeResponse:
        return self.send("project.get_state")

    def get_mixer_track(self, index: int) -> BridgeResponse:
        return self.send("mixer.get_track", {"index": int(index)})

    def set_mixer_volume(self, index: int, value: float) -> BridgeResponse:
        val = float(value)
        if val < 0.0 or val > 1.0:
            raise ValueError(f"Volume fora do intervalo [0.0, 1.0]: {val}")
        return self.send("mixer.set_volume", {"index": int(index), "value": val})

    def close(self) -> None:
        for attr in ("_out_port", "_in_port"):
            port = getattr(self, attr, None)
            if port is not None:
                try:
                    port.close()
                except Exception:
                    pass
                setattr(self, attr, None)
        self._connected = False


class PianoRollIPCClient:
    """Escreve comandos e lê confirmações do script `fl_agent_music.pyscript`."""

    def __init__(self, ipc_dir: Path) -> None:
        self.ipc_dir = Path(ipc_dir)
        self.cmd_file = self.ipc_dir / "pianoroll_cmd.json"
        self.state_file = self.ipc_dir / "pianoroll_state.json"

    def queue_read(self) -> str:
        cmd_id = str(uuid.uuid4())
        write_json_atomic(
            self.cmd_file,
            {"id": cmd_id, "op": "read", "timestamp": time.time()},
        )
        return cmd_id

    def queue_write_notes(
        self,
        notes: list[dict[str, Any]],
        clear_all: bool = False,
    ) -> str:
        for note in notes:
            num = int(note["number"])
            if num < 0 or num > 127:
                raise ValueError(f"Nota MIDI fora do intervalo [0, 127]: {num}")
            if int(note["length"]) <= 0:
                raise ValueError("Duração da nota deve ser maior que zero.")
            vel = float(note.get("velocity", 0.8))
            if vel < 0.0 or vel > 1.0:
                raise ValueError(f"Velocity fora do intervalo [0.0, 1.0]: {vel}")

        cmd_id = str(uuid.uuid4())
        write_json_atomic(
            self.cmd_file,
            {
                "id": cmd_id,
                "op": "write_notes",
                "clear_all": bool(clear_all),
                "notes": notes,
                "timestamp": time.time(),
            },
        )
        return cmd_id

    def read_state(self) -> dict[str, Any] | None:
        return read_json_safe(self.state_file)
