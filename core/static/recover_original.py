"""Recover original game files with complete PFSC decompression and hash them."""
from pathlib import Path
import subprocess, json
ROOT=Path(__file__).resolve().parents[1]
assert not any((ROOT/'staging/stock-update').glob('*.recovered')),'Review an interrupted recovery first'
subprocess.run(['wsl','-d',__import__('os').environ.get('RB4DX_WSL_DISTRO','Ubuntu'),'--cd',str(ROOT),'--exec','dotnet','bin/pkgtool/PkgTool.Local.dll',
    'pkg_recovergame',json.loads((ROOT/'config.json').read_text())['update_linux'],
    'staging/stock-update','static/original-game-recovery.json'],check=True)
