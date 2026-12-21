# Test Charters · BloodCount (แทร็ก A · ข้อ 9)

Time box ทุกใบ 30 นาที · ข้อมูลตาม docs/TEST-DATA.md · TC ดูรายละเอียดใน test/TEST-PLAN.md

## Charter ก · ส่งชุด G1–G3
- **Mission:** สำรวจการตรวจชุดภาพตอนส่งว่ารับ/ปฏิเสธทั้งชุดถูกที่ค่าขอบ ขนาดชุด (G1) ขนาด/ชนิดไฟล์ (G2) และชุดด่วน (G3) โดยผิดข้อใดต้องไม่มีแถวเข้า DB
- **Areas:** `/submit` (`submit-files` `submit-urgent` `submit-send` `submit-error`) · `POST /api/submit` · ตาราง `items` · FR-02 FR-03 · BR G1 G2 G3 · US-01 US-02 US-03 · TC-G1-1..4 TC-G2-1..4 TC-G3-1..3
- **Time box:** 30 นาที
- **Risks:** off-by-one ที่ 30/31 · 5,242,880/5,242,881 ไบต์ · 5/6 ไฟล์ด่วน · ชุดผิดบางส่วนแต่บันทึกบางแถว (ผิด atomic) · เว็บตรวจเนื้อไฟล์แทนนามสกุล

## Charter ข · คิวและลองซ้ำ G4–G6
- **Mission:** สำรวจลำดับ Dispatcher 4 : 1 การลองซ้ำไม่เกิน 3 ครั้ง และเพดานคิว 429 พร้อม Retry-After
- **Areas:** Dispatcher (`FOR UPDATE SKIP LOCKED`) · `data-seq` `data-attempts` · mock `fail2` `poison` · Test API · FR-03 FR-04 FR-12 · BR G4 G5 G6 · US-04 US-05 US-06 · TC-G4-1..2 TC-G5-1 TC-G6-1..4 TC-OB-1 TC-DISP-1 TC-LB-2
- **Time box:** 30 นาที
- **Risks:** ด่วนติดกัน 5 ขณะมีปกติรอ · `seq` ถูกตั้งใหม่ตอนลองซ้ำ · ลองครั้งที่ 4 · นับ P ผิด (ด่วนถูกนับ) · Retry-After ผิดที่เส้น 8/9/17

## Charter ค · กติกา R1–R4 + G7 ค่าขอบ
- **Mission:** ตรวจสถานะที่ได้ตรงตามกติกา R1–R4 ที่ทุกค่าขอบ (ต่ำกว่า · เท่ากับ · สูงกว่าเส้น) และลำดับ INVALID > ALERT > WARN > OK
- **Areas:** `/results` `data-status` `data-original-status` · mock ชื่อไฟล์ `r<rbc>_w<wbc>_p<plt>` · FR-05 FR-06 FR-12 · BR R1 R2 R3 R4 G7 · US-08 US-09 US-10 US-11 · TC-R1-1..4 TC-R2-1..3 TC-R3-1..6 TC-R4-1..6 TC-PRI-1 TC-G7-1 TC-MOCK-1
- **Time box:** 30 นาที
- **Risks:** ใช้ `>` แทน `≥` ที่เส้น wbc=3 plt=4 rbc=5/8 · T=40 vs 41 · T=0 vs 1 · ลำดับความรุนแรงผิดเมื่อหลายกติกาชน · ชื่อไฟล์ไม่ตรงรูปแบบ

## Charter ง · สิทธิ์ รายงาน override G8–G12
- **Mission:** สำรวจการแก้ผล (เหตุผล ≥ 10 ตัวอักษร) รายงานรายวัน อัตราปกติ/สีแดง CSV และสิทธิ์ 3 บทบาททั้งหน้าเว็บและ API
- **Areas:** `override-*` · `/report` `report-row` `report-export-csv` · `/telemetry` · `/login` · FR-01 FR-06 FR-07 FR-08 FR-09 FR-10 · BR G8 G9 G10 G11 G12 · US-12 US-13 US-14 US-15 US-16 · TC-G8-1..3 TC-G9-1..3 TC-G10-1 TC-G11-1 TC-G12-1..4 TC-OV-1 TC-RPT-1 TC-TEL-1 TC-LOGIN-1..2
- **Time box:** 30 นาที
- **Risks:** เหตุผล 9 vs 10 (นับ code point ไทย) · 70.0 vs 69.9 · ปัดครึ่งขึ้น · ตัวหาร 0 ต้องเป็น NA · รายงานไม่ใช้สถานะหลังแก้ · `overrides` ถูกแก้/ลบ · `admin1` ส่งหรือแก้ได้ · API ไม่ตรวจสิทธิ์แม้หน้าเว็บซ่อน
