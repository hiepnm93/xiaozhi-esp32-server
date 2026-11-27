#!/usr/bin/env bash
# Native (no Docker) setup for macOS Apple Silicon. Idempotent.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=/opt/homebrew/bin/python3.12
brew list opus >/dev/null 2>&1 || brew install opus
brew list ffmpeg >/dev/null 2>&1 || brew install ffmpeg
mkdir -p data tmp
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
# vosk==0.3.45 has no macOS arm64 wheel; the vosk ASR provider is unused on this branch.
grep -v '^vosk' requirements.txt > tmp/requirements-mac.txt
.venv/bin/pip install -q -r tmp/requirements-mac.txt -r requirements-vi.txt
echo "setup ok"
