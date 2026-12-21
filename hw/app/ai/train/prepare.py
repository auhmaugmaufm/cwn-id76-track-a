"""Download and inventory the public BCCD v2 YOLO dataset."""
import hashlib
import json
import os
import shutil
from pathlib import Path

from roboflow import Roboflow
import yaml

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "dataset"))
OUT_DIR = Path(os.environ.get("RESULTS_DIR", "/workspace/cwn76-a/hw/results/train"))


def image_files(folder):
    return sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}), key=lambda p: p.name)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not (DATA_DIR / "data.yaml").exists():
        key = os.environ.get("ROBOFLOW_API_KEY")
        if not key:
            raise RuntimeError("ROBOFLOW_API_KEY is required to download BCCD v2")
        dataset = Roboflow(api_key=key).workspace("roboflow-100").project("bccd-ouzjz").version(2).download("yolov8", location=str(DATA_DIR))
        # Keep credentials in the environment only.
        del dataset
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    split = {}
    for name, candidates in (("train", ("train",)), ("val", ("valid", "val"))):
        folder = next((DATA_DIR / c / "images" for c in candidates if (DATA_DIR / c / "images").is_dir()), None)
        if folder is None:
            raise FileNotFoundError(f"missing {name} images under {DATA_DIR}")
        split[name] = [{"id": p.name, "sha256": sha256(p)} for p in image_files(folder)]
    if len(split["train"]) != 255 or len(split["val"]) != 73:
        raise ValueError(f"expected train=255 and val=73, got {len(split['train'])} and {len(split['val'])}")
    (OUT_DIR / "split.json").write_text(json.dumps(split, indent=2) + "\n")
    # Roboflow's data.yaml uses paths relative to its own folder; rewrite them as absolute so training works
    # from any results folder, and drop the test split (never used for training or selection).
    src_cfg = yaml.safe_load((DATA_DIR / "data.yaml").read_text())
    train_dir = next(c for c in ("train",) if (DATA_DIR / c / "images").is_dir())
    val_dir = next(c for c in ("valid", "val") if (DATA_DIR / c / "images").is_dir())
    cfg = {"path": str(DATA_DIR.resolve()), "train": f"{train_dir}/images", "val": f"{val_dir}/images",
           "nc": src_cfg["nc"], "names": src_cfg["names"]}
    (OUT_DIR / "data.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True))
    names = list(cfg["names"].values()) if isinstance(cfg["names"], dict) else list(cfg["names"])
    boxes = {}
    for name, d in (("train", train_dir), ("val", val_dir)):
        counts = {n: 0 for n in names}
        for lf in (DATA_DIR / d / "labels").glob("*.txt"):
            for line in lf.read_text().splitlines():
                if line.strip():
                    counts[names[int(line.split()[0])]] += 1
        boxes[name] = counts
    box_lines = "\n".join(f"- {n}: " + ", ".join(f"{c}={v}" for c, v in boxes[n].items()) for n in ("train", "val"))
    (OUT_DIR / "DATA-CARD.md").write_text(
        "# BCCD v2 data card\n\nPublic Roboflow dataset `roboflow-100/bccd-ouzjz`, version 2, YOLO format.\n"
        "Training split: 255 images. Validation split: 73 images. The test split (36 images) is excluded from all training, checkpoint selection, and threshold selection.\n"
        "Boxes per class (count of labelled boxes):\n" + box_lines + "\n\n"
        "Image IDs and SHA-256 digests are recorded in `split.json`; `data.yaml` in this folder lists only the train and val splits (absolute paths).\n"
        "License: CC BY 4.0. Download requires `ROBOFLOW_API_KEY` in the environment.\n")


if __name__ == "__main__":
    main()
