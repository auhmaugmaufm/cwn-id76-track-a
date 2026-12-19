# Requirements · BloodCount (แทร็ก A · ข้อ 9)

**ระบบ:** BloodCount · **เลขผู้สอบ:** 76 · **ป้ายเครื่อง (`tag`):** `hw-76a-vul8gd`
**nonce:** `vul8gdtpa6yj` · **SEED:** `2225652931` (= `int(sha256(nonce)[:8], 16)`)
**อ้างอิง:** [USER-STORIES.md](USER-STORIES.md) · [PROBLEM.md](PROBLEM.md) · โจทย์กลาง `05_Final_Homework/README.md`

นิยามที่ใช้ทั้งเอกสาร
- `answer = {"rbc", "wbc", "plt"}` = จำนวนกรอบที่ `conf ≥ conf_threshold` ของคลาส `RBC` `WBC` `Platelets`
- **T = `rbc` + `wbc` + `plt`**
- ค่าขอบทศนิยม/ร้อยละเทียบด้วยจำนวนเต็ม (70.0 → 700 ในหน่วย 1/10 %) · ความยาวข้อความนับเป็น Unicode code point หลังตัดช่องว่างหัวท้าย

---

## 1. Functional Requirements (FR)

| รหัส | ชื่อ | รายละเอียด |
|---|---|---|
| FR-01 | เข้าสู่ระบบ | หน้า `/login` (`login-username` `login-password` `login-submit` `login-error`) · API `POST /api/auth/login` `POST /api/auth/logout` · session cookie `HttpOnly` · รหัสผิด → `login-error` ไม่สร้าง session |
| FR-02 | ส่งภาพเป็นชุด | หน้า `/submit` (`submit-files` multiple · `submit-urgent` · `submit-send` · `submit-error`) · `POST /api/submit` (route handler `formData()` · รับได้ ≥ 160 MB ต่อคำขอ) ตรวจ G1 G2 G3 G6 แบบ atomic ใน transaction เดียว · ผิดข้อใด → ปฏิเสธทั้งชุด ไม่บันทึกแถวใด · เว็บไม่ decode ภาพ |
| FR-03 | Outbox | 1 แถวต่อ 1 ภาพในตาราง `items` สถานะ `QUEUED` · `attempts=0` · `seq=NULL` · `urgent` · `unit` ของผู้ส่ง · `created_at` (timestamptz) · วันของรายการ = วันที่ส่งตาม Asia/Bangkok |
| FR-04 | Dispatcher | หยิบงานด้วย `FOR UPDATE SKIP LOCKED` ตาม G4 · ตั้ง `seq` เฉพาะการหยิบครั้งแรก (ลำดับทั้งระบบ เริ่ม 1) · ส่ง `POST {AI_BASE_URL}/v1/detect` พร้อม `Authorization: Bearer <AI_API_KEY>` · บันทึก `X-Request-Id` `X-Upstream` ตามที่ได้รับ · ลองซ้ำตาม G5 |
| FR-05 | กติกาสถานะ | โมดูลเดียว `web/lib/rules.ts` คิด R1–R4 + G7 จาก `answer` · ใช้ร่วมทั้งโหมดจำลองและโหมด GPU · เก็บ `original_status` = สถานะจากโมเดล |
| FR-06 | หน้า `/results` | ทุกรายการที่ผู้ใช้มีสิทธิ์เห็นในหน้าเดียว ไม่แบ่งหน้า (≥ 300 แถว) รายการใหม่อยู่บน · `result-row` มี `data-item` (ชื่อไฟล์) `data-unit` `data-urgent` `data-status` `data-original-status` `data-seq` `data-attempts` `data-upstream` `data-request-id` · แสดง `rbc` `wbc` `plt` |
| FR-07 | แก้ผล | ปุ่ม `override-open` เห็นเฉพาะ `reviewer1` · กล่อง `override-status` `override-reason` `override-submit` `override-error` · ตาราง `overrides` เพิ่มอย่างเดียว (เดิม · ใหม่ · ผู้แก้ · เวลา · เหตุผล) ตาม G8 |
| FR-08 | หน้า `/report` | `report-date` (ค่าเริ่ม = วันนี้ Asia/Bangkok) · `report-row` ต่อหน่วย มี `data-unit` `data-ok-rate` `data-alert` `data-total` `data-n-ok` `data-n-warn` `data-n-alert` `data-n-invalid` `data-n-error` · `total` = รายการที่ได้สถานะสุดท้ายแล้ว · `report-export-csv` ตาม G11 |
| FR-09 | หน้า `/telemetry` | เฉพาะ `admin1` · `telemetry-pending` = ปกติ `QUEUED`+`PROCESSING` · `upstream-row` ต่อ upstream: `data-upstream` (= `X-Upstream`) `data-state` (`up`/`down`) `data-count` (จำนวนคำตอบตั้งแต่ reset) |
| FR-10 | สิทธิ์ | ตรวจทั้งหน้า (ไม่มีสิทธิ์ → redirect `/login` หรือ 403) และ API (401/403) ตาม G12 |
| FR-11 | build-stamp + health | `build-stamp` ท้ายทุกหน้า: `STUDENT_TAG` · `AI_MODE` · commit สั้น · เวลา UTC ของเซิร์ฟเวอร์ · (โหมด GPU) instance id ของ Vast.ai · `GET /api/health` → 200 `{"status":"ok"}` |
| FR-12 | โหมดจำลอง + Test API | compose service `web` `db` `nginx` `mock-ai-0` `mock-ai-1` · mock อ่านชื่อไฟล์ `r<rbc>_w<wbc>_p<plt>` (อื่น ๆ = `r12_w1_p1`) · `poison` → 500 ทุกครั้ง · `fail2` → 500 สองครั้งแรก · หน่วง `MOCK_DELAY_MS` · `POST /api/test/reset` · `POST /api/test/dispatcher {"paused"}` (ต้องมี `ENABLE_TEST_API=1` + header `X-Test-Key: hw-test-key`) |
| FR-13 | BUG_MODE | `BUG_MODE=1` ทำให้ 3 กติกาผิดที่ค่าขอบตาม `BUGS-SECRET.md` · ไม่มีคำใบ้บนหน้าเว็บ |
| FR-14 | เทรนโมเดล | ดาวน์โหลด Roboflow `bccd-ouzjz` v2 (YOLO) · train 255 / val 73 · ไม่ใช้ test 36 · `yolo11s.pt` fine-tune ≥ 10 epoch · seed SEED · `baseline.pt` = จบ epoch 3 · `best.pt` · `conf_threshold` เลือกจาก val · `train-log.csv` `val-log.csv` ตาม schema |
| FR-15 | Serving + วัดผล | FastAPI micro-batch GPU0 `8101–8104` GPU1 `8201–8204` หลัง NGINX `:8080` `least_conn` · สคริปต์วัดคุณภาพชุดลับ (36 ภาพ · ผ่าน NGINX · ไม่ลองซ้ำ ไม่ตัดทิ้ง · ล้มเหลวบันทึก `answer: null` + `error` · DESIGN §5.6) · `loadgen` c1/c2/c3 · failover |

---

## 2. Business Rules (BR) · 16 ข้อ

### 2.1 กติกากลาง G1–G12

| รหัส | เรื่อง | กติกา | ค่าขอบ 3 จุด (ต่ำกว่าเส้น · เท่ากับเส้น · สูงกว่าเส้น) |
|---|---|---|---|
| **G1** | ขนาดชุด | ชุดละ 1–30 รายการ | เส้น 30: 29 → รับ · **30 → รับ** · 31 → ปฏิเสธทั้งชุด · เส้น 1: 0 → ปฏิเสธ · 1 → รับ · 2 → รับ |
| **G2** | ขนาดรายการ | JPG หรือ PNG ไม่เกิน 5 MB · มีรายการใดผิด ปฏิเสธทั้งชุด · ชนิดตัดสินจากนามสกุล `.jpg` `.jpeg` `.png` หรือ MIME (ไม่ตรวจเนื้อไฟล์) | เส้น 5 × 1024 × 1024: 5,242,879 ไบต์ → รับ · **5,242,880 → รับ** · 5,242,881 → ปฏิเสธ · ชนิดไฟล์: `.jpg`/`.png` → รับ · `.gif`/`.txt` → ปฏิเสธ |
| **G3** | งานด่วน | ติ๊ก "ด่วน" ได้ทั้งชุด · ชุดด่วนไม่เกิน 5 รายการ | 4 → รับ · **5 → รับ** · 6 → ปฏิเสธทั้งชุด |
| **G4** | ลำดับ 4 : 1 | ด่วนก่อนปกติ · เมื่อมีปกติรอ ด่วนติดกันได้ไม่เกิน 4 ถัดไปต้องเป็นปกติ · ในกลุ่มเดียวกันเรียงตามเวลาที่รับ · วัดจาก `data-seq` | ด่วนติดกัน 3 → ถัดไปด่วนได้ · **ด่วนติดกัน 4 → ถัดไปต้องเป็นปกติ** · (ถ้าเป็นด่วนที่ 5 ขณะมีปกติรอ = ผิด) · ไม่มีปกติรอ → ด่วนติดกันกี่รายการก็ได้ |
| **G5** | ลองซ้ำ 3 ครั้ง | ไม่สำเร็จ = HTTP ≠ 200 หรือเกิน 60 วินาที · ส่งรวมไม่เกิน 3 ครั้ง · ครบ 3 → `ERROR` | ล้ม 1 แล้วสำเร็จ → ผลปกติ `attempts=2` · **ล้ม 2 แล้วครั้งที่ 3 สำเร็จ → ผลปกติ `attempts=3`** · ล้ม 3 → `ERROR` `attempts=3` (ไม่มีครั้งที่ 4) |
| **G6** | เพดาน 429 | P = ปกติ `QUEUED`+`PROCESSING` ทั้งระบบ · ชุดปกติขนาด n รับเมื่อ P + n ≤ 200 · เกิน → 429 + `Retry-After` = max(60, ⌈(P + n − 200) ÷ 8⌉ × 60) วินาที · ชุดด่วนไม่นับ ไม่ถูกปฏิเสธ | P + n = 199 → รับ · **200 → รับ** · 201 → 429 `Retry-After: 60` · (เส้นกลุ่ม Retry-After: เกิน 8 → 60 · เกิน 9 → 120 · เกิน 17 → 180) |
| **G7** | ลำดับสถานะ | หลายเงื่อนไข → `INVALID` > `ALERT` > `WARN` > `OK` | `r39_w3_p0` (R4 + R1) → `INVALID` · `r6_w3_p1` (R3 WARN + R1 ALERT) → `ALERT` · `r11_w3_p4` (R1 ALERT + R2 WARN) → `ALERT` |
| **G8** | การแก้ผล | ผู้ตรวจทานเท่านั้น · เหตุผล ≥ 10 ตัวอักษร · เก็บสถานะเดิม ผู้แก้ เวลา | 9 → ปฏิเสธ · **10 → รับ** · 11 → รับ |
| **G9** | อัตราปกติรายวัน | OK ÷ (OK + WARN + ALERT) × 100 ปัดครึ่งขึ้น 1 ตำแหน่ง · สถานะหลังแก้ · ไม่นับ INVALID ERROR · ตัวหาร 0 → `NA` · วัน = วันที่ส่ง Asia/Bangkok | ตัวหาร 0 → `NA` · 2/3 → `66.7` · 1/8 = 12.5 → `12.5` · ปัดครึ่งขึ้น: 0.05 → `0.1` |
| **G10** | สีแดง | อัตราปกติ **< 70.0** → แดง (`data-alert="red"`) · `NA` ไม่แดง | **69.9 → red** · **70.0 → none** · 70.1 → none (เช่น 699/1000 · 7/10 · 701/1000) |
| **G11** | CSV | คอลัมน์ `date,unit,total,ok,warn,alert,invalid,error,ok_rate` | หัวตาราง 9 คอลัมน์ตามลำดับ · `total` = ok+warn+alert+invalid+error · ตัวเลขตรง `report-row` |
| **G12** | สิทธิ์ | ผู้ส่งงาน: ส่ง + ดูผลหน่วยตัวเอง · ผู้ตรวจทาน: ดูทุกหน่วย แก้ผล ดูรายงาน · ผู้ดูแลระบบ: `/telemetry` อย่างเดียว | `staff2` ไม่เห็น `U1` · `admin1` ส่งงาน/แก้ผลไม่ได้ · `staff1` เปิด `/telemetry` ไม่ได้ |

### 2.2 กติกาเฉพาะ R1–R4

| รหัส | เรื่อง | เงื่อนไข → สถานะ | ค่าขอบ 3 จุด (ชื่อไฟล์โหมดจำลอง) |
|---|---|---|---|
| **R1** | เม็ดเลือดขาวมาก | `wbc` = 2 → `WARN` · `wbc` ≥ 3 → `ALERT` | เส้น `wbc`=2: `r11_w1_p1` → OK · `r11_w2_p1` → WARN · `r11_w3_p1` → ALERT · เส้น `wbc`=3: `r11_w2_p1` → WARN · `r11_w3_p1` → ALERT · `r11_w4_p1` → ALERT |
| **R2** | เกล็ดเลือดจับกลุ่ม | `plt` ≥ 4 → อย่างน้อย `WARN` | เส้น `plt`=4: `r11_w1_p3` → OK · `r11_w1_p4` → WARN · `r11_w1_p5` → WARN |
| **R3** | เม็ดเลือดแดงน้อย | 5 ≤ `rbc` ≤ 7 → `WARN` · `rbc` < 5 → `ALERT` | เส้น `rbc`=8: `r7_w1_p1` → WARN · `r8_w1_p1` → OK · `r9_w1_p1` → OK · เส้น `rbc`=5: `r4_w1_p1` → ALERT · `r5_w1_p1` → WARN · `r6_w1_p1` → WARN |
| **R4** | ภาพใช้ไม่ได้ | T = 0 หรือ T > 40 → `INVALID` | เส้น T=40: `r37_w1_p1` (39) → OK · `r38_w1_p1` (40) → OK · `r39_w1_p1` (41) → INVALID · เส้น T=1: `r0_w0_p0` (0) → INVALID · `r0_w1_p0` (1) → ALERT (R3) · `r0_w1_p1` (2) → ALERT (R3) |

ไม่เข้ากติกาใด → `OK` · โหมดจำลอง: ชื่อไฟล์ไม่ตรงรูปแบบ (`slide.jpg`) = `r12_w1_p1` → `OK`

---

## 3. Non-Functional Requirements (NFR · 8 ข้อ)

| รหัส | หมวด | ข้อกำหนด (ตัวเลข) |
|---|---|---|
| NFR-01 | Serving SLO | ทุกขั้นของ loadgen (warm-up 10 วิ + วัด 60 วิ ผ่าน `http://127.0.0.1:8080`) ผ่านเมื่อ **p95 `latency_ms` ≤ 500 ms** และ **error rate < 1%** · percentile แบบ nearest-rank |
| NFR-02 | คุณภาพโมเดล | บนชุดวัดผลลับ 36 ภาพ: **`status_agreement` ของโมเดลที่เทรน ≥ 70.0** และ **trained − baseline ≥ 5.0** จุดร้อยละ |
| NFR-03 | Failover | แบบที่ 3 หยุดกลุ่ม GPU 1 (8201–8204) ที่วินาที 30 ของ 90 วิ → **error ช่วง [40, 90) = 0** · โหมดจำลอง: `docker compose stop mock-ai-1` รอ 10 วิ ส่ง 20 รายการ → ไม่มี `ERROR` ครบ 20 |
| NFR-04 | การเปิดระบบ | `cd hw/app && cp .env.example .env && docker compose up -d --build` → `/api/health` 200 ภายใน **600 วินาที** · ชุด **30 รายการได้สถานะสุดท้ายภายใน 60 วินาที** |
| NFR-05 | ความปลอดภัย | ทุกคำขอ Dispatcher → NGINX มี `Authorization: Bearer <AI_API_KEY>` (NGINX ตอบ 401 ถ้าไม่ตรง) · ห้าม commit `.env` key token storage state · nginx.conf ที่ commit ใช้ `<AI_API_KEY>` · ภาพชุดลับห้ามส่งออกนอกเครื่องที่เช่า |
| NFR-06 | ความถูกต้องและร่องรอย | Outbox ใช้ `FOR UPDATE SKIP LOCKED` · `overrides` เพิ่มอย่างเดียว · บันทึก `X-Request-Id` `X-Upstream` จาก NGINX ไม่สร้างเอง · ล็อก NGINX `log_format hw` ช่องสุดท้าย `hw-76a-vul8gd` |
| NFR-07 | ทำซ้ำได้ | SEED `2225652931` ทุกไลบรารี · ไม่ใช้ test split และชุดลับในการเทรน/เลือก checkpoint/เลือก `conf_threshold` · ช่วง `train` ≤ **60 นาที** (เป้า 25 นาที) |
| NFR-08 | ทดสอบได้ | `data-testid` และ `data-*` ครบตามข้อกำหนดเพื่อการตรวจ · `/results` ≥ 300 แถว · ค่ากติกาทั้งหมดอยู่ใน `web/lib/rules.ts` ไฟล์เดียว |

---

## 4. Traceability: User Story → Requirement

| User Story | ลำดับ | FR | BR | NFR |
|---|---|---|---|---|
| US-01 ส่งภาพเป็นชุด 1–30 | Must | FR-02 FR-03 | G1 | NFR-04 |
| US-02 ปฏิเสธไฟล์ผิดชนิด/ใหญ่เกิน | Must | FR-02 | G2 | NFR-06 |
| US-03 ชุดด่วน ≤ 5 | Must | FR-02 FR-03 | G3 | NFR-06 |
| US-04 ด่วนก่อน 4 : 1 | Should | FR-04 | G4 | NFR-06 |
| US-05 คิวเต็ม 429 | Must | FR-02 | G6 | NFR-06 |
| US-06 ลองใหม่ 3 ครั้ง | Should | FR-04 FR-12 | G5 | NFR-03 |
| US-07 เห็นจำนวนและสถานะ | Must | FR-06 FR-05 | G12 | NFR-08 |
| US-08 เม็ดเลือดขาว | Must | FR-05 FR-14 | R1 | NFR-02 |
| US-09 เกล็ดเลือด | Must | FR-05 FR-14 | R2 G7 | NFR-02 |
| US-10 เม็ดเลือดแดง | Must | FR-05 FR-14 | R3 | NFR-02 |
| US-11 ภาพใช้ไม่ได้ + ลำดับสถานะ | Must | FR-05 | R4 G7 | NFR-08 |
| US-12 เห็นเฉพาะหน่วยตัวเอง | Must | FR-01 FR-06 FR-10 | G12 | NFR-05 |
| US-13 แก้ผล | Must | FR-07 FR-10 | G8 G12 | NFR-06 |
| US-14 รายงานรายวัน | Must | FR-08 | G9 G10 | NFR-08 |
| US-15 CSV | Must | FR-08 | G11 | NFR-08 |
| US-16 /telemetry | Must | FR-09 FR-10 FR-11 | G12 | NFR-03 NFR-05 |
| US-17 ความเร็ว | Could | FR-15 | — | NFR-01 |

ทุกเรื่องที่เป็น Must มี Requirement ≥ 1 ข้อ
