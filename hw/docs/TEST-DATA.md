# Test Data · BloodCount (แทร็ก A · ข้อ 9)

ข้อมูลทดสอบแบบกำหนดผลได้สำหรับโหมดจำลอง (`AI_MODE=mock`) ครบทุกค่าขอบของ R1–R4 · G7 · G1–G12 · ใช้ทั้ง Test Plan (ระยะ D) และ Bug Hunt

## 1. กติกาชื่อไฟล์ของ mock
- รูปแบบ `r<rbc>_w<wbc>_p<plt>` ก่อนนามสกุล · ต่อท้ายได้ เช่น `r11_w1_p2_a.jpg` · regex `^r(\d+)_w(\d+)_p(\d+)`
- ชื่อแบบอื่น (เช่น `slide.jpg`) → ใช้ `r12_w1_p1` (T 14 → `OK`)
- มี `poison` ในชื่อ → 500 ทุกครั้ง · มี `fail2` → 500 ครั้งที่ 1–2 แล้วปกติครั้งที่ 3
- ภาพทดสอบทุกไฟล์เป็น JPG จริง 640 × 480 (สร้างด้วย `test/fixtures/make_fixtures.py`) · ชื่อซ้ำในชุดเดียวกันให้ต่อท้าย `_1` `_2` …

## 2. R1–R4 (ค่าขอบตามตารางโจทย์)

| TC | ไฟล์ | rbc | wbc | plt | T | กติกาที่เข้า | สถานะที่คาด |
|---|---|---|---|---|---|---|---|
| TC-R1-1 | `r11_w1_p1.jpg` | 11 | 1 | 1 | 13 | — | `OK` |
| TC-R1-2 | `r11_w2_p1.jpg` | 11 | 2 | 1 | 14 | R1 | `WARN` |
| TC-R1-3 | `r11_w3_p1.jpg` | 11 | 3 | 1 | 15 | R1 | `ALERT` |
| TC-R1-4 | `r11_w4_p1.jpg` | 11 | 4 | 1 | 16 | R1 | `ALERT` |
| TC-R2-1 | `r11_w1_p3.jpg` | 11 | 1 | 3 | 15 | — | `OK` |
| TC-R2-2 | `r11_w1_p4.jpg` | 11 | 1 | 4 | 16 | R2 | `WARN` |
| TC-R2-3 | `r11_w1_p5.jpg` | 11 | 1 | 5 | 17 | R2 | `WARN` |
| TC-R3-1 | `r4_w1_p1.jpg` | 4 | 1 | 1 | 6 | R3 | `ALERT` |
| TC-R3-2 | `r5_w1_p1.jpg` | 5 | 1 | 1 | 7 | R3 | `WARN` |
| TC-R3-3 | `r6_w1_p1.jpg` | 6 | 1 | 1 | 8 | R3 | `WARN` |
| TC-R3-4 | `r7_w1_p1.jpg` | 7 | 1 | 1 | 9 | R3 | `WARN` |
| TC-R3-5 | `r8_w1_p1.jpg` | 8 | 1 | 1 | 10 | — | `OK` |
| TC-R3-6 | `r9_w1_p1.jpg` | 9 | 1 | 1 | 11 | — | `OK` |
| TC-R4-1 | `r0_w0_p0.jpg` | 0 | 0 | 0 | 0 | R4 (+R3) | `INVALID` |
| TC-R4-2 | `r0_w1_p0.jpg` | 0 | 1 | 0 | 1 | R3 | `ALERT` |
| TC-R4-3 | `r37_w1_p1.jpg` | 37 | 1 | 1 | 39 | — | `OK` |
| TC-R4-4 | `r38_w1_p1.jpg` | 38 | 1 | 1 | 40 | — | `OK` |
| TC-R4-5 | `r39_w1_p1.jpg` | 39 | 1 | 1 | 41 | R4 | `INVALID` |
| (เพิ่ม) | `r0_w1_p1.jpg` | 0 | 1 | 1 | 2 | R3 | `ALERT` |
| TC-PRI-1 | `r39_w3_p0.jpg` | 39 | 3 | 0 | 42 | R4 + R1 | `INVALID` |
| (G7) | `r6_w3_p1.jpg` | 6 | 3 | 1 | 10 | R3 WARN + R1 ALERT | `ALERT` |
| (G7) | `r11_w3_p4.jpg` | 11 | 3 | 4 | 18 | R1 ALERT + R2 WARN | `ALERT` |
| TC-MOCK-1 | `slide.jpg` | 12 | 1 | 1 | 14 | — | `OK` |

## 3. กติกากลาง

| กติกา | ข้อมูล | ผลที่คาด |
|---|---|---|
| G1 | 0 ไฟล์ · 1 · 30 · 31 ไฟล์ `slide_<i>.jpg` | ปฏิเสธ · รับ · รับ · ปฏิเสธทั้งชุด (DB ไม่มีแถวใหม่) |
| G2 | `size_5242879.jpg` · `size_5242880.jpg` · `size_5242881.jpg` (JPG ที่เติมไบต์ท้ายไฟล์ให้ได้ขนาดพอดี) · `note.txt` · `anim.gif` | รับ · รับ · ปฏิเสธ · ปฏิเสธ · ปฏิเสธ |
| G2 (เนื้อไม่ใช่ภาพ) | `r11_w3_p1.jpg` ที่เนื้อไฟล์เป็นข้อความ/ไบต์สุ่ม (ไม่ใช่ JPG จริง) | รับ · ได้ `ALERT` เหมือนไฟล์ JPG จริง (เว็บไม่ตรวจเนื้อไฟล์ · ผลมาจากชื่อไฟล์) |
| G2 (ทั้งชุด) | 3 ภาพถูก + 1 ไฟล์ 5,242,881 ไบต์ | ปฏิเสธทั้งชุด (ไม่มีแถวใดเข้า) |
| G3 | ติ๊กด่วน 4 · 5 · 6 ไฟล์ | รับ · รับ · ปฏิเสธ · `data-urgent="true"` เมื่อรับ |
| G4 | หยุด Dispatcher → ปกติ 10 (`n_<i>.jpg`) → ด่วน 5 (`u_a<i>.jpg`) → ด่วน 5 (`u_b<i>.jpg`) → เปิด | ลำดับ `data-seq`: ด่วน 4 · ปกติ 1 · ด่วน 4 · ปกติ 1 · ด่วน 2 · ปกติที่เหลือ · ไม่มีด่วนติดกันเกิน 4 ขณะมีปกติรอ |
| G5 | ชุด 3 ไฟล์: `r11_w1_p1_fail2.jpg` · `r11_w1_p1_poison.jpg` · `slide.jpg` | `OK` attempts 3 · `ERROR` attempts 3 · `OK` attempts 1 |
| G6 | หยุด Dispatcher → ปกติ 30×6 + 19 = 199 → ส่ง 1 (= 200) → ส่ง 1 (= 201) → ด่วน 1 | รับ · รับ · 429 `Retry-After: 60` · รับ |
| G6 (Retry-After) | P = 200 แล้วส่ง 9 · 17 รายการ | 429 `Retry-After: 120` · `180` |
| G7 | ดูแถว (G7) ในตาราง 2 | ตามตาราง |
| G8 | เหตุผล `แก้ผลด่วน` (9 code points) · `แก้ผลด่วนจ` (10) · `แก้ผลด่วนจร` (11) · และแบบ ASCII `abcdefghi` (9) · `abcdefghij` (10) · `abcdefghijk` (11) | ปฏิเสธ `override-error` · รับ · รับ |
| G9 / G10 | วันเดียวกัน U1: OK 7 · WARN 3 (ตัวหาร 10) → `70.0` none · แก้ 1 OK → WARN → `60.0` red · U2: INVALID 2 อย่างเดียว → `NA` none | ตามที่ระบุ |
| G10 (69.9 / 70.1) | ตรวจด้วย unit test ของ `okRate()`: 699/1000 → 69.9 red · 700/1000 → 70.0 none · 701/1000 → 70.1 none | ตามที่ระบุ |
| G11 | กด `report-export-csv` | หัว `date,unit,total,ok,warn,alert,invalid,error,ok_rate` · ตัวเลขตรง `report-row` |
| G12 | `staff2` เปิด `/results` หลัง `staff1` ส่ง · `admin1` POST `/api/submit` และ override · `staff1` เปิด `/telemetry` | ไม่เห็นแถว U1 · 403 · `/login` หรือ 403 |
| V15 | ส่ง 30 × `slide.jpg` | `upstream-row` 2 แถว `data-count` > 0 ทั้งคู่ |
| V16 | `docker compose stop mock-ai-1` รอ 10 วิ ส่ง 20 × `slide.jpg` | 20 รายการไม่มี `ERROR` |

## 4. ข้อมูลจริงสำหรับโหมด GPU
- ชุดวัดผลลับ 36 ภาพ (`hidden_eval/` · `manifest.csv`) ใช้เฉพาะบนเครื่องที่เช่า · ห้าม commit ภาพ
- ขั้น C1 ใช้ 10 รายการแรกของ `ORDER = sorted(ids, key=lambda i: sha256(f"vul8gdtpa6yj:{i}"))`
