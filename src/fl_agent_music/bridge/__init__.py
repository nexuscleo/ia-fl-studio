"""Ponte confiável JSON + loopMIDI para o FL Studio 2026 (26.2+)."""

from .client import BridgeError, FLBridgeClient, PianoRollIPCClient
from .midi_wakeup import MidiWakeup
from .protocol import (
    ALLOWED_OPERATIONS,
    PROTOCOL_VERSION,
    BridgeCommand,
    BridgeResponse,
    HeartbeatStatus,
    build_command,
    read_json_safe,
    write_json_atomic,
)

__all__ = [
    "ALLOWED_OPERATIONS",
    "PROTOCOL_VERSION",
    "BridgeCommand",
    "BridgeError",
    "BridgeResponse",
    "FLBridgeClient",
    "HeartbeatStatus",
    "MidiWakeup",
    "PianoRollIPCClient",
    "build_command",
    "read_json_safe",
    "write_json_atomic",
]
