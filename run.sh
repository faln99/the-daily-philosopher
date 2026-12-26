#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -f .env ]; then
  echo "File .env belum ada. Salin .env.example menjadi .env lalu isi konfigurasi."
  exit 1
fi
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
waitress-serve --listen=127.0.0.1:5000 run:app
