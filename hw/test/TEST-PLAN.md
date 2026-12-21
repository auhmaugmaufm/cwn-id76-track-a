# Test Plan · BloodCount (แทร็ก A · ข้อ 9)

อ้างอิง: docs/REQUIREMENTS.md · TEST-DATA.md · USER-STORIES.md · PROBLEM.md §9 · Charter: test/CHARTERS.md

## 1. ขอบเขตและแนวทาง
- ทดสอบโหมดจำลอง (`AI_MODE=mock`) ผ่านเว็บ (Playwright) และ API · ข้อมูลตาม `docs/TEST-DATA.md` · ภาพสร้างด้วย `test/fixtures/make_fixtures.py`
- ผลที่คาดคัดจาก docs ตรงตัว · ใช้ Test API (`ENABLE_TEST_API=1` + `X-Test-Key: hw-test-key`) reset และหยุด Dispatcher
- ความสำคัญ: Must = ต้องผ่านก่อนส่งมอบ · Should = ควรผ่าน
- รัน `POST /api/test/reset` ก่อนทุก TC ที่ระบุการนับ (G4 G6 G9) · แต่ละ TC ต้องอิสระต่อกัน: ระบุ setup ของตนเองหลัง reset (ห้ามพึ่งข้อมูลจาก TC ก่อนหน้า)
- การปัดเศษ okRate ครึ่งขึ้น (G9) ตรวจใน TC-G9-4 · audit ของ override ตรวจใน TC-G8-2/G8-3

## 2. Test Case ขั้นต่ำข้อ A (PROBLEM.md §9) ↔ TC

| ข้อขั้นต่ำ | TC ที่ตรง |
|---|---|
| TC-R1-1 ถึง TC-R1-4 | TC-R1-1 · TC-R1-2 · TC-R1-3 · TC-R1-4 |
| TC-R2-1 ถึง TC-R2-3 | TC-R2-1 · TC-R2-2 · TC-R2-3 |
| TC-R3-1 ถึง TC-R3-6 | TC-R3-1 · TC-R3-2 · TC-R3-3 · TC-R3-4 · TC-R3-5 · TC-R3-6 |
| TC-R4-1 ถึง TC-R4-5 | TC-R4-1 · TC-R4-2 · TC-R4-3 · TC-R4-4 · TC-R4-5 |
| TC-PRI-1 | TC-PRI-1 |
| TC-MOCK-1 | TC-MOCK-1 |

## 3. รายการ Test Case

| รหัส | ชื่อ | ข้อมูลทดสอบ | ขั้นตอน | ผลที่คาด | ความสำคัญ | FR/BR |
|---|---|---|---|---|---|---|
| TC-R1-1 | R1 wbc=1 | `r11_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `OK` | Must | R1 FR-05 FR-06 FR-12 |
| TC-R1-2 | R1 wbc=2 | `r11_w2_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `WARN` | Must | R1 FR-05 FR-06 FR-12 |
| TC-R1-3 | R1 wbc=3 | `r11_w3_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `ALERT` | Must | R1 FR-05 FR-06 FR-12 |
| TC-R1-4 | R1 wbc=4 | `r11_w4_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `ALERT` | Must | R1 FR-05 FR-06 FR-12 |
| TC-R2-1 | R2 plt=3 | `r11_w1_p3.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `OK` | Must | R2 FR-05 FR-06 FR-12 |
| TC-R2-2 | R2 plt=4 | `r11_w1_p4.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `WARN` | Must | R2 FR-05 FR-06 FR-12 |
| TC-R2-3 | R2 plt=5 | `r11_w1_p5.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `WARN` | Must | R2 FR-05 FR-06 FR-12 |
| TC-R3-1 | R3 rbc=4 | `r4_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `ALERT` | Must | R3 FR-05 FR-06 FR-12 |
| TC-R3-2 | R3 rbc=5 | `r5_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `WARN` | Must | R3 FR-05 FR-06 FR-12 |
| TC-R3-3 | R3 rbc=6 | `r6_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `WARN` | Must | R3 FR-05 FR-06 FR-12 |
| TC-R3-4 | R3 rbc=7 | `r7_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `WARN` | Must | R3 FR-05 FR-06 FR-12 |
| TC-R3-5 | R3 rbc=8 | `r8_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `OK` | Must | R3 FR-05 FR-06 FR-12 |
| TC-R3-6 | R3 rbc=9 | `r9_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `OK` | Must | R3 FR-05 FR-06 FR-12 |
| TC-R4-1 | R4 T=0 | `r0_w0_p0.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `INVALID` | Must | R4 FR-05 FR-06 FR-12 |
| TC-R4-2 | R4 T=1 | `r0_w1_p0.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `ALERT` | Must | R4 FR-05 FR-06 FR-12 |
| TC-R4-3 | R4 T=39 | `r37_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `OK` | Must | R4 FR-05 FR-06 FR-12 |
| TC-R4-4 | R4 T=40 | `r38_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `OK` | Must | R4 FR-05 FR-06 FR-12 |
| TC-R4-5 | R4 T=41 | `r39_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `INVALID` | Must | R4 FR-05 FR-06 FR-12 |
| TC-PRI-1 | ลำดับสถานะ R4+R1 | `r39_w3_p0.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `INVALID` | Must | G7 R4 R1 FR-05 |
| TC-MOCK-1 | ชื่อไฟล์ไม่ตรงรูปแบบ | `slide.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `OK` (ค่าตั้งต้น `r12_w1_p1`) | Must | FR-12 FR-05 |
| TC-G7-1 | G7 ลำดับสถานะหลายเงื่อนไข | `r6_w3_p1.jpg` · `r11_w3_p4.jpg` · `r39_w3_p0.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `ALERT` · `ALERT` · `INVALID` | Must | G7 R1 R2 R3 R4 FR-05 |
| TC-R4-6 | R4 T=2 (ค่าเพิ่ม) | `r0_w1_p1.jpg` | ล็อกอิน staff1 → /submit → เลือกไฟล์ → กด submit-send → รอสถานะสุดท้ายที่ /results → อ่าน data-status ของ result-row ตาม data-item | `ALERT` (R3) | Should | R4 R3 FR-05 |
| TC-LOGIN-1 | ล็อกอินสำเร็จและออกจากระบบ | staff1 / รหัสถูก | เปิด /login → กรอก login-username login-password → login-submit → ตรวจคุกกี้ → POST /api/auth/logout | เข้าระบบได้ · session cookie เป็น HttpOnly · หลัง logout เข้าหน้าที่ต้องล็อกอินไม่ได้ | Must | FR-01 |
| TC-LOGIN-2 | ล็อกอินรหัสผิด | staff1 / รหัสผิด | กรอกรหัสผิด → login-submit | แสดง `login-error` · ไม่สร้าง session cookie | Must | FR-01 |
| TC-G1-1 | G1 ชุด 0 ไฟล์ | ชุด 0 ไฟล์ | ที่ /submit ไม่เลือกไฟล์ → submit-send | ปฏิเสธ `submit-error` | Must | G1 FR-02 |
| TC-G1-2 | G1 ชุด 30 ไฟล์ (เส้น) | 30 ไฟล์ `slide_<i>.jpg` | เลือก 30 ไฟล์ → submit-send → ดูตาราง items | รับ 30 แถว | Must | G1 FR-02 FR-03 |
| TC-G1-3 | G1 ชุด 31 ไฟล์ | 31 ไฟล์ | เลือก 31 ไฟล์ → submit-send → ตรวจ DB | ปฏิเสธทั้งชุด (DB ไม่มีแถวใหม่) | Must | G1 FR-02 |
| TC-G1-4 | G1 ชุด 1 ไฟล์ (เส้นล่าง) | 1 ไฟล์ `slide.jpg` | ส่ง 1 ไฟล์ | รับ 1 แถว | Should | G1 FR-02 |
| TC-G2-1 | G2 ขนาด 5,242,880 ไบต์ | `size_5242880.jpg` | ส่งไฟล์เดียว | รับ | Must | G2 FR-02 |
| TC-G2-2 | G2 ขนาด 5,242,881 ไบต์ | `size_5242881.jpg` + ภาพถูก 3 ภาพ | ส่งรวมชุดเดียว → ตรวจ DB | ปฏิเสธทั้งชุด (ไม่มีแถวใดเข้า) | Must | G2 FR-02 |
| TC-G2-3 | G2 ชนิดไฟล์ผิด | `note.txt` · `anim.gif` | ส่งแต่ละไฟล์ | ปฏิเสธ | Must | G2 FR-02 |
| TC-G2-4 | G2 ตัดสินจากนามสกุล ไม่ตรวจเนื้อไฟล์ | `r11_w3_p1.jpg` เนื้อเป็นไบต์สุ่ม | ส่งไฟล์ → ดูผล | รับ · `ALERT` เหมือนไฟล์จริง (เว็บไม่ตรวจเนื้อไฟล์) | Should | G2 FR-02 R1 |
| TC-G3-1 | G3 ด่วน 4 ไฟล์ | ด่วน 4 ไฟล์ | ติ๊ก submit-urgent เลือก 4 ไฟล์ → ส่ง | รับ · `data-urgent="true"` | Must | G3 FR-02 FR-03 |
| TC-G3-2 | G3 ด่วน 5 ไฟล์ (เส้น) | ด่วน 5 ไฟล์ | ติ๊กด่วน เลือก 5 ไฟล์ → ส่ง | รับ · `data-urgent="true"` | Must | G3 FR-02 FR-03 |
| TC-G3-3 | G3 ด่วน 6 ไฟล์ | ด่วน 6 ไฟล์ | ติ๊กด่วน เลือก 6 ไฟล์ → ส่ง → ตรวจ DB | ปฏิเสธทั้งชุด | Must | G3 FR-02 |
| TC-G4-1 | G4 ลำดับ 4:1 | ปกติ 10 `n_<i>.jpg` · ด่วน 5 `u_a<i>.jpg` · ด่วน 5 `u_b<i>.jpg` | POST /api/test/dispatcher {paused:true} → ส่งปกติ 10 → ด่วน 5 → ด่วน 5 → เปิด Dispatcher → อ่าน data-seq | `data-seq`: ด่วน 4 · ปกติ 1 · ด่วน 4 · ปกติ 1 · ด่วน 2 · ปกติที่เหลือ · ไม่มีด่วนติดกันเกิน 4 ขณะมีปกติรอ · ด่วนทุกรายการถูกหยิบก่อนปกติรายการที่ 3 | Should | G4 FR-04 FR-03 |
| TC-G4-2 | G4 ไม่มีปกติรอ | ด่วน 5 ไฟล์อย่างเดียว | หยุด Dispatcher → ส่งด่วน 5 → เปิด | ด่วน 5 ติดกัน (ไม่มีปกติรอ) | Should | G4 FR-04 |
| TC-G5-1 | G5 ลองซ้ำ 3 ครั้ง | `r11_w1_p1_fail2.jpg` · `r11_w1_p1_poison.jpg` · `slide.jpg` | ส่งชุด 3 ไฟล์ → รอสถานะสุดท้าย → อ่าน data-status data-attempts | `OK` attempts 3 · `ERROR` attempts 3 · `OK` attempts 1 · request ที่ mock/NGINX log ได้รับของ poison = 3 พอดี ไม่มีครั้งที่ 4 หลังสถานะเป็น `ERROR` (รอเพิ่ม ≥ 10 วิ แล้วตรวจซ้ำ) | Should | G5 FR-04 FR-12 |
| TC-G6-1 | G6 P+n=200 | ปกติ 30×6 + 19 = 199 ค้าง + 1 ไฟล์ | หยุด Dispatcher → ส่งปกติ 30×6 และ 19 → ส่ง 1 | รับ | Must | G6 FR-02 |
| TC-G6-2 | G6 P+n=201 → 429 | reset → หยุด Dispatcher → สร้างคิวปกติค้าง P=200 (30×6 + 20) → ส่งปกติ 1 ไฟล์ | ยืนยัน P=200 ก่อนส่ง → ส่งปกติ 1 | 429 + `Retry-After: 60` · `submit-error` · ไม่บันทึกแถว | Must | G6 FR-02 |
| TC-G6-3 | G6 ชุดด่วนไม่นับ | reset → หยุด Dispatcher → สร้างคิวปกติค้าง P=200 → ด่วน 1 ไฟล์ | ยืนยัน P=200 → ส่งชุดด่วน 1 | รับ (ด่วนไม่นับ) | Must | G6 FR-02 FR-03 |
| TC-G6-4 | G6 กลุ่ม Retry-After | reset → หยุด Dispatcher → สร้างรายการปกติค้าง P=200 → ชุด 9 และชุด 17 รายการ | ยืนยัน P=200 → ส่งปกติ 9 → ยืนยัน P ยังเป็น 200 → ส่งปกติ 17 (แยกกัน) | 429 `Retry-After: 120` · `180` | Should | G6 FR-02 |
| TC-G8-1 | G8 เหตุผล 9 ตัวอักษร | `แก้ผลด่วน` · `abcdefghi` | reviewer1 → override-open → เลือก override-status → กรอก override-reason → override-submit | ปฏิเสธ `override-error` | Must | G8 FR-07 |
| TC-G8-2 | G8 เหตุผล 10 ตัวอักษร (เส้น) | `แก้ผลด่วนจ` · `abcdefghij` | เหมือน TC-G8-1 | รับ · `data-original-status` คงค่าเดิม · มีแถวใน overrides ที่ค่าตรงกับการแก้ (สถานะเดิม · สถานะใหม่ · ผู้แก้ `reviewer1` · เวลา · เหตุผล) | Must | G8 FR-07 |
| TC-G8-3 | G8 เหตุผล 11 ตัวอักษร | `แก้ผลด่วนจร` · `abcdefghijk` | เหมือน TC-G8-1 → แก้รายการเดิมอีกครั้งด้วยสถานะ/เหตุผลใหม่ | รับ · การแก้ครั้งที่ 2 เพิ่มแถวใหม่ใน overrides (append-only) แถวเดิมไม่ถูกทับหรือลบ · ค่าแถวใหม่ตรงกับการแก้ | Must | G8 FR-07 |
| TC-G9-1 | G9 70.0 ไม่แดง | reset → U1 วันเดียวกัน OK 7 · WARN 3 | ล็อกอิน reviewer1 → /report → เลือก report-date | `70.0` · `data-alert="none"` | Must | G9 G10 FR-08 |
| TC-G9-2 | G9 แก้ผลแล้วคำนวณใหม่ | reset → สร้าง U1 วันเดียวกัน OK 7 · WARN 3 ภายใน TC นี้ → แก้ OK 1 รายการ → WARN (เหตุผล ≥ 10 ตัวอักษร) | override แล้วโหลด /report ใหม่ | `60.0` · `red` | Must | G9 G10 FR-07 FR-08 |
| TC-G9-3 | G9 ตัวหาร 0 | reset → U2 มีแต่ INVALID 2 รายการ | เปิด /report | `NA` · `none` | Must | G9 FR-08 |
| TC-G9-4 | G9 ปัดครึ่งขึ้น | unit test `okRate()`: 2/3 · 1/8 (12.5) · 1/16 (6.25 → ปัดที่ 1 ตำแหน่ง) · อัตราที่ลงท้าย .05 เช่น 1/2000 (0.05) | รัน unit test เทียบค่าก่อนปัด/หลังปัด | 2/3 = 66.7 (ก่อนปัด 66.666…) · 0.05 → 0.1 · 12.5 คงที่ 12.5 · 6.25 → 6.3 · ปัดครึ่งขึ้น (ไม่ใช่ปัดแบบธนาคาร) · สีตามเส้น 70.0: ทั้งหมด < 70 → `red` | Must | G9 G10 FR-08 |
| TC-G10-1 | G10 okRate() หน่วย | unit test `okRate()`: 699/1000 · 700/1000 · 701/1000 | รัน unit test | 69.9 red · 70.0 none · 70.1 none | Must | G10 FR-08 FR-05 |
| TC-G11-1 | G11 CSV | รายงานวันที่มีข้อมูล | กด report-export-csv → เปิดไฟล์ → เทียบ report-row | หัว `date,unit,total,ok,warn,alert,invalid,error,ok_rate` · ตัวเลขตรง `report-row` | Must | G11 FR-08 |
| TC-G12-1 | G12 หน่วยอื่นไม่เห็น | staff1 ส่ง แล้ว staff2 เปิด /results | staff1 ส่ง → ล็อกอิน staff2 → /results | ไม่เห็นแถว U1 (และเห็นเฉพาะแถว U2 ของตน) | Must | G12 FR-06 FR-10 |
| TC-G12-2 | G12 admin1 ส่ง/แก้ไม่ได้ | admin1 | POST /api/submit และ override ด้วย session admin1 | 403 | Must | G12 FR-10 FR-07 |
| TC-G12-5 | G12 reviewer1 เห็นสองหน่วย · staff เห็นเฉพาะหน่วยตน | reset → staff1 ส่ง 1 (U1) · staff2 ส่ง 1 (U2) | ล็อกอิน reviewer1 → /results และ /report · ล็อกอิน staff1 → /results · ล็อกอิน staff2 → /results | reviewer1 เห็นทั้ง U1 และ U2 · staff1 เห็นเฉพาะ U1 · staff2 เห็นเฉพาะ U2 | Must | G12 FR-06 FR-10 |
| TC-G12-3 | G12 staff1 เปิด /telemetry | staff1 | เปิด /telemetry | redirect `/login` หรือ 403 | Must | G12 FR-09 FR-10 |
| TC-G12-4 | API ไม่ล็อกอิน | ไม่มี session | เรียก /api/submit และ /api/auth ต่าง ๆ โดยไม่ล็อกอิน | 401/403 | Should | G12 FR-10 |
| TC-OV-1 | ปุ่มแก้ผลเห็นเฉพาะ reviewer1 | staff1 · reviewer1 | เปิด /results ด้วยแต่ละบัญชี | `override-open` เห็นเฉพาะ `reviewer1` (staff1 ไม่เห็น · reviewer1 เห็นทั้งแถว U1 และ U2) | Must | FR-07 G12 |
| TC-RES-1 | /results แสดงแถวครบ | ส่ง ≥ 300 รายการสะสม | เปิด /results | ทุกรายการในหน้าเดียวไม่แบ่งหน้า · รายการใหม่อยู่บน · result-row มี `data-item` `data-unit` `data-urgent` `data-status` `data-original-status` `data-seq` `data-attempts` `data-upstream` `data-request-id` ครบ · รายการใหม่สุดอยู่บนสุด (เทียบ created_at/ลำดับส่ง) · แสดง rbc wbc plt | Must | FR-06 |
| TC-OB-1 | Outbox แถวเริ่มต้น | ส่ง 3 ไฟล์ ขณะหยุด Dispatcher | ตรวจตาราง items | 1 แถวต่อภาพ · `QUEUED` · `attempts=0` · `seq=NULL` · `urgent` · `unit` ผู้ส่ง · created_at | Must | FR-03 |
| TC-DISP-1 | Dispatcher ส่ง Bearer และบันทึก header | `slide.jpg` | ส่งแล้วดู data-upstream data-request-id และล็อก NGINX | ส่ง `Authorization: Bearer <AI_API_KEY>` · บันทึก `X-Request-Id` `X-Upstream` · `seq` เริ่ม 1 | Must | FR-04 |
| TC-RPT-1 | /report ค่าเริ่มต้นและฟิลด์ | วันนี้ Asia/Bangkok | เปิด /report | report-date = วันนี้ · report-row ต่อหน่วยมี data-total data-n-ok data-n-warn data-n-alert data-n-invalid data-n-error · total = รายการสถานะสุดท้าย | Must | FR-08 |
| TC-TEL-1 | /telemetry admin1 | admin1 · ส่ง 30×`slide.jpg` ก่อน | ล็อกอิน admin1 → /telemetry | telemetry-pending ถูกต้อง · upstream-row ต่อ upstream มี data-upstream data-state data-count | Must | FR-09 |
| TC-HEALTH-1 | build-stamp และ health | ทุกหน้า | GET /api/health · เปิดทุกหน้าดู build-stamp | 200 `{"status":"ok"}` · build-stamp มี `STUDENT_TAG` `AI_MODE` commit เวลา UTC | Must | FR-11 |
| TC-TESTAPI-1 | Test API และ mock | header `X-Test-Key: hw-test-key` | POST /api/test/reset · /api/test/dispatcher ทั้งมีและไม่มี ENABLE_TEST_API/คีย์ | ใช้ได้เมื่อมีทั้งสอง · reset ล้างข้อมูล · compose มี web db nginx mock-ai-0 mock-ai-1 | Must | FR-12 |
| TC-LB-1 | LB กระจาย upstream | 30 × `slide.jpg` | ส่ง → /telemetry (admin1) | `upstream-row` 2 แถว `data-count` > 0 ทั้งคู่ · log มี 2 upstream | Must | FR-09 FR-12 FR-15 |
| TC-LB-2 | Failover โหมดจำลอง (รันอัตโนมัติ · แยกจากเช็ก GPU) | 20 × `slide.jpg` | `docker compose stop mock-ai-1` → รอ 10 วิ → ส่ง 20 | 20 รายการไม่มี `ERROR` · `data-upstream` ทุกแถวเป็น mock-ai-0 · (กรณีหยุด GPU 1 จริงตาม NFR-03 เป็น GPU check ที่ตรวจบนเครื่องเช่า ดู §6) | Should | FR-04 FR-12 FR-15 G5 |
| TC-BUG-1 | BUG_MODE ไม่มีคำใบ้ | BUG_MODE=1 | เปิดทุกหน้าดูข้อความ | ไม่มีคำใบ้ใด ๆ บนหน้าเว็บ | Should | FR-13 |
| TC-AI-1 | สคริปต์ train/eval/serving ตาม DESIGN | ผล `train-log.csv` `val-log.csv` | ตรวจ schema ไฟล์และพารามิเตอร์เทรน (val 73 · ไม่ใช้ test) | assertion: epoch ตรงที่ FR-14 กำหนด · มี baseline · แบ่ง train/val (val 73) ไม่ใช้ test · threshold ตาม FR-14 · `train-log.csv` `val-log.csv` header/schema ตรง DESIGN | Should | FR-14 |
| TC-AI-2 | Serving + loadgen + eval | ชุดลับ 36 ภาพ (บนเครื่องเช่า) | รัน eval ผ่าน NGINX :8080 · loadgen c1/c2/c3 | ล้มเหลวบันทึก `answer: null` + `error` · ไม่ลองซ้ำ · มี c1 c2 c3 · assertion FR-15/NFR-01–02: p95 latency และ error rate แต่ละระดับ c1/c2/c3 ตามเกณฑ์ · status agreement ของเว็บเทียบ ground truth · ผลต่างเทียบ baseline ตามเกณฑ์ (ตรวจบนเครื่องเช่า) | Should | FR-15 |

## 4. Traceability (FR/BR → TC)

| Requirement | TC |
|---|---|
| FR-01 | TC-LOGIN-1 · TC-LOGIN-2 |
| FR-02 | TC-G1-1 · TC-G1-2 · TC-G1-3 · TC-G1-4 · TC-G2-1 · TC-G2-2 · TC-G2-3 · TC-G2-4 · TC-G3-1 · TC-G3-2 · TC-G3-3 · TC-G6-1 · TC-G6-2 · TC-G6-3 · TC-G6-4 |
| FR-03 | TC-G1-2 · TC-G3-1 · TC-G3-2 · TC-G4-1 · TC-G6-3 · TC-OB-1 |
| FR-04 | TC-G4-1 · TC-G4-2 · TC-G5-1 · TC-DISP-1 · TC-LB-2 |
| FR-05 | TC-R1-1 · TC-R1-2 · TC-R1-3 · TC-R1-4 · TC-R2-1 · TC-R2-2 · TC-R2-3 · TC-R3-1 · TC-R3-2 · TC-R3-3 · TC-R3-4 · TC-R3-5 · TC-R3-6 · TC-R4-1 · TC-R4-2 · TC-R4-3 · TC-R4-4 · TC-R4-5 · TC-PRI-1 · TC-MOCK-1 · TC-G7-1 · TC-R4-6 · TC-G10-1 |
| FR-06 | TC-R1-1 · TC-R1-2 · TC-R1-3 · TC-R1-4 · TC-R2-1 · TC-R2-2 · TC-R2-3 · TC-R3-1 · TC-R3-2 · TC-R3-3 · TC-R3-4 · TC-R3-5 · TC-R3-6 · TC-R4-1 · TC-R4-2 · TC-R4-3 · TC-R4-4 · TC-R4-5 · TC-G12-1 · TC-RES-1 |
| FR-07 | TC-G8-1 · TC-G8-2 · TC-G8-3 · TC-G9-2 · TC-G12-2 · TC-OV-1 |
| FR-08 | TC-G9-4 · TC-G9-1 · TC-G9-2 · TC-G9-3 · TC-G10-1 · TC-G11-1 · TC-RPT-1 |
| FR-09 | TC-G12-3 · TC-TEL-1 · TC-LB-1 |
| FR-10 | TC-G12-5 · TC-G12-1 · TC-G12-2 · TC-G12-3 · TC-G12-4 |
| FR-11 | TC-HEALTH-1 |
| FR-12 | TC-R1-1 · TC-R1-2 · TC-R1-3 · TC-R1-4 · TC-R2-1 · TC-R2-2 · TC-R2-3 · TC-R3-1 · TC-R3-2 · TC-R3-3 · TC-R3-4 · TC-R3-5 · TC-R3-6 · TC-R4-1 · TC-R4-2 · TC-R4-3 · TC-R4-4 · TC-R4-5 · TC-MOCK-1 · TC-G5-1 · TC-TESTAPI-1 · TC-LB-1 · TC-LB-2 |
| FR-13 | TC-BUG-1 |
| FR-14 | TC-AI-1 |
| FR-15 | TC-LB-1 · TC-LB-2 · TC-AI-2 |
| G1 | TC-G1-1 · TC-G1-2 · TC-G1-3 · TC-G1-4 |
| G2 | TC-G2-1 · TC-G2-2 · TC-G2-3 · TC-G2-4 |
| G3 | TC-G3-1 · TC-G3-2 · TC-G3-3 |
| G4 | TC-G4-1 · TC-G4-2 |
| G5 | TC-G5-1 · TC-LB-2 |
| G6 | TC-G6-1 · TC-G6-2 · TC-G6-3 · TC-G6-4 |
| G7 | TC-PRI-1 · TC-G7-1 |
| G8 | TC-G8-1 · TC-G8-2 · TC-G8-3 |
| G9 | TC-G9-4 · TC-G9-1 · TC-G9-2 · TC-G9-3 |
| G10 | TC-G9-4 · TC-G9-1 · TC-G9-2 · TC-G10-1 |
| G11 | TC-G11-1 |
| G12 | TC-G12-5 · TC-G12-1 · TC-G12-2 · TC-G12-3 · TC-G12-4 · TC-OV-1 |
| R1 | TC-R1-1 · TC-R1-2 · TC-R1-3 · TC-R1-4 · TC-PRI-1 · TC-G7-1 · TC-G2-4 |
| R2 | TC-R2-1 · TC-R2-2 · TC-R2-3 · TC-G7-1 |
| R3 | TC-R3-1 · TC-R3-2 · TC-R3-3 · TC-R3-4 · TC-R3-5 · TC-R3-6 · TC-G7-1 · TC-R4-6 |
| R4 | TC-R4-1 · TC-R4-2 · TC-R4-3 · TC-R4-4 · TC-R4-5 · TC-PRI-1 · TC-G7-1 · TC-R4-6 |

## 4.1 การจัด TC ระบบ/AI เข้า Charter
TC เหล่านี้อยู่ใน Charter เพิ่มเติม (นอก test/CHARTERS.md) · time box ใบละ 30 นาที
- **Charter จ · ระบบและ Test API:** TC-HEALTH-1 · TC-TESTAPI-1 · TC-LB-1 · TC-LB-2 · TC-DISP-1 · Risks: build-stamp ขาดฟิลด์ · Test API เปิดโดยไม่มีคีย์ · กระจายเข้า upstream เดียว · failover ล้มเหลว
- **Charter ฉ · งานเทรนและวัดผล AI:** TC-AI-1 · TC-AI-2 · Risks: ใช้ชุด test เทรน · schema log ผิด · ลองซ้ำเมื่อล้มเหลว · ขาดผล c1/c2/c3

## 5. Exit Criteria
1. TC ที่รันผ่าน ≥ 95% ของ TC ทั้งหมด
2. TC ระดับ Must ผ่าน 100%
3. บั๊กระดับสูง (High/Critical) ที่ค้าง = 0
4. ทุก FR และ BR มี TC อย่างน้อย 1 ข้อที่ผ่าน (ครอบคลุม Requirement 100%)

## 6. สิ่งที่ไม่ครอบคลุม
- NFR-01/02/07 บนเครื่อง GPU เช่า (ตรวจในขั้นวัดผลของโหมด GPU)
