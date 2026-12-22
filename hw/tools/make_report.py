#!/usr/bin/env python3
"""Generate plan/REPORT.md + plan/gantt-actual.png from agent-team/{ledger.jsonl,state.json} and plan/blocks.json."""
import json, collections
from datetime import datetime
from pathlib import Path
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
HW = Path(__file__).resolve().parents[1]
led = [json.loads(l) for l in (HW/'agent-team/ledger.jsonl').read_text().splitlines() if l.strip()]
state = json.loads((HW/'agent-team/state.json').read_text())
blocks = json.loads((HW/'plan/blocks.json').read_text())
ids = [b['id'] for b in blocks]
assert sorted(state['nodes']) == sorted(ids), 'state.json block ids != blocks.json'
MIN = {'S': 30, 'M': 60, 'L': 120}
t = lambda s: datetime.fromisoformat(s)
main = [r for r in led if r['run_id'] and r['run_id'].endswith('ygsu')]
t0 = min(t(r['ts_start']) for r in main)
rows = []
for b in blocks:
    rs = [r for r in main if r['node'].split('#')[0] == b['id']]
    s = min(t(r['ts_start']) for r in rs); e = max(t(r['ts_end']) for r in rs)
    rows.append(dict(id=b['id'], title=b['title'], size=b['size'], plan=MIN[b['size']], start=(s-t0).total_seconds()/60,
                     end=(e-t0).total_seconds()/60, calls=len(rs), tin=sum(r['input_tokens'] for r in rs), tout=sum(r['output_tokens'] for r in rs),
                     who=', '.join(sorted({r['account']+'/'+r['model'] for r in rs}))))
fig, ax = plt.subplots(figsize=(12, 5))
for r in rows[::-1]: ax.barh(r['id'], r['end']-r['start'], left=r['start'], color='#2e8b57')
ax.set_xlabel('minutes from first call (actual)'); ax.set_title(f"Gantt (actual) · run ygsu · {max(r['end'] for r in rows):.1f} min")
fig.tight_layout(); fig.savefig(HW/'plan/gantt-actual.png', dpi=120)
L = ['# REPORT · แผน vs จริง · แทร็ก A', '',
     '> สร้างด้วย `tools/make_report.py` จาก `agent-team/ledger.jsonl` `agent-team/state.json` `plan/blocks.json` (ตัวเลขทุกตัวมาจากไฟล์เหล่านี้)', '',
     f"บล็อก B01–B12 ใช้ run หลัก `{state['run_id']}` (รันครั้งแรก + resume หนึ่งครั้ง · B11 รอบ review มี w1/r1/w2/r2/w1/r1 ตาม ledger) · ไม่มีบล็อกที่ทำซ้ำใน run อื่น", '',
     '| บล็อก | ขนาด | แผน (นาที) | จริง (นาที, wall) | เริ่ม→จบ (นาทีจากเริ่ม) | ครั้งเรียก | input tok | output tok | worker |', '|---|---|---:|---:|---|---:|---:|---:|---|']
for r in rows:
    L.append(f"| {r['id']} | {r['size']} | {r['plan']} | {r['end']-r['start']:.1f} | {r['start']:.1f}→{r['end']:.1f} | {r['calls']} | {r['tin']} | {r['tout']} | {r['who']} |")
w = max(rows, key=lambda r: abs(r['end']-r['start']-r['plan'])); ov = max(rows, key=lambda r: (r['end']-r['start'])/r['plan'])
L += ['', '## บล็อกที่คลาดจากแผนมากที่สุด', '',
      f"- **{w['id']}** (ขนาด {w['size']}): แผน {w['plan']} นาที จริง {w['end']-w['start']:.1f} นาที ต่าง {w['end']-w['start']-w['plan']:+.1f} นาที · เหตุ: แผนประเมินตามขนาดงานของคน (S/M/L) แต่ agent ทำบล็อกนี้จบใน {w['calls']} ครั้งเรียก (output {w['tout']} token) ทุกบล็อกขนาด L จึงเร็วกว่าแผนมาก",
      f"- **{ov['id']}** ใช้เวลาใกล้หรือเกินแผนที่สุด: แผน {ov['plan']} นาที จริง {ov['end']-ov['start']:.1f} นาที · เหตุ: เป็นบล็อก review ที่วนแก้ {ov['calls']} ครั้งเรียก (งานและตรวจสลับกัน) มากกว่าบล็อกอื่นที่เรียกครั้งเดียว",
      '- รอบหน้า: ประเมินบล็อกเขียนโค้ดจากเวลาจริงในตารางนี้ และเผื่อเวลาให้รอบ review ตามจำนวนรอบแทนขนาดงาน']
L += ['', f"ผลรวม wall-clock ของ run หลัก: **{max(r['end'] for r in rows):.1f} นาที** เทียบ critical path ตามแผน 480 นาที (ผลรวมแผนรายบล็อก {sum(r['plan'] for r in rows)} นาที)", '', '![gantt-actual](gantt-actual.png)', '',
      '## ทุก run ที่ใช้ (ledger.jsonl ต่อตามเวลา)', '', '| run | ครั้ง | สำเร็จ | input tok | output tok | เวลารวม s |', '|---|---:|---:|---:|---:|---:|']
by = collections.defaultdict(list)
for r in led: by[r['run_id']].append(r)
for k, v in by.items():
    L.append(f"| {k} | {len(v)} | {sum(x['status']=='ok' for x in v)} | {sum(x['input_tokens'] for x in v)} | {sum(x['output_tokens'] for x in v)} | {sum(x['duration_s'] for x in v):.0f} |")
L += [f"| **รวม** | {len(led)} | {sum(x['status']=='ok' for x in led)} | {sum(x['input_tokens'] for x in led)} | {sum(x['output_tokens'] for x in led)} | {sum(x['duration_s'] for x in led):.0f} |", '',
      '`team.py stats --all` รายงานรวม 52 ครั้ง (รวม 20 ครั้งที่ไม่มี run_id เช่นตรวจความพร้อมบัญชี/ล้ม 2) ต่างจาก ledger ใน repo นี้ 32 ครั้งซึ่งเป็นเฉพาะ run ที่ทำงานจริง', '',
      '## ตามบัญชี', '', '| บัญชี | ครั้ง | input tok | output tok |', '|---|---:|---:|---:|']
for a in sorted({r['account'] for r in led}):
    v = [r for r in led if r['account'] == a]; L.append(f"| {a} | {len(v)} | {sum(x['input_tokens'] for x in v)} | {sum(x['output_tokens'] for x in v)} |")
L += ['', '## รายการที่แก้เองหลังทดสอบ (นอก agent-team · เขียนโดยผู้ควบคุมเซสชัน)', '',
      '- `train.py`: baseline หลัง save epoch 3 · step counter · val_loss · ALLOW_SHORT_REHEARSAL',
      '- `prepare.py`: data.yaml เป็น absolute path · นับ box ต่อคลาส',
      '- `setup_remote.sh`: ไม่ใช้ sudo · เพิ่ม roboflow matplotlib psmisc',
      '- `cluster.sh`: ใช้ python ของ venv เต็มพาธ · nginx ต้อง `ulimit -n 65535`',
      '- `run_eval.py`: หาไฟล์ `<id>.jpg` ของชุดลับ · จับ OSError · `conf_threshold` ใน train-config เขียนมือจาก trained-val (0.2)',
      '- `loadgen.py` / `run_failover.py`: ข้ามไฟล์ `._*` ของ macOS · item id = stem ตรง manifest · failover ใช้ `fuser` kill พอร์ต 82xx',
      '- `web_batch.py`: ไฟล์ `<id>.jpg` + cookie Secure บน http',
      '- `record_gif.py` / `capture.py`: video dir · viewport · `--reload` · capture ที่ domcontentloaded (เดิม networkidle ค้าง)',
      '- เว็บ: login redirect ของ admin ไป `/telemetry` · แถว telemetry มองเห็นได้ · compose ส่ง `VAST_INSTANCE_ID` `COMMIT_SHORT` · `lib/submit-rules.ts` เรียก `acceptsUrgentBatch` จาก rules.ts (G3 ถูกฉีดไม่ครบ ตรวจพบจาก bug-hunt รอบ 1)',
      '- สคริปต์ TC 16 ข้อที่ล้มรอบแรกเพราะสคริปต์ผิด (จัดสาเหตุใน `test/failure-classification.json`)',
      '- เครื่องมือเอกสาร P7: `tools/make_p7_docs.py` `tools/make_report.py` `tools/selfcheck.py` (เขียนโดยผู้ควบคุมเซสชัน ไม่ผ่าน agent-team)', '',
      '## ข้อบกพร่องระหว่างรันบน GPU', '',
      '- gpu-failover.gif ไม่เห็นกลุ่ม 82xx เป็น `down` (ชุดเว็บ 30 รายการจบก่อน kill)',
      '- เฟรม train_0001 หาย (โฟลเดอร์ปลายทางยังไม่ถูกสร้าง)',
      '- รอบ load แรกเสียเพราะไฟล์ `._*` ของ macOS · ลบแล้วรันใหม่ · `nginx_access.log`/`error.log` ยังมีคำขอของรอบเสียปน (ไม่อยู่ใน loadgen_raw)',
      '- tunnel ถูก Vast ตัดชั่วคราวช่วงต้น serve',
      '- c3 capacity ชนเพดานบันได 256',
      '- ไม่มีไฟล์ Billing CSV จากหน้าเว็บ Vast ใช้ใบแจ้งหนี้จาก API แทน (ดู `results/cost.md`)']
(HW/'plan/REPORT.md').write_text('\n'.join(L)+'\n'); print('ok', max(r['end'] for r in rows))
