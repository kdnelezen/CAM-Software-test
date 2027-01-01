#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "$0")" && pwd)"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/cam-software-test"

if [[ "$(uname -s)" != Linux ]] || ! command -v apt-get >/dev/null; then
  echo "This installer requires Linux Mint or another Ubuntu-based Linux distribution." >&2
  exit 1
fi
if [[ "$(id -u)" -eq 0 ]]; then
  echo "Please run this installer as your normal user, without sudo." >&2
  exit 1
fi

echo "Installing system prerequisites. You may be asked for your login password."
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-tk

echo "Installing CAM Software Test for your account..."
mkdir -p "$APP_DIR" "$DATA_HOME/applications"
python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/python" -m pip install --upgrade "$ROOT"
install -m 0644 "$ROOT/packaging/linux/icons/cam-software.svg" "$APP_DIR/icon.svg"

"$APP_DIR/venv/bin/python" - "$APP_DIR" "$DATA_HOME/applications" <<'PY'
import sys
from pathlib import Path

app_dir, applications = map(Path, sys.argv[1:])

def desktop_arg(path: Path) -> str:
    value = str(path).replace("%", "%%")
    for char in ('\\', '"', '`', '$'):
        value = value.replace(char, '\\' + char)
    return f'"{value}"'

desktop = applications / "io.github.kdnelezen.CAMSoftware.desktop"
desktop.write_text(
    "[Desktop Entry]\n"
    "Type=Application\n"
    "Name=CAM Software Test\n"
    "Comment=CAM toolpath test application\n"
    f"Exec={desktop_arg(app_dir / 'venv/bin/cam-desktop')}\n"
    f"Icon={app_dir / 'icon.svg'}\n"
    "Terminal=false\n"
    "Categories=Science;Engineering;\n",
    encoding="utf-8",
)
PY

echo
echo "Installation complete. Open 'CAM Software Test' from your application menu."
