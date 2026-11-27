#!/usr/bin/env bash
# Start LM Studio (server + model) then the XiaoZhi server. Used by launchd.
set -uo pipefail
cd "$(dirname "$0")/../.."
LMS="$HOME/.lmstudio/bin/lms"
MODEL="${XIAOZHI_LMS_MODEL:-gemma-4-e4b-it}"

"$LMS" server start >/dev/null 2>&1 || true
if ! "$LMS" ps 2>/dev/null | grep -q "$MODEL"; then
  "$LMS" load "$MODEL" --yes --identifier "$MODEL" >/dev/null 2>&1 || echo "warn: lms load $MODEL failed"
fi
for _ in $(seq 1 60); do
  curl -fs http://127.0.0.1:1234/v1/models | grep -q "$MODEL" && break
  sleep 2
done
curl -fs http://127.0.0.1:1234/v1/models | grep -q "$MODEL" || echo "warn: LM Studio model $MODEL not ready; server starts anyway"

export HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-0}"
exec .venv/bin/python app.py
