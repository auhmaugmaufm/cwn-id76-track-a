import os
import re
import asyncio

from fastapi import FastAPI, Header, HTTPException, UploadFile
from fastapi import File

app = FastAPI()
COUNTS = re.compile(r"^r(\d+)_w(\d+)_p(\d+)")


@app.post("/v1/detect")
async def detect(file: UploadFile = File(...), x_attempt: int = Header(1, alias="X-Attempt")):
    name = file.filename or ""
    if "poison" in name:
        raise HTTPException(status_code=500, detail="mock poison")
    if "fail2" in name and x_attempt <= 2:
        raise HTTPException(status_code=500, detail="mock fail2")

    delay_ms = max(0, int(os.getenv("MOCK_DELAY_MS", "200")))
    if delay_ms:
        await asyncio.sleep(delay_ms / 1000)

    match = COUNTS.match(name)
    rbc, wbc, plt = map(int, match.groups()) if match else (12, 1, 1)
    boxes = (
        [{"cls": "RBC", "conf": 0.9, "xyxy": [i, 0, i + 1, 1]} for i in range(rbc)]
        + [{"cls": "WBC", "conf": 0.9, "xyxy": [i, 0, i + 1, 1]} for i in range(wbc)]
        + [{"cls": "Platelets", "conf": 0.9, "xyxy": [i, 0, i + 1, 1]} for i in range(plt)]
    )
    return {"boxes": boxes, "conf_threshold": 0.25, "imgsz": 640}
