# REPORT · แผน vs จริง · แทร็ก A

> สร้างด้วย `tools/make_report.py` จาก `agent-team/ledger.jsonl` `agent-team/state.json` `plan/blocks.json` (ตัวเลขทุกตัวมาจากไฟล์เหล่านี้)

บล็อก B01–B12 ใช้ run หลัก `20261221-121641-ygsu` (รันครั้งแรก + resume หนึ่งครั้ง · B11 รอบ review มี w1/r1/w2/r2/w1/r1 ตาม ledger) · ไม่มีบล็อกที่ทำซ้ำใน run อื่น

| บล็อก | ขนาด | แผน (นาที) | จริง (นาที, wall) | เริ่ม→จบ (นาทีจากเริ่ม) | ครั้งเรียก | input tok | output tok | worker |
|---|---|---:|---:|---|---:|---:|---:|---|
| B01 | S | 30 | 2.8 | 0.0→2.8 | 1 | 825892 | 5841 | cyolo1/gpt-6-luna |
| B02 | M | 60 | 2.0 | 2.8→4.8 | 1 | 424441 | 5603 | cyolo1/gpt-6-luna |
| B03 | M | 60 | 2.4 | 4.8→7.2 | 1 | 593191 | 6185 | cyolo1/gpt-6-luna |
| B04 | L | 120 | 3.3 | 7.2→10.4 | 1 | 761384 | 8783 | cyolo1/gpt-6-luna |
| B05 | S | 30 | 1.5 | 2.8→4.2 | 1 | 296184 | 3425 | cyolo1/gpt-6-luna |
| B06 | M | 60 | 0.9 | 10.4→11.3 | 1 | 12 | 7089 | yolo1/sonnet |
| B07 | M | 60 | 0.9 | 11.3→12.2 | 1 | 14 | 6799 | yolo1/sonnet |
| B08 | M | 60 | 2.2 | 0.0→2.2 | 1 | 591165 | 5284 | cyolo1/gpt-6-luna |
| B09 | L | 120 | 3.5 | 0.0→3.5 | 1 | 624702 | 9653 | cyolo1/gpt-6-luna |
| B10 | L | 120 | 6.7 | 3.5→10.2 | 1 | 1621953 | 19151 | cyolo1/gpt-6-luna |
| B11 | S | 30 | 29.1 | 12.3→41.4 | 6 | 2129616 | 138637 | cyolo1/gpt-6-luna, yolo1/opus |
| B12 | M | 60 | 3.2 | 41.4→44.6 | 1 | 26 | 27555 | yolo1/sonnet |

## บล็อกที่คลาดจากแผนมากที่สุด

- **B04** (ขนาด L): แผน 120 นาที จริง 3.3 นาที ต่าง -116.7 นาที · เหตุ: แผนประเมินตามขนาดงานของคน (S/M/L) แต่ agent ทำบล็อกนี้จบใน 1 ครั้งเรียก (output 8783 token) ทุกบล็อกขนาด L จึงเร็วกว่าแผนมาก
- **B11** ใช้เวลาใกล้หรือเกินแผนที่สุด: แผน 30 นาที จริง 29.1 นาที · เหตุ: เป็นบล็อก review ที่วนแก้ 6 ครั้งเรียก (งานและตรวจสลับกัน) มากกว่าบล็อกอื่นที่เรียกครั้งเดียว
- รอบหน้า: ประเมินบล็อกเขียนโค้ดจากเวลาจริงในตารางนี้ และเผื่อเวลาให้รอบ review ตามจำนวนรอบแทนขนาดงาน

ผลรวม wall-clock ของ run หลัก: **44.6 นาที** เทียบ critical path ตามแผน 480 นาที (ผลรวมแผนรายบล็อก 810 นาที)

![gantt-actual](gantt-actual.png)

## ทุก run ที่ใช้ (ledger.jsonl ต่อตามเวลา)

| run | ครั้ง | สำเร็จ | input tok | output tok | เวลารวม s |
|---|---:|---:|---:|---:|---:|
| 20261221-121641-ygsu | 17 | 17 | 7868580 | 244005 | 3458 |
| 20261221-133407-gwwu | 1 | 1 | 721175 | 16238 | 316 |
| 20261221-134040-izwf | 4 | 4 | 772534 | 25802 | 392 |
| 20261221-142705-qjac | 2 | 2 | 280797 | 12771 | 203 |
| 20261221-165804-vsbt | 5 | 5 | 2660549 | 56220 | 901 |
| 20261221-185102-sfnw | 2 | 2 | 303430 | 5661 | 129 |
| 20261221-190316-vpnf | 1 | 1 | 235221 | 2899 | 67 |
| **รวม** | 32 | 32 | 12842286 | 363596 | 5466 |

`team.py stats --all` รายงานรวม 52 ครั้ง (รวม 20 ครั้งที่ไม่มี run_id เช่นตรวจความพร้อมบัญชี/ล้ม 2) ต่างจาก ledger ใน repo นี้ 32 ครั้งซึ่งเป็นเฉพาะ run ที่ทำงานจริง

## ตามบัญชี

| บัญชี | ครั้ง | input tok | output tok |
|---|---:|---:|---:|
| cyolo1 | 22 | 12841964 | 161435 |
| yolo1 | 10 | 322 | 202161 |

## รายการที่แก้เองหลังทดสอบ (นอก agent-team · เขียนโดยผู้ควบคุมเซสชัน)

- `train.py`: baseline หลัง save epoch 3 · step counter · val_loss · ALLOW_SHORT_REHEARSAL
- `prepare.py`: data.yaml เป็น absolute path · นับ box ต่อคลาส
- `setup_remote.sh`: ไม่ใช้ sudo · เพิ่ม roboflow matplotlib psmisc
- `cluster.sh`: ใช้ python ของ venv เต็มพาธ · nginx ต้อง `ulimit -n 65535`
- `run_eval.py`: หาไฟล์ `<id>.jpg` ของชุดลับ · จับ OSError · `conf_threshold` ใน train-config เขียนมือจาก trained-val (0.2)
- `loadgen.py` / `run_failover.py`: ข้ามไฟล์ `._*` ของ macOS · item id = stem ตรง manifest · failover ใช้ `fuser` kill พอร์ต 82xx
- `web_batch.py`: ไฟล์ `<id>.jpg` + cookie Secure บน http
- `record_gif.py` / `capture.py`: video dir · viewport · `--reload` · capture ที่ domcontentloaded (เดิม networkidle ค้าง)
- เว็บ: login redirect ของ admin ไป `/telemetry` · แถว telemetry มองเห็นได้ · compose ส่ง `VAST_INSTANCE_ID` `COMMIT_SHORT` · `lib/submit-rules.ts` เรียก `acceptsUrgentBatch` จาก rules.ts (G3 ถูกฉีดไม่ครบ ตรวจพบจาก bug-hunt รอบ 1)
- สคริปต์ TC 16 ข้อที่ล้มรอบแรกเพราะสคริปต์ผิด (จัดสาเหตุใน `test/failure-classification.json`)
- เครื่องมือเอกสาร P7: `tools/make_p7_docs.py` `tools/make_report.py` `tools/selfcheck.py` (เขียนโดยผู้ควบคุมเซสชัน ไม่ผ่าน agent-team)

## ข้อบกพร่องระหว่างรันบน GPU

- gpu-failover.gif ไม่เห็นกลุ่ม 82xx เป็น `down` (ชุดเว็บ 30 รายการจบก่อน kill)
- เฟรม train_0001 หาย (โฟลเดอร์ปลายทางยังไม่ถูกสร้าง)
- รอบ load แรกเสียเพราะไฟล์ `._*` ของ macOS · ลบแล้วรันใหม่ · `nginx_access.log`/`error.log` ยังมีคำขอของรอบเสียปน (ไม่อยู่ใน loadgen_raw)
- tunnel ถูก Vast ตัดชั่วคราวช่วงต้น serve
- c3 capacity ชนเพดานบันได 256
- ไม่มีไฟล์ Billing CSV จากหน้าเว็บ Vast ใช้ใบแจ้งหนี้จาก API แทน (ดู `results/cost.md`)
