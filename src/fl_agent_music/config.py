"""Configuração central e detecção segura do ambiente FL Studio 2026."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

MIN_FL_VERSION = (26, 2)
VALID_MODES = ("consulta", "assistido", "autonomo")


def _load_dotenv_file(env_path: Path) -> None:
    """Carrega variáveis de um arquivo .env sem sobrescrever o ambiente atual."""
    if not env_path.is_file():
        return
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except OSError:
        pass


def default_ipc_dir() -> Path:
    """Retorna pasta de IPC local fora do OneDrive."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    base = Path(local_app_data) if local_app_data else Path.home()
    return base / "fl_agent_music" / "ipc"


def detect_fl_settings_dir() -> Path | None:
    """Localiza a pasta Settings do usuário do FL Studio.

    Prioriza FL_USER_DATA_DIR (se definido no .env), depois Documents\\Image-Line
    (padrão real do FL Studio), e por fim OneDrive.
    """
    override = os.environ.get("FL_USER_DATA_DIR", "").strip()
    if override:
        base = Path(override)
        return base / "FL Studio" / "Settings" if (base / "FL Studio").is_dir() or base.name.lower() == "image-line" else base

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

    # Se a pasta base Documents\Image-Line existir mesmo sem Settings ainda:
    for base in (user / "Documents" / "Image-Line", user / "Documentos" / "Image-Line"):
        if base.is_dir():
            return base / "FL Studio" / "Settings"
    return None


def parse_fl_version(version_str: str | None) -> tuple[int, int] | None:
    """Extrai (major, minor) de uma string de versão como '26.2.3.5893'."""
    if not version_str:
        return None
    parts = version_str.strip().split(".")
    if len(parts) < 2:
        return None
    if not (parts[0].isdigit() and parts[1].isdigit()):
        return None
    return int(parts[0]), int(parts[1])


def is_fl_version_supported(version_str: str | None) -> bool:
    """Exige FL Studio 2026.2 ou mais novo (aviso de segurança Image-Line ans=1020)."""
    parsed = parse_fl_version(version_str)
    if parsed is None:
        return False
    return parsed >= MIN_FL_VERSION


def detect_fl_executable() -> tuple[Path | None, str | None]:
    """Detecta o executável FL64.exe do FL Studio 2026 e sua versão."""
    candidates = [
        Path(r"C:\Program Files\Image-Line\FL Studio 2026\FL64.exe"),
    ]
    for exe in candidates:
        if not exe.is_file():
            continue
        version: str | None = None
        try:
            cmd = [
                "powershell",
                "-NoProfile",
                "-Command",
                f"(Get-Item '{exe}').VersionInfo.ProductVersion",
            ]
            out = subprocess.check_output(cmd, text=True, timeout=10).strip()
            version = out or None
        except Exception:
            version = None
        return exe, version
    return None, None


@dataclass(frozen=True)
class Settings:
    """Configurações tipadas carregadas do ambiente / .env."""

    gemini_api_key: str
    gemini_model: str
    agent_mode: str
    max_steps: int
    midi_port_out: str
    ipc_dir: Path
    allow_gui_automation: bool
    bridge_timeout_s: float
    stale_command_s: float
    project_root: Path

    @property
    def cmd_file(self) -> Path:
        return self.ipc_dir / "command.json"

    @property
    def resp_file(self) -> Path:
        return self.ipc_dir / "response.json"

    @property
    def heartbeat_file(self) -> Path:
        return self.ipc_dir / "heartbeat.json"

    @property
    def pr_cmd_file(self) -> Path:
        return self.ipc_dir / "pianoroll_cmd.json"

    @property
    def pr_state_file(self) -> Path:
        return self.ipc_dir / "pianoroll_state.json"

    @property
    def has_gemini_key(self) -> bool:
        return bool(self.gemini_api_key.strip())


def load_settings(project_root: Path | None = None) -> Settings:
    """Carrega e valida as configurações do fl_agent_music."""
    root = project_root or Path.cwd()
    _load_dotenv_file(root / ".env")

    mode = os.environ.get("FL_AGENT_MODE", "autonomo").strip().lower()
    if mode not in VALID_MODES:
        mode = "autonomo"

    try:
        max_steps = max(1, min(50, int(os.environ.get("FL_AGENT_MAX_STEPS", "15"))))
    except ValueError:
        max_steps = 15

    ipc_override = os.environ.get("FL_IPC_DIR", "").strip()
    ipc_dir = Path(ipc_override) if ipc_override else default_ipc_dir()

    allow_gui = os.environ.get("FL_ALLOW_GUI_AUTOMATION", "false").strip().lower() in (
        "1",
        "true",
        "yes",
        "sim",
    )

    try:
        timeout_s = max(0.2, min(30.0, float(os.environ.get("FL_BRIDGE_TIMEOUT_S", "3.0"))))
    except ValueError:
        timeout_s = 3.0

    try:
        stale_s = max(1.0, min(60.0, float(os.environ.get("FL_BRIDGE_STALE_S", "10.0"))))
    except ValueError:
        stale_s = 10.0

    return Settings(
        gemini_api_key=os.environ.get("GEMINI_API_KEY", "").strip(),
        gemini_model=os.environ.get("GEMINI_MODEL", "gemini-3.8-flash").strip(),
        agent_mode=mode,
        max_steps=max_steps,
        midi_port_out=os.environ.get("FL_MIDI_PORT_OUT", "fl_agent_music").strip(),
        ipc_dir=ipc_dir,
        allow_gui_automation=allow_gui,
        bridge_timeout_s=timeout_s,
        stale_command_s=stale_s,
        project_root=root,
    )
