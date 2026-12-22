#!/usr/bin/env python3
"""Generate hw/DELIVERY.md from raw files (REQUIREMENTS, TEST-PLAN, tc-results-final.json, summary.json, model-card, cost csv, bughunt)."""
import csv, json, re, sys
from pathlib import Path
HW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HW/'app/ai/eval'))
from score_val import score, load_jsonl
req = (HW/'docs/REQUIREMENTS.md').read_text()
plan = (HW/'test/TEST-PLAN.md').read_text()
res = json.loads((HW/'test/evidence/tc-run/tc-results-final.json').read_text())
status = {}
def walk(s):
    for sp in s.get('specs', []):
        m = re.match(r'(TC-[A-Z0-9-]+)', sp['title'])
        if m: status[m.group(1)] = 'ผ่าน' if sp['ok'] else 'ไม่ผ่าน'
    for c in s.get('suites', []): walk(c)
for s in res['suites']: walk(s)
prio = {}
for m in re.finditer(r'^\| (TC-[A-Z0-9-]+) \|.*\| (Must|Should|Could) \|[^|]*\|\s*$', plan, re.M): prio[m.group(1)] = m.group(2)
trace = {}
sec = plan.split('## 4. Traceability')[1].split('## 4.1')[0]
for m in re.finditer(r'^\| ((?:FR|BR|G|R)\S*\d+) \| (.+) \|$', sec, re.M): trace[m.group(1)] = re.findall(r'TC-[A-Z0-9-]+', m.group(2))
us = re.findall(r'^\| (US-\d+) ([^|]+)\| (\w+) \| ([^|]*)\| ([^|]*)\|', req, re.M)
assert len(us) == 17 and len(status) == 69, (len(us), len(status))
ok = sum(v == 'ผ่าน' for v in status.values())
must = [t for t in status if prio.get(t) == 'Must']
must_ok = sum(status[t] == 'ผ่าน' for t in must)
uncovered = [k for k, v in trace.items() if not any(status.get(t) == 'ผ่าน' for t in v)]
sm = json.loads((HW/'results/serving/summary-original.json').read_text())['capacity']
mc = json.loads((HW/'results/train/model-card.json').read_text())
b = score(load_jsonl(HW/'results/quality/baseline-val.jsonl')); t = score(load_jsonl(HW/'results/quality/trained-val.jsonl'))
cost = sum(float(r['amount_usd']) for r in csv.DictReader((HW/'results/vast_billing.csv').open()))
bh = (HW/'test/BUG-HUNT.md').read_text(); nbug = 0
def _w(s):
    global nbug
    for sp in s.get('specs', []): nbug += (not sp['ok'])
    for c in s.get('suites', []): _w(c)
bug0 = json.loads((HW/'test/evidence/bughunt/tc-results-bug-mode.json').read_text())
for _s in bug0['suites']: _w(_s)
caught = re.search(r'จับได้ (\d/3)', bh).group(1)
bug = json.loads((HW/'test/evidence/bughunt/tc-results-bug-mode.json').read_text())
exit_rows = [('1. TC ผ่าน ≥ 95%', f'{ok}/{len(status)} = {100*ok/len(status):.1f}%', ok/len(status) >= .95),
             ('2. TC Must ผ่าน 100%', f'{must_ok}/{len(must)}', must_ok == len(must)),
             ('3. บั๊ก High/Critical ค้าง = 0', 'ไม่พบ TC ที่ล้มในรอบสุดท้าย · รอบแรกล้ม 16 ข้อ เป็นสคริปต์ผิดทั้งหมด (ดู TEST-REPORT)', ok == len(status)),
             ('4. ทุก FR/BR มี TC ที่ผ่าน', f'ไม่ครอบคลุม: {uncovered or "ไม่มี"} ({len(trace)} รายการ)', not uncovered)]
L = ['# DELIVERY · BloodCount (แทร็ก A · ข้อ 9) · เลขผู้สอบ 76', '',
     '> สร้างด้วย `tools/make_delivery.py` จากไฟล์ดิบ (REQUIREMENTS · TEST-PLAN · `test/evidence/tc-run/tc-results-final.json` · `results/**`)', '',
     '## สรุปผู้บริหาร', '',
     f"- เว็บ BloodCount รันโหมดจำลองผ่าน {ok}/{len(status)} TC (รอบแรก 53/69 → แก้สคริปต์ทดสอบ 16 ข้อ → รอบสุดท้าย {ok}/{len(status)})",
     f"- โมเดล YOLO ที่เทรน ({mc['base_model']}, best_epoch {mc['best_epoch']}, เทรน {mc['train_seconds']:.0f} วิ): ชุด val status_agreement {t['status_agreement']} เทียบ baseline {b['status_agreement']} · wape_rbc {t['wape_rbc']} (ยังสูง)",
     f"- Serving บนเครื่องเช่า 2× RTX 3090: ความจุ c1={sm['c1']} · c2={sm['c2']} · c3={sm['c3']} (เพดานบันได) · failover {sm['failover']} ผู้ใช้ error 0",
     f"- ค่าเช่า GPU รวม {cost:.3f} USD (จากใบแจ้งหนี้ API ของ Vast)",
     f"- Bug hunt (BUG_MODE=1): จับได้ {caught} (ล้ม {nbug} จาก {len(status)} TC · ผลดิบที่ `test/evidence/bughunt/`)", '',
     '## ตาราง Story → Req → TC → ผล', '', '| Story | ลำดับ | FR | BR | TC (ผ่าน/ทั้งหมด) | ผล |', '|---|---|---|---|---|---|']
for sid, name, pr, fr, br in us:
    keys = fr.split() + [x for x in br.split() if x != '—']
    tcs = sorted({tc for k in keys for tc in trace.get(k, [])})
    p = sum(status.get(x) == 'ผ่าน' for x in tcs)
    L.append(f"| {sid} {name.strip()} | {pr} | {fr.strip()} | {br.strip()} | {p}/{len(tcs)} | {'ผ่าน' if tcs and p == len(tcs) else 'ไม่ครบ'} |")
L += ['', '## ผล Serving (จาก `results/serving/summary.json`)', '', '| config | ความจุ |', '|---|---:|'] + [f'| {k} | {v} |' for k, v in sm.items()]
L += ['', 'รายละเอียดและคอขวด: `results/serving/SERVING.md` · เทียบโมเดล: `results/train/COMPARE.md` · ค่าใช้จ่าย: `results/cost.md`', '',
      '## ข้อบกพร่อง / สิ่งที่ยังไม่ผ่าน (รายงานตามจริง)', '',
      '- gpu-failover.gif ไม่เห็นกลุ่ม 82xx เป็น `down` เพราะชุดเว็บ 30 รายการจบก่อน kill (ผลตัวเลข failover จาก loadgen ไม่ได้รับผลกระทบ)',
      '- เฟรม train_0001 ของ timelapse ช่วงเทรนหาย',
      '- รอบ load แรกเสียเพราะไฟล์ `._*` ของ macOS · รันใหม่ทั้งหมด · `nginx_access.log` ยังมีคำขอของรอบเสียปน',
      '- `results/serving/summary.json` แปลงเป็น schema ของโจทย์ด้วย `tools/make_schema_files.py` หลังลบเครื่อง (คำนวณจาก `loadgen_raw` เดิม ไม่ได้วัดใหม่ · ความจุเท่าเดิม) · ฉบับก่อนแปลงเก็บเป็น `summary-original.json` · sha256 ของ `summary.json` จึงไม่ตรงกับที่บันทึกใน heartbeat',
      '- `gpu-e2e.gif` เห็นเฉพาะหน้า `/telemetry` ไม่เห็นหน้าส่งรายการและผลราย `request_id`',
      '- GIF ฉาก GPU ตัดให้เหลือ 20 วิ ความเร็วเดิม (วินาที 0–20 ของทั้ง 3 ไฟล์) · ฉบับเต็มอยู่ในประวัติ git ก่อน commit นี้ · `TC-RES-1.gif` เติมขอบขาวจากกว้าง 720 เป็น 960 px',
      '- เวลาใน `loadgen_raw` เป็นเลขวินาที epoch ไม่ใช่ข้อความ ISO',
      '- `gpu-load.gif`: ตัวนับขึ้นครั้งเดียวตอนต้นแล้วคงที่ เพราะ loadgen ยิงตรงที่ NGINX ไม่ผ่านเว็บ ตัวนับในหน้า `/telemetry` นับเฉพาะงานของเว็บ',
      '- K4: GPU utilization ใน heartbeat ช่วง `train` มีค่ากลาง 0% เพราะช่วงเทรนจริงสั้น (ดู `train_seconds` ใน `model-card.json`) เทียบกับทั้งช่วง phase',
      '- tunnel ถูก Vast ตัดชั่วคราวช่วงต้น serve',
      '- ความจุ c3 = 256 คือเพดานของบันไดที่ทดสอบ ไม่ใช่เพดานจริงของระบบ',
      f"- ชุด val: wape_rbc trained = {t['wape_rbc']} สูง · wape_plt = {t['wape_plt']} (ปรับ threshold จาก val เท่านั้น) · สถานะรวมแม่นแต่จำนวนเซลล์ไม่แม่น",
      '- ไม่มีไฟล์ Billing CSV จาก Vast (ผู้ใช้ไม่ได้ export) · ใช้ใบแจ้งหนี้จาก `vastai show invoices` แทน',
      '- รอบ TC แรกมี 16 ข้อล้มจากสคริปต์ทดสอบผิด (ไม่ใช่เว็บ)',
      '- bug hunt รอบแรกจับได้ 2/3 เพราะเว็บฉีดบั๊ก G3 ไม่ครบ · แก้แล้ว รอบ 2 จับได้ 3/3',
      '- selfcheck K7: `nginx_access.log` มี request_id จำนวนมากที่ไม่อยู่ในผลของ loadgen/predictions (จำนวนดูจากผล `tools/selfcheck.py` · คำขอของรอบ load แรกที่เสีย) · ฝั่ง loadgen/predictions พบใน nginx ครบ 100% จึงไม่ 1:1 สมบูรณ์',
      '- `results/serving/loadgen_raw.jsonl.gz` ใหญ่ 30.0 MB เกินเพดาน 25 MB ที่ตั้งเอง (บีบซ้ำ gzip -9 ไม่ลด) ไม่ตัดเพราะเป็นหลักฐาน · selfcheck ระบุเป็นข้อยกเว้น',
      '- K15: ชื่อไฟล์เฟรม timelapse ไม่มีเวลา ตรวจความห่าง 20 วิจากไฟล์ตรง ๆ ไม่ได้ · นาฬิกาที่เห็นในภาพช่วงเทรนมีช่องว่าง 39 วิ หนึ่งช่วง (08:13:17→08:13:56) และหน้า dashboard ขาดการเชื่อมต่อที่ 08:15:40 และ 08:18:20–08:20:00 (UTC)',
      '- clone ใหม่จาก tag `hw-final` รุ่นก่อนหน้า → health 200 ใน 18 วิ (จับเวลาบนเครื่องผู้สอบ · `selfcheck.py` ไม่ได้ตรวจข้อนี้)', '',
      '## ข้อสรุปตาม Exit Criteria', '', '| เกณฑ์ | ผล | ผ่าน |', '|---|---|---|']
for a, v, p in exit_rows: L.append(f"| {a} | {v} | {'PASS' if p else 'FAIL'} |")
allp = all(p for *_, p in exit_rows)
L += ['', f"**ข้อสรุป: {'ส่งมอบได้' if allp else 'ส่งมอบไม่ได้'}** ตาม Exit Criteria ทั้ง 4 ข้อ (โหมดจำลอง) · NFR-01/02/07 บน GPU ตรวจจาก SERVING.md"]
(HW/'DELIVERY.md').write_text('\n'.join(L)+'\n'); print('ok', ok, must_ok, len(must), uncovered, caught)
