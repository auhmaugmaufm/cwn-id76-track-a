"""Closed-loop load generator for the BloodCount GPU NGINX endpoint."""
import argparse, concurrent.futures, csv, hashlib, json, os, time, urllib.request, urllib.error
from pathlib import Path
ORDER=[]
NONCE='vul8gdtpa6yj'
SEED=int(hashlib.sha256(NONCE.encode()).hexdigest()[:8],16)
def ordered(items):
 return sorted(items,key=lambda x:hashlib.sha256((NONCE+':'+x[0]).encode()).hexdigest())
def worker(u,n,deadline,items,url,key,config,run,level_start,records):
 j=0
 while time.monotonic()<deadline:
  item=items[(u+j)%len(items)]; j+=1; start=time.time(); status=0; err=None; rid=up=None; first=None
  try:
   req=urllib.request.Request(url, data=item[1], headers={'Authorization':'Bearer '+key,'Content-Type':'multipart/form-data; boundary=BOUND'},method='POST')
   first=time.time()
   with urllib.request.urlopen(req,timeout=65) as resp: status=resp.status; rid=resp.headers.get('X-Request-Id'); up=resp.headers.get('X-Upstream'); resp.read()
  except Exception as e: err=type(e).__name__
  end=time.time(); records.append(dict(tag='hw-76a-vul8gd',request_id=rid,x_upstream=up,status=status,error=err,config=config,n=n,run=run,user=u,item_id=item[0],level_start=level_start,t_start=start,t_first=first,t_end=end))
def main():
 p=argparse.ArgumentParser(); p.add_argument('--config',choices=['c1','c2','c3','failover'],required=True); p.add_argument('--images',type=Path,required=True); p.add_argument('--key',default=os.getenv('AI_API_KEY','')); p.add_argument('--url',default='http://127.0.0.1:8080/v1/detect'); p.add_argument('--output',default='loadgen_raw.jsonl'); p.add_argument('--warmup',type=int,default=10); p.add_argument('--duration',type=int,default=60); a=p.parse_args()
 items=[]
 for f in sorted(a.images.iterdir()):
  if f.name.startswith('.') or f.suffix.lower() not in ('.jpg','.jpeg','.png'): continue  # skip macOS ._ AppleDouble files
  body=b'--BOUND\r\nContent-Disposition: form-data; name="file"; filename="'+f.name.encode()+b'"\r\nContent-Type: application/octet-stream\r\n\r\n'+f.read_bytes()+b'\r\n--BOUND--\r\n'; items.append((f.stem,body))  # id = manifest id (no extension); ORDER hashes NONCE:id
 items=ordered(items)
 records=[]
 failures=0
 for n in (1,2,4,8,16,32,48,64,96,128,192,256):
  start=time.time(); stop=time.monotonic()+a.warmup+a.duration
  with concurrent.futures.ThreadPoolExecutor(max_workers=n) as pool:
   fs=[pool.submit(worker,u,n,stop,items,a.url,a.key,a.config,1,start,records) for u in range(n)]
   concurrent.futures.wait(fs)
  if a.config=='failover': break
  from summarize import percentile
  recent=[(r['t_end']-r['t_start'])*1000 for r in records if r['n']==n and r['level_start']==start and r['status']==200]
  if len(recent) and percentile(recent,.95)>500: failures+=1
  else: failures=0
  if failures>=2: break
 with open(a.output,'w') as f:
  for r in records: f.write(json.dumps(r,separators=(',',':'))+'\n')
if __name__=='__main__': main()
