# Track A · GPU runbook · P5

ทำตามลำดับนี้ตั้งแต่ 0 ถึง 9 ใช้เครื่องเช่าต่อเนื่องหนึ่งครั้ง ห้ามเขียนหรือแก้โค้ดบนเครื่องเช่า

ค่าคงที่ของรอบนี้: Vast label `hw-76a-vul8gd` · tag `hw-76a-vul8gd` · nonce `vul8gdtpa6yj` · examinee `76a` · repo `https://github.com/auhmaugmaufm/cwn-id76-track-a` · worktree หลักฐาน `evidence-live` อยู่ที่ `../../ev-a` · SSH key `~/.ssh/cwn76` · image `pytorch/pytorch:2.5.1-cuda12.4-cudnn9-runtime` · 2× RTX 3090 · ราคาไม่เกิน $0.35/ชม. · disk 25 GB.

เพดาน Track A คือ $1.00 ต่อเครื่องและเงินสำรอง $0.50 ห้ามใช้เงินสำรอง เวลาเช่าสูงสุด 2.5 ชม. เตือนผู้ใช้เมื่อค่าใช้จ่ายสะสมถึง $0.70. ตรวจ credit ทุกครั้งที่เปลี่ยน phase และบันทึกค่าใช้จ่าย/เวลาจริงใน `../../scratch/cost.md`. เครื่องหยุดคิดค่า GPU เมื่อ destroy เท่านั้น; stop ยังคิดค่า disk.

## เตรียมก่อนเช่า

ก่อนเริ่ม P5 ต้องผ่าน P4 ข้อ 7 (ซ้อม train บน CPU/MPS) และตรวจว่า yolo1 ใช้ไปไม่เกิน 40% และ credit พร้อมใช้ เตรียมคำสั่งทั้งหมดก่อนสร้าง instance. ใช้ token/key ผ่าน environment ของ shell เท่านั้น; ห้ามใส่ค่าจริงในไฟล์หรือ command history.

## 0 · หา offer และขออนุมัติก่อน create

### HOST · phase 0

```bash
# HOST · phase 0 · จากโฟลเดอร์ hw
export VASTAI=/Users/supitchak/Library/Python/3.12/bin/vastai
"$VASTAI" search offers 'num_gpus=2 gpu_name=RTX_3090 gpu_ram>=24 reliability>=0.98 verified=true rentable=true direct_port_count>=1 dph_total<=0.35 inet_down>=300 inet_down_cost<=0.01' --storage 25 -o dph_total
"$VASTAI" show user --raw
```

เลือก offer ที่ถูกที่สุดและตรงเงื่อนไข. ก่อนสร้าง ให้แจ้งผู้ใช้ offer id, รุ่น GPU, dph_total, disk 25 GB, download อย่างน้อย 300 Mbps, ค่าเน็ตประมาณ 2 GB ตาม `inet_down_cost`, เวลาคาดหมาย, ค่าใช้จ่ายคาดหมายและเพดาน $1.00 พร้อมขออนุมัติ. **รอคำว่า “ตกลง” ก่อนทำ phase 1**. ระหว่างรอห้ามสร้างเครื่อง เพราะเครื่องที่เปิดทิ้งไว้คิดเงิน.

หลังได้รับอนุมัติ เปิดตัวจับเวลาเตือนบน Mac ก่อนสร้าง instance:

```bash
# HOST · phase 0 · Terminal แยกสำหรับเตือน 90 นาที
( sleep 5400; osascript -e 'display notification "Vast: ครบ 1.5 ชม. ตรวจค่าใช้จ่าย" with title "CWN76"' ) &
```

## เตรียม upload bundle ใน HOST ก่อนเช่า

สร้าง tarball ก้อนเดียวจากโค้ด `app/ai` `app/dashboard` และชุดลับ 36 JPG พร้อม `manifest.csv`; ไฟล์ recorder ส่งแยกด้วย scp และต้องตรวจ hash ก่อนรัน. อย่าส่งชุดลับไปที่อื่น. คำสั่งนี้สมมติว่า shell อยู่ที่ `/Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw` และ source ชุดลับอยู่ตาม path ด้านล่าง.

```bash
# HOST · phase 0 · เตรียม bundle ก่อน create
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
mkdir -p ../../scratch
tar --exclude=__pycache__ --exclude='*.pyc' --exclude=.pytest_cache -czf ../../scratch/upload-a.tar.gz app/ai app/dashboard -C /Users/supitchak/Works/Workshop/cwn-id76/scratch/p09 hidden_eval
test -s ../../scratch/upload-a.tar.gz
test "$(find /Users/supitchak/Works/Workshop/cwn-id76/scratch/p09/hidden_eval -maxdepth 1 -type f -name '*.jpg' | wc -l | tr -d ' ')" = 36
test -f /Users/supitchak/Works/Workshop/cwn-id76/scratch/p09/hidden_eval/manifest.csv
shasum -a 256 /Users/supitchak/Works/Workshop/Teching_CWN_DEC2026/05_Final_Homework/t0_kit/recorder.py
```

ยืนยัน hash recorder ว่าเป็น `954d3c36115e00a9f0d90f5f1024283e3d6addc6126e3ac0ead50517545d4f3a`. หาก source path ไม่อยู่บน host ที่กำลังรันคำสั่ง ให้หยุดก่อนเช่าและเตรียมไฟล์จาก host จริงให้ครบ.

## 1 · Create instance และเก็บ start JSON

### HOST · phase 1

```bash
# HOST · phase 1 · ใส่ offer id ที่อนุมัติแล้วใน environment
export VASTAI=/Users/supitchak/Library/Python/3.12/bin/vastai
export OFFER_ID
"$VASTAI" create instance "$OFFER_ID" --image pytorch/pytorch:2.5.1-cuda12.4-cudnn9-runtime --disk 25 --ssh --direct --label hw-76a-vul8gd
```

จาก output กำหนดค่า `INSTANCE_ID` ใน shell host และตรวจสถานะทุกนาทีไม่เกิน 10 นาที. ถ้าไม่เป็น `running` ภายใน 10 นาที ให้ destroy ทันที, เพิ่มแถวใน `../../scratch/cost.md` แล้วกลับไป phase 0 หา offer ใหม่. ห้ามใช้ image `vastai/pytorch`.

```bash
# HOST · phase 1 · รันเมื่อ instance พร้อม; ใส่ instance id จาก create output
export VASTAI=/Users/supitchak/Library/Python/3.12/bin/vastai
export INSTANCE_ID
mkdir -p ../../scratch
"$VASTAI" show instance "$INSTANCE_ID" --raw > ../../scratch/start_raw.json
python3 -c 'import json; p="../../scratch/start_raw.json"; d=json.load(open(p)); [d.pop(k,None) for k in ("extra_env","jupyter_token","onstart","ssh_key")]; json.dump(d,open("../../scratch/vast_instance_start.json","w"),indent=1)'
"$VASTAI" show user --raw
```

## 2 · Setup

REMOTE ใช้ root โดยตรง; ห้าม `sudo`. Set host connection variables in the host shell and use the same values in each host command. `PORT` is the SSH port printed by Vast Direct Port mapping; `IP` is the instance IP.

```bash
# HOST · phase 2 · ตั้งการเชื่อมต่อ
export IP PORT INSTANCE_ID
ssh -i ~/.ssh/cwn76 -p "$PORT" "root@$IP" 'python3 -c "import torch; print(torch.cuda.is_available(), torch.cuda.device_count())"'
```

ผลต้องเป็น `True 2`. หากไม่ใช่ ให้แก้ปัญหาได้ไม่เกิน 15 นาที; ถ้าแก้ไม่ได้ให้ถามผู้ใช้ว่าจะดำเนินการต่อ ข้าม phase หรือ teardown แล้ว destroy.

### REMOTE · phase 2

```bash
# REMOTE · phase 2 · เชื่อม SSH ด้วยคำสั่งจาก HOST แล้วรันใน shell root
mkdir -p ~/hw/{app,results/{train,quality,serving,dashboard},logs/serving}
echo setup > ~/hw/PHASE
export GH_EVIDENCE_TOKEN
git clone --branch evidence-live --single-branch "https://x-access-token:${GH_EVIDENCE_TOKEN}@github.com/auhmaugmaufm/cwn-id76-track-a.git" ~/evidence
unset GH_EVIDENCE_TOKEN
```

ป้อน `GH_EVIDENCE_TOKEN` ใน shell เท่านั้น; อย่าใส่ token จริงใน runbook. เมื่อ clone เสร็จให้แน่ใจว่า shell ไม่มี token ที่พิมพ์ค้างอยู่.

### HOST · phase 2 · scp recorder และ JSON start

```bash
# HOST · phase 2 · scp ไฟล์ที่ยืนยัน hash แล้วและ JSON ที่กรอง secret แล้ว
scp -i ~/.ssh/cwn76 -P "$PORT" /Users/supitchak/Works/Workshop/Teching_CWN_DEC2026/05_Final_Homework/t0_kit/recorder.py "root@$IP:~/recorder.py"
scp -i ~/.ssh/cwn76 -P "$PORT" ../../scratch/vast_instance_start.json "root@$IP:~/vast_instance_start.json"
scp -i ~/.ssh/cwn76 -P "$PORT" ../../scratch/upload-a.tar.gz "root@$IP:~/upload-a.tar.gz"
```

### REMOTE · phase 2 · verify, recorder, upload และ prepare

```bash
# REMOTE · phase 2 · ตรวจ hash, instance id, แตก bundle และเตรียม dataset
echo '954d3c36115e00a9f0d90f5f1024283e3d6addc6126e3ac0ead50517545d4f3a  /root/recorder.py' | sha256sum -c -
export INSTANCE_ID="$(python3 -c 'import json; d=json.load(open("/root/vast_instance_start.json")); print(d.get("id",d.get("instance_id")))')"
test "$INSTANCE_ID" != None
cp ~/vast_instance_start.json ~/evidence/evidence/live/vast_instance_start.json
mkdir -p ~/hw/results
nohup python3 ~/recorder.py --nonce vul8gdtpa6yj --examinee 76a --repo ~/evidence --watch ~/hw/results --phase-file ~/hw/PHASE > ~/recorder.log 2>&1 &
sleep 2
if grep -qi 'instance_id.*None' <(head -1 ~/recorder.log); then
  kill "$!" 2>/dev/null || true
  nohup python3 ~/recorder.py --nonce vul8gdtpa6yj --examinee 76a --repo ~/evidence --watch ~/hw/results --phase-file ~/hw/PHASE --instance-id "$INSTANCE_ID" > ~/recorder.log 2>&1 &
  sleep 2
fi
head -1 ~/recorder.log
tar -xzf ~/upload-a.tar.gz -C ~/hw
test -d ~/hw/hidden_eval && test -f ~/hw/hidden_eval/manifest.csv
test "$(find ~/hw/hidden_eval -maxdepth 1 -type f -name '*.jpg' | wc -l | tr -d ' ')" = 36
cd ~/hw
bash app/ai/setup_remote.sh
export RESULTS_DIR=/root/hw/results/train DATA_DIR=/root/hw/app/ai/train/dataset
export ROBOFLOW_API_KEY
/root/hw/.venv/bin/python /root/hw/app/ai/train/prepare.py
```

`setup_remote.sh` ติดตั้ง `roboflow` และ `matplotlib` ให้แล้ว (ไม่ต้อง pip เพิ่ม). ป้อน `ROBOFLOW_API_KEY` ใน shell เท่านั้น. `prepare.py` ดาวน์โหลด BCCD ผ่าน Roboflow หาก `data.yaml` ยังไม่มี และตรวจจำนวน train 255 / val 73; ผล `split.json`, `data.yaml`, `DATA-CARD.md` ต้องอยู่ใน `~/hw/results/train/`. ตรวจว่า setup จบก่อนเริ่ม train. หากใช้เวลาแก้ error ที่แก้ไม่ได้ครบ 15 นาที ให้ถามผู้ใช้ตามมาตรการ 8.1b.

### REMOTE · phase 2 · เปิด dashboard agent

`setup_remote.sh` ติดตั้ง `fastapi` และ `uvicorn` ให้แล้ว (ไม่ต้อง `uv pip` เพิ่ม). agent ฟังเฉพาะ 127.0.0.1:9000 และ HOST เข้าถึงผ่าน SSH tunnel.

```bash
# REMOTE · phase 2 · เปิด agent หลัง setup เสร็จ (cwd ~/hw) แล้วตรวจ /meta
cd ~/hw
nohup /root/hw/.venv/bin/python -m uvicorn app.dashboard.agent:app --host 127.0.0.1 --port 9000 > ~/hw/logs/agent.log 2>&1 &
sleep 3
curl -s 127.0.0.1:9000/meta
```

### HOST · phase 2 · tunnel, vast_shot และ host_server

เปิดหลัง agent ขึ้นแล้ว และก่อนเริ่ม capture. `vast_shot.py` ต้องมี Playwright storage state ของ Vast (ค่าเริ่มต้น `~/cwn-secrets/vast_state.json`) และบันทึก `~/vast-shots-a/vast.jpg`; `host_server.py` เสิร์ฟ `index.html` และ `/vast.jpg` ที่พอร์ต 9001 แล้วหน้าเว็บอ่านข้อมูล agent ผ่าน `http://127.0.0.1:19000`.

```bash
# HOST · phase 2 · Terminal 1: SSH tunnel ค้างไว้ (19000→agent 9000, 18080→NGINX 8080)
ssh -i ~/.ssh/cwn76 -N -L 19000:127.0.0.1:9000 -L 18080:127.0.0.1:8080 -p "$PORT" "root@$IP" &
```

```bash
# HOST · phase 2 · Terminal 2: ถ่ายภาพหน้า Vast Instances เป็นระยะ (ค้างไว้)
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
python3 app/dashboard/vast_shot.py --state ~/cwn-secrets/vast_state.json --vast-dir ~/vast-shots-a --interval 60
```

```bash
# HOST · phase 2 · Terminal 3: เปิด dashboard บนพอร์ต 9001 (ค้างไว้)
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
python3 app/dashboard/host_server.py --vast-dir ~/vast-shots-a --port 9001
```

```bash
# HOST · phase 2 · ตรวจ tunnel และ dashboard ก่อนเริ่ม capture
curl -s http://127.0.0.1:19000/meta
curl -sI http://127.0.0.1:9001/ | head -1
open http://127.0.0.1:9001/
```

ต้องเห็นข้อมูลบนหน้า dashboard (GPU/meta ไม่ใช่ข้อความ error) ก่อนเริ่ม capture ใน phase 3.

### HOST · phase 2 · credit checkpoint

```bash
# HOST · phase 2 · ตรวจ credit และจดค่าใช้จ่าย/เวลาสะสม
"$VASTAI" show user --raw
```

## 3 · Train (K5)

เป้าหมาย A ไม่เกิน 25 นาที; ห้าม train ซ้ำ. คำสั่ง train ไม่มี CLI flags: ตั้งค่าผ่าน environment `EPOCHS`, `BATCH_SIZE`, `LEARNING_RATE`, `RESULTS_DIR`, `STUDENT_TAG`.

```bash
# REMOTE · phase 3 · สั่ง phase train ก่อนเริ่ม capture
echo train > ~/hw/PHASE
```

```bash
# HOST · phase 3 · Terminal สำหรับ dashboard capture บนเครื่องเรา; DASHBOARD_URL ต้องเป็น dashboard ที่เปิดอยู่บน host
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
export DASHBOARD_URL=http://127.0.0.1:9001/
python3 app/dashboard/capture.py --prefix train --url "$DASHBOARD_URL" --out-dir /Users/supitchak/Works/Workshop/cwn-id76/scratch/frames-a/train-frames --remote "root@$IP" --port "$PORT" --identity ~/.ssh/cwn76 --interval 20
```

`--prefix` รับ `train|eval|serve` และตั้งชื่อไฟล์เป็น `<prefix>_NNNN.jpg` (ตรงกับ `train_%04d.jpg` ที่ ffmpeg ใช้ใน phase 8); เลขเฟรมต่อจากเลขสูงสุดที่มีใน `--out-dir`. `--remote` ส่งแต่ละเฟรมขึ้น `~/evidence/evidence/live/timelapse/frames` (ค่าเริ่มต้นของ `--remote-dir`) ด้วย scp ใน thread แยก. ใช้ `--duration <วินาที>` ถ้าอยากให้หยุดเอง.

รันบล็อกนี้ใน remote shell อีกหน้าต่าง แล้วกลับไปดู log และผลลัพธ์:

```bash
# REMOTE · phase 3 · train ครั้งเดียว
export RESULTS_DIR=/root/hw/results/train STUDENT_TAG=hw-76a-vul8gd EPOCHS=50 BATCH_SIZE=16 LEARNING_RATE=0.01
/root/hw/.venv/bin/python /root/hw/app/ai/train/train.py
test -s ~/hw/results/train/weights/best.pt
test -s ~/hw/results/train/weights/baseline.pt
test -s ~/hw/results/train/train-log.csv
test -s ~/hw/results/train/val-log.csv
test -s ~/hw/results/train/train-config.json
```

หลัง train จบ (ยังอยู่ phase train) สร้างกราฟและ model card จาก log:

```bash
# REMOTE · phase 3 · สร้าง curves.png และ model-card.json
export RESULTS_DIR=/root/hw/results/train
/root/hw/.venv/bin/python /root/hw/app/ai/train/make_train_artifacts.py
test -s ~/hw/results/train/curves.png
test -s ~/hw/results/train/model-card.json
```

รอให้ weights และ CSV เขียนเสร็จครบก่อนหยุด capture. ตรวจว่า `train-log.csv` ทุก `ts_utc` อยู่ในช่วง PHASE=train และก่อนเปลี่ยน PHASE เป็น eval; ตรวจ push ของ recorder ทุก 10 นาที (ช่องว่างไม่เกิน 15 นาที), ภาพไม่เกิน 150 KB และภาพขึ้น remote ภายใน 60 วินาที.

```bash
# HOST · phase 3 · หยุด capture ด้วย Ctrl-C ใน terminal capture หลังตรวจไฟล์ครบ
# REMOTE · phase 3 · เปลี่ยน phase หลัง capture หยุดแล้ว
echo eval > ~/hw/PHASE
```

### HOST · phase 3 · credit checkpoint

```bash
# HOST · phase 3 · ตรวจ credit และบันทึกยอดสะสม
"$VASTAI" show user --raw
```

## 4 · Eval และเลือก threshold จาก validation เท่านั้น

เริ่ม eval capture หลัง phase เปลี่ยนเป็น eval. เปิด c3 ทั้ง 2 GPU ด้วย `cluster.sh`; สคริปต์เปิด 4 worker บน GPU 0 (8101–8104) และ 4 worker บน GPU 1 (8201–8204). ตั้ง key ใน remote shell และสร้าง NGINX auth include โดย root.

```bash
# REMOTE · phase 4 · (capture eval เปิดใน HOST ก่อน ดูบล็อกถัดไป) ตั้ง key และเปิด NGINX + cluster
export AI_API_KEY
printf 'if ($http_authorization != "Bearer %s") { return 401; }\n' "$AI_API_KEY" > /etc/nginx/hw_key.conf
chmod 600 /etc/nginx/hw_key.conf
cp ~/hw/app/ai/serve/nginx.conf /etc/nginx/nginx.conf
nginx -t
nginx
cd ~/hw/app/ai/serve
MODEL=best bash ~/hw/app/ai/serve/cluster.sh
```

```bash
# HOST · phase 4 · Terminal capture สำหรับ phase eval; เปิดหลัง PHASE=eval ก่อนยิงคำขอ
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
python3 app/dashboard/capture.py --prefix eval --url "$DASHBOARD_URL" --out-dir /Users/supitchak/Works/Workshop/cwn-id76/scratch/frames-a/eval-frames --remote "root@$IP" --port "$PORT" --identity ~/.ssh/cwn76 --interval 20
```

NGINX เขียน error log ที่ `~/hw/results/serving/nginx_error.log` (ระดับ warn; กำหนดใน `nginx.conf`/`nginx_c1.conf`/`nginx_c2.conf`) คู่กับ `nginx_access.log`; โฟลเดอร์ถูกสร้างใน phase 2 แล้ว ต้องมีก่อนสั่ง `nginx`.

รอ health/worker logs ยืนยันว่า worker ทั้ง 8 เริ่มและโหลดโมเดลเสร็จก่อน eval. Validation ใช้ชุด val ใน BCCD; trained validation เลือก threshold และบันทึกลง `train-config.json`. จากนั้น baseline validation ใช้ threshold ที่เลือกไว้นี้.

```bash
# REMOTE · phase 4 · validation trained แล้ว baseline; concurrency ภายใน run_eval.py คือ 4
export AI_API_KEY RESULTS_DIR=/root/hw/results/train DATA_DIR=/root/hw/app/ai/train/dataset
VENV=/root/hw/.venv/bin/python
$VENV ~/hw/app/ai/eval/run_eval.py ~/hw/results/train/split.json ~/hw/app/ai/train/dataset/valid/images ~/hw/results/quality/trained-val.jsonl --model trained --validation --token "$AI_API_KEY" --url http://127.0.0.1:8080/v1/detect
$VENV ~/hw/app/ai/eval/run_eval.py ~/hw/results/train/split.json ~/hw/app/ai/train/dataset/valid/images ~/hw/results/quality/baseline-val.jsonl --model baseline --threshold "$(python3 -c 'import json; print(json.load(open("/root/hw/results/train/train-config.json"))["conf_threshold"])')" --validation --token "$AI_API_KEY" --url http://127.0.0.1:8080/v1/detect
$VENV ~/hw/app/ai/eval/score_val.py ~/hw/results/quality/trained-val.jsonl
$VENV ~/hw/app/ai/eval/score_val.py ~/hw/results/quality/baseline-val.jsonl
```

ชุดลับต้องใช้ `~/hw/hidden_eval/manifest.csv` และ `~/hw/hidden_eval` เท่านั้น ไม่ใช้ validation images. `run_eval.py` concurrency คงที่ 4 ตามโค้ดจริง. รัน baseline ก่อน trained; output ต้องเป็น `baseline_predictions.jsonl` และ `predictions.jsonl`.

```bash
# REMOTE · phase 4 · hidden eval 36 ภาพที่ concurrency 4
export AI_API_KEY
VENV=/root/hw/.venv/bin/python
$VENV ~/hw/app/ai/eval/run_eval.py ~/hw/hidden_eval/manifest.csv ~/hw/hidden_eval ~/hw/results/quality/baseline_predictions.jsonl --model baseline --threshold "$(python3 -c 'import json; print(json.load(open("/root/hw/results/train/train-config.json"))["conf_threshold"])')" --token "$AI_API_KEY" --url http://127.0.0.1:8080/v1/detect
$VENV ~/hw/app/ai/eval/run_eval.py ~/hw/hidden_eval/manifest.csv ~/hw/hidden_eval ~/hw/results/quality/predictions.jsonl --model trained --threshold "$(python3 -c 'import json; print(json.load(open("/root/hw/results/train/train-config.json"))["conf_threshold"])')" --token "$AI_API_KEY" --url http://127.0.0.1:8080/v1/detect
test "$(wc -l < ~/hw/results/quality/baseline_predictions.jsonl | tr -d ' ')" = 36
test "$(wc -l < ~/hw/results/quality/predictions.jsonl | tr -d ' ')" = 36
python3 -c 'import json; from pathlib import Path; files=[Path("/root/hw/results/quality/baseline_predictions.jsonl"),Path("/root/hw/results/quality/predictions.jsonl")]; [(lambda rows: (_ for _ in ()).throw(SystemExit(f"bad count/duplicate ids in {p}")) if len(rows)!=36 or len({r["id"] for r in rows})!=36 else None)([json.loads(x) for x in p.read_text().splitlines() if x.strip()]) for p in files]'
```

ยืนยัน ID ใน JSONL ว่าครบ 36 และไม่ซ้ำจริง (ตรวจ field `id`; คำสั่ง `cut` เป็น sanity check เท่านั้น). ตรวจทุก request_id มีใน `~/hw/results/serving/nginx_access.log` และแต่ละกลุ่ม GPU มีงานอย่างน้อย 20%. ถ้าคุณภาพไม่ถึงเกณฑ์ ห้าม train ใหม่; บันทึกผลจริงและดำเนินต่อ.

หยุด capture eval หลังไฟล์ eval ครบ และก่อนสั่ง phase serve.

### HOST · phase 4 · credit checkpoint

```bash
# HOST · phase 4 · ตรวจ credit และบันทึกยอดสะสม
"$VASTAI" show user --raw
```

## 5 · Serve เว็บผ่าน GPU (C1)

```bash
# REMOTE · phase 5 · เปลี่ยน phase
echo serve > ~/hw/PHASE
```

```bash
# HOST · phase 5 · Terminal capture ช่วง serve (หยุดด้วย Ctrl-C ก่อนเปลี่ยน PHASE=teardown)
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
python3 app/dashboard/capture.py --prefix serve --url "$DASHBOARD_URL" --out-dir /Users/supitchak/Works/Workshop/cwn-id76/scratch/frames-a/serve-frames --remote "root@$IP" --port "$PORT" --identity ~/.ssh/cwn76 --interval 20
```

SSH tunnel (18080 และ 19000) เปิดค้างไว้แล้วตั้งแต่ phase 2; ไม่ต้องเปิดซ้ำ.

ตั้งค่า `.env` ของเว็บบน host โดย export key ที่มีอยู่ใน shell เท่านั้น จากนั้นเปิดเว็บ.

```bash
# HOST · phase 5 · ตั้ง env เว็บและเปิด compose; AI_API_KEY ต้อง export จาก shell ก่อน
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw/app
export AI_API_KEY VAST_INSTANCE_ID="$INSTANCE_ID"
printf '\nAI_MODE=gpu\nAI_BASE_URL=http://host.docker.internal:18080\nAI_API_KEY=%s\nVAST_INSTANCE_ID=%s\n' "$AI_API_KEY" "$VAST_INSTANCE_ID" >> .env
docker compose up -d web
```

ส่ง 10 รายการแรกของ ORDER เป็นชุดเดียวด้วย `web_batch.py` (เว็บที่ `http://127.0.0.1:3430` เป็นค่าเริ่มต้นของ `--base-url`). ORDER คือ manifest เรียงตาม sha256(`nonce:id`) (nonce `vul8gdtpa6yj` เป็นค่าเริ่มต้น); `--offset` เริ่มที่ 0 และ `--count` ต้องระบุ. สคริปต์ login เป็น `staff1`, ส่ง multipart ครั้งเดียว (ชุดละไม่เกิน 30) แล้วรอจน `/results` ขึ้นสถานะ OK/WARN/ALERT/INVALID/ERROR ครบ. รหัสผ่านอ่านจาก environment `WEB_PASSWORD` เท่านั้น (ห้ามใส่ในไฟล์).

เริ่มอัด `gpu-e2e.gif` ก่อน (record_gif เปิดหน้า `/telemetry` ที่ต้อง login จึงต้องมี Playwright storage state ผ่าน `--state`; ไฟล์ต้องเป็น `.gif` และไม่เกิน 3 MB):

```bash
# HOST · phase 5 · Terminal A: อัด gpu-e2e.gif ระหว่างส่งชุด 10 รายการ
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
export WEB_STATE=/path/to/storage-state.json
python3 app/dashboard/record_gif.py --url http://127.0.0.1:3430/telemetry --seconds 45 --out evidence/gif/gpu-e2e.gif --width 960 --state "$WEB_STATE"
```

```bash
# HOST · phase 5 · Terminal B: ส่ง 10 รายการแรกเป็นชุดเดียว แล้วสร้าง E2E.md จาก /results
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
export WEB_PASSWORD
HIDDEN=/Users/supitchak/Works/Workshop/cwn-id76/scratch/p09/hidden_eval
python3 app/ai/loadgen/web_batch.py --images "$HIDDEN" --manifest "$HIDDEN/manifest.csv" --count 10 --offset 0
python3 app/ai/loadgen/e2e_report.py --out results/deploy/E2E.md
cat results/deploy/E2E.md
```

`e2e_report.py` login เป็น `reviewer1` (ใช้ `WEB_PASSWORD` เดียวกัน) แล้วอ่านแถว `data-testid="result-row"` จาก `/results` เขียนตาราง `item | request_id | x_upstream | attempts | status` ลง `--out` (ค่าเริ่มต้น `results/deploy/E2E.md`). ถ้าหน้า results ขาด field หรือมีแถวไม่มี request_id/upstream มันจะหยุดด้วยข้อความ `CONFLICT:`; ให้รายงานและห้ามเดา. อย่าลง token/key ใน E2E.md.

ตรวจว่า 10 แถวมีทั้งสองกลุ่ม GPU (พอร์ต 81xx = GPU 0, 82xx = GPU 1) และทั้ง 10 request_id อยู่ใน access log:

```bash
# HOST · phase 5 · ตรวจกลุ่ม upstream และ request_id ใน access log บน remote
grep -c ':81[0-9][0-9]' results/deploy/E2E.md
grep -c ':82[0-9][0-9]' results/deploy/E2E.md
for id in $(awk -F'|' 'NR>2 {gsub(/ /,"",$3); print $3}' results/deploy/E2E.md); do
  ssh -i ~/.ssh/cwn76 -p "$PORT" "root@$IP" "grep -q '^$id|' ~/hw/results/serving/nginx_access.log" || echo "missing $id"
done
```

ถ้าทั้ง 10 ไปกลุ่มเดียว (หนึ่งในสองตัวนับเป็น 0) ให้รัน `web_batch.py ... --count 10 --offset 0` ซ้ำหนึ่งครั้ง, สร้าง E2E.md ใหม่ และบันทึกชุดที่มีทั้งสองกลุ่มพร้อมเหตุผลใน `results/deploy/E2E.md`. อัด `gpu-e2e.gif` ให้เห็น `build-stamp` และหน้า `/telemetry` แสดง upstream GPU ทั้ง 2 กลุ่ม up.

### HOST · phase 5 · credit checkpoint

```bash
# HOST · phase 5 · ตรวจ credit และบันทึกยอดสะสม
"$VASTAI" show user --raw
```

## 6 · Load c1 → c2 → c3

```bash
# REMOTE · phase 6 · เปลี่ยน phase และเตรียม process ครบสอง GPU
echo load > ~/hw/PHASE
```

ก่อน c1/c2 ต้องมี process/replica ของ GPU 1 เปิดค้างและโหลดโมเดลไว้ตลอด (K4); `cluster.sh` เปิด workers บนทั้งสอง GPU. c1, c2 และ c3 เปลี่ยน NGINX bằng `nginx -s reload`; ไม่ restart NGINX, ไม่ rotate log. ใช้ validation image folder เป็น load data เพราะชุดลับสงวนไว้เฉพาะ hidden eval. ตัวเลือก `--images` ต้องชี้ไป `~/hw/app/ai/train/dataset/valid/images`.

```bash
# REMOTE · phase 6 · รันแต่ละ config ตามลำดับ; รอแต่ละ loadgen จบก่อน reload ถัดไป
cp ~/hw/app/ai/serve/nginx_c1.conf /etc/nginx/nginx.conf
nginx -t && nginx -s reload
/root/hw/.venv/bin/python ~/hw/app/ai/loadgen/loadgen.py --config c1 --images ~/hw/hidden_eval --key "$AI_API_KEY" --output ~/hw/results/serving/c1.jsonl
cp ~/hw/app/ai/serve/nginx_c2.conf /etc/nginx/nginx.conf
nginx -t && nginx -s reload
/root/hw/.venv/bin/python ~/hw/app/ai/loadgen/loadgen.py --config c2 --images ~/hw/hidden_eval --key "$AI_API_KEY" --output ~/hw/results/serving/c2.jsonl
cp ~/hw/app/ai/serve/nginx.conf /etc/nginx/nginx.conf
nginx -t && nginx -s reload
/root/hw/.venv/bin/python ~/hw/app/ai/loadgen/loadgen.py --config c3 --images ~/hw/hidden_eval --key "$AI_API_KEY" --output ~/hw/results/serving/c3.jsonl
/root/hw/.venv/bin/python ~/hw/app/ai/loadgen/summarize.py ~/hw/results/serving/c1.jsonl --output ~/hw/results/serving/c1-summary.json
/root/hw/.venv/bin/python ~/hw/app/ai/loadgen/summarize.py ~/hw/results/serving/c2.jsonl --output ~/hw/results/serving/c2-summary.json
/root/hw/.venv/bin/python ~/hw/app/ai/loadgen/summarize.py ~/hw/results/serving/c3.jsonl --output ~/hw/results/serving/summary.json
```

ระหว่าง c1/c2 ตรวจ `nvidia-smi` ว่า GPU 1 ใช้ memory ≥ 500 MB; ตอน c3 ตรวจทั้งสอง GPU memory ≥ 500 MB และ util > 0. จด c1/c2/c3 capacity จาก `summary.json`. ระหว่าง c3 (สั่ง loadgen c3 บน remote แล้วทำสองขั้นนี้ทันที) อัด `gpu-load.gif` และส่งชุด 30 รายการต่อเนื่องผ่านเว็บให้ `/telemetry` counters ขยับ:

```bash
# HOST · phase 6 · Terminal A: อัด gpu-load.gif ระหว่าง c3
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
python3 app/dashboard/record_gif.py --url http://127.0.0.1:3430/telemetry --seconds 60 --out evidence/gif/gpu-load.gif --width 960 --state "$WEB_STATE"
```

```bash
# HOST · phase 6 · Terminal B: ส่ง 30 รายการแรกของ ORDER ต่อเนื่อง (web_batch ส่งเป็นชุดเดียว ชุดละ 30)
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
export WEB_PASSWORD
HIDDEN=/Users/supitchak/Works/Workshop/cwn-id76/scratch/p09/hidden_eval
python3 app/ai/loadgen/web_batch.py --images "$HIDDEN" --manifest "$HIDDEN/manifest.csv" --count 30 --offset 0
```

### HOST · phase 6 · credit checkpoint

```bash
# HOST · phase 6 · ตรวจ credit และบันทึกยอดสะสม
"$VASTAI" show user --raw
```

## 7 · Failover

คำนวณ `N_f = max(1, floor(capacity_c3 × 0.5))` จาก capacity c3 ใน `summary.json` แล้วใช้ค่านั้นเป็น `--n-users`. `run_failover.py` จะรัน 90 วินาทีและ kill ทุก compute PID ที่ nvidia-smi จัดให้ GPU 1 ด้วย SIGKILL ที่วินาที 30. ต้องให้มันทำงานต่อจนวินาที 90; อย่าเปิด GPU 1 กลับก่อนจบ.

```bash
# REMOTE · phase 7 · failover ใช้ชุดลับ (ORDER ตามโจทย์)
echo failover > ~/hw/PHASE
export AI_API_KEY
/root/hw/.venv/bin/python ~/hw/app/ai/loadgen/run_failover.py --n-users "$N_F" --images ~/hw/hidden_eval --key "$AI_API_KEY" --url http://127.0.0.1:8080/v1/detect --output ~/hw/results/serving/failover_timeline.json --raw-output ~/hw/results/serving/failover_raw.jsonl
nvidia-smi --query-gpu=index,memory.used --format=csv
```

ตั้ง `N_F` ใน shell จากผลคำนวณก่อนรัน. บันทึก `stop_utc` จาก timeline; ยืนยัน memory.used ของ GPU 1 ลดลงภายใน 15 วินาทีหลังหยุด. ตรวจ NGINX error log มี connect fail ของกลุ่ม 1 ภายใน 10 วินาที และ error ช่วงวินาที 40–90 เท่ากับ 0. อัด `gpu-failover.gif` ครอบคลุมวินาที 25–45 และเห็นกลุ่ม 1 down (ดูบล็อกอัดด้านล่าง). `run_failover.py` ไม่ตรวจ memory และ error rate ให้ จึงเป็นขั้นตรวจมือ (ดูบล็อกตรวจมือด้านล่าง). หาก PID บางตัวไม่ถูกเก็บโดย run_failover ให้ใช้คำสั่งด้านล่างภายในหน้าต่างเวลาเดียวกัน โดยเลือกเฉพาะ UUID ของ GPU index 1:

```bash
# HOST · phase 7 · อัด gpu-failover.gif: เริ่มสั่งเมื่อ run_failover ผ่านไปราว 22 วินาที (หน้าโหลดกินเวลาไม่กี่วินาที) ให้ครอบคลุมวินาที 25–45
cd /Users/supitchak/Works/Workshop/cwn-id76/cwn-id76-track-a/hw
python3 app/dashboard/record_gif.py --url http://127.0.0.1:3430/telemetry --seconds 25 --out evidence/gif/gpu-failover.gif --width 960 --state "$WEB_STATE"
```

```bash
# REMOTE · phase 7 · ขั้นตรวจมือหลัง failover (run_failover ไม่ตรวจ memory): memory.used ของ GPU 1 ต้องลดลงภายใน 15 วินาทีหลัง stop_utc
nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv
# connect fail ของกลุ่ม 1 ต้องอยู่ภายใน 10 วินาทีหลัง stop_utc และต้องไม่มี error ช่วงวินาที 40–90 (เทียบเวลาใน log กับ timeline)
grep -E 'connect\(\)|upstream' ~/hw/results/serving/nginx_error.log | grep -E ':82[0-9][0-9]'
wc -l ~/hw/results/serving/nginx_error.log
```

```bash
# REMOTE · phase 7 · คำสั่งฉุกเฉินสำหรับ PID ที่ nvidia-smi แสดงบน GPU 1 เท่านั้น
nvidia-smi --query-compute-apps=pid,gpu_uuid --format=csv
```

### HOST · phase 7 · credit checkpoint

```bash
# HOST · phase 7 · ตรวจ credit และบันทึกยอดสะสม
"$VASTAI" show user --raw
```

## 8 · Teardown และดึงหลักฐาน/weights

เปลี่ยน phase เป็น teardown. ทำ timelapse ด้วยคำสั่งตาม P5-SPEC. หาก MP4 เกิน 10 MB ให้สร้างใหม่ด้วย `-crf 32` หรือ `scale=960:-2`.

```bash
# REMOTE · phase 8 · เปลี่ยน phase และสร้าง timelapse
echo teardown > ~/hw/PHASE
cd ~/evidence/evidence/live/timelapse
ffmpeg -framerate 1 -i frames/train_%04d.jpg -vf scale=1280:-2 -c:v libx264 -crf 28 -preset slow -pix_fmt yuv420p train.mp4
ffmpeg -framerate 1 -i frames/eval_%04d.jpg -vf scale=1280:-2 -c:v libx264 -crf 28 -preset slow -pix_fmt yuv420p eval.mp4
ls -lh train.mp4 eval.mp4
```

```bash
# HOST · phase 8 · เก็บ end JSON ที่ scrubbed แล้วส่งเข้า evidence repo
"$VASTAI" show instance "$INSTANCE_ID" --raw > ../../scratch/end_raw.json
python3 -c 'import json; p="../../scratch/end_raw.json"; d=json.load(open(p)); [d.pop(k,None) for k in ("extra_env","jupyter_token","onstart","ssh_key")]; json.dump(d,open("../../scratch/vast_instance_end.json","w"),indent=1)'
scp -i ~/.ssh/cwn76 -P "$PORT" ../../scratch/vast_instance_end.json "root@$IP:~/vast_instance_end.json"
scp -i ~/.ssh/cwn76 -P "$PORT" -r "root@$IP:~/evidence/evidence/live/timelapse/train.mp4" "root@$IP:~/evidence/evidence/live/timelapse/eval.mp4" ../../ev-a/evidence/live/timelapse/
```

```bash
# REMOTE · phase 8 · บันทึก end JSON และหยุด recorder แบบ graceful
cp ~/vast_instance_end.json ~/evidence/evidence/live/vast_instance_end.json
kill -TERM "$(pgrep -f '^python3 recorder.py' | head -1)"
```

รอ `~/recorder.log` แสดง exit on signal และ `final_push=ok`; อย่า destroy ก่อน push เสร็จ. บน HOST ดึง results โดยไม่เอา weights แล้ว weights แยกไปที่ `../../scratch/weights-a/`:

```bash
# HOST · phase 8 · rsync results ยกเว้น weights และ scp weights แยก
mkdir -p results ../../scratch/weights-a
rsync -a --exclude 'train/weights/' -e "ssh -i $HOME/.ssh/cwn76 -p $PORT" "root@$IP:~/hw/results/" results/
scp -i ~/.ssh/cwn76 -P "$PORT" -r "root@$IP:~/hw/results/train/weights" ../../scratch/weights-a/
```

ตรวจ SHA-256 ของไฟล์ที่ดึงกลับเทียบ heartbeat ล่าสุด; ตรวจ evidence-live มี heartbeat ช่วง teardown และ `final_push=ok`. ตรวจ credit สะสมและบันทึก `cost.md`.

```bash
# HOST · phase 8 · ปิดโปรเซสฝั่ง host: capture, vast_shot, host_server และ SSH tunnel
pkill -f 'app/dashboard/capture.py' || true
pkill -f 'app/dashboard/vast_shot.py' || true
pkill -f 'app/dashboard/host_server.py' || true
pkill -f 'ssh -i .*cwn76 -N -L 19000' || true
sleep 1
pgrep -fl 'dashboard/(capture|vast_shot|host_server)\.py|-N -L 19000' || echo "host processes stopped"
```

### HOST · phase 8 · credit checkpoint

```bash
# HOST · phase 8 · ตรวจ credit ก่อน destroy
"$VASTAI" show user --raw
```

## 9 · Destroy ทันที และ backcheck ภายใน 60 นาที

### HOST · phase 9

```bash
# HOST · phase 9 · destroy แล้วบันทึก instances_empty.txt ใน evidence-live
"$VASTAI" destroy instance "$INSTANCE_ID" -y
cd ../../ev-a
git pull -q
( date -u +%Y-%m-%dT%H:%M:%SZ; "$VASTAI" show instances ) > evidence/live/instances_empty.txt
```

ตรวจว่า `vastai show instances` ว่าง. ภายใน 60 นาทีใช้ Playwright storage state ที่อนุมัติไว้ อัด `evidence/live/vast_backcheck.mp4` ความยาวไม่เกิน 60 วินาที ขนาด 1280×720: หน้า Billing เห็น instance label นี้ แล้วหน้า Instances ว่าง; ให้มุมนาฬิกา UTC และ nonce อยู่ในภาพ และเบลออีเมล/ยอดเงิน/key. แปลง webm เป็น mp4 ด้วย ffmpeg. ห้ามเช่ารอบถัดไปก่อนยืนยัน `vastai show instances` ว่าง; ตรวจซ้ำอีกครั้งก่อนนอน. รายงานค่าใช้จ่ายจริงสะสมและ checkpoint P5 ให้ผู้ใช้.

### HOST · phase 9 · credit checkpoint

```bash
# HOST · phase 9 · ตรวจ credit หลัง destroy และจดค่าใช้จ่ายจริง
"$VASTAI" show user --raw
```

## ขัดแย้งกับสคริปต์ใน repository ที่ยังไม่ปิด (จัดการก่อนรัน phase ที่เกี่ยวข้อง)

- `setup_remote.sh` ไม่ดาวน์โหลด dataset/model; `prepare.py` ดาวน์โหลด BCCD ผ่าน Roboflow ใน phase 2 แทน (ต้องมี `ROBOFLOW_API_KEY`). P5 8.1b กำหนดให้ setup script ไฟล์เดียวทำครบ แต่ห้ามแก้สคริปต์ AI ตามงานนี้.
- `nginx_c1.conf` และ `nginx_c2.conf` เป็นไฟล์ identical (SHA-256 เดียวกัน) และทั้งคู่ส่งเฉพาะ 8101; จึงไม่มีความแตกต่าง c1/c2 ตามสเปกให้วัด แม้ยัง reload ได้.
- `run_eval.py` ใช้ concurrency 4 คงที่และไม่มี flag สำหรับ concurrency; ตรงกับ hidden eval ที่ต้อง 4 แต่ validation ที่สเปกให้เพิ่ม concurrency เพื่อประหยัดเวลาไม่สามารถตั้งได้.
- `run_failover.py` หยุด GPU 1 เองที่วินาที 30 แต่ไม่ตรวจ memory ลดลงใน 15 วินาทีหรือ error rate หลังวินาที 40; ต้องตรวจมือด้วย `nvidia-smi` และ `nginx_error.log` ใน phase 7 (failover).
- ไม่มี Playwright backcheck script/storage state ใน `hw/tools` หรือ dashboard ที่ตรวจพบ; ขั้นตอน backcheck ต้องใช้ผู้ควบคุมกับ storage state บน HOST.
