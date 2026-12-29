"""Protocolo JSON serializado da ponte fl_agent_music <-> FL Studio 2026."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PROTOCOL_VERSION = 1

# Allowlist estrita — nenhuma operação fora daqui é enviada pelo cliente.
ALLOWED_OPERATIONS: frozenset[str] = frozenset(
    {
        "ping",
        "project.get_state",
        "mixer.get_track",
        "mixer.set_volume",
    }
)


@dataclass(frozen=True)
class BridgeCommand:
    id: str
    op: str
    args: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    protocol: int = PROTOCOL_VERSION
    expires_at: float | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "id": self.id,
            "op": self.op,
            "args": self.args,
            "timestamp": self.timestamp,
            "protocol": self.protocol,
        }
        if self.expires_at is not None:
            payload["expires_at"] = self.expires_at
        return payload


@dataclass(frozen=True)
class BridgeResponse:
    id: str
    ok: bool
    data: Any = None
    error: str | None = None
    source: str | None = None
    timestamp: float | None = None

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> BridgeResponse:
        return cls(
            id=str(raw.get("id", "")),
            ok=bool(raw.get("ok", False)),
            data=raw.get("data"),
            error=raw.get("error"),
            source=raw.get("source"),
            timestamp=raw.get("timestamp"),
        )


@dataclass(frozen=True)
class HeartbeatStatus:
    alive: bool
    timestamp: float | None
    source: str | None
    fl_version: str | None
    api_version: int | None
    on_idle_calls: int
    on_midi_calls: int
    on_refresh_calls: int
    age_s: float | None

    @classmethod
    def from_dict(cls, raw: dict[str, Any], now: float | None = None) -> HeartbeatStatus:
        ts = raw.get("timestamp")
        age = None
        if isinstance(ts, (int, float)):
            age = max(0.0, (now if now is not None else time.time()) - float(ts))
        return cls(
            alive=bool(raw.get("alive", False)),
            timestamp=float(ts) if isinstance(ts, (int, float)) else None,
            source=raw.get("source"),
            fl_version=raw.get("fl_version"),
            api_version=int(raw["api_version"]) if isinstance(raw.get("api_version"), int) else None,
            on_idle_calls=int(raw.get("on_idle_calls", 0)),
            on_midi_calls=int(raw.get("on_midi_calls", 0)),
            on_refresh_calls=int(raw.get("on_refresh_calls", 0)),
            age_s=age,
        )


def build_command(
    op: str,
    args: dict[str, Any] | None = None,
    stale_after_s: float = 10.0,
) -> BridgeCommand:
    if op not in ALLOWED_OPERATIONS:
        raise ValueError(f"Operação fora da allowlist da ponte: {op}")
    now = time.time()
    return BridgeCommand(
        id=str(uuid.uuid4()),
        op=op,
        args=dict(args or {}),
        timestamp=now,
        protocol=PROTOCOL_VERSION,
        expires_at=now + stale_after_s,
    )


def write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    """Escrita atômica (.tmp + os.replace) para evitar leitura parcial."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    text = json.dumps(payload, ensure_ascii=False)
    tmp.write_text(text, encoding="utf-8")
    try:
        os.replace(tmp, path)
    except OSError:
        path.write_text(text, encoding="utf-8")


def read_json_safe(path: Path) -> dict[str, Any] | None:
    """Lê JSON tolerando arquivo inexistente ou sendo gravado."""
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None
