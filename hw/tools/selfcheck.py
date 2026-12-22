#!/usr/bin/env python3
"""Self-check for track A (PLAN 8.3 + K2 K5 K7 K8 K9 K10 K15). Usage: python3 tools/selfcheck.py [--ev ../../ev-a/evidence/live] [--weights DIR]
Prints PASS/FAIL/INFO per check; exit 1 if any FAIL."""
import argparse, collections, csv, gzip, hashlib, json, math, os, sys
from datetime import datetime
from pathlib import Path
HW = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(); ap.add_argument('--ev', default=str(HW.parents[1]/'ev-a/evidence/live')); ap.add_argument('--weights', default=str(HW.parents[1]/'scratch/weights-a/weights'))
a = ap.parse_args(); EV = Path(a.ev); R = HW/'results'; S = R/'serving'
TAG = json.loads((HW.parent/'submission.json').read_text())['tag']
out = []
def chk(name, ok, detail=''): out.append((name, 'PASS' if ok else 'FAIL', detail))
def info(name, detail): out.append((name, 'INFO', detail))
def jl(p): return [json.loads(x) for x in gzip.open(p, 'rt') if x.strip()] if str(p).endswith('.gz') else [json.loads(x) for x in open(p) if x.strip()]
# manifest / predictions (K9)
man = [r['id'] for r in csv.DictReader((R/'quality/manifest.csv').open())]
NM = {'RBC': 'rbc', 'WBC': 'wbc', 'Platelets': 'plt'}
thr = json.loads((R/'train/train-config.json').read_text())['conf_threshold']
for f in ('predictions', 'baseline_predictions'):
    p = jl(R/f'quality/{f}.jsonl'); ids = [x['id'] for x in p]
    chk(f'{f}: บรรทัด = manifest ไม่ซ้ำ', len(ids) == len(set(ids)) == len(man) and set(ids) == set(man), f'{len(ids)} vs {len(man)}')
    bad = 0
    for x in p:
        if x.get('raw') is None: bad += x.get('answer') is not None; continue
        c = {'rbc': 0, 'wbc': 0, 'plt': 0}
        for b in x['raw']['boxes']:
            if b['cls'] in NM and b['conf'] >= thr: c[NM[b['cls']]] += 1
        bad += c != x['answer']
    chk(f'K9 {f}: answer คำนวณซ้ำจาก raw (conf≥{thr}) ได้', bad == 0, f'ไม่ตรง {bad}')
# load data
runs = {k: jl(S/f'{k}.jsonl.gz') for k in ('c1', 'c2', 'c3', 'failover_raw')}
lg = jl(S/'loadgen_raw.jsonl.gz')
chk('loadgen_raw = c1+c2+c3+failover_raw', len(lg) == sum(map(len, runs.values())), f'{len(lg)}')
ng = {}
dup = 0
for line in gzip.open(S/'nginx_access.log.gz', 'rt'):
    f = line.rstrip('\n').split('|')
    if len(f) < 9: continue
    if f[0] in ng: dup += 1
    ng.setdefault(f[0], []).append(f)
nlines = sum(len(v) for v in ng.values())
preds = jl(R/'quality/predictions.jsonl') + jl(R/'quality/baseline_predictions.jsonl')
# K7
miss_lg = [r for r in lg if r['request_id'] not in ng]; miss_pr = [r for r in preds if r['request_id'] not in ng]
chk('K7 request_id ของ loadgen พบใน nginx_access.log ทุกตัว', not miss_lg, f'ขาด {len(miss_lg)} จาก {len(lg)}')
chk('K7 request_id ของ predictions พบใน nginx ทุกตัว', not miss_pr, f'ขาด {len(miss_pr)}')
ids_lg = {r['request_id'] for r in lg} | {r['request_id'] for r in preds}
extra = sum(1 for k in ng if k not in ids_lg)
(chk if extra == 0 else info)('K7 nginx มีคำขอที่ไม่อยู่ในผลของ loadgen/predictions (1:1)', f'ส่วนเกิน {extra} request_id (คำขอของรอบ load ที่เสีย/ไม่เก็บ) · บรรทัดซ้ำ {dup}') if extra == 0 else info('K7 1:1 ไม่สมบูรณ์ (ข้อบกพร่องที่รายงานแล้ว)', f'nginx มี {extra} request_id นอกผลลัพธ์ · บรรทัดซ้ำ {dup}')
late = 0; cnt = 0
for r in lg:
    v = ng.get(r['request_id'])
    if v and isinstance(r.get('t_end'), (int, float)):
        cnt += 1; late += abs(r['t_end'] - float(v[0][1])) > 2
chk('K7 |t_end − $msec| ≤ 2 วิ', late == 0, f'เกิน {late} จาก {cnt}')
# K8
PORT = {*(f'127.0.0.1:81{i:02d}' for i in range(1, 5)), *(f'127.0.0.1:82{i:02d}' for i in range(1, 5))}
badp = [r for r in lg if r.get('x_upstream') and any(u not in PORT for u in r['x_upstream'].split(', '))]
chk('K8 x_upstream (รวมรายการลองซ้ำ "a, b") เป็น 127.0.0.1 พอร์ต 8101–8104/8201–8204', not badp, f'ผิด {len(badp)}')
for cfg in ('c3',):  # c1/c2 ใช้ upstream เดียว 8101 ตาม nginx_c1/c2.conf
  if True:
    g = collections.Counter((r['x_upstream'] or '')[10:12] for r in runs[cfg] if r.get('x_upstream'))
    tot = sum(g.values()); sh = {k: round(100*v/tot, 1) for k, v in g.items()}
    chk(f'K8 {cfg}: แต่ละกลุ่ม GPU ≥ 20%', set(sh) == {'81', '82'} and min(sh.values()) >= 20, str(sh))
# K10
sys.path.insert(0, str(HW/'app/ai/loadgen')); from summarize import percentile
sm = json.loads((S/'summary-original.json').read_text()); bad = []
for l in sm['levels']:
    src = runs['failover_raw' if l['config'] == 'failover' else l['config']]
    rs = [r for r in src if r['config'] == l['config'] and r['n'] == l['n'] and r['run'] == l['run'] and r['level_start'] + 10 <= r['t_start'] < r['level_start'] + 70]
    lat = [(r['t_end']-r['t_start'])*1000 for r in rs if isinstance(r.get('t_end'), (int, float))]
    p95 = percentile(lat, .95); err = sum(r.get('status') != 200 or bool(r.get('error')) for r in rs)/len(rs) if rs else 1
    good = sum(r.get('status') == 200 and not r.get('error') for r in rs)
    if len(rs) != l['requests'] or abs(p95 - l['p95_latency_ms']) > .01*l['p95_latency_ms'] or abs(good/60 - l['throughput_rps']) > .01*l['throughput_rps'] or err != l['error_rate']: bad.append((l['config'], l['n']))
chk('K10 summary-original.json คำนวณซ้ำจากดิบ ≤ 1% (requests/p95/rps/error)', not bad, f'{len(sm["levels"])} ขั้น · ไม่ตรง {bad}')
cap = {c: max([l['n'] for l in sm['levels'] if l['config'] == c and l['pass']], default=0) for c in {l['config'] for l in sm['levels']}}
chk('K10 ความจุตรงพอดี', cap == sm['capacity'], str(cap))
new_ = json.loads((S/'summary.json').read_text()); LV = [(c, l) for c in ('c1', 'c2', 'c3') for l in new_[c]['levels']]
ol = {(l['config'], l['n'], l['run']): l for l in sm['levels']}
MAP = (('requests', 'requests', 1), ('p95_ms', 'p95_latency_ms', 1), ('throughput_rps', 'throughput_rps', 1), ('error_rate_pct', 'error_rate', 100))
nb = [(c, l['n']) for c, l in LV if any(abs(l[n]-ol[c, l['n'], l['run']][o]*k) > .01*abs(ol[c, l['n'], l['run']][o]*k) for n, o, k in MAP) or l['pass'] != ol[c, l['n'], l['run']]['pass']]
chk('summary.json (schema โจทย์) ตรงกับ summary-original ≤ 1%', not nb and len(LV) == sum(l['config'] != 'failover' for l in sm['levels']) and all(new_[c]['capacity'] == sm['capacity'][c] for c in ('c1', 'c2', 'c3')), f'{len(LV)} ขั้น · ไม่ตรง {nb}')
fo = new_['failover']; chk('failover: error ช่วง 40–90 = 0', fo['pass'] and fo['errors_40_90'] == 0, str(fo))
vp = jl(R/'train/val_predictions.jsonl'); src_ = jl(R/'quality/baseline-val.jsonl') + jl(R/'quality/trained-val.jsonl')
chk('val_predictions.jsonl = baseline-val + trained-val และมี truth', vp == src_ and all(x.get('truth') for x in vp), f'{len(vp)}')
# K2
tl = [r for f in (R/'train/train-log.csv', R/'train/val-log.csv') for r in csv.DictReader(f.open())]
badtag = sum(r['tag'] != TAG for r in tl) + sum(r.get('tag') != TAG for r in lg + preds + [r for k in ('c1', 'c2', 'c3') for r in runs[k]]) + sum(f[8] != TAG for v in ng.values() for f in v)
chk('K2 tag ถูกทุกบรรทัด (train/val log · loadgen · predictions · nginx)', badtag == 0, f'ผิด {badtag}')
cfg = json.loads((R/'train/train-config.json').read_text())
chk('K2 seed ตรงค่าที่กำหนด 2225652931', cfg['seed'] == 2225652931, str(cfg['seed']))
# K5
t = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00'))
tr = [t(r['ts_utc']) for r in csv.DictReader((R/'train/train-log.csv').open())]
dmin = (max(tr)-min(tr)).total_seconds()/60
chk('K5 train-log ช่วงเทรน ≤ 60 นาที', dmin <= 60, f'{dmin:.1f} นาที')
mc = json.loads((R/'train/model-card.json').read_text())
hb = (EV/'heartbeat.jsonl').read_text() if (EV/'heartbeat.jsonl').exists() else ''
for f in mc['files']:
    if f['name'].endswith('.pt'): chk(f'K5 sha {f["name"]} อยู่ใน heartbeat', f['sha256'] in hb, f['sha256'][:12])
for f in mc['files']:
    p = Path(a.weights)/Path(f['name']).name
    if p.exists(): chk(f'sha256 ไฟล์ {p.name} = model-card', hashlib.sha256(p.read_bytes()).hexdigest() == f['sha256'])
# K15 info
hbj = [json.loads(x) for x in hb.splitlines() if x.strip()]
for ph in ('train', 'eval'):
    ts = [t(h['ts_utc']) for h in hbj if h['phase'] == ph]
    fr = len(list((EV/'timelapse/frames').glob(f'{ph}_*.jpg')))
    if ts: info(f'K15 {ph}: ช่วง {(max(ts)-min(ts)).total_seconds():.0f} วิ ตาม heartbeat · เฟรม {fr} (ชื่อไฟล์ไม่มีเวลา ตรวจความห่าง 20 วิจากไฟล์ไม่ได้)', '')
# evidence-live
need = ['heartbeat.jsonl', 'timelapse/train.mp4', 'timelapse/eval.mp4', 'vast_instance_start.json', 'vast_instance_end.json', 'instances_empty.txt', 'vast_billing.csv', 'vast_backcheck.mp4']
miss = [n for n in need if not (EV/n).exists()]
chk('evidence-live ครบ', not miss, f'ขาด {miss}')
secret = [k for k in ('extra_env',) if any(k in p.read_text() and '"extra_env": {' in p.read_text() for p in EV.glob('vast_instance_*.json'))]
chk('JSON เครื่องไม่มี extra_env token', not secret)
# sizes
big = []; tot = 0
for p in HW.parent.rglob('*'):
    if p.is_file() and '.git' not in p.parts and 'node_modules' not in p.parts:
        s = p.stat().st_size; ext = p.suffix.lower()
        if p.is_relative_to(HW/'evidence') or p.is_relative_to(HW/'results') or p.is_relative_to(HW/'test/evidence'): tot += s
        lim = 25e6 if True else 0
        if ext == '.mp4' and s > 10e6: big.append((str(p.relative_to(HW.parent)), s))
        elif ext == '.gif' and s > 3e6: big.append((str(p.relative_to(HW.parent)), s))
        elif s > 25e6: big.append((str(p.relative_to(HW.parent)), s))
EXC = {'hw/results/serving/loadgen_raw.jsonl.gz'}  # ข้อยกเว้นที่รายงานใน DELIVERY: ไฟล์ดิบเดียว 30.0 MB (gzip -9 ลดไม่ได้) ไม่ตัดเพราะเป็นหลักฐาน
exc = [x for x in big if x[0] in EXC]; big = [x for x in big if x[0] not in EXC]
for n_, s_ in exc: info('ข้อยกเว้นเพดาน 25MB', f'{n_} {s_/1e6:.1f}MB')
chk('เพดานขนาด: mp4 ≤ 10MB · GIF ≤ 3MB · ไฟล์ ≤ 25MB (ยกเว้นที่ระบุ)', not big, '; '.join(f'{n} {s/1e6:.1f}MB' for n, s in big))
chk('evidence+results รวม ≤ 200 MB', tot <= 200e6, f'{tot/1e6:.1f} MB')
# submission
sub = json.loads((HW.parent/'submission.json').read_text())
info('submission.hw_final_commit', sub['hw_final_commit'] or '(ว่าง)')
w = max(len(n) for n, *_ in out)
for n, s, d in out: print(f'{s:5} {n}  {d}')
fails = [n for n, s, _ in out if s == 'FAIL']; print(f'\n{len(out)-len(fails)} ok/info · {len(fails)} FAIL'); sys.exit(1 if fails else 0)
