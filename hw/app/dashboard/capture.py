"""Capture a scrubbed 1280x720 dashboard every 20 seconds on an absolute timer."""
import asyncio, os, subprocess, time
from pathlib import Path
from playwright.async_api import async_playwright
URL=os.getenv('DASHBOARD_URL','http://127.0.0.1:9001'); OUT=Path(os.getenv('CAPTURE_DIR','/root/hw/results/dashboard')); OUT.mkdir(parents=True,exist_ok=True)
REMOTE=os.getenv('DASHBOARD_SCP_TARGET','')
def upload(path):
 if not REMOTE: return
 for _ in range(3):
  try:
   subprocess.run(['scp',str(path),REMOTE],check=True,timeout=20); return
  except Exception: time.sleep(.2)
async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(headless=True); page=await browser.new_page(viewport={'width':1280,'height':720},device_scale_factor=1)
  k=0
  while True:
   target=origin+k*20 if k else origin
   await asyncio.sleep(max(0,target-time.monotonic()))
   try:
    await page.goto(URL,wait_until='networkidle',timeout=10000)
    await page.evaluate("""() => { const re=/[A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,}|(?:\\$|฿)\\s?[\\d,.]+|(?:api[_ -]?key|token)\\s*[:=]\\s*\\S+/ig; const walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT); while(walk.nextNode()){let n=walk.currentNode;if(re.test(n.nodeValue)){n.nodeValue=n.nodeValue.replace(re,'[hidden]');re.lastIndex=0}} }""")
    stamp=int(time.time()); dest=OUT/f'{stamp}.jpg'
    for quality in (70,55,40,25):
     await page.screenshot(path=str(dest),type='jpeg',quality=quality,full_page=False)
     if dest.stat().st_size<=150_000: break
    if dest.stat().st_size<=150_000: await asyncio.to_thread(upload,dest)
   except Exception: pass
   k+=1
async def start():
 global origin
 origin=time.monotonic()
 await main()
asyncio.run(start())
