#!/bin/bash
# Doble clic o:  bash iniciar_mac_linux.sh
cd "$(dirname "$0")"
if ! command -v pdftoppm >/dev/null 2>&1; then
  echo "Falta poppler (pdftoppm)."
  echo "  Mac:   brew install poppler"
  echo "  Linux: sudo apt install poppler-utils"
  exit 1
fi
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt
python app.py
