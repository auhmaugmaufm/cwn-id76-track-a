"""Read-only localhost telemetry API for the training dashboard."""
import csv, json, os, subprocess, time
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse
ROOT=Path(os.getenv('HW_ROOT','/root/hw')); RESULTS=ROOT/'results'; app=FastAPI()
def read_csv(name):
 p=RESULTS/'train'/name
 try:
  with p.open(newline='') as f: return list(csv.DictReader(f))
 except (OSError, csv.Error): return []
@app.get('/gpu')
def gpu():
 try: return {'cards':subprocess.check_output(['nvidia-smi','--query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu','--format=csv,noheader,nounits'],text=True,timeout=2).strip().splitlines(),'ts':time.time()}
 except Exception: return JSONResponse({'error':'nvidia-smi unavailable'},503)
@app.get('/train')
def train(): return {'train':read_csv('train-log.csv'),'val':read_csv('val-log.csv')}
@app.get('/eval')
def evaluation():
 files={}
 for n in ('baseline.jsonl','trained.jsonl','baseline-val.jsonl','trained-val.jsonl'):
  p=RESULTS/'quality'/n; files[n]=sum(1 for _ in p.open()) if p.exists() else 0
 return {'files':files}
@app.get('/meta')
def meta():
 p=RESULTS/'train'/'phase.json'
 try: phase=json.loads(p.read_text())
 except Exception: phase={'phase':'idle'}
 return {'tag':'hw-76a-vul8gd','nonce':'vul8gdtpa6yj','utc':time.time(),'phase':phase}
@app.get('/vast/latest')
def vast_latest():
 candidates=list((RESULTS/'dashboard').glob('*.jpg'))
 if not candidates: return JSONResponse({'error':'no captured image'},404)
 return FileResponse(max(candidates,key=lambda p:p.stat().st_mtime),media_type='image/jpeg')
