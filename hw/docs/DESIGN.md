# Design · BloodCount (แทร็ก A · ข้อ 9)

**ป้ายเครื่อง:** `hw-76a-vul8gd` · **อ้างอิง:** [REQUIREMENTS.md](REQUIREMENTS.md) · [PROBLEM.md](PROBLEM.md) · โจทย์กลาง

ระบบมี 2 ฝั่งคุยกันด้วย HTTP ตรง ไม่มีโบรกเกอร์: **เครื่องเรา** (เว็บ · PostgreSQL · Dispatcher) และ **เครื่องที่เช่า 1 โหนด × 2 GPU** (NGINX · โมเดล) · เครื่องที่เช่าเรียกกลับมาหาเครื่องเราไม่ได้ Dispatcher จึงเป็นฝ่ายเรียกเสมอ · กติกาคิดที่เว็บ โค้ดชุดเดียวทั้งโหมดจำลองและโหมด GPU

---

## 1. Architecture (Mermaid 1/4)

```mermaid
flowchart LR
  subgraph LOCAL["เครื่องเรา · docker compose"]
    B["เบราว์เซอร์<br/>staff1 · staff2 · reviewer1 · admin1"] -->|HTTP :3430| W["web (Next.js)<br/>หน้าเว็บ · API · rules.ts · Dispatcher"]
    W <-->|SQL| DB[("db (PostgreSQL)<br/>users · items (Outbox) · overrides · dispatcher_state · upstream_stats")]
    W -->|"AI_MODE=mock<br/>POST /v1/detect + Bearer"| NM["nginx (mock)<br/>least_conn :8080"]
    NM --> M0["mock-ai-0"]
    NM --> M1["mock-ai-1"]
  end
  subgraph GPU["เครื่องที่เช่า Vast.ai · 2× GPU ≥ 24 GB · label hw-76a-vul8gd"]
    N["NGINX :8080<br/>API key · least_conn · failover<br/>X-Upstream · X-Request-Id · log_format hw"]
    N --> G0["GPU 0: FastAPI micro-batch<br/>127.0.0.1:8101–8104"]
    N --> G1["GPU 1: FastAPI micro-batch<br/>127.0.0.1:8201–8204"]
    REC["recorder.py<br/>heartbeat → evidence-live"]
  end
  W -->|"AI_MODE=gpu · SSH tunnel :18080 → :8080<br/>POST /v1/detect + Bearer"| N
```

---

## 2. ER (Mermaid 2/4)

```mermaid
erDiagram
  users ||--o{ batches : submits
  batches ||--|{ items : contains
  items ||--o{ overrides : "has history"
  users ||--o{ overrides : makes
  users {
    int id PK
    text username UK
    text password_hash
    text role "staff | reviewer | admin"
    text unit "U1 | U2 | null"
  }
  batches {
    int id PK
    int user_id FK
    text unit
    bool urgent
    int n_items
    timestamptz created_at
  }
  items {
    bigint id PK
    int batch_id FK
    text unit
    bool urgent
    text filename "data-item"
    bytea image
    int width
    int height
    text status "QUEUED PROCESSING OK WARN ALERT INVALID ERROR"
    text original_status "สถานะจากโมเดล"
    int attempts "0-3"
    bigint seq "ลำดับหยิบครั้งแรก"
    timestamptz next_try_at
    int rbc
    int wbc
    int plt
    jsonb raw "boxes conf_threshold imgsz"
    text upstream "X-Upstream"
    text request_id "X-Request-Id"
    text last_error
    timestamptz created_at
    date local_date "Asia/Bangkok"
    timestamptz finished_at
  }
  overrides {
    bigint id PK
    bigint item_id FK
    int user_id FK
    text old_status
    text new_status
    text reason
    timestamptz created_at
  }
  dispatcher_state {
    int id PK "เสมอ 1"
    bool paused
    int urgent_streak
    bigint next_seq
  }
  upstream_stats {
    text upstream PK
    int count_ok
    timestamptz last_ok_at
    timestamptz last_fail_at
    bool last_failed
  }
```

---

## 3. Sequence (Mermaid 3/4)

```mermaid
sequenceDiagram
  actor S as staff1 (U1)
  participant W as web /api/submit
  participant DB as PostgreSQL (Outbox)
  participant D as Dispatcher
  participant N as NGINX :8080
  participant G as upstream (GPU 0 / GPU 1)
  actor R as reviewer1
  S->>W: POST /api/submit (files[], urgent)
  W->>DB: BEGIN · lock · ตรวจ G1 G2 G3 · นับ P (G6)
  alt ผิดกติกา
    W-->>S: 400 / 429 + Retry-After · ไม่บันทึกอะไร
  else ผ่าน
    W->>DB: INSERT items (QUEUED) · COMMIT
    W-->>S: 201 รับแล้ว
  end
  loop จนคิวว่าง (worker หลายตัวพร้อมกัน)
    D->>DB: เลือกรายการถัดไปตาม G4 (FOR UPDATE SKIP LOCKED) · ตั้ง seq ครั้งแรก · PROCESSING
    D->>N: POST /v1/detect + Authorization: Bearer
    N->>G: least_conn
    G-->>N: 200 {boxes, conf_threshold, imgsz}
    N-->>D: 200 + X-Upstream + X-Request-Id
    alt สำเร็จ
      D->>DB: บันทึก raw · answer · rules.ts → status = original_status
    else ไม่สำเร็จ (≠200 / > 60 วิ)
      D->>DB: attempts+1 · < 3 → QUEUED · = 3 → ERROR (G5)
    end
  end
  S->>W: GET /results (เฉพาะ U1)
  R->>W: POST /api/items/:id/override (reason ≥ 10)
  W->>DB: INSERT overrides · UPDATE items.status
```

---

## 4. State ของ 1 รายการ (Mermaid 4/4)

```mermaid
stateDiagram-v2
  [*] --> QUEUED: ชุดผ่าน G1 G2 G3 G6
  QUEUED --> PROCESSING: Dispatcher หยิบ (G4) · attempts+1
  PROCESSING --> OK: 200 · rules = OK
  PROCESSING --> WARN: 200 · rules = WARN
  PROCESSING --> ALERT: 200 · rules = ALERT
  PROCESSING --> INVALID: 200 · R4
  PROCESSING --> QUEUED: ล้มเหลว · attempts < 3
  PROCESSING --> ERROR: ล้มเหลว · attempts = 3
  OK --> OK: override (reviewer · reason ≥ 10)
  OK --> WARN: override
  WARN --> OK: override
  WARN --> ALERT: override
  ALERT --> WARN: override
  INVALID --> OK: override
  OK --> [*]
  WARN --> [*]
  ALERT --> [*]
  INVALID --> [*]
  ERROR --> [*]: ผู้ส่งงานส่งรายการใหม่ได้
```

การแก้ผลเปลี่ยนจากสถานะสุดท้ายใด ๆ (`OK` `WARN` `ALERT` `INVALID`) ไปสถานะสุดท้ายอื่นได้ · `original_status` ไม่เปลี่ยน

---

## 5. API contract · Dispatcher ↔ NGINX ↔ upstream

### 5.1 Endpoint
| เมธอด | path | ใช้ทำอะไร |
|---|---|---|
| `POST` | `/v1/detect` | ตรวจ 1 ภาพ (1 คำขอ = 1 รายการ) |
| `GET` | `/healthz` | NGINX ตอบ 200 (ไม่ต้องมี key) |

### 5.2 Request
```http
POST /v1/detect HTTP/1.1
Host: <AI_BASE_URL>
Authorization: Bearer <AI_API_KEY>
X-Attempt: 1
Content-Type: multipart/form-data; boundary=...

file=<ไบต์ของภาพ JPG/PNG ≤ 5 MB> · filename=<ชื่อไฟล์เดิม>
```
- NGINX ตรวจ `Authorization` เทียบค่าใน `include /etc/nginx/hw_key.conf` (ไม่ commit) · ไม่ตรง → 401 (ไม่ส่งต่อ upstream)
- timeout ฝั่ง Dispatcher 60 วินาที (นับจนได้คำตอบครบ)

### 5.3 Response 200
```json
{
  "boxes": [
    {"cls": "RBC", "conf": 0.9134, "xyxy": [12, 40, 118, 96]},
    {"cls": "WBC", "conf": 0.8711, "xyxy": [300, 210, 420, 330]},
    {"cls": "Platelets", "conf": 0.1822, "xyxy": [50, 60, 70, 82]}
  ],
  "conf_threshold": 0.25,
  "imgsz": 640
}
```
Header: `X-Upstream: 127.0.0.1:8203` · `X-Request-Id: <32 hex>`
- `boxes` = ทุกกรอบที่ `conf ≥ 0.10` · `conf` ทศนิยม 4 ตำแหน่ง · `xyxy` พิกเซลของภาพต้นฉบับ · `cls` ∈ `RBC` `WBC` `Platelets`
- Dispatcher คิด `answer` เอง: `rbc` = จำนวนกรอบ `RBC` ที่ `conf ≥ conf_threshold` (เช่นเดียวกับ `wbc` `plt`) แล้วส่งเข้า `rules.ts`
- `conf_threshold` 1 ค่าที่เลือกจาก validation และใช้ตลอด (บันทึกใน `train-config.json`)
- mock ตอบรูปแบบเดียวกัน: สร้างกรอบจำนวนตามชื่อไฟล์ `conf=0.9` · `conf_threshold=0.25` · `imgsz=640`

### 5.4 NGINX (ทั้งโหมด GPU และโหมดจำลอง)
```nginx
log_format hw '$request_id|$msec|$upstream_addr|$upstream_response_time|$request_time|$status|$request_method|$uri|hw-76a-vul8gd';
access_log /root/hw/results/serving/nginx_access.log hw;   # mock: /var/log/hw/nginx_access.log → hw/app/logs/
error_log  /root/hw/results/serving/nginx_error.log warn;
upstream detect {
  least_conn;
  server 127.0.0.1:8101 max_fails=1 fail_timeout=10s;  # … 8102–8104 (GPU 0)
  server 127.0.0.1:8201 max_fails=1 fail_timeout=10s;  # … 8202–8204 (GPU 1)
}
server {
  listen 8080;
  client_max_body_size 32m;
  add_header X-Request-Id $request_id always;
  add_header X-Upstream   $upstream_addr always;
  location /v1/ {
    include /etc/nginx/hw_key.conf;          # if ($http_authorization != "Bearer <AI_API_KEY>") { return 401; }
    proxy_pass http://detect;
    proxy_next_upstream error timeout non_idempotent;
    proxy_read_timeout 60s;
  }
}
```
ค่าที่บทเรียนใช้ (รายงานค่าจริงใน `SERVING.md`): 4 process ต่อ GPU · `MAX_BATCH=32` · รอ 5 ms · `max_fails=1 fail_timeout=10s`

---

## 6. Outbox และ Dispatcher (G3 · G4 · G5 · G6)

### 6.1 รับชุด (G1 G2 G3 G6) แบบ atomic
1. ตรวจ G1 (1–30) · G2 (ตรวจ magic bytes JPG `FF D8 FF` / PNG `89 50 4E 47` และขนาด ≤ 5,242,880 ไบต์) · G3 (ด่วน ≤ 5) → ผิด → 400 + ข้อความ ไม่แตะ DB
2. `BEGIN` → `SELECT pg_advisory_xact_lock(42)` (กันชุดพร้อมกันนับ P ผิด)
3. ชุดปกติ: `P = count(*) WHERE urgent=false AND status IN ('QUEUED','PROCESSING')` · ถ้า `P + n > 200` → `ROLLBACK` · 429 + `Retry-After = max(60, ceil((P+n-200)/8)*60)`
4. `INSERT` batch + items (`QUEUED`) → `COMMIT` → 201

### 6.2 เลือกรายการถัดไป (G4) และ `seq`
ทำใน transaction เดียวที่ถือ `pg_advisory_xact_lock(43)` (เลือกทีละ 1 รายการ แม้มี worker หลายตัว):
```text
has_urgent = มี QUEUED urgent ที่ next_try_at ≤ now
has_normal = มี QUEUED ปกติ ที่ next_try_at ≤ now
if has_urgent and (not has_normal or state.urgent_streak < 4): เลือกด่วนที่ created_at เก่าสุด · streak += 1
elif has_normal: เลือกปกติที่ created_at เก่าสุด · streak = 0
else: ไม่มีงาน
SELECT … FOR UPDATE SKIP LOCKED · UPDATE status='PROCESSING', attempts=attempts+1,
       seq = COALESCE(seq, state.next_seq) (และ next_seq+1 เฉพาะเมื่อ seq เดิมว่าง)
```
- `paused=true` (Test API) → ไม่เลือกงาน · `reset` → ล้าง items/overrides/upstream_stats · `next_seq=1` · `streak=0` · `paused=false`
- worker พร้อมกัน 8 ตัว (ให้ชุด 30 รายการเสร็จใน 60 วิด้วย mock 200 ms)

### 6.3 ลองซ้ำ (G5)
- สำเร็จ = HTTP 200 และ JSON ถูกต้อง ภายใน 60 วิ
- ไม่สำเร็จ: `attempts < 3` → `QUEUED` (คง `seq` เดิม · `next_try_at = now + 1s`) · `attempts = 3` → `ERROR` (`original_status = ERROR`)
- `data-attempts` = `attempts` (ไม่เกิน 3)

### 6.4 `/telemetry` · `data-state`
- อัปเดต `upstream_stats` จาก `X-Upstream` ทุกคำตอบ: ค่าหลายที่อยู่ (`a, b`) = ที่อยู่ก่อนหน้าล้ม ที่อยู่สุดท้ายตอบ · คำตอบ 200 → `count_ok+1` `last_ok_at` `last_failed=false` · ที่อยู่ที่ล้ม → `last_fail_at` `last_failed=true`
- `down` เมื่อ `last_failed=true` หรือ (`last_ok_at` เก่ากว่า 30 วิ และ upstream อื่นมี `last_ok_at` ภายใน 30 วิ) · อื่น ๆ `up`
- `data-count` = `count_ok` ตั้งแต่ reset

---

## 7. ข้อกำหนดของเว็บเพื่อการตรวจ (5 ส่วน · คัดจากโจทย์กลาง)

### ส่วนที่ 1 · การเปิดระบบ
```bash
cd hw/app
cp .env.example .env
docker compose up -d --build
```
- `GET http://127.0.0.1:3430/api/health` → 200 `{"status":"ok"}` ภายใน 600 วินาที โดยไม่แก้ไฟล์ใด
- `.env.example`: `AI_MODE=mock` · `ENABLE_TEST_API=1` · `TEST_KEY=hw-test-key` · `BUG_MODE=0` · `MOCK_DELAY_MS=200` · `STUDENT_TAG=hw-76a-vul8gd`
- service: `web` · `db` · `nginx` · `mock-ai-0` · `mock-ai-1`
- NGINX โหมดจำลองใช้ `least_conn` + Failover + `log_format hw` เขียนที่ `hw/app/logs/nginx_access.log` (mount)
- ชุด 30 รายการได้สถานะสุดท้ายครบภายใน 60 วินาที

### ส่วนที่ 2 · บัญชีทดสอบ (รหัสผ่าน `Hw-test-pass` เฉพาะโหมดจำลอง)
| ชื่อผู้ใช้ | บทบาท | หน่วยงาน |
|---|---|---|
| `staff1` | ผู้ส่งงาน | `U1` (หอผู้ป่วยใน) |
| `staff2` | ผู้ส่งงาน | `U2` (แผนกผู้ป่วยนอก) |
| `reviewer1` | ผู้ตรวจทาน | ทุกหน่วยงาน |
| `admin1` | ผู้ดูแลระบบ | — |

### ส่วนที่ 3 · ตัวประมวลผลจำลองและ API ทดสอบ
- `mock-ai-0` `mock-ai-1` ใช้ contract เดียวกับข้อ 5 · ผลจากชื่อไฟล์ `r<rbc>_w<wbc>_p<plt>` (ต่อท้ายได้ เช่น `_a`) · ชื่อแบบอื่น = `r12_w1_p1` · หน่วง `MOCK_DELAY_MS`
- `poison` → 500 ทุกครั้ง · `fail2` → 500 ใน 2 ครั้งแรกของรายการนั้น แล้วปกติครั้งที่ 3 (Dispatcher ส่ง header `X-Attempt: <1|2|3>` ทุกคำขอ · mock ตอบ 500 เมื่อชื่อมี `fail2` และ `X-Attempt ≤ 2` · ไม่ต้องเก็บตัวนับใน mock จึงถูกต้องแม้ NGINX ส่งไปคนละ container)
- `POST /api/test/reset` · `POST /api/test/dispatcher {"paused": true|false}` · ต้อง `ENABLE_TEST_API=1` และ `X-Test-Key: hw-test-key`

### ส่วนที่ 4 · หน้าเว็บและ `data-testid`
| หน้า | เส้นทาง | `data-testid` |
|---|---|---|
| เข้าสู่ระบบ | `/login` | `login-username` · `login-password` · `login-submit` · `login-error` |
| ส่งงาน | `/submit` | `submit-files` (input file multiple) · `submit-urgent` · `submit-send` · `submit-error` |
| ผล | `/results` | `result-row` · ในแถว `override-open` (เฉพาะผู้มีสิทธิ์) |
| แก้ผล | กล่องโต้ตอบ | `override-status` · `override-reason` · `override-submit` · `override-error` |
| รายงาน | `/report` | `report-date` · `report-row` · `report-export-csv` |
| สถานะระบบ | `/telemetry` | `telemetry-pending` · `upstream-row` |
| ทุกหน้า | — | `build-stamp` (`STUDENT_TAG` · `AI_MODE` · commit สั้น · เวลา UTC · instance id ในโหมด GPU) |

| องค์ประกอบ | แอตทริบิวต์ |
|---|---|
| `result-row` | `data-item` (ชื่อไฟล์) · `data-unit` · `data-urgent` · `data-status` · `data-original-status` · `data-seq` · `data-attempts` · `data-upstream` · `data-request-id` |
| `report-row` | `data-unit` · `data-ok-rate` · `data-alert` (`red`/`none`) · `data-total` · `data-n-ok` · `data-n-warn` · `data-n-alert` · `data-n-invalid` · `data-n-error` |
| `upstream-row` | `data-upstream` · `data-state` (`up`/`down`) · `data-count` |

- `/results` แสดงทุกรายการที่มีสิทธิ์ในหน้าเดียว ไม่แบ่งหน้า (≥ 300 แถว) รายการใหม่อยู่บน
- `/report` เปิดมาเป็นวันนี้ (Asia/Bangkok) · `total` = OK+WARN+ALERT+INVALID+ERROR
- คำขอที่ถูกปฏิเสธแสดงข้อความใน `submit-error` / `override-error` และไม่บันทึกรายการใดในชุด · G6 ตอบ 429 + `Retry-After` ที่ API ส่งชุด
- ไม่มีสิทธิ์ → `/login` หรือ 403

### ส่วนที่ 5 · สิ่งที่ชุดทดสอบของผู้สอนตรวจ (V1–V17 · 22 คะแนน)
| รหัส | ตรวจ | ระบบรองรับด้วย |
|---|---|---|
| V1 | health · ล็อกอิน 4 บัญชี · รหัสผิด · รายการปกติได้ OK | FR-01 FR-11 · `slide.jpg` → OK |
| V2–V5 | R1–R4 ที่ค่าขอบ 3 จุด | `rules.ts` + mock ชื่อไฟล์ |
| V6 | G7 | `rules.ts` ใช้ max severity |
| V7 | G1 G2 | ตรวจก่อนแตะ DB |
| V8 | G3 + `data-urgent` | 6.1 |
| V9 | G4 | 6.2 (`paused` → ส่ง → เปิด) |
| V10 | G5 `fail2` `poison` | 6.3 |
| V11 | G6 ค้าง 200 · 201 → 429 `Retry-After: 60` · ด่วนยังรับ | 6.1 |
| V12 | G8 | FR-07 |
| V13 | G9 G10 G11 | FR-08 |
| V14 | G12 | FR-10 |
| V15 | 30 รายการ → `upstream-row` 2 แถว count > 0 · log มี 2 upstream | 6.4 + `least_conn` |
| V16 | stop `mock-ai-1` → 20 รายการไม่มี ERROR | `proxy_next_upstream` + G5 |
| V17 | `BUG_MODE=1` ไม่ผ่าน ≥ 3 กติกา | `BUGS-SECRET.md` |

---

## 8. โครงซอร์สเป้าหมาย `hw/app/`
```text
hw/app/
├── docker-compose.yml · .env.example
├── web/            Next.js (app/ · lib/rules.ts · lib/db.ts · lib/auth.ts · dispatcher/ · db/schema.sql · Dockerfile)
├── nginx/          nginx.conf (mock) · hw_key.conf.example
├── mock-ai/        server.py (FastAPI · /v1/detect · fail2/poison) · Dockerfile
├── logs/           nginx_access.log (mount)
├── dashboard/      Live Training Dashboard + capture.py
└── ai/             train/ · serve/ · eval/ · loadgen/ · tests/
```
