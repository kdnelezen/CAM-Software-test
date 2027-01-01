#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" -eq 0 ]]; then
  echo "Please run this uninstaller as your normal user, without sudo." >&2
  exit 1
fi

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
rm -rf -- "$DATA_HOME/cam-software-test"
rm -f -- "$DATA_HOME/applications/io.github.kdnelezen.CAMSoftware.desktop"
echo "CAM Software Test was removed. Your CAD and G-code files were not changed."
