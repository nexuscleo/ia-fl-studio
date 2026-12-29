"""
scripts/diagnosticar.py
Diagnostico da Fase 0 do fl_agent_music (FL Studio 2026.2+).
Verifica:
- versao exata do FL Studio instalado (exige >= 26.2);
- pastas de scripts do usuario (incluindo OneDrive em portugues);
- dependencias Python necessarias;
- status do arquivo .env (sem exibir segredos);
- estado da ponte IPC (%LOCALAPPDATA%\\fl_agent_music\\ipc) e opcionalmente envia ping/leitura/teste.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

LOCAL_APPDATA = Path(os.environ.get("LOCALAPPDATA") or Path.home())
IPC_DIR = LOCAL_APPDATA / "fl_agent_music" / "ipc"
CMD_FILE = IPC_DIR / "command.json"
RESP_FILE = IPC_DIR / "response.json"
HEARTBEAT_FILE = IPC_DIR / "heartbeat.json"
PR_STATE_FILE = IPC_DIR / "pianoroll_state.json"


def detect_fl_2026() -> dict:
    candidates = [
        Path(r"C:\Program Files\Image-Line\FL Studio 2026\FL64.exe"),
        Path(r"C:\Program Files\Image-Line\FL Studio 2025\FL64.exe"),
    ]
    for exe in candidates:
        if exe.is_file():
            try:
                cmd = [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    f"(Get-Item '{exe}').VersionInfo.ProductVersion",
                ]
                out = subprocess.check_output(cmd, text=True, timeout=10).strip()
            except Exception as exc:
                out = f"erro_ao_ler: {exc}"
            meets_min = False
            parts = out.split(".")
            if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                meets_min = (int(parts[0]), int(parts[1])) >= (26, 2)
            return {
                "found": True,
                "path": str(exe),
                "version": out,
                "meets_min_26_2": meets_min,
            }
    return {"found": False, "path": None, "version": None, "meets_min_26_2": False}


def detect_fl_settings_dir() -> Path | None:
    user = Path.home()
    candidates = [
        user / "Documents" / "Image-Line" / "FL Studio" / "Settings",
        user / "Documentos" / "Image-Line" / "FL Studio" / "Settings",
        user / "OneDrive" / "Documentos" / "Image-Line" / "FL Studio" / "Settings",
        user / "OneDrive" / "Documents" / "Image-Line" / "FL Studio" / "Settings",
    ]
    for path in candidates:
        if path.is_dir():
            return path
    for base in (user / "Documents" / "Image-Line", user / "Documentos" / "Image-Line"):
        if base.is_dir():
            return base / "FL Studio" / "Settings"
    return None


def check_python_deps() -> dict[str, bool]:
    modules = ["google.genai", "customtkinter", "mido", "rtmidi", "mcp", "numpy", "pytest"]
    result = {}
    for mod in modules:
        try:
            __import__(mod)
            result[mod] = True
        except Exception:
            result[mod] = False
    return result


def check_env() -> dict:
    env_path = Path(".env")
    if not env_path.is_file():
        return {"exists": False, "has_gemini_key": False, "gemini_model": None}
    data: dict[str, str] = {}
    for line in env_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        data[k.strip()] = v.strip().strip('"').strip("'")
    key = data.get("GEMINI_API_KEY", "")
    return {
        "exists": True,
        "has_gemini_key": bool(key),
        "key_prefix": key[:6] + "..." if len(key) >= 6 else "",
        "gemini_model": data.get("GEMINI_MODEL", ""),
    }


def send_ipc_command(op: str, args: dict | None = None, timeout_s: float = 3.0) -> dict:
    IPC_DIR.mkdir(parents=True, exist_ok=True)
    cmd_id = str(uuid.uuid4())
    payload = {"id": cmd_id, "op": op, "args": args or {}, "timestamp": time.time()}
    CMD_FILE.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if RESP_FILE.is_file():
            try:
                resp = json.loads(RESP_FILE.read_text(encoding="utf-8"))
                if resp.get("id") == cmd_id:
                    return resp
            except Exception:
                pass
        time.sleep(0.1)
    return {"id": cmd_id, "ok": False, "error": "timeout_waiting_for_fl_bridge"}


def main() -> int:
    fl_info = detect_fl_2026()
    settings_dir = detect_fl_settings_dir()
    deps = check_python_deps()
    env_info = check_env()

    report = {
        "fl_studio": fl_info,
        "fl_settings_dir": str(settings_dir) if settings_dir else None,
        "ipc_dir": str(IPC_DIR),
        "heartbeat": json.loads(HEARTBEAT_FILE.read_text(encoding="utf-8"))
        if HEARTBEAT_FILE.is_file()
        else None,
        "pianoroll_state_exists": PR_STATE_FILE.is_file(),
        "python_deps": deps,
        "env": env_info,
    }

    if "--probe" in sys.argv:
        report["probe_ping"] = send_ipc_command("ping", timeout_s=3.0)
        if report["probe_ping"].get("ok"):
            report["probe_state"] = send_ipc_command("project.get_state", timeout_s=3.0)

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if fl_info.get("meets_min_26_2") else 1


if __name__ == "__main__":
    raise SystemExit(main())
