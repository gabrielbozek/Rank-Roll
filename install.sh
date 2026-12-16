#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
static_ffmpeg -version
for tool in ffmpeg ffprobe; do
    binary=$(realpath .venv/lib/python*/site-packages/static_ffmpeg/bin/linux/"$tool")
    test -x "$binary"
    if [[ ! -e .venv/bin/$tool ]]; then ln -s "$binary" ".venv/bin/$tool"; fi
    "$tool" -version | head -1
done
