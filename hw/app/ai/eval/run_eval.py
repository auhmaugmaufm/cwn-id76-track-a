"""Run one request per manifest item, preserving failures in JSONL."""
import argparse
import csv
import hashlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml
from score_val import select_threshold

NONCE = "vul8gdtpa6yj"
CLASSES = {"RBC": "rbc", "WBC": "wbc", "Platelets": "plt"}


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def answer_for(raw, threshold):
    counts = {"rbc": 0, "wbc": 0, "plt": 0}
    for box in raw["boxes"]:
        if box["cls"] in CLASSES and float(box["conf"]) >= threshold:
            counts[CLASSES[box["cls"]]] += 1
    return counts


def find_image(images, image_id):
    """Hidden-set manifest ids have no extension (files are <id>.jpg); validation ids already include it."""
    direct = images / image_id
    if direct.exists():
        return direct
    for ext in (".jpg", ".jpeg", ".png"):
        candidate = images / (image_id + ext)
        if candidate.exists():
            return candidate
    return direct


def request_one(item, image, model_name, tag, threshold, token, url):
    sent = timestamp()
    result = {"tag": tag, "id": item["id"], "model": model_name, "request_id": None, "x_upstream": None,
              "t_send": sent, "t_recv": None, "status": 0, "raw": None, "answer": None, "error": None}
    try:
        with image.open("rb") as f:
            response = requests.post(url, headers={"Authorization": f"Bearer {token}"}, files={"file": (image.name, f)}, timeout=60)
        result.update(status=response.status_code, request_id=response.headers.get("X-Request-Id"), x_upstream=response.headers.get("X-Upstream"))
        result["t_recv"] = timestamp()
        if response.status_code != 200:
            result["error"] = f"http_{response.status_code}"
        else:
            raw = response.json()
            if not isinstance(raw, dict) or not isinstance(raw.get("boxes"), list):
                raise ValueError("response has no boxes list")
            raw["conf_threshold"] = threshold
            raw.setdefault("imgsz", 640)
            result["raw"] = raw
            result["answer"] = answer_for(raw, threshold)
    except requests.Timeout:
        result.update(t_recv=timestamp(), error="timeout")
    except requests.ConnectionError:
        result.update(t_recv=timestamp(), error="connect")
    except (OSError, requests.RequestException) as exc:  # never crash the whole run; record the failure and move on
        result.update(t_recv=timestamp(), error=type(exc).__name__)
    except (ValueError, json.JSONDecodeError):
        result.update(t_recv=timestamp(), raw=None, answer=None, error="bad_json")
    return result


def run(manifest, images, model_name, tag, threshold, token, url):
    ordered = sorted(manifest, key=lambda x: hashlib.sha256(f"{NONCE}:{x['id']}".encode()).hexdigest())
    results = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {pool.submit(request_one, item, find_image(images, item["id"]), model_name, tag, threshold, token, url): item["id"] for item in ordered}
        for future in as_completed(jobs):
            results[jobs[future]] = future.result()
    return [results[item["id"]] for item in ordered]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("images", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--model", choices=("baseline", "trained"), required=True)
    parser.add_argument("--tag", default=os.environ.get("STUDENT_TAG", "hw-76a-vul8gd"))
    parser.add_argument("--threshold", type=float, default=0.25)
    parser.add_argument("--token", default=os.environ.get("AI_API_KEY", "mock-key"))
    parser.add_argument("--url", default="http://127.0.0.1:8080/v1/detect")
    parser.add_argument("--validation", action="store_true")
    args = parser.parse_args()
    if args.manifest.suffix.lower() == ".json":
        split_data = json.loads(args.manifest.read_text())
        manifest = split_data["val"] if args.validation else split_data.get("test", [])
    else:
        with args.manifest.open(newline="") as f:
            manifest = list(csv.DictReader(f))
    rows = run(manifest, args.images, args.model, args.tag, args.threshold, args.token, args.url)
    if args.validation:
        for row, item in zip(rows, sorted(manifest, key=lambda x: hashlib.sha256(f"{NONCE}:{x['id']}".encode()).hexdigest())):
            truth_path = args.images.parent / "labels" / (Path(item["id"]).stem + ".txt")
            # Derive object counts from normalized YOLO labels, using class names in the dataset YAML order.
            data_yaml = args.images.parent.parent / "data.yaml"
            names_by_id = yaml.safe_load(data_yaml.read_text())["names"]
            names = [names_by_id[i] for i in range(len(names_by_id))] if isinstance(names_by_id, list) else [names_by_id[i] for i in sorted(names_by_id, key=int)]
            counts = {"rbc": 0, "wbc": 0, "plt": 0}
            for line in truth_path.read_text().splitlines():
                cls = names[int(line.split()[0])]
                counts[CLASSES[cls]] += 1
            row["truth"] = counts
        config_path = args.output.parent / "train-config.json"
        if not config_path.exists():  # results/quality/<file> -> results/train/train-config.json
            config_path = args.output.parent.parent / "train" / "train-config.json"
        config = json.loads(config_path.read_text()) if config_path.exists() else {}
        threshold = select_threshold(rows) if args.model == "trained" else (config.get("conf_threshold") or args.threshold)
        for row in rows:
            if row["raw"] is not None:
                row["raw"]["conf_threshold"] = threshold
                row["answer"] = answer_for(row["raw"], threshold)
        if args.model == "trained" and config_path.exists():
            config["conf_threshold"] = threshold
            config["selected_checkpoint"] = "weights/best.pt"
            config_path.write_text(json.dumps(config, indent=2) + "\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w") as f:
        for row in rows:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
