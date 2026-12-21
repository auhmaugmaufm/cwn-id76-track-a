#!/usr/bin/env bash
set -euo pipefail
ROOT=${ROOT:-/root/hw}
mkdir -p "$ROOT/logs/serving"
for gpu in 0 1; do
  base=8100; [ "$gpu" = 1 ] && base=8200
  for i in 1 2 3 4; do
    port=$((base+i)); export CUDA_VISIBLE_DEVICES=$gpu MODEL=${MODEL:-best} MODEL_ROOT="$ROOT/results/train/weights"
    nohup setsid "${PYTHON:-/root/hw/.venv/bin/python}" -m uvicorn server:app --app-dir "$ROOT/app/ai/serve" --host 127.0.0.1 --port "$port" >"$ROOT/logs/serving/server_$port.log" 2>&1 &
    echo $! > "$ROOT/logs/serving/server_$port.pid"
  done
done
