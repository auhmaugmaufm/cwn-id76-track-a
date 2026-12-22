# DELIVERY · BloodCount (แทร็ก A · ข้อ 9) · เลขผู้สอบ 76

> สร้างด้วย `tools/make_delivery.py` จากไฟล์ดิบ (REQUIREMENTS · TEST-PLAN · `test/evidence/tc-run/tc-results-final.json` · `results/**`)

## สรุปผู้บริหาร

- เว็บ BloodCount รันโหมดจำลองผ่าน 69/69 TC (รอบแรก 53/69 → แก้สคริปต์ทดสอบ 16 ข้อ → รอบสุดท้าย 69/69)
- โมเดล YOLO ที่เทรน (yolo11s.pt, best_epoch 31, เทรน 117 วิ): ชุด val status_agreement 90.4 เทียบ baseline 15.1 · wape_rbc 88.5 (ยังสูง)
- Serving บนเครื่องเช่า 2× RTX 3090: ความจุ c1=32 · c2=96 · c3=256 (เพดานบันได) · failover 128 ผู้ใช้ error 0
- ค่าเช่า GPU รวม 0.680 USD (จากใบแจ้งหนี้ API ของ Vast)
- Bug hunt (BUG_MODE=1): จับได้ 3/3 (ล้ม 5 จาก 69 TC · ผลดิบที่ `test/evidence/bughunt/`)

## ตาราง Story → Req → TC → ผล

| Story | ลำดับ | FR | BR | TC (ผ่าน/ทั้งหมด) | ผล |
|---|---|---|---|---|---|
| US-01 ส่งภาพเป็นชุด 1–30 | Must | FR-02 FR-03 | G1 | 17/17 | ผ่าน |
| US-02 ปฏิเสธไฟล์ผิดชนิด/ใหญ่เกิน | Must | FR-02 | G2 | 15/15 | ผ่าน |
| US-03 ชุดด่วน ≤ 5 | Must | FR-02 FR-03 | G3 | 17/17 | ผ่าน |
| US-04 ด่วนก่อน 4 : 1 | Should | FR-04 | G4 | 5/5 | ผ่าน |
| US-05 คิวเต็ม 429 | Must | FR-02 | G6 | 15/15 | ผ่าน |
| US-06 ลองใหม่ 3 ครั้ง | Should | FR-04 FR-12 | G5 | 26/26 | ผ่าน |
| US-07 เห็นจำนวนและสถานะ | Must | FR-06 FR-05 | G12 | 30/30 | ผ่าน |
| US-08 เม็ดเลือดขาว | Must | FR-05 FR-14 | R1 | 25/25 | ผ่าน |
| US-09 เกล็ดเลือด | Must | FR-05 FR-14 | R2 G7 | 24/24 | ผ่าน |
| US-10 เม็ดเลือดแดง | Must | FR-05 FR-14 | R3 | 24/24 | ผ่าน |
| US-11 ภาพใช้ไม่ได้ + ลำดับสถานะ | Must | FR-05 | R4 G7 | 23/23 | ผ่าน |
| US-12 เห็นเฉพาะหน่วยตัวเอง | Must | FR-01 FR-06 FR-10 | G12 | 27/27 | ผ่าน |
| US-13 แก้ผล | Must | FR-07 FR-10 | G8 G12 | 10/10 | ผ่าน |
| US-14 รายงานรายวัน | Must | FR-08 | G9 G10 | 7/7 | ผ่าน |
| US-15 CSV | Must | FR-08 | G11 | 7/7 | ผ่าน |
| US-16 /telemetry | Must | FR-09 FR-10 FR-11 | G12 | 9/9 | ผ่าน |
| US-17 ความเร็ว | Could | FR-15 | — | 3/3 | ผ่าน |

## ผล Serving (จาก `results/serving/summary.json`)

| config | ความจุ |
|---|---:|
| c1 | 32 |
| c2 | 96 |
| c3 | 256 |
| failover | 128 |

รายละเอียดและคอขวด: `results/serving/SERVING.md` · เทียบโมเดล: `results/train/COMPARE.md` · ค่าใช้จ่าย: `results/cost.md`

## ข้อบกพร่อง / สิ่งที่ยังไม่ผ่าน (รายงานตามจริง)

- gpu-failover.gif ไม่เห็นกลุ่ม 82xx เป็น `down` เพราะชุดเว็บ 30 รายการจบก่อน kill (ผลตัวเลข failover จาก loadgen ไม่ได้รับผลกระทบ)
- เฟรม train_0001 ของ timelapse ช่วงเทรนหาย
- รอบ load แรกเสียเพราะไฟล์ `._*` ของ macOS · รันใหม่ทั้งหมด · `nginx_access.log` ยังมีคำขอของรอบเสียปน
- `results/serving/summary.json` แปลงเป็น schema ของโจทย์ด้วย `tools/make_schema_files.py` หลังลบเครื่อง (คำนวณจาก `loadgen_raw` เดิม ไม่ได้วัดใหม่ · ความจุเท่าเดิม) · ฉบับก่อนแปลงเก็บเป็น `summary-original.json` · sha256 ของ `summary.json` จึงไม่ตรงกับที่บันทึกใน heartbeat
- `gpu-e2e.gif` เห็นเฉพาะหน้า `/telemetry` ไม่เห็นหน้าส่งรายการและผลราย `request_id`
- GIF ฉาก GPU ตัดให้เหลือ 20 วิ ความเร็วเดิม (วินาที 0–20 ของทั้ง 3 ไฟล์) · ฉบับเต็มอยู่ในประวัติ git ก่อน commit นี้ · `TC-RES-1.gif` เติมขอบขาวจากกว้าง 720 เป็น 960 px
- เวลาใน `loadgen_raw` เป็นเลขวินาที epoch ไม่ใช่ข้อความ ISO
- `gpu-load.gif`: ตัวนับขึ้นครั้งเดียวตอนต้นแล้วคงที่ เพราะ loadgen ยิงตรงที่ NGINX ไม่ผ่านเว็บ ตัวนับในหน้า `/telemetry` นับเฉพาะงานของเว็บ
- K4: GPU utilization ใน heartbeat ช่วง `train` มีค่ากลาง 0% เพราะช่วงเทรนจริงสั้น (ดู `train_seconds` ใน `model-card.json`) เทียบกับทั้งช่วง phase
- tunnel ถูก Vast ตัดชั่วคราวช่วงต้น serve
- ความจุ c3 = 256 คือเพดานของบันไดที่ทดสอบ ไม่ใช่เพดานจริงของระบบ
- ชุด val: wape_rbc trained = 88.5 สูง · wape_plt = 48.7 (ปรับ threshold จาก val เท่านั้น) · สถานะรวมแม่นแต่จำนวนเซลล์ไม่แม่น
- ไม่มีไฟล์ Billing CSV จาก Vast (ผู้ใช้ไม่ได้ export) · ใช้ใบแจ้งหนี้จาก `vastai show invoices` แทน
- รอบ TC แรกมี 16 ข้อล้มจากสคริปต์ทดสอบผิด (ไม่ใช่เว็บ)
- bug hunt รอบแรกจับได้ 2/3 เพราะเว็บฉีดบั๊ก G3 ไม่ครบ · แก้แล้ว รอบ 2 จับได้ 3/3
- selfcheck K7: `nginx_access.log` มี request_id จำนวนมากที่ไม่อยู่ในผลของ loadgen/predictions (จำนวนดูจากผล `tools/selfcheck.py` · คำขอของรอบ load แรกที่เสีย) · ฝั่ง loadgen/predictions พบใน nginx ครบ 100% จึงไม่ 1:1 สมบูรณ์
- `results/serving/loadgen_raw.jsonl.gz` ใหญ่ 30.0 MB เกินเพดาน 25 MB ที่ตั้งเอง (บีบซ้ำ gzip -9 ไม่ลด) ไม่ตัดเพราะเป็นหลักฐาน · selfcheck ระบุเป็นข้อยกเว้น
- K15: ชื่อไฟล์เฟรม timelapse ไม่มีเวลา ตรวจความห่าง 20 วิจากไฟล์ตรง ๆ ไม่ได้ · นาฬิกาที่เห็นในภาพช่วงเทรนมีช่องว่าง 39 วิ หนึ่งช่วง (08:13:17→08:13:56) และหน้า dashboard ขาดการเชื่อมต่อที่ 08:15:40 และ 08:18:20–08:20:00 (UTC)
- clone ใหม่จาก tag `hw-final` รุ่นก่อนหน้า → health 200 ใน 18 วิ (จับเวลาบนเครื่องผู้สอบ · `selfcheck.py` ไม่ได้ตรวจข้อนี้)

## ข้อสรุปตาม Exit Criteria

| เกณฑ์ | ผล | ผ่าน |
|---|---|---|
| 1. TC ผ่าน ≥ 95% | 69/69 = 100.0% | PASS |
| 2. TC Must ผ่าน 100% | 57/57 | PASS |
| 3. บั๊ก High/Critical ค้าง = 0 | ไม่พบ TC ที่ล้มในรอบสุดท้าย · รอบแรกล้ม 16 ข้อ เป็นสคริปต์ผิดทั้งหมด (ดู TEST-REPORT) | PASS |
| 4. ทุก FR/BR มี TC ที่ผ่าน | ไม่ครอบคลุม: ไม่มี (31 รายการ) | PASS |

**ข้อสรุป: ส่งมอบได้** ตาม Exit Criteria ทั้ง 4 ข้อ (โหมดจำลอง) · NFR-01/02/07 บน GPU ตรวจจาก SERVING.md
