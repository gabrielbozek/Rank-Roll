#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
source .venv/bin/activate
if [[ -z "${RR_MEDIA:-}" ]]; then
    python -c 'from rankroll.main import MEDIA; from rankroll.media import generate_demo; MEDIA.mkdir(parents=True, exist_ok=True); generate_demo(MEDIA)'
fi
exec python -m uvicorn rankroll.main:app --host 127.0.0.1 --port "${RR_PORT:-8765}"
