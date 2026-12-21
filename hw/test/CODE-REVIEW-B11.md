# CODE REVIEW · B11 · บล็อก B03–B07 (`hw/app/web/`)

## ผลตรวจอิสระ B11 · 2026-12-21

**ข้อสรุป: ผ่านตามเกณฑ์ตรวจ B03–B07 และ H7** · ตรวจซอร์สปัจจุบันเทียบ `docs/DESIGN.md`, `docs/REQUIREMENTS.md` และ `docs/TEST-DATA.md`; ไม่พบข้อแก้ไขค้างที่บล็อกการอนุมัติ

| เกณฑ์ | ผลตรวจ |
|---|---|
| `data-testid` ที่สเปกระบุ | ครบและชื่อตรง: login 4, submit 4, result 1, override 5, report 3, telemetry 2, build-stamp 1 |
| พอร์ตและ service | `web:3430`, `nginx:8080`, `db`, `mock-ai-0`, `mock-ai-1` ตรงกับสเปก |
| G1–G3/G6 และ G2 | ขนาด 5 MiB รับ, เกิน 1 ไบต์ปฏิเสธ; batch 1–30; urgent ≤5; MIME/extension ใช้ตัดสิน และไม่ตรวจ magic bytes |
| G4/G5 | G4 นับ normal ที่รอ retry, ใช้ advisory lock 43 และ `FOR UPDATE SKIP LOCKED`; G5 จำกัด 3 attempts และ timeout 60 วินาที |
| G7–G12/R1–R4 | ลำดับ severity, override, rate/CSV, role และ telemetry สอดคล้องกับสเปก; ตรวจค่าขอบจาก implementation และ unit tests |
| H7 / secret | auth และ middleware ใช้ `getSessionSecret()` แหล่งเดียว; ไม่มี fallback ใน source; ไม่มี secret → ไม่ออก/ไม่รับ session; `.env.example` มีค่า development สำหรับ clone ใหม่ |
| ฟีเจอร์นอกสเปก | ไม่พบ |

**การทดสอบ:** worker รายงาน `npx vitest run` ผ่าน 71 ข้อและข้าม 2 ข้อที่ต้องมี PostgreSQL จริง, `npx tsc --noEmit` ผ่าน และ `npx next build` ผ่าน (อ้างอิงผลจากรอบ 3 ในรายงานนี้; รอบตรวจอิสระนี้ไม่ได้รันคำสั่งซ้ำ)

**ข้อแก้ไขระดับสูงค้าง:** ไม่มี

---

- ผู้ตรวจ/ผู้แก้ (worker): `yolo1` · วันที่ 2026-12-21 · run `20261221-121641-ygsu` · **ฉบับแก้ไขรอบที่ 3** (รอบ 2 แก้ตาม `B11.r1.review.md` · รอบ 3 แก้ H7 ตามผลตรวจ r2)
- อ้างอิงสเปก: `hw/docs/DESIGN.md` · `REQUIREMENTS.md` · `TEST-DATA.md` (ไม่ได้เปิด `BUGS-SECRET.md` ตามกติกา · ตรวจ R1–R4 เฉพาะโหมดปกติ `BUG_MODE` ไม่ตั้งค่า)
- ขอบเขต: B03 ส่งชุด (`/api/submit` · `/submit` · `lib/submit-rules.ts`) · B04 Dispatcher/Test API/telemetry (`lib/dispatcher.ts` · `lib/selection.ts` · `app/api/test/*` · `/telemetry`) · B05 `lib/rules.ts` (พฤติกรรม) · B06 แก้ผล/`/results` · B07 `/report` + CSV
- ระดับ: **สูง** = ผิดสเปก/กติกาที่ค่าขอบ หรือทำให้ข้อตรวจ V1–V17 ล้ม → แก้ในรอบนี้ครบทุกข้อ · **กลาง** = ผิดสเปกบางส่วน/เสี่ยง · **ต่ำ** = ความเรียบร้อย
- เลขบรรทัดเป็นของโค้ด **หลังแก้รอบที่ 2** (ยกเว้น H7 ใช้เลขบรรทัดหลังแก้รอบที่ 3)

## สรุป

| ระดับ | จำนวน | แก้แล้ว |
|---|---|---|
| สูง | 7 | **7 ครบ** (H1–H4 รอบแรก · H5 รอบตรวจซ้ำ · H6 PostgreSQL รอบที่ 2 · **H7 SESSION_SECRET รอบที่ 3**) |
| กลาง | 7 | 5 (M1–M4 · M6 = H5) · M5 แก้ส่วนหลักไปพร้อม H6 · M7 นอกขอบเขต (B02) |
| ต่ำ | 7 | 0 (แนะนำเท่านั้น) |
| CONFLICT | 1 | ปิดแล้ว · แก้โค้ดให้ตรงสเปก (H6) |

ผลเทสล่าสุด (รอบที่ 3): `cd hw/app/web && npx vitest run` → **11 ไฟล์ · 71 ผ่าน · 2 ข้าม** (2 ข้อที่ข้ามต้องมี PostgreSQL จริง) · `npx tsc --noEmit` → exit 0 · `npx next build` → ผ่าน · (รอบที่ 2: `TEST_DATABASE_URL=…` กับ `postgres:16-alpine` → 69/69 ผ่าน · รอบ 3 ไม่ได้รันซ้ำกับ PostgreSQL จริง)

---

## ระดับสูงจากรอบแรก (แก้แล้วทุกข้อในรายการนี้)

### H1 · `/api/submit` รับชุดที่ body > 10 MB ไม่ได้ (FR-02 ต้อง ≥ 160 MB)
- **ไฟล์:** `web/next.config.mjs:5` (ต้นเหตุร่วม `web/middleware.ts:30` matcher ครอบ `/api/submit`)
- **ปัญหา:** Next 15.5.29 มี `experimental.middlewareClientMaxBodySize` ค่าเริ่ม 10 MB เมื่อมี middleware ครอบ route ตัว body ถูกตัดเหลือ 10 MB แล้ว `request.formData()` พัง → 400 · ยืนยันจริงด้วย `next dev`: 1 × 5 MiB → 201 แต่ 3 × 5 MiB → **400 `อ่านชุดไฟล์ไม่สำเร็จ`** และล็อก `Request body exceeded 10MB for /api/submit` · ชุด 2 ไฟล์ขนาด 5 MiB ก็ล้มแล้ว (TC-G2-1/TC-G2-2 · V7 · NFR-04)
- **วิธีแก้:** ตั้ง `experimental: { middlewareClientMaxBodySize: '200mb' }` (≥ 160 MB · เท่ากับ `client_max_body_size 200m` ของ B08)
- **ยืนยัน:** หลังแก้ 3 × 5 MiB → 201 · **30 × 5 MiB (≈157 MB) → 201** บันทึก 33 แถว 173,015,040 ไบต์ · ไฟล์ 5,242,881 ไบต์ยังได้ 400 · เทส `H1` ใน `tests/b11-review.test.ts`

### H2 · Dispatcher นับกรอบทุกกรอบ ไม่กรอง `conf ≥ conf_threshold`
- **ไฟล์:** `web/lib/dispatcher.ts:81` · ใหม่ `web/lib/answer.ts`
- **ปัญหา:** DESIGN §5.3 / REQUIREMENTS นิยาม `answer` = จำนวนกรอบที่ `conf ≥ conf_threshold` แต่โค้ดนับทุกกรอบใน `boxes` (upstream ส่งทุกกรอบที่ `conf ≥ 0.10`) → โหมด GPU นับเกิน → สถานะผิด (R1–R4) · โหมด mock ไม่เห็นเพราะ `conf=0.9` ทุกกรอบ · และไม่ตรวจว่า `conf_threshold` มีจริง
- **วิธีแก้:** แยกฟังก์ชันบริสุทธิ์ `answerFromDetect(payload)` นับต่อคลาสเฉพาะ `conf ≥ conf_threshold` · คำตอบ 200 ที่ไม่มี `boxes` array หรือ `conf_threshold` ตัวเลข = ไม่สำเร็จ (`bad_json`) ตาม §6.3 “HTTP 200 และ JSON ถูกต้อง”
- **ยืนยัน:** เทส `H2` (ค่าเท่าเส้น 0.25 นับ · 0.2499 ไม่นับ) · e2e กับ mock จำลองที่เพิ่มกรอบ WBC conf 0.12: `r11_w1_p1` ได้ `wbc=1` → `OK` ถูกต้อง

### H3 · G8 นับความยาวเหตุผลโดยไม่ตัดช่องว่างหัวท้าย
- **ไฟล์:** `web/lib/override.ts:11` และ `:28`
- **ปัญหา:** REQUIREMENTS (นิยามท้ายหัวเอกสาร): “ความยาวข้อความนับเป็น Unicode code point **หลังตัดช่องว่างหัวท้าย**” · โค้ดเดิม `Array.from(reason).length` → `"  แก้ผลด่วน  "` (9 ตัวจริง) ถูกรับ = ผิดค่าขอบ 9 → ปฏิเสธ
- **วิธีแก้:** `Array.from(reason.trim()).length` และเก็บ `reason` ที่ trim แล้วลง `overrides`
- **ยืนยัน:** เทสเดิม 28 ข้อของ G8 ยังผ่าน + เทส `H3` (9 + ช่องว่าง → 400 · 10 + ช่องว่าง → รับ เก็บข้อความที่ trim)

### H4 · หน้า `/submit` ส่งชุด 0 ไฟล์ไม่ได้ → `submit-error` ไม่มีข้อความ (TC-G1-1 · V7)
- **ไฟล์:** `web/app/submit/submit-form.tsx:25`
- **ปัญหา:** `<input … required>` ทำให้เบราว์เซอร์บล็อก submit ด้วย validation ของตัวเอง `onSubmit` ไม่ถูกเรียก → ไม่มีข้อความใน `submit-error` ตามที่ TC-G1-1 คาด (“ชุด 0 ไฟล์ → ปฏิเสธ `submit-error`”)
- **วิธีแก้:** เอา `required` ออก ให้ API ตอบ 400 `เลือกไฟล์ 1–30 ไฟล์` แล้วแสดงใน `submit-error` (ยืนยัน API: ไม่มีไฟล์ → 400 ข้อความนี้)

---

## ระดับกลาง

### M1 · ข้อความ “รับชุดงานแล้ว” แสดงใน `submit-error` (แก้แล้ว)
- **ไฟล์:** `web/app/submit/submit-form.tsx:17-18, 29`
- **ปัญหา:** DESIGN §7 ส่วนที่ 4: `submit-error` ใช้กับคำขอที่ถูกปฏิเสธ · เดิมข้อความสำเร็จก็ใส่ใน `submit-error` → ชุดทดสอบที่ตรวจว่า `submit-error` มีข้อความ/มองเห็นได้จะผ่านผิด ๆ แม้ชุดถูกรับ
- **วิธีแก้:** แยกข้อความสำเร็จไปที่ `<p role="status">` (ไม่มี testid) · `submit-error` มีข้อความเฉพาะเมื่อ 400/401/403/429

### M2 · รายการที่ล้มเหลวไม่บันทึก `X-Upstream` / `X-Request-Id` (แก้แล้ว)
- **ไฟล์:** `web/lib/dispatcher.ts:55-63, 89-91`
- **ปัญหา:** DESIGN §7: `data-upstream` / `data-request-id` = ค่าของ **คำตอบล่าสุด** · เดิมบันทึกเฉพาะเมื่อสำเร็จ รายการ `poison` → `ERROR` จึงมีค่าว่างแม้ได้คำตอบ 500 จาก NGINX
- **วิธีแก้:** `failItem` รับ header ของคำตอบ (ถ้ามี) แล้วบันทึกด้วย `COALESCE` (ไม่มีคำตอบ เช่นเชื่อมต่อไม่ได้ → คงค่าเดิม) · `last_error` ใช้รูปแบบ `http_<code>`/`bad_json` ตาม §5.6
- **ยืนยัน:** e2e: `r11_w1_p1_poison.jpg` → `ERROR` `attempts=3` `data-upstream` และ `data-request-id` (32 hex) มีค่า

### M3 · worker ของ Dispatcher ตายถาวรเมื่อเกิด exception นอก `processOne` (แก้แล้ว)
- **ไฟล์:** `web/lib/dispatcher.ts:94-106`
- **ปัญหา:** `void worker()` ไม่มี try/catch รอบ `claimOne()` · ถ้า DB โยน error ครั้งเดียว worker ตัวนั้นหายไปจนรีสตาร์ต (8 ตัวลดลงเรื่อย ๆ → NFR-04 30 รายการ/60 วิ เสี่ยง)
- **วิธีแก้:** ครอบ loop ด้วย try/catch · log แล้วรอ 1 วิ แล้วทำต่อ · รอบที่ 2: ถ้าหยิบรายการไปแล้วแต่เขียนผลไม่สำเร็จ จะเรียก `failItem(…,'dispatcher_error')` เพื่อไม่ให้รายการค้าง `PROCESSING`

### M4 · `claimOne` อ่าน BLOB ภาพของทุกรายการ QUEUED ทุกครั้งที่หยิบ (แก้แล้ว)
- **ไฟล์:** `web/lib/dispatcher.ts:18-25`
- **ปัญหา:** `SELECT … image FROM items WHERE status='QUEUED'` ทุกการหยิบ (8 worker · ทุก 200 ms) · คิว 200 × 5 MiB = อ่าน ~1 GB ต่อครั้ง → ช้า/หน่วยความจำพุ่ง
- **วิธีแก้:** เลือก candidate โดยไม่อ่าน `image` แล้วอ่านภาพเฉพาะรายการที่ถูกเลือก (ใน transaction เดิม) · ตรรกะ G4 ไม่เปลี่ยน

### M5 · race หลัง `/api/test/reset`: id ถูกใช้ซ้ำ (ส่วนหลักแก้แล้วพร้อม H6)
- **ไฟล์:** `web/app/api/test/reset/route.ts:8-13` · `web/db/schema.sql` (`items.id BIGINT GENERATED BY DEFAULT AS IDENTITY`)
- **ปัญหา (รอบแรก):** SQLite `INTEGER PRIMARY KEY` เริ่ม id ใหม่หลัง `DELETE` → คำตอบของรายการเก่าที่ค้างอยู่ตอน reset จะ `UPDATE … WHERE id=?` ทับรายการใหม่ที่ได้ id เดียวกัน
- **สถานะรอบที่ 2:** PostgreSQL identity **ไม่ย้อนเลขหลัง `DELETE`** (reset ไม่ใช้ `TRUNCATE … RESTART IDENTITY`) → ผลเก่าเขียนทับรายการใหม่ไม่ได้แล้ว (ยืนยัน e2e: หลัง reset รายการแรกได้ `id=36` และ `data-seq=1`) · reset ถือ advisory lock 42 และ 43 จึงไม่สลับกับการรับชุดหรือการหยิบงาน
- **ที่เหลือ (ระดับต่ำ):** คำตอบของคำขอที่ค้างตอน reset ยังเพิ่ม `upstream_stats.count_ok` หลัง reset ได้ ถ้าต้องการกันจริงให้เก็บ "รุ่น reset" ไว้กับรายการที่หยิบ (ไม่แก้ในรอบนี้ เพราะเป็นงานเพิ่ม)

### M6 · `staff` เปิด `/report` และ CSV ได้ (แก้แล้วในรอบตรวจซ้ำ = H5)
- **ไฟล์:** `web/middleware.ts:26` · `web/lib/auth.ts:46` (`canAccess(…'report')`) · `web/app/report/page.tsx:13`
- **ปัญหา:** G12: “ผู้ส่งงาน: ส่ง + ดูผลหน่วยตัวเอง · ผู้ตรวจทาน: ดูทุกหน่วย แก้ผล **ดูรายงาน**” และ US-14/US-15 เป็นของผู้ตรวจทาน · โค้ดให้ staff ดูรายงานหน่วยตัวเอง = สิทธิ์เกินสเปก
- **วิธีแก้:** `/report` และ `/api/report/*` ให้ `reviewer` เท่านั้น (ดู H5) · e2e รอบที่ 2: staff1 เปิด `/report` → 307 ไป `/login` · `/api/report/csv` → 403

### M7 · cookie session เป็น `Secure` เมื่อ `NODE_ENV=production` แต่ระบบเปิดผ่าน HTTP (นอกขอบเขต B02 · ยังไม่แก้)
- **ไฟล์:** `web/app/api/auth/login/route.ts:10`
- **ปัญหา:** container รัน `npm start` (`next start` → production) ที่ `http://…:3430` · cookie `Secure` บน HTTP ใช้ได้เฉพาะ host ที่เบราว์เซอร์ถือว่า localhost · ถ้าชุดทดสอบเข้าผ่านชื่อ host อื่น (เช่น `http://web:3430` ในเครือข่าย docker หรือ IP เครื่อง) หรือใช้ WebKit → ไม่มี session → V1–V14 ล้มทั้งหมด
- **วิธีแก้ที่แนะนำ:** ให้ B02/ผู้ควบคุมตัดสิน เช่น `secure: process.env.COOKIE_SECURE === '1'` (ค่าเริ่ม false สำหรับโหมดจำลอง HTTP)

---

## ระดับต่ำ (แนะนำ ไม่ได้แก้)

| # | ไฟล์:บรรทัด | ปัญหา | วิธีแก้ที่แนะนำ |
|---|---|---|---|
| L1 | `web/lib/submit-rules.ts:11` | ชื่อไฟล์ไม่มีจุดแต่ชื่อเป็น `jpg` (เช่น `jpg`) ถูกนับว่านามสกุล `.jpg` | ใช้ `/\.(jpe?g|png)$/i.test(name)` |
| L2 | `web/app/api/submit/route.ts:12` | `urgent` รับเฉพาะสตริง `'true'` (`on`/`1` = ปกติ) · UI ส่ง `'true'` ถูกแล้ว | ยอมรับ `true`/`on`/`1` ถ้าชุดทดสอบเรียก API ตรง |
| L3 | `web/app/api/submit/route.ts:13-22` | ตรวจ G1–G3 ก่อนตรวจสิทธิ์ (ผู้ไม่มีสิทธิ์ + ชุดผิดได้ 400 แทน 403) · ปัจจุบัน middleware ตอบ 401/403 ก่อนถึง route แล้ว จึงไม่กระทบ | ย้ายตรวจ session ขึ้นก่อน (defense-in-depth) |
| L4 | `web/lib/dispatcher.ts` | รายการค้าง `PROCESSING` เมื่อ server รีสตาร์ตกลางคัน ไม่มีการคืนคิว | ตอน `startDispatcher` คืน `PROCESSING` → `QUEUED` |
| L5 | `web/app/results/page.tsx:12` · `web/app/telemetry/page.tsx` | หน้าไม่ตรวจ role เอง พึ่ง middleware อย่างเดียว | เรียก `canAccess` ในหน้า (กันพลาดถ้า matcher เปลี่ยน) |
| L6 | `web/lib/dispatcher.ts` | DESIGN §8 วาง Dispatcher ที่ `web/dispatcher/` แต่โค้ดอยู่ `web/lib/dispatcher.ts` | ย้ายหรือบันทึกใน README (ไม่กระทบการทำงาน) |
| L7 | `web/Dockerfile:6` | ไม่มี `.dockerignore` → `COPY . .` คัด `node_modules` `.next` และไฟล์เก่า `data/bloodcount.sqlite` ของเครื่อง host ทับของ image | เพิ่ม `web/.dockerignore` (`node_modules` `.next` `data`) · ลบ `web/data/bloodcount.sqlite` ที่ไม่ใช้แล้ว (ไม่ได้ลบเองเพราะเป็นข้อมูล) |

แก้เพิ่ม (กลาง/FR) · **FR-06 `/results` ต้องแสดง `rbc` `wbc` `plt`** · เดิมไม่แสดง → เพิ่มคอลัมน์ `RBC · WBC · PLT` ใน `web/app/results/page.tsx:14, 20` (ไม่เปลี่ยน testid/แอตทริบิวต์)

---

## CONFLICT (ปิดแล้วในรอบที่ 2)
- รอบแรกพบว่า DESIGN §1–§3, §6.1–6.2, FR-04 และ NFR-06 กำหนด **PostgreSQL** + `pg_advisory_xact_lock` + `FOR UPDATE SKIP LOCKED` แต่โค้ดใช้ SQLite · ผู้ตรวจยกระดับเป็น H6 (บล็อกการอนุมัติ) · รอบที่ 2 แก้โค้ดให้ตรงสเปกแล้ว ไม่ต้องรอผู้ตัดสิน (รายละเอียดใน H6)

---

## รายการที่ตรวจแล้วถูกต้อง
- **data-testid ครบ 20 ตัวตรง DESIGN §7 ส่วนที่ 4** (`login-*` 4 · `submit-*` 4 · `result-row` · `override-*` 5 · `report-*` 3 · `telemetry-pending` · `upstream-row` · `build-stamp`) · แอตทริบิวต์ `result-row` (`data-item` ชื่อไฟล์ตรงตัว · `data-unit` · `data-urgent` · `data-status` · `data-original-status` ว่างจนได้สถานะสุดท้าย · `data-seq` · `data-attempts` · `data-upstream` · `data-request-id`) · `report-row` (`data-ok-rate` `data-alert` `data-total` `data-n-*`) · `upstream-row` (`data-upstream` `data-state` `data-count`) ตรงหมด
- **G1/G2/G3** ตรวจก่อนแตะ DB · G2 ใช้นามสกุล **หรือ** MIME + ขนาด 5,242,880 · **ไม่ตรวจ magic bytes ไม่ decode ภาพ** (ยืนยัน: ไฟล์ไบต์สุ่มชื่อ `r6_w3_p1.jpg` → `ALERT`) · ไม่เปลี่ยนชื่อไฟล์
- **G6** P = ปกติ QUEUED+PROCESSING ใน transaction เดียวกับ INSERT ที่ถือ `pg_advisory_xact_lock(42)` (รอบที่ 2) · 199/200 รับ · 201 → 429 `Retry-After` = max(60, ⌈(P+n−200)/8⌉×60) · 8→60 · 9→120 · 17→180 · ด่วนไม่นับ
- **G4** `selectNext` ตรง pseudo-code §6.2 · หยิบใน transaction ที่ถือ `pg_advisory_xact_lock(43)` + `FOR UPDATE SKIP LOCKED` (รอบที่ 2) (has_normal นับปกติที่รอลองใหม่ · streak ≥ 4 → ปกติ · ไม่มีปกติรอ → ด่วนต่อได้) · `seq` ตั้งเฉพาะครั้งแรก · ไม่หยิบซ้ำเมื่อหลาย worker
- **G5** `X-Attempt` 1/2/3 ทุกคำขอ · timeout 60 วิ · `fail2` → OK attempts 3 · `poison` → ERROR attempts 3 · retry `next_try_at = now + 1s` คง `seq` (ยืนยัน e2e)
- **R1–R4 + G7** (BUG_MODE ไม่ตั้ง): ทุก 23 แถวของ TEST-DATA ส่วน 2 ให้สถานะตรง (สคริปต์ตรวจแยก)
- **G8** reviewer เท่านั้น (admin/staff → 403) · เฉพาะ OK/WARN/ALERT/INVALID · `original_status` ไม่เปลี่ยน · `overrides` append-only
- **G9/G10/G11** ok_rate จำนวนเต็มปัดครึ่งขึ้น (2/3→66.7 · 1/8→12.5 · 1/2000→0.1 · 699/1000→69.9 red · 700→none) · NA ไม่แดง · CSV หัว 9 คอลัมน์ ตัวเลขตรง `report-row` · `/report` ค่าเริ่ม = วันนี้ Asia/Bangkok · `total` ไม่นับ QUEUED/PROCESSING
- **§6.4 telemetry** `X-Upstream` หลายที่อยู่ = ตัวก่อนล้ม ตัวสุดท้ายตอบ · down เมื่อ `last_failed` หรือเก่ากว่า 30 วิขณะตัวอื่นสด · `telemetry-pending` = P
- **Test API** ต้อง `ENABLE_TEST_API=1` + `X-Test-Key` · reset ล้าง items/batches/overrides/upstream_stats + `next_seq=1` `urgent_streak=0` `paused=0` คง users
- **secret ในโค้ด:** รอบตรวจ r2 พบ fallback `SESSION_SECRET` แบบค่าคงที่ใน `web/lib/auth.ts:8` และ `web/middleware.ts:3` (H7) · **แก้แล้วในรอบที่ 3** ไม่มี fallback ในโค้ดแล้ว · ค่าโหมดจำลอง `mock-key`/`hw-test-key` มาจากสเปกและ env

## ไฟล์ที่แก้ในรอบแรก
- `web/next.config.mjs` (H1) · `web/lib/answer.ts` ใหม่ (H2) · `web/lib/dispatcher.ts` (H2 M2 M3 M4) · `web/lib/override.ts` (H3) · `web/app/submit/submit-form.tsx` (H4 M1) · `web/app/results/page.tsx` (FR-06) · `web/tests/b11-review.test.ts` ใหม่ (เทสถดถอย + ค่าขอบที่ยังไม่ครอบ: G1 2/29 · G2 5,242,879/.png/.txt/ชุดผสม · G6 P+n=199 และ Retry-After 8/16)
- (รอบแรก) ไม่ได้แก้เทสเดิมใด · ไม่ได้แตะ `hw/docs/` · ไม่ได้เปิด `BUGS-SECRET.md`

## วิธีตรวจซ้ำ
```bash
cd hw/app/web
npx vitest run      # รอบที่ 3: 11 files · 71 passed · 2 skipped
npx tsc --noEmit    # exit 0
# เทส concurrency กับ PostgreSQL จริง (ตารางในฐานนั้นถูกล้าง):
docker run -d --name b11-pg -e POSTGRES_USER=bloodcount -e POSTGRES_PASSWORD=bloodcount -e POSTGRES_DB=bloodcount -p 55432:5432 postgres:16-alpine
TEST_DATABASE_URL=postgresql://bloodcount:bloodcount@127.0.0.1:55432/bloodcount npx vitest run   # 69 passed
```
รอบแรก: การยืนยัน H1/H2/H4/M2 ใช้ `next dev` พอร์ตทดสอบ + SQLite ชั่วคราวใน `/tmp` + mock จำลองตาม contract §5.3 · รอบที่ 2: ใช้ `next start` (build production) + `postgres:16-alpine` ใน docker + mock Node ตาม contract (ดู H6)

---

## ผลตรวจซ้ำ B11 · 2026-12-21

ตรวจโค้ดจริงกับ `DESIGN.md`, `REQUIREMENTS.md` และ `TEST-DATA.md` ซ้ำแล้ว; ตัวระบุ `data-testid` ในรายการตรวจ 20 ตัวตรงตามสเปก, compose มี service `web`, `db`, `nginx`, `mock-ai-0`, `mock-ai-1` และพอร์ตเว็บ/NGINX เป็น `3430`/`8080`. G2 ตัดสินจากนามสกุลหรือ MIME และขนาด โดยไม่มีการอ่าน magic bytes หรือ decode ภาพ. ค่าขอบ R1–R4, G1–G11 ที่ตรวจในโค้ดและเทสตรงตามสเปก.

### H5 · รายงานรั่วให้ staff (แก้แล้ว)
- **ไฟล์:** `web/lib/auth.ts:46` เดิม · `web/middleware.ts:26` เดิม
- **ปัญหา:** G12 ระบุให้ผู้ตรวจทานดูรายงาน; staff เปิด `/report` และ `/api/report/csv` ได้ จึงเห็นข้อมูลรายงานแม้จำกัดไว้หน่วยตัวเอง.
- **วิธีแก้:** จำกัด `canAccess(..., 'report')` และ middleware ของ `/report` กับ `/api/report/*` ให้ reviewer เท่านั้น. เพิ่ม unit test ใน `web/tests/access.test.ts` ครอบคลุม staff1, staff2, reviewer1 และ admin1.
- **ผล:** แก้แล้ว; unit tests ผ่าน.

### H6 · เว็บไม่ใช้ PostgreSQL ตามสเปก (รอบตรวจซ้ำพบ · **แก้แล้วในรอบที่ 2**)
- **ไฟล์เดิม:** `web/lib/db.ts:1-17` (เปิด SQLite ด้วย `better-sqlite3`) · `docker-compose.yml:15,21-33` (ส่ง `DATABASE_URL` และรอ service `db` ที่เว็บไม่อ่าน)
- **ปัญหา:** DESIGN §1–§3, §6.1–6.2, FR-04 และ NFR-06 กำหนด PostgreSQL, `pg_advisory_xact_lock(42)` ตอนรับชุด, `pg_advisory_xact_lock(43)` + `FOR UPDATE SKIP LOCKED` ตอนหยิบงาน แต่โค้ดใช้ SQLite ในไฟล์ภายใน container (ข้อมูลหายเมื่อสร้าง container ใหม่ และ service `db` เปิดค้างไว้เฉย ๆ)
- **วิธีแก้ (ทำแล้ว · ไม่เพิ่มฟีเจอร์ พฤติกรรมเดิมทุกข้อ):**
  - `web/lib/db.ts:1-110` ใช้ `pg` `Pool` จาก `DATABASE_URL` (ค่าใน compose) · ต่อแบบ lazy (`next build` ไม่ต้องมี DB) · ตอนเริ่มรัน `db/schema.sql` ใต้ `pg_advisory_xact_lock(41)` แล้ว seed บัญชีทดสอบด้วย `ON CONFLICT DO NOTHING` ถ้าต่อ DB ไม่ได้จะลองใหม่ในการเรียกครั้งถัดไป · `Db.tx()` = `BEGIN … COMMIT` บน connection เดียว และ `ROLLBACK` เมื่อเกิด error
  - `web/db/schema.sql:1-36` ใช้ชนิดตาม ER §2: `boolean` `bytea` `jsonb` `timestamptz` `bigint` identity และ `local_date date DEFAULT (now() AT TIME ZONE 'Asia/Bangkok')::date`
  - `web/lib/submit.ts:8-26` (ย้ายจาก `app/api/submit/route.ts`) **G6** เป็น `BEGIN` → `pg_advisory_xact_lock(42)` → นับ P → `INSERT` batch + items → `COMMIT` ตาม §6.1 · route อ่านไบต์ไฟล์ครบก่อนเปิด transaction
  - `web/lib/dispatcher.ts:12-32` **G4** ใช้ transaction เดียว: `pg_advisory_xact_lock(43)` → `dispatcher_state … FOR UPDATE` → `selectNext` (ใช้ `now()` ของ DB) → `SELECT … FOR UPDATE SKIP LOCKED` → `PROCESSING` · `attempts+1` · `seq = COALESCE(seq,next_seq)` · `failItem` ใช้ `now() + interval '1 second'` (G5)
  - `web/app/api/test/reset/route.ts:8-13` ถือ lock 42 และ 43 ก่อนล้างตาราง · `web/app/telemetry/page.tsx:7` ให้ PostgreSQL คำนวณอายุ `last_ok_at` (ใช้นาฬิกาเดียวกับตอนเขียน)
  - ทุก query ใน `lib/auth.ts` `lib/override.ts` (`SELECT … FOR UPDATE`) `lib/report.ts` `app/results` `app/report` `app/api/*` เปลี่ยนเป็น async + `$n`
  - `package.json` เอา `better-sqlite3` ออกแล้วเพิ่ม `pg` · เทสใช้ `@electric-sql/pglite` (PostgreSQL แบบ WASM ใน process) · `next.config.mjs` `serverExternalPackages: ['pg']` · `Dockerfile:7` เลิกสร้าง `/data`
- **เทส:** เทสเดิม 5 ไฟล์ที่เปิด SQLite (`migrate` `seed` `override` `report` `b11-review`) **เปลี่ยนเฉพาะส่วนเตรียมข้อมูล** ให้ใช้ PGlite ผ่าน `tests/helpers/pglite.ts` ส่วนค่าที่ assert ไม่เปลี่ยน · เพิ่ม `tests/postgres.test.ts`:
  - PGlite: G6 ค่าขอบ 199/200/201 · Retry-After 60/120 · ด่วนไม่นับ · ถูกปฏิเสธแล้วไม่เขียนอะไรลง DB · G4 ผ่าน DB (`u1–u4, n1, u5, n2` · seq ตามลำดับหยิบ · `paused`) · G5 (คง seq · รอ `next_try_at` · ERROR ครั้งที่ 3 · เก็บ header)
  - PostgreSQL จริง (`TEST_DATABASE_URL`): worker 8 ตัวหยิบ 40 รายการพร้อมกัน แต่ละรายการถูกหยิบครั้งเดียว seq 1..40 ไม่ซ้ำและไม่ขาด · P=190 + ส่ง 10 ชุด × 8 พร้อมกัน ได้ 201 หนึ่งชุด อีก 9 ชุดได้ Retry-After 60 และ P=198
  - **Mutation check:** ลบ `pg_advisory_xact_lock(42)` ออกชั่วคราว เทส G6 race ล้ม 3/3 ครั้ง · ใส่คืนแล้วผ่าน 3/3 ครั้ง
- **e2e (`next start` + `postgres:16-alpine` + mock Node ตาม contract §5.3):** ส่งชุดได้ 201 · 0 ไฟล์ได้ 400 · reviewer ส่งงานได้ 403 · ลำดับด่วนได้ seq 1–2 ก่อนปกติ · `fail2` ได้ OK ใน 3 ครั้ง · `poison` ได้ ERROR ใน 3 ครั้งพร้อม upstream และ request-id · กรอบ conf 0.12 ไม่ถูกนับ · override 9 ตัว + ช่องว่างได้ 400 · 10 ตัวได้ OK (`original_status` คงเดิม) · id เกิน bigint ได้ 404 · `report-row` และ CSV ตรงกัน · staff เปิด `/report` ไม่ได้ · ส่ง 30 × 5 MiB ได้ 201 (157,286,400 ไบต์ลง `bytea` ใน 0.7 วิ) · 5,242,881 ไบต์ได้ 400 · หลัง reset ได้ `data-seq=1`
- **ข้อจำกัด:** สร้าง image ด้วย `docker build` ในเครื่องนี้ไม่ได้ (`RUN` ทุกขั้นล้มด้วย `rosetta error … runc` แม้ใช้ `package.json` เดิม จึงเป็นปัญหาของเครื่อง ไม่ใช่โค้ด) · ยืนยันแทนแล้วว่า `npm ci` กับ lockfile ใหม่ผ่าน และ `next build` ผ่าน · ยังไม่ได้รัน `docker compose up` ทั้งชุด

### ผลตรวจและเทสล่าสุด (รอบที่ 2)
- `cd hw/app/web && npx vitest run` → **10 files · 67 passed · 2 skipped** (2 ข้อเป็นเทส concurrency ที่ต้องมี `TEST_DATABASE_URL`)
- `TEST_DATABASE_URL=postgresql://…@127.0.0.1:55432/bloodcount npx vitest run` (`postgres:16-alpine`) → **10 files · 69 passed**
- `npx tsc --noEmit` → exit 0 · `npx next build` → ผ่าน
- ข้อระดับสูง H1–H6 แก้ครบทุกข้อ

## ผลตรวจ B11 เพิ่มเติม · 2026-12-21

### H7 · ค่า session signing secret แบบตายตัวทำให้ปลอม session ได้ (**แก้แล้วในรอบที่ 3**)
- **ไฟล์:** `web/lib/auth.ts:8` เดิม · `web/middleware.ts:3` เดิม
- **ปัญหา:** เมื่อไม่ได้ตั้ง `SESSION_SECRET` ทั้งตัวสร้าง/ตรวจ session และ middleware ใช้ค่า `bloodcount-local-development-session-secret` ที่ฝังอยู่ใน source code. ผู้ที่รู้ค่านี้สามารถสร้าง cookie ลายเซ็นถูกต้องและปลอม role เช่น `reviewer` หรือ `admin` เพื่อผ่าน middleware และเข้าถึงข้อมูล/endpoint ที่จำกัดสิทธิ์ได้. จึงไม่ผ่านเกณฑ์ตรวจว่าไม่มี secret ในโค้ด และเป็นช่องโหว่การยืนยันตัวตนระดับสูง.
- **วิธีแก้:** เอา fallback คงที่ออกจากทั้งสองไฟล์; บังคับให้ `SESSION_SECRET` ถูกตั้งก่อนให้บริการเริ่มทำงาน และให้ auth กับ middleware อ่านค่าจากแหล่งเดียวกัน. เพิ่มการตรวจกรณีไม่มีค่าเพื่อให้ระบบปฏิเสธการเริ่ม/การออก session แทนการใช้ค่าที่เดาได้.
- **สถานะ:** แก้แล้วในรอบที่ 3 (ด้านล่าง).

ข้อสรุปของรอบ r2: H1–H6 ถูกแก้ตามรายงานเดิม แต่ H7 ยังเปิดอยู่ จึงยังไม่อนุมัติ B11 · **รอบที่ 3 แก้ H7 แล้ว (รายละเอียดด้านล่าง)**

### H7 · สิ่งที่แก้ในรอบที่ 3
- **แหล่งเดียว:** ไฟล์ใหม่ `web/lib/session-secret.ts:3` `getSessionSecret()` อ่าน `process.env.SESSION_SECRET` ตอนเรียก (ไม่ใช่ค่าคงที่ตอนโหลดโมดูล) · ค่าว่างหรือมีแต่ช่องว่างถือว่า**ไม่มีค่า** → คืน `null` · ไม่มีค่า fallback · ไฟล์นี้ไม่ import โมดูล Node จึงใช้ได้ทั้ง Node และ Edge
- `web/lib/auth.ts:17-18` `createSession` เรียก `getSessionSecret()` ถ้าไม่มีค่าจะ throw `SessionSecretMissingError` (`:9`) = **ไม่ออก session** · `:23-24` `readSession` คืน `null` เมื่อไม่มีค่า
- `web/middleware.ts:5-6` ใช้ `getSessionSecret()` ตัวเดียวกัน · ไม่มีค่า → ทุก cookie ไม่ผ่าน (API ได้ 401 · หน้าเว็บ redirect `/login`)
- `web/app/api/auth/login/route.ts:6` ไม่มีค่า → ตอบ **503** พร้อมข้อความก่อนตรวจรหัสผ่าน (ไม่ออก cookie)
- `web/instrumentation.ts:3-4` ตอนเซิร์ฟเวอร์เริ่ม ถ้าไม่มีค่าจะเขียน log `[auth] SESSION_SECRET is not set …` ให้ผู้ดูแลเห็น
- `hw/app/docker-compose.yml:16` ส่ง `SESSION_SECRET: ${SESSION_SECRET:?…}` ให้ service `web` → **ถ้าไม่ได้ตั้งค่า `docker compose` จะไม่เริ่มบริการ** (ตรวจแล้ว: `docker compose --env-file /dev/null config` ล้มด้วย `required variable SESSION_SECRET is missing a value` · `--env-file .env.example` ผ่าน)
- `hw/app/.env.example:10` เพิ่ม `SESSION_SECRET=hw-dev-only-session-secret-change-me` เป็น**ค่าทดสอบ ไม่ใช่ความลับจริง** (มีหมายเหตุให้ production สุ่มใหม่) → clone ใหม่แล้ว `cp .env.example .env` ยังรันได้
- `web/vitest.config.ts:10` ตั้ง `test.env.SESSION_SECRET` เป็นค่าทดสอบสำหรับเทสหน่วย
- เทสใหม่ `web/tests/session-secret.test.ts` (4 เทส): ค่าว่าง/ช่องว่าง = ไม่มีค่า · ไม่มีค่าแล้ว `createSession` throw, `readSession` และ middleware ปฏิเสธ (401) · cookie ที่เซ็นด้วย fallback เดิม `bloodcount-local-development-session-secret` ถูกปฏิเสธทั้งใน auth และ middleware · auth กับ middleware ใช้ secret เดียวกัน (เปลี่ยน secret แล้ว token เดิมใช้ไม่ได้ทั้งสองที่)
- **ยืนยันกับ `next start` (build production):** `SESSION_SECRET=s1-test` → cookie ที่เซ็นด้วย `s1-test` ผ่าน middleware · cookie ที่เซ็นด้วย fallback เดิมได้ 401 · ไม่ตั้ง `SESSION_SECRET` → ทั้งสองแบบได้ 401 · `POST /api/auth/login` ได้ 503 · log ตอนเริ่มขึ้นตามคาด (ยืนยันว่า middleware อ่านค่าตอนรันจริง ไม่ได้ฝังค่าตอน build)
- `grep -rn bloodcount-local-development web/` (ไม่รวม `node_modules`/`.next`) เหลือเฉพาะในเทสที่ใช้ยืนยันว่าค่าเดิมถูกปฏิเสธ
- **ผลกระทบ:** การรันนอก compose (เช่น `next dev`/`next start` ตรง ๆ หรือ e2e ของ B12) ต้องตั้ง `SESSION_SECRET` เอง ไม่เช่นนั้นจะเข้าสู่ระบบไม่ได้ (503)

### ผลเทสรอบที่ 3
- `cd hw/app/web && npx vitest run` → **11 files · 71 passed · 2 skipped** (เพิ่ม 4 เทส H7 · 2 ข้อที่ข้ามต้องมี `TEST_DATABASE_URL`)
- `npx tsc --noEmit` → exit 0 · `npx next build` → ผ่าน (middleware 34.8 kB)
- ข้อระดับสูง **H1–H7 แก้ครบทุกข้อ** · ไม่ได้เพิ่มฟีเจอร์ · ไม่ได้แตะ `hw/docs/` · ไม่ได้เปิด `BUGS-SECRET.md`

### ไฟล์ที่แก้ในรอบที่ 3
- ใหม่: `web/lib/session-secret.ts` · `web/tests/session-secret.test.ts`
- แก้: `web/lib/auth.ts` · `web/middleware.ts` · `web/app/api/auth/login/route.ts` · `web/instrumentation.ts` · `web/vitest.config.ts` · `hw/app/docker-compose.yml` · `hw/app/.env.example`

### ไฟล์ที่แก้ในรอบที่ 2
- ใหม่: `web/lib/submit.ts` · `web/tests/postgres.test.ts` · `web/tests/helpers/pglite.ts`
- แก้: `web/lib/db.ts` · `web/db/schema.sql` · `web/db/seed.ts` · `web/db/migrate-cli.ts` · `web/db/seed-cli.ts` · `web/lib/dispatcher.ts` · `web/lib/auth.ts` · `web/lib/override.ts` · `web/lib/report.ts` · `web/app/api/submit/route.ts` · `web/app/api/auth/login/route.ts` · `web/app/api/items/[id]/override/route.ts` · `web/app/api/report/csv/route.ts` · `web/app/api/test/reset/route.ts` · `web/app/api/test/dispatcher/route.ts` · `web/app/results/page.tsx` · `web/app/report/page.tsx` · `web/app/telemetry/page.tsx` · `web/next.config.mjs` · `web/Dockerfile` · `web/package.json` · `web/package-lock.json`
- เทสเดิมที่เปลี่ยนเฉพาะส่วนเตรียมข้อมูล (SQLite → PGlite · ค่าที่ assert ไม่เปลี่ยน): `web/tests/migrate.test.ts` `seed.test.ts` `override.test.ts` `report.test.ts` `b11-review.test.ts`
- ไม่ได้แตะ `hw/docs/` · `docker-compose.yml` (มี `db` และ `DATABASE_URL` อยู่แล้ว) · ไม่ได้เปิด `BUGS-SECRET.md`
