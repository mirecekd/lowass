# scripts/make_shortcut.py
"""Windows only: puts a LOWASS shortcut with the icon on the desktop (starts the app without a console window).

  python scripts/make_shortcut.py                # desktop shortcut
  python scripts/make_shortcut.py --startup      # shortcut in the Startup folder: LOWASS starts at Windows sign-in
  python scripts/make_shortcut.py --no-startup   # remove that autostart again
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PS = r"""
$link = Join-Path ([Environment]::GetFolderPath($env:LOWASS_FOLDER)) 'LOWASS.lnk'
if ($env:LOWASS_REMOVE -eq '1') { Remove-Item -ErrorAction SilentlyContinue $link; Write-Output "removed $link"; exit 0 }
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
$s.TargetPath = $env:LOWASS_PYW
$s.Arguments = '-m lowass'
$s.WorkingDirectory = $env:LOWASS_ROOT
$s.IconLocation = $env:LOWASS_ICON
$s.Description = 'LOWASS - live meeting assistant'
$s.Save()
Write-Output $link
"""


def main() -> int:
    if sys.platform != "win32":
        print("Windows only.", file=sys.stderr)
        return 2
    startup = "--startup" in sys.argv or "--no-startup" in sys.argv
    pyw = ROOT / ".venv" / "Scripts" / "pythonw.exe"
    if not pyw.is_file():
        print(f"{pyw} not found: run run.bat once first (it creates .venv).", file=sys.stderr)
        return 2
    env = {**__import__("os").environ, "LOWASS_PYW": str(pyw), "LOWASS_ROOT": str(ROOT),
           "LOWASS_ICON": str(ROOT / "assets" / "lowass.ico"),
           "LOWASS_FOLDER": "Startup" if startup else "Desktop", "LOWASS_REMOVE": "1" if "--no-startup" in sys.argv else "0"}
    done = subprocess.run(["powershell", "-NoProfile", "-Command", PS], env=env, capture_output=True, text=True, check=False)
    print(done.stdout.strip() or done.stderr.strip())
    return done.returncode


if __name__ == "__main__":
    raise SystemExit(main())
