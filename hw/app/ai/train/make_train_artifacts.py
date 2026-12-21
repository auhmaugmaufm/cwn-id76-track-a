"""Build training curves and a compact model card from training outputs."""
import csv
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


RESULTS = Path(os.environ.get("RESULTS_DIR", "/root/hw/results/train"))


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
    return {"name": str(path.relative_to(RESULTS)), "sha256": sha.hexdigest(), "bytes": path.stat().st_size}


def main():
    train_rows = read_csv(RESULTS / "train-log.csv")
    val_rows = read_csv(RESULTS / "val-log.csv")
    config = json.loads((RESULTS / "train-config.json").read_text(encoding="utf-8"))

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot([int(row["step"]) for row in train_rows], [float(row["train_loss"]) for row in train_rows])
    axes[0].set(xlabel="step", ylabel="train_loss", title="Training loss")
    axes[1].plot([int(row["epoch"]) for row in val_rows], [float(row["val_metric"]) for row in val_rows], marker="o")
    axes[1].set(xlabel="epoch", ylabel="val_metric", title="Validation metric")
    fig.tight_layout()
    fig.savefig(RESULTS / "curves.png", dpi=150)
    plt.close(fig)

    first = timestamp(train_rows[0]["ts_utc"])
    last = timestamp(train_rows[-1]["ts_utc"])
    best = max(val_rows, key=lambda row: float(row["val_metric"]))
    candidates = [RESULTS / "weights" / "best.pt", RESULTS / "weights" / "baseline.pt",
                  RESULTS / "train-config.json", RESULTS / "split.json"]
    card = {
        "tag": config["tag"],
        "base_model": config["base_model"],
        "train_seconds": (last - first).total_seconds(),
        "best_epoch": int(best["epoch"]),
        "files": [digest(path) for path in candidates if path.exists()],
    }
    (RESULTS / "model-card.json").write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
