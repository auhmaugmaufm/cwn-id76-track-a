import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from summarize import percentile, summarize

def test_nearest_rank_20_values():
 xs=list(range(1,21)); assert percentile(xs,.95)==19; assert percentile(xs,.05)==1

def test_summarize_synthetic(tmp_path):
 p=tmp_path/'raw.jsonl'; rows=[]
 for i in range(20): rows.append({'config':'c2','n':2,'run':1,'level_start':100,'t_start':110+i,'t_end':110+i+.1,'status':200,'error':None})
 p.write_text(''.join(json.dumps(x)+'\n' for x in rows)); out=summarize(p,tmp_path/'summary.json')
 assert out['levels'][0]['p95_latency_ms']==100
 assert out['levels'][0]['throughput_rps']==20/60
 assert out['capacity']['c2']==2

def test_seed_order_and_closed_loop_rotation():
 from loadgen import SEED, ordered
 assert SEED==2225652931
 items=ordered([('z.jpg',b''),('a.jpg',b''),('m.jpg',b'')])
 assert [items[(u+j)%len(items)][0] for u,j in ((0,0),(1,0),(0,1),(2,2))]==[items[0][0],items[1][0],items[1][0],items[1][0]]
