"""Sinal MIDI leve (loopMIDI) para acordar o script dentro do FL Studio 2026."""

from __future__ import annotations

from typing import Callable


class MidiWakeup:
    """Envia uma mensagem MIDI inofensiva (CC 119 = 0) para disparar OnMidiMsg."""

    def __init__(self, port_name: str = "fl_agent_music") -> None:
        self.port_name = port_name
        self._port = None
        self._backend_error: str | None = None

    @property
    def last_error(self) -> str | None:
        return self._backend_error

    def list_output_ports(self) -> list[str]:
        try:
            import mido  # type: ignore

            return list(mido.get_output_names())
        except Exception as exc:
            self._backend_error = f"MIDI indisponível: {exc}"
            return []

    def connect(self) -> bool:
        try:
            import mido  # type: ignore

            ports = list(mido.get_output_names())
            match = next(
                (p for p in ports if self.port_name.lower() in p.lower()),
                None,
            )
            if match is None:
                self._backend_error = (
                    f"Porta MIDI '{self.port_name}' não encontrada. "
                    f"Portas disponíveis: {ports or 'nenhuma'}."
                )
                return False
            self._port = mido.open_output(match)
            self._backend_error = None
            return True
        except Exception as exc:
            self._backend_error = f"Falha ao abrir porta MIDI '{self.port_name}': {exc}"
            self._port = None
            return False

    def wake(self) -> bool:
        if self._port is None and not self.connect():
            return False
        try:
            import mido  # type: ignore

            # CC 119 valor 0 no canal 16 (uso interno do script, não toca nota)
            msg = mido.Message("control_change", channel=15, control=119, value=0)
            self._port.send(msg)
            return True
        except Exception as exc:
            self._backend_error = f"Falha ao enviar ping MIDI: {exc}"
            self.close()
            return False

    def close(self) -> None:
        if self._port is not None:
            try:
                self._port.close()
            except Exception:
                pass
            self._port = None

    def as_callback(self) -> Callable[[], bool]:
        return self.wake
