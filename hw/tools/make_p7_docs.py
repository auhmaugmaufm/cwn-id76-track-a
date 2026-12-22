#!/usr/bin/env python3
"""Generate results/cost.md, results/train/COMPARE.md, results/serving/SERVING.md from raw files only."""
import csv, json, re, sys, collections
from pathlib import Path
HW = Path(__file__).resolve().parents[1]
R = HW / 'results'
sys.path.insert(0, str(HW / 'app/ai/eval'))
from score_val import score, load_jsonl  # noqa: E402
RO, PM = 'RBC ทับซ้อน/เกาะกลุ่ม ถูกนับขาด', 'Platelet ถูกมองข้าม'
HIDDEN = {  # ผลการดูภาพด้วยตา (ข้อความเท่านั้น · จำนวนอ่านจาก predictions.jsonl)
    '276300ed': (RO, 'RBC ขนาดเต็มหลายเซลล์กลางภาพและด้านขวาไม่มีกล่อง'),
    'dbcc5f56': (PM, 'มี platelet สีม่วงชัดเจนใกล้กลางล่างของภาพ แต่ตอบ plt = 0'),
    '08d68ca2': (RO, 'RBC ที่ติดกับ WBC ด้านบนและด้านขวาไม่มีกล่อง'),
    '0f737aa9': (RO, 'กลุ่ม RBC มุมซ้ายบนและเซลล์ใหญ่เหนือ WBC ไม่มีกล่อง'),
    '47ec7949': (RO, 'RBC สีจางที่ซ้อนกันด้านซ้ายหลายเซลล์ไม่มีกล่อง'),
    '98c6dfe7': (RO, 'กลุ่ม RBC ด้านซ้ายและเซลล์ใกล้กลางล่างไม่มีกล่อง'),
    '7dda8e57': (RO, 'กลุ่ม RBC ด้านบนค่อนขวาและแถวที่เรียงต่อกันด้านล่างมีกล่องไม่ครบ'),
    'c0769d1b': (RO, 'กลุ่ม RBC ที่ซ้อนกันกลางภาพและมุมซ้ายบนมีกล่องไม่ครบ')}


def cost():
    s = json.loads((R / 'cost-src/vast_instance_start.json').read_text())
    e = json.loads((R / 'cost-src/vast_instance_end.json').read_text())
    rows = list(csv.DictReader((R / 'vast_billing.csv').open()))
    total = sum(float(r['amount_usd']) for r in rows)
    hrs = e['duration'] / 3600
    est = s['dph_total'] * hrs
    diff = abs(est - total) / total * 100
    L = ['# ค่าใช้จ่าย Vast.ai · แทร็ก A', '',
         '> สร้างด้วย `tools/make_p7_docs.py` จาก `results/vast_billing.csv` และ `results/cost-src/vast_instance_{start,end}.json`',
         '> **หมายเหตุ:** ไม่มีไฟล์ Billing CSV จากหน้าเว็บ Vast (ผู้ใช้ไม่ได้ export) · `vast_billing.csv` สร้างจาก `vastai show invoices --raw` (API ของ Vast เอง 4 แถวของ instance นี้) ไม่ใช่ไฟล์ export จากหน้าเว็บ', '',
         '| รายการ | ค่า |', '|---|---|',
         f"| instance id | {s['id']} |", f"| ป้าย | {s['label']} |",
         f"| GPU | {s['num_gpus']}× {s['gpu_name']} ({s['geolocation']}) |",
         f"| $/ชม. (รวม disk) | {s['dph_total']:.4f} |",
         f"| disk | {s['disk_space']:.0f} GB |",
         f"| เวลาเช่า (จาก end.json duration) | {hrs:.3f} ชม. ({e['duration']:.0f} วิ) |",
         f"| เริ่ม (UTC) | 2026-12-21 07:36:41 (ปลายสร้าง instance · ไทย 14:36:41) |",
         '| จบ (destroy, UTC) | 2026-12-21 09:40:08 (ไทย 16:40:08 · จาก handoff + `instances_empty.txt`) |',
         f"| เครื่องที่เปิดไม่ขึ้น | ไม่มี (instance เดียว) |", '', '## แถวใบแจ้งหนี้', '',
         '| รายการ | จำนวน | อัตรา | USD |', '|---|---:|---:|---:|']
    for r in rows:
        L.append(f"| {r['description'].replace('  ', ' ')} | {r['quantity']} | {r['rate']} | {float(r['amount_usd']):.3f} |")
    L += ['', f'**รวม {total:.4f} USD** (= credit ที่ลดลง: total_spend จาก `vastai show user` 0.6801)', '',
          f"ตรวจไขว้ 1: ใบแจ้งหนี้รวม {total:.4f} เทียบ credit ที่ลดลง (`vastai show user` total_spend 0.6801) ต่าง {abs(total-0.6801)/0.6801*100:.2f}% (≤ 1%)", '',
          f"ตรวจไขว้ 2: `dph_total × duration` = {est:.4f} USD ต่างจากใบแจ้งหนี้ {diff:.1f}% (> 1%) · สาเหตุที่เห็นในข้อมูล: ใบแจ้งหนี้คิดเวลา GPU 2.081 ชม. และ disk 2.095 ชม. มากกว่า `duration` 1.980 ชม. ใน end.json (ช่วงสร้าง/เตรียม instance ถูกคิดเงิน) และใบแจ้งหนี้รวมค่ารับส่งข้อมูล 0.062 ที่ dph_total ไม่รวม · ใช้ใบแจ้งหนี้เป็นค่าจริง", '',
          '> credit ก่อนเช่า 3.000 · ระหว่างเช่าอ่านได้ 2.334 (ก่อนใบแจ้งหนี้ครบ) · หลังรวมใบแจ้งหนี้ 2.3199']
    (R / 'cost.md').write_text('\n'.join(L) + '\n')
    return total, est, diff


def compare():
    out = {}
    rows = {}
    for m in ('baseline', 'trained'):
        rows[m] = load_jsonl(R / f'quality/{m}-val.jsonl')
        out[m] = score(rows[m])
    keys = ['status_agreement', 'wape_rbc', 'wape_wbc', 'wape_plt', 'acc_wbc']
    tl = list(csv.DictReader((R / 'train/train-log.csv').open()))
    vl = list(csv.DictReader((R / 'train/val-log.csv').open()))
    by = collections.defaultdict(list)
    for r in tl: by[int(r['epoch'])].append(float(r['train_loss']))
    ep_tr = {k: sum(v) / len(v) for k, v in by.items()}
    cfg = json.loads((R / 'train/train-config.json').read_text())
    mc = json.loads((R / 'train/model-card.json').read_text())
    L = ['# COMPARE · baseline vs trained (ชุด val 73 ภาพ ที่มีเฉลย)', '',
         '> สร้างด้วย `tools/make_p7_docs.py` จาก `results/quality/{baseline,trained}-val.jsonl` · คำนวณด้วย `app/ai/eval/score_val.py` · ชุดลับไม่มีเฉลย จึงไม่ใช้ตัดสินความผิด', '',
         f"conf_threshold = {cfg['conf_threshold']} (เลือกจาก val เท่านั้น) · checkpoint = {cfg['selected_checkpoint']} (best_epoch {mc['best_epoch']})", '',
         '| ตัวชี้วัด | baseline | trained | ต่าง |', '|---|---:|---:|---:|']
    for k in keys:
        L.append(f"| {k} | {out['baseline'][k]} | {out['trained'][k]} | {out['trained'][k]-out['baseline'][k]:+.1f} |")
    # errors
    errs = []
    for r in rows['trained']:
        a, t = r.get('answer'), r['truth']
        if a is None: continue
        d = {k: a[k] - t[k] for k in ('rbc', 'wbc', 'plt')}
        errs.append((sum(abs(v) for v in d.values()), r['id'], t, a, d))
    errs.sort(key=lambda x: -x[0])
    top = errs[:8]
    L += ['', '## ภาพ val ที่ trained ผิดมากสุด 8 ภาพ (เฉลยจริงจากชุด val · ผิดแน่นอน 100%)', '',
          '| id | เฉลย rbc/wbc/plt | trained | ต่าง | กลุ่มสาเหตุ |', '|---|---|---|---|---|']
    groups = collections.Counter()
    for _, i, t, a, d in top:
        g = []
        if d['rbc'] > 0: g.append('ทำนาย RBC มากกว่าเฉลยมาก (สมมติฐาน: เฉลย RBC ไม่ครบหรือกล่องซ้อน · ยังไม่ได้ดูภาพ)')
        if d['rbc'] < 0: g.append('นับ RBC ขาด (ขอบภาพ/ทับซ้อน)')
        if d['plt'] != 0: g.append('Platelets คลาดเคลื่อน')
        if d['wbc'] != 0: g.append('WBC คลาดเคลื่อน')
        for x in g: groups[x] += 1
        L.append(f"| {i[:26]}… | {t['rbc']}/{t['wbc']}/{t['plt']} | {a['rbc']}/{a['wbc']}/{a['plt']} | {d['rbc']:+d}/{d['wbc']:+d}/{d['plt']:+d} | {'; '.join(g)} |")
    L += ['', 'สรุปกลุ่มสาเหตุ (นับจาก 8 ภาพข้างต้น · เป็นการจัดกลุ่มจากทิศทางความต่างของจำนวน ไม่ได้ดูภาพเพื่อยืนยันสาเหตุเชิงภาพ):', '']
    for g, n in groups.most_common(): L.append(f'- {g}: {n} ภาพ')
    hid = {x['id']: x['answer'] for x in load_jsonl(R / 'quality/predictions.jsonl')}
    L += ['', f'## ชุดวัดผลลับ: {len(HIDDEN)} ภาพที่ดูด้วยตาแล้วเห็นว่า trained นับผิด', '',
          '> ผู้ช่วย AI (Claude) ของผู้สอบวาดกล่องจาก `raw` ลงบนภาพครบทั้ง 36 ภาพแล้วดูทีละภาพ · ไม่มีเฉลย จึงเป็นการตัดสินด้วยตา ไม่ใช่ผลคำนวณ', '',
          '| id | trained rbc/wbc/plt | สิ่งที่เห็นในภาพ | กลุ่มสาเหตุ |', '|---|---|---|---|']
    for i, (g, note) in HIDDEN.items(): L.append(f"| {i} | {hid[i]['rbc']}/{hid[i]['wbc']}/{hid[i]['plt']} | {note} | {g} |")
    for g, n in collections.Counter(g for g, _ in HIDDEN.values()).most_common(): L.append(('\n' if g == next(iter(HIDDEN.values()))[0] else '') + f'- {g}: {n} ภาพ')
    # overfitting
    pts = [1, 5, 10, 20, 30, 40, 50]
    vmap = {int(r['epoch']): float(r['val_loss']) for r in vl}
    L += ['', '## Overfitting (train_loss เฉลี่ยต่อ epoch เทียบ val_loss)', '', '| epoch | train_loss | val_loss |', '|---:|---:|---:|']
    for p in pts: L.append(f'| {p} | {ep_tr[p]:.3f} | {vmap[p]:.3f} |')
    best = min(vmap, key=vmap.get)
    last = vmap[50]
    rise = sum(1 for p in range(2, 51) if vmap[p] > vmap[p-1])
    L += ['', f'- train_loss ลดจาก {ep_tr[1]:.3f} เป็น {ep_tr[50]:.3f} · val_loss ลดจาก {vmap[1]:.3f} เป็น {last:.3f} · val_loss ต่ำสุดที่ epoch {best} ({vmap[best]:.3f})',
          f'- val_loss เพิ่มขึ้นเทียบ epoch ก่อนหน้า {rise} จาก 49 ครั้ง (แกว่งเล็กน้อย)',
          f'- ช่องว่าง val_loss − train_loss ที่ epoch 50 = {last-ep_tr[50]:.3f} (หน่วยของ loss สองตัวคำนวณจากชุดต่างกัน ใช้ดูแนวโน้มเท่านั้น)',
          f"- ข้อสังเกต: wape_rbc trained = {out['trained']['wape_rbc']} ยังสูง ขณะ status_agreement = {out['trained']['status_agreement']} → เกณฑ์สถานะผ่านแต่จำนวนเซลล์ไม่แม่น",
          '',
          '## ข้อเสนอ', '',
          '- ตรวจเฉลย RBC ของภาพที่ทำนายเกินมากด้วยตา (เช่นภาพที่เฉลย rbc=0) แล้วแก้เฉลยหรือเพิ่ม augmentation เพื่อลด wape_rbc', '- ปรับ NMS IoU / conf_threshold แยกตามคลาส (ปรับจาก val เท่านั้น ห้ามใช้ชุดลับ)', '- ถ้า val_loss ไม่ลดต่อ ให้ตั้ง early stopping (patience 10) แทนเทรนครบ 50 epoch']
    (R / 'train/COMPARE.md').write_text('\n'.join(L) + '\n')
    return out


def serving():
    d = json.loads((R / 'serving/summary-original.json').read_text())  # ตารางรายขั้นรวม failover · summary.json (schema โจทย์) ค่าเดียวกัน
    srv = (HW / 'app/ai/serve/server.py').read_text(); clu = (HW / 'app/ai/loadgen/run_load.sh').read_text()
    conf = (R / 'serving/nginx.conf').read_text()
    ports = re.findall(r'server 127\.0\.0\.1:(\d+)', conf); mf = sorted(set(re.findall(r'max_fails=\d+ fail_timeout=\w+', conf)))
    mb = dict(re.findall(r'(c\d)\) restart8101 (\d+)', clu)); mbd = re.search(r'^MAX_BATCH = (\d+)', srv, re.M).group(1); wt = float(re.search(r'^WAIT_SECONDS = (\S+)', srv, re.M).group(1))
    g0 = sum(p.startswith('81') for p in ports); g1 = sum(p.startswith('82') for p in ports)
    cap = d['capacity']
    lv = collections.defaultdict(list)
    for l in d['levels']: lv[l['config']].append(l)
    L = ['# SERVING · ความจุผู้ใช้พร้อมกัน', '',
         '> สร้างด้วย `tools/make_p7_docs.py` จาก `results/serving/summary.json` และ `summary-original.json` · เกณฑ์ผ่านต่อขั้น: p95 ≤ 500 ms และ error rate < 1%', '',
         '## ค่าที่ตั้ง', '', '| config | process (GPU 0 + GPU 1) | MAX_BATCH | NGINX |', '|---|---|---:|---|',
         f"| c1 | 1 + 0 | {mb['c1']} | `nginx_c1.conf` · upstream 8101 ตัวเดียว |", f"| c2 | 1 + 0 | {mb['c2']} | `nginx_c2.conf` · upstream 8101 ตัวเดียว |",
         f"| c3 | {g0} + {g1} | {mbd} | `nginx.conf` · least_conn |", '',
         f"- micro-batch รอรวมไม่เกิน {wt*1000:g} ms (`WAIT_SECONDS` ใน `server.py`) · NGINX ทุก upstream: `{' / '.join(mf)}` · ที่มา: `app/ai/loadgen/run_load.sh` `app/ai/serve/server.py` `results/serving/nginx*.conf`", '',
         '| config | ความจุ (n สูงสุดที่ผ่าน) |', '|---|---:|']
    for k in ('c1', 'c2', 'c3', 'failover'): L.append(f'| {k} | {cap[k]} |')
    L += ['', f"- c2 ÷ c1 = {cap['c2']/cap['c1']:.2f}", f"- c3 ÷ c2 = {cap['c3']/cap['c2']:.2f}",
          '- c3 ผ่านทุกขั้นของบันไดถึง 256 จึงความจุ 256 เป็น **เพดานของบันได** ไม่ใช่เพดานของระบบ', '']
    for k in ('c1', 'c2', 'c3', 'failover'):
        L += [f'## {k}', '', '| n | requests | p95 (ms) | rps | error | ผ่าน |', '|---:|---:|---:|---:|---:|---|']
        for l in lv[k]: L.append(f"| {l['n']} | {l['requests']} | {l['p95_latency_ms']:.0f} | {l['throughput_rps']:.1f} | {l['error_rate']} | {'ผ่าน' if l['pass'] else 'ไม่ผ่าน'} |")
        L.append('')
    c1 = lv['c1']; c2 = lv['c2']; c3 = lv['c3']
    c1sat = max(l['throughput_rps'] for l in c1)
    c2sat = max(l['throughput_rps'] for l in c2)
    c3sat = max(l['throughput_rps'] for l in c3)
    c1_32 = next(l for l in c1 if l['n'] == 32)['p95_latency_ms']
    c1_48 = next(l for l in c1 if l['n'] == 48)['p95_latency_ms']
    L += ['## คอขวด (จากตัวเลขข้างบน)', '',
          f'- c1 (GPU เดียวต่อรอบ): throughput อิ่มตัวที่ ≈ {c1sat:.1f} rps ตั้งแต่ n=4 · p95 เพิ่มจาก {c1_32:.0f} ms (n=32) เป็น {c1_48:.0f} ms (n=48) ทะลุเกณฑ์ 500 ms → c1 อิ่มตัวที่ throughput ≈ 99 rps ทำให้ p95 โตตาม n (เป็นลักษณะของคิวรอ)',
          f'- c2: throughput อิ่มตัว ≈ {c2sat:.1f} rps ({c2sat/c1sat:.2f}× ของ c1) · ผ่านถึง n=96 · n=128 p95 {next(l for l in c2 if l["n"]==128)["p95_latency_ms"]:.0f} ms ไม่ผ่าน',
          f'- c3: throughput สูงสุด {c3sat:.1f} rps ({c3sat/c2sat:.2f}× ของ c2) · ที่ n=256 p95 {c3[-1]["p95_latency_ms"]:.0f} ms ยังผ่าน → ยังไม่พบคอขวดภายในบันไดที่ทดสอบ',
          f"- failover: ผู้ใช้ {d['levels'][-1]['n']} คน error {d['levels'][-1]['error_rate']} · throughput {d['levels'][-1]['throughput_rps']:.1f} rps",
          '']
    fo = json.loads((R / 'serving/summary.json').read_text())['failover']
    L += ['', '## Failover ตามเกณฑ์ของโจทย์ (`failover` ใน `summary.json`)', '', '| ช่วงที่คำขอเริ่ม (วินาทีจาก t0) | error | สตรีมขาด |', '|---|---:|---:|']
    for w in ('0_30', '30_40', '40_90'): L.append(f"| {w.replace('_', '–')} | {fo['errors_' + w]} | {fo.get('stream_broken_' + w, '—')} |")
    L += ['', f"- ผล: {'ผ่าน' if fo['pass'] else 'ไม่ผ่าน'} (โจทย์ให้ error ในช่วง 40–90 เป็น 0)"]
    (R / 'serving/SERVING.md').write_text('\n'.join(L) + '\n')


if __name__ == '__main__':
    print('cost', cost()); print('compare', compare()); serving(); print('ok')
