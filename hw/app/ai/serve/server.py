"""BloodCount detector API with bounded micro-batching."""
import asyncio, os, queue, threading, time
from contextlib import asynccontextmanager
from pathlib import Path
import cv2
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile

MAX_BATCH = 32
WAIT_SECONDS = .005
if os.getenv('MAX_BATCH'):
    MAX_BATCH = int(os.environ['MAX_BATCH'])
MODEL_KIND = os.getenv('MODEL', 'best')
MODEL_ROOT = Path(os.getenv('MODEL_ROOT', '/root/hw/results/train/weights'))
CONF_THRESHOLD = float(os.getenv('CONF_THRESHOLD', '0.25'))
IMGSZ = 640

class Job:
    def __init__(self, image, loop): self.image, self.loop, self.future, self.at = image, loop, loop.create_future(), time.monotonic()

class Worker(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True); self.q = queue.Queue(); self.ready = threading.Event(); self.error = None; self.model = None; self.names = {}
    def run(self):
        try:
            from ultralytics import YOLO
            path = MODEL_ROOT / ('best.pt' if MODEL_KIND == 'best' else 'baseline.pt')
            self.model = YOLO(str(path)); self.names = self.model.names
        except Exception as e: self.error = str(e); self.ready.set(); return
        self.ready.set()
        while True:
            j = self.q.get()
            if j is None: return
            batch = [j]; until = time.monotonic() + WAIT_SECONDS
            while len(batch) < MAX_BATCH:
                try: batch.append(self.q.get(timeout=max(0, until-time.monotonic())))
                except queue.Empty: break
            try:
                results = self.model.predict([x[0] for x in batch], imgsz=IMGSZ, conf=.10, verbose=False)
                for job, result in zip(batch, results):
                    boxes=[]
                    for b,p,c in zip(result.boxes.xyxy.cpu().numpy(), result.boxes.conf.cpu().numpy(), result.boxes.cls.cpu().numpy().astype(int)):
                        if float(p) >= .10:
                            cls = self.names.get(int(c), str(int(c)))
                            cls = {'RBC':'RBC','WBC':'WBC','Platelets':'Platelets'}.get(cls, cls)
                            boxes.append({'cls':cls,'conf':round(float(p),4),'xyxy':[int(round(float(v))) for v in b]})
                    job[1].call_soon_threadsafe(resolve, job[2], {'boxes':boxes,'conf_threshold':CONF_THRESHOLD,'imgsz':IMGSZ}, None)
            except Exception as e:
                for job in batch: job[1].call_soon_threadsafe(resolve, job[2], None, e)
def resolve(f, value, error):
    if f.done(): return
    if error: f.set_exception(error)
    else: f.set_result(value)
worker=Worker()
@asynccontextmanager
async def lifespan(app):
    worker.start(); await asyncio.to_thread(worker.ready.wait)
    if worker.error: raise RuntimeError(worker.error)
    yield; worker.q.put(None)
app=FastAPI(lifespan=lifespan)
@app.post('/v1/detect')
async def detect(file: UploadFile=File(...)):
    data=await file.read()
    image=cv2.imdecode(np.frombuffer(data,dtype=np.uint8),cv2.IMREAD_COLOR)
    if image is None: raise HTTPException(400,'invalid image')
    loop=asyncio.get_running_loop(); fut=loop.create_future(); worker.q.put((image,loop,fut))
    return await fut
@app.get('/healthz')
def health(): return {'status':'ok','model':MODEL_KIND,'max_batch':MAX_BATCH,'wait_ms':5}
