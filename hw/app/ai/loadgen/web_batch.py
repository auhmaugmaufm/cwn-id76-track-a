"""Submit an ordered manifest slice to the real BloodCount web application."""
import argparse
import csv
import hashlib
import http.cookiejar
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

NONCE = "vul8gdtpa6yj"


def ordered_rows(manifest, nonce=NONCE):
    with open(manifest, newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or "id" not in rows[0]:
        raise ValueError("manifest.csv must have an id column and at least one row")
    return sorted(rows, key=lambda row: hashlib.sha256(f"{nonce}:{row['id']}".encode()).hexdigest())


def multipart(files, boundary="----bloodcount-web-batch"):
    chunks = []
    for item_id, path in files:
        chunks.extend((
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"{item_id}.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n".encode(),
            Path(path).read_bytes(), b"\r\n"))
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks), boundary


class WebBatch:
    def __init__(self, base_url, password, opener=None, sleep=time.sleep):
        self.base_url = base_url.rstrip("/")
        self.password = password
        self.opener = opener or urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar(policy=http.cookiejar.DefaultCookiePolicy(secure_protocols=("https", "http")))))  # the app's session cookie is Secure but we talk plain http to 127.0.0.1
        self.sleep = sleep

    def request(self, path, data=None, headers=None, method=None):
        req = urllib.request.Request(self.base_url + path, data=data, headers=headers or {}, method=method)
        with self.opener.open(req, timeout=65) as response:
            return response.status, response.read(), response.headers

    def login(self, username="staff1"):
        status, body, _ = self.request("/api/auth/login", json.dumps({"username": username, "password": self.password}).encode(), {"Content-Type": "application/json"}, "POST")
        if status != 200:
            raise RuntimeError(f"login failed: HTTP {status}")

    def submit(self, files):
        payload, boundary = multipart(files)
        status, body, _ = self.request("/api/submit", payload, {"Content-Type": f"multipart/form-data; boundary={boundary}"}, "POST")
        if status != 201:
            raise RuntimeError(f"submit failed: HTTP {status}: {body.decode(errors='replace')}")
        return json.loads(body)

    def wait_batch(self, filenames, timeout=900, interval=2):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            _, body, _ = self.request("/results")
            text = body.decode("utf-8", errors="replace")
            done = all((f'data-item="{name}"' in text and any(f'data-item="{name}"' in row and any(f'data-status="{s}"' in row for s in ("OK", "WARN", "ALERT", "INVALID", "ERROR")) for row in text.split("<tr"))) for name in filenames)
            if done:
                return
            self.sleep(interval)
        raise TimeoutError("submitted batch did not finish before timeout")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:3430")
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--nonce", default=NONCE)
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--offset", type=int, default=0)
    args = parser.parse_args(argv)
    if args.count < 1 or args.offset < 0:
        parser.error("--count must be positive and --offset non-negative")
    rows = ordered_rows(args.manifest, args.nonce)[args.offset:args.offset + args.count]
    if len(rows) != args.count:
        parser.error("requested slice extends past the manifest")
    files = []
    for row in rows:
        item_id = row["id"]
        source = args.images / item_id
        if not source.is_file():  # hidden-set manifest ids carry no extension; the files are <id>.jpg
            source = args.images / f"{item_id}.jpg"
        if not source.is_file():
            raise FileNotFoundError(source)
        files.append((item_id, source))
    password = os.environ.get("WEB_PASSWORD")
    if not password:
        parser.error("WEB_PASSWORD environment variable is required")
    client = WebBatch(args.base_url, password)
    client.login()
    for start in range(0, len(files), 30):
        batch = files[start:start + 30]
        client.submit(batch)
        client.wait_batch([f"{item_id}.jpg" for item_id, _ in batch])


if __name__ == "__main__":
    main()
