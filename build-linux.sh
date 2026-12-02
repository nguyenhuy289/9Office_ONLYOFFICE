#!/usr/bin/env bash
# Build 9Office tren Ubuntu 20.04/22.04 x64 (ban chay thu, khong dong goi .deb).
# Can: git, python3, sudo (automate.py cua ONLYOFFICE se tu cai goi apt, Qt 5.9.9, sysroot).
# O dia >= 60 GB. Ket qua: work/build_tools/out/linux_64/onlyoffice/desktopeditors/DesktopEditors
set -euo pipefail
cd "$(dirname "$0")"
python3 scripts/build.py --steps "${1:-fetch,brand,make}"
