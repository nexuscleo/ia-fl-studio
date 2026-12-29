"""
scripts/desinstalar.py
Remove os scripts do fl_agent_music instalados na pasta do usuario do FL Studio 2026.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from fl_agent_music.config import detect_fl_settings_dir  # noqa: E402


def main() -> int:
    settings_dir = detect_fl_settings_dir()
    if settings_dir is None:
        print("Pasta de configuracoes do FL Studio nao encontrada.")
        return 1

    hw_dest_dir = settings_dir / "Hardware" / "fl_agent_music"
    pr_dest_file = settings_dir / "Piano roll scripts" / "fl_agent_music.pyscript"

    removed = False
    if hw_dest_dir.is_dir():
        shutil.rmtree(hw_dest_dir)
        print(f"Removido: {hw_dest_dir}")
        removed = True
    if pr_dest_file.is_file():
        pr_dest_file.unlink()
        print(f"Removido: {pr_dest_file}")
        removed = True

    if not removed:
        print("Nenhum script do fl_agent_music estava instalado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
