"""Run a 90 second load and stop every GPU 1 server at second 30."""
import argparse, concurrent.futures, json, os, signal, subprocess, time
from datetime import datetime, timezone
from pathlib import Path

def utc(): return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def main():
 p=argparse.ArgumentParser(); p.add_argument('--n-users',type=int,default=32); p.add_argument('--images',default='/root/hw/hidden_eval'); p.add_argument('--key',default=os.getenv('AI_API_KEY','')); p.add_argument('--url',default='http://127.0.0.1:8080/v1/detect'); p.add_argument('--output',default='failover_timeline.json'); p.add_argument('--raw-output',default='loadgen_raw.jsonl'); a=p.parse_args()
 from loadgen import worker, ordered
 from pathlib import Path
 items=[]
 for f in Path(a.images).iterdir():
  if not f.name.startswith('.') and f.suffix.lower() in ('.jpg','.jpeg','.png'):
   body=b'--BOUND\r\nContent-Disposition: form-data; name="file"; filename="'+f.name.encode()+b'"\r\nContent-Type: application/octet-stream\r\n\r\n'+f.read_bytes()+b'\r\n--BOUND--\r\n'; items.append((f.stem,body))  # id = manifest id (no extension); ORDER hashes NONCE:id
 items=ordered(items); records=[]; t0=time.monotonic(); level_start=time.time(); entry={'tag':'hw-76a-vul8gd','t0_utc':utc(),'stop_utc':None,'restart_utc':None,'stopped_upstreams':['127.0.0.1:8201','127.0.0.1:8202','127.0.0.1:8203','127.0.0.1:8204'],'n_users':a.n_users}
 pool=concurrent.futures.ThreadPoolExecutor(max_workers=a.n_users)
 jobs=[pool.submit(worker,u,a.n_users,t0+90,items,a.url,a.key,'failover',1,level_start,records) for u in range(a.n_users)]
 time.sleep(max(0,30-(time.monotonic()-t0)))
 pids=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader,nounits'],text=True).splitlines()
 # Map GPU index explicitly, then terminate all compute PIDs reported on GPU 1.
 uuids=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid','--format=csv,noheader'],text=True).splitlines(); gpu1=next(x.split(',')[1].strip() for x in uuids if x.split(',')[0].strip()=='1')
 killed=[]
 for row in pids:
  parts=[x.strip() for x in row.split(',')]
  if len(parts)==2 and parts[0]==gpu1:
   try: os.kill(int(parts[1]),signal.SIGKILL); killed.append(int(parts[1]))
   except ProcessLookupError: pass
# nvidia-smi inside a rented container may not list PIDs; also kill whatever listens on the GPU 1 ports.
 for port in (8201,8202,8203,8204):
  try: subprocess.run(['fuser','-k','-9',f'{port}/tcp'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
  except Exception: pass
 entry['stop_utc']=utc()
 time.sleep(max(0,90-(time.monotonic()-t0))); entry['restart_utc']=utc()
 concurrent.futures.wait(jobs); pool.shutdown()
 with open(a.raw_output,'w') as f:
  for row in records: f.write(json.dumps(row,separators=(',',':'))+'\n')
 Path(a.output).write_text(json.dumps(entry,indent=2)+'\n')
if __name__=='__main__': main()
