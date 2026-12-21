# แทร็ก A · GPU runbook (P5)

เครื่องเช่า: `hw-76a-vul8gd` · nonce `vul8gdtpa6yj` · examinee `76a` · ทำคำสั่งตาม phase ด้านล่างในเครื่องเช่า (Ubuntu, 2 GPU)

```bash
# setup
export STUDENT_TAG=hw-76a-vul8gd NONCE=vul8gdtpa6yj EXAMINEE=76a
mkdir -p /root/hw/{app,results/{train,quality,serving,dashboard},logs/serving}
cd /root/hw
bash app/ai/setup_remote.sh
# copy workspace app/ ไป /root/hw/app ก่อนเริ่ม
export RESULTS_DIR=/root/hw/results/train DATA_DIR=/root/hw/app/ai/train/dataset
export ROBOFLOW_API_KEY='<set securely in shell environment>'
python /root/hw/app/ai/train/prepare.py

# train
export EPOCHS=50 BATCH_SIZE=16 LEARNING_RATE=0.01
python /root/hw/app/ai/train/train.py

# serve: key include exists on rented host only
export AI_API_KEY='<set securely in shell environment>'
printf 'if ($http_authorization != "Bearer %s") { return 401; }\n' "$AI_API_KEY" | sudo tee /etc/nginx/hw_key.conf >/dev/null
sudo cp /root/hw/app/ai/serve/nginx.conf /etc/nginx/nginx.conf
sudo nginx -t && sudo systemctl restart nginx
MODEL=best bash /root/hw/app/ai/serve/cluster.sh

# eval: choose threshold on trained validation before baseline
python /root/hw/app/ai/eval/run_eval.py /root/hw/results/train/split.json /root/hw/app/ai/train/dataset/valid/images /root/hw/results/quality/trained-val.jsonl --model trained --validation --token "$AI_API_KEY" --url http://127.0.0.1:8080/v1/detect
for f in /root/hw/logs/serving/server_*.pid; do [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null || true; done
MODEL=baseline bash /root/hw/app/ai/serve/cluster.sh
python /root/hw/app/ai/eval/run_eval.py /root/hw/results/train/split.json /root/hw/app/ai/train/dataset/valid/images /root/hw/results/quality/baseline-val.jsonl --model baseline --validation --threshold "$(python -c 'import json;print(json.load(open("/root/hw/results/train/train-config.json"))["conf_threshold"])')" --token "$AI_API_KEY" --url http://127.0.0.1:8080/v1/detect


for f in /root/hw/logs/serving/server_*.pid; do [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null || true; done
MODEL=best bash /root/hw/app/ai/serve/cluster.sh

# load + summarize
python /root/hw/app/ai/loadgen/loadgen.py --config c3 --images /root/hw/app/ai/train/dataset/valid/images --key "$AI_API_KEY" --output /root/hw/results/serving/loadgen_raw.jsonl
python /root/hw/app/ai/loadgen/summarize.py /root/hw/results/serving/loadgen_raw.jsonl --output /root/hw/results/serving/summary.json

# failover (90 seconds, GPU 1 process PIDs killed at second 30)
python /root/hw/app/ai/loadgen/run_failover.py --n-users 32 --output /root/hw/results/serving/failover_timeline.json

# teardown
sudo nginx -s stop || true
for f in /root/hw/logs/serving/server_*.pid; do [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null || true; done
sudo rm -f /etc/nginx/hw_key.conf
```

Keep `AI_API_KEY` and `ROBOFLOW_API_KEY` in the remote shell environment; never commit the NGINX include. The load ladder is 1,2,4,8,16,32,48,64,96,128,192,256; each level warms 10 seconds and measures 60 seconds.
