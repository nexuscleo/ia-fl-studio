"""
scripts/instalar.py
Instala os scripts do fl_agent_music no FL Studio 2026 (26.2+).
Recusa instalacao caso a versao detectada seja inferior a 26.2 (ans=1020).
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from fl_agent_music.config import (  # noqa: E402
    default_ipc_dir,
    detect_fl_executable,
    detect_fl_settings_dir,
    is_fl_version_supported,
)


def main() -> int:
    exe, version = detect_fl_executable()
    if exe is None:
        print("ERRO: FL Studio 2026 nao encontrado em C:\\Program Files\\Image-Line\\FL Studio 2026\\FL64.exe")
        return 1
    if not is_fl_version_supported(version):
        print(f"ERRO: Versao do FL Studio ({version}) inferior ao minimo seguro 26.2 (ans=1020).")
        return 1

    settings_dir = detect_fl_settings_dir()
    if settings_dir is None:
        print("ERRO: Pasta de configuracoes do usuario do FL Studio nao encontrada.")
        return 1

    hw_dest_dir = settings_dir / "Hardware" / "fl_agent_music"
    pr_dest_dir = settings_dir / "Piano roll scripts"
    hw_src = ROOT / "fl_scripts" / "device_fl_agent_music.py"
    pr_src = ROOT / "fl_scripts" / "fl_agent_music.pyscript"

    hw_dest_dir.mkdir(parents=True, exist_ok=True)
    pr_dest_dir.mkdir(parents=True, exist_ok=True)
    ipc_dir = default_ipc_dir()
    ipc_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(hw_src, hw_dest_dir / hw_src.name)
    shutil.copy2(pr_src, pr_dest_dir / pr_src.name)

    print(f"OK: FL Studio {version} validado.")
    print(f"OK: Script de controlador instalado em: {hw_dest_dir / hw_src.name}")
    print(f"OK: Script de Piano Roll instalado em:  {pr_dest_dir / pr_src.name}")
    print(f"OK: Pasta IPC criada em:                {ipc_dir}")
    print("\nProximo passo manual no FL Studio 2026:")
    print("1. Abra o loopMIDI e crie/mantenha ativa a porta 'fl_agent_music'.")
    print("2. Abra o FL Studio 2026 -> Options > MIDI Settings.")
    print("3. Selecione a porta 'fl_agent_music', defina Controller type = 'fl_agent_music' e marque Enable.")
    print("4. Rode: python scripts/diagnosticar.py --probe")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
