"""Summarize loadgen records with nearest-rank percentiles."""
import json, math
from pathlib import Path

def percentile(values, q):
    xs=sorted(values)
    return xs[max(0, math.ceil(q*len(xs))-1)] if xs else None

def summarize(path, output=None):
    rows=[json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]
    levels=sorted({(r['config'],r['n'],r['run'],r['level_start']) for r in rows})
    out={'levels':[],'capacity':{}}
    for config,n,run,start in levels:
        rs=[r for r in rows if r['config']==config and r['n']==n and r['run']==run and r['level_start']==start and start+10 <= r['t_start'] < start+70]
        lat=[round((r['t_end']-r['t_start'])*1000,3) for r in rs if isinstance(r.get('t_end'),(int,float))]
        good=sum(r.get('status')==200 and not r.get('error') for r in rs)
        errors=sum(bool(r.get('status')!=200 or r.get('error')) for r in rs)
        rate=errors/len(rs) if rs else 1
        passed=percentile(lat,.95) is not None and percentile(lat,.95)<=500 and rate<.01
        out['levels'].append({'config':config,'n':n,'run':run,'requests':len(rs),'p95_latency_ms':percentile(lat,.95),'throughput_rps':good/60,'error_rate':rate,'pass':passed})
    for c in sorted({x['config'] for x in out['levels']}): out['capacity'][c]=max([x['n'] for x in out['levels'] if x['config']==c and x['pass']],default=0)
    dest=Path(output) if output else Path(path).with_name('summary.json'); dest.write_text(json.dumps(out,indent=2)+'\n'); return out
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(); p.add_argument('input'); p.add_argument('--output'); a=p.parse_args(); print(json.dumps(summarize(a.input,a.output),indent=2))
