#!/usr/bin/env bash
# remote load driver (c1 -> c2 -> c3); key arrives via env, never written to disk
set -u
export PATH=/root/hw/.venv/bin:$PATH
cd /root/hw
LOG=/root/hw/logs/load.log
say() { echo "$(date -u +%H:%M:%S) $*" >> "$LOG"; }
restart8101() {
  fuser -k -TERM 8101/tcp >/dev/null 2>&1; sleep 3
  CUDA_VISIBLE_DEVICES=0 MODEL=best MODEL_ROOT=/root/hw/results/train/weights MAX_BATCH=$1 setsid nohup python -m uvicorn server:app --app-dir /root/hw/app/ai/serve --host 127.0.0.1 --port 8101 > logs/serving/server_8101.log 2>&1 < /dev/null &
  echo $! > logs/serving/server_8101.pid
  sleep 10
  curl -s -m 60 -F "file=@hidden_eval/08d68ca2.jpg" http://127.0.0.1:8101/v1/detect -o /dev/null -w "warm8101 MAX_BATCH=$1 http=%{http_code}\n" >> "$LOG"
}
echo load > /root/hw/PHASE
say "PHASE load"
for cfg in c1 c2 c3; do
  case $cfg in
    c1) restart8101 1;  cp app/ai/serve/nginx_c1.conf /etc/nginx/nginx.conf ;;
    c2) restart8101 32; cp app/ai/serve/nginx_c2.conf /etc/nginx/nginx.conf ;;
    c3) cp app/ai/serve/nginx.conf /etc/nginx/nginx.conf ;;
  esac
  nginx -t >> "$LOG" 2>&1 && nginx -s reload
  nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader | sed "s/^/$cfg gpu /" >> "$LOG"
  say "START $cfg"
  python app/ai/loadgen/loadgen.py --config $cfg --images /root/hw/hidden_eval --key "$AI_API_KEY" --output /root/hw/results/serving/$cfg.jsonl >> "$LOG" 2>&1
  nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader | sed "s/^/$cfg gpu-after /" >> "$LOG"
  say "END $cfg"
done
python app/ai/loadgen/summarize.py results/serving/c1.jsonl --output results/serving/c1-summary.json >/dev/null 2>&1
python app/ai/loadgen/summarize.py results/serving/c2.jsonl --output results/serving/c2-summary.json >/dev/null 2>&1
python app/ai/loadgen/summarize.py results/serving/c3.jsonl --output results/serving/summary.json >/dev/null 2>&1
say "ALL DONE"
