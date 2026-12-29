"""Cliente serializado da ponte FL Studio 2026 (arquivos JSON + despertar MIDI)."""

from __future__ import annotations

import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from .midi_wakeup import MidiWakeup
from .protocol import (
    BridgeResponse,
    HeartbeatStatus,
    build_command,
    read_json_safe,
    write_json_atomic,
)


class BridgeError(RuntimeError):
    """Erro claro e acionável da ponte com o FL Studio 2026."""


class FLBridgeClient:
    """Envia comandos serializados ao script de controlador MIDI no FL Studio 2026."""

    def __init__(
        self,
        ipc_dir: Path,
        midi_port_out: str = "fl_agent_music",
        timeout_s: float = 3.0,
        stale_after_s: float = 10.0,
        poll_interval_s: float = 0.05,
        wakeup_fn: Callable[[], bool] | None = None,
    ) -> None:
        self.ipc_dir = Path(ipc_dir)
        self.cmd_file = self.ipc_dir / "command.json"
        self.resp_file = self.ipc_dir / "response.json"
        self.heartbeat_file = self.ipc_dir / "heartbeat.json"
        self.timeout_s = timeout_s
        self.stale_after_s = stale_after_s
        self.poll_interval_s = poll_interval_s
        self._lock = threading.Lock()
        self._midi = MidiWakeup(port_name=midi_port_out)
        self._wakeup_fn = wakeup_fn if wakeup_fn is not None else self._midi.wake
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def midi_last_error(self) -> str | None:
        return self._midi.last_error

    def read_heartbeat(self) -> HeartbeatStatus | None:
        raw = read_json_safe(self.heartbeat_file)
        if raw is None:
            return None
        return HeartbeatStatus.from_dict(raw)

    def send(
        self,
        op: str,
        args: dict[str, Any] | None = None,
        timeout_s: float | None = None,
    ) -> BridgeResponse:
        """Envia um comando serializado e aguarda resposta confirmada pelo mesmo ID."""
        wait_s = self.timeout_s if timeout_s is None else timeout_s
        cmd = build_command(op, args=args, stale_after_s=self.stale_after_s)

        with self._lock:
            write_json_atomic(self.cmd_file, cmd.to_dict())
            # Tenta acordar via MIDI; se não houver porta, ainda aguarda OnIdle/OnRefresh.
            woke = False
            try:
                woke = bool(self._wakeup_fn())
            except Exception:
                woke = False

            deadline = time.time() + wait_s
            while time.time() < deadline:
                raw_resp = read_json_safe(self.resp_file)
                if raw_resp is not None and raw_resp.get("id") == cmd.id:
                    resp = BridgeResponse.from_dict(raw_resp)
                    self._connected = True
                    return resp
                time.sleep(self.poll_interval_s)

            self._connected = False
            if not woke and self._midi.last_error:
                raise BridgeError(
                    f"Sem resposta do FL Studio em {wait_s:.1f}s para '{op}'. "
                    f"{self._midi.last_error}"
                )
            raise BridgeError(
                f"Sem resposta do FL Studio em {wait_s:.1f}s para '{op}'. "
                "Verifique se o FL Studio 2026 está aberto e o controlador "
                "'fl_agent_music' está ativado em Options > MIDI Settings."
            )

    def ping(self, timeout_s: float | None = None) -> BridgeResponse:
        return self.send("ping", timeout_s=timeout_s)

    def reconnect(self, retries: int = 3, delay_s: float = 0.5) -> bool:
        """Tenta restabelecer conexão com o FL Studio via ping."""
        self._midi.close()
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
        self._midi.close()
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
