"""Codificação/decodificação de quadros SysEx (JSON ASCII 7-bit) para FL Studio 2026."""

from __future__ import annotations

import json
from typing import Any

MANUFACTURER_ID = 0x7D
DIR_REQUEST = 0x51   # 'Q' (externo -> FL)
DIR_RESPONSE = 0x52  # 'R' (FL -> externo)


def encode_sysex_data(payload: dict[str, Any], direction: int = DIR_REQUEST) -> list[int]:
    """Retorna os bytes INTERNOS (sem F0 e F7), prontos para mido.Message('sysex', data=...)."""
    if direction not in (DIR_REQUEST, DIR_RESPONSE):
        raise ValueError(f"Direção SysEx inválida: {direction:#x}")
    text = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    raw = text.encode("ascii")
    return [MANUFACTURER_ID, direction, *raw]


def encode_sysex_frame(payload: dict[str, Any], direction: int = DIR_REQUEST) -> bytes:
    """Retorna o quadro SysEx completo com F0 e F7."""
    return bytes([0xF0, *encode_sysex_data(payload, direction=direction), 0xF7])


def decode_sysex_data(
    data: list[int] | tuple[int, ...] | bytes,
    expected_direction: int = DIR_RESPONSE,
) -> dict[str, Any] | None:
    """Decodifica payload vindo de mido (sem F0/F7) ou completo (com F0/F7)."""
    raw = list(data)
    if len(raw) >= 2 and raw[0] == 0xF0 and raw[-1] == 0xF7:
        raw = raw[1:-1]
    if len(raw) < 2:
        return None
    if raw[0] != MANUFACTURER_ID or raw[1] != expected_direction:
        return None
    body = bytes(raw[2:]).decode("ascii")
    parsed = json.loads(body)
    return parsed if isinstance(parsed, dict) else None
