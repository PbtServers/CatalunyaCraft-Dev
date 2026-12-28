#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 - <<'PY'
import os,platform,sys
if sys.version_info<(3,11) or platform.system()!="Linux" or platform.machine()!="x86_64":
    sys.exit("Usa Linux x86_64 y Python 3.11 o posterior.")
from catalunya import ROOT,ZIP,binary
ZIP.mkdir(parents=True,exist_ok=True)
binary()
print("Arnis verificado. Datos en",ROOT)
PY
python3 pruebas.py >/dev/null
