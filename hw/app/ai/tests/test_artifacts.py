import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "train" / "make_train_artifacts.py"


def test_make_train_artifacts_from_small_csvs(tmp_path):
    (tmp_path / "weights").mkdir()
    (tmp_path / "weights" / "best.pt").write_bytes(b"best checkpoint")
    (tmp_path / "train-config.json").write_text(json.dumps({"tag": "sample", "base_model": "yolo11s.pt"}))
    (tmp_path / "split.json").write_text('{"train": [], "val": []}\n')
    (tmp_path / "train-log.csv").write_text(
        "tag,ts_utc,step,epoch,train_loss,lr,gpu_mem_mb\n"
        "sample,2026-01-01T00:00:00Z,1,1,2.5,0.01,0\n"
        "sample,2026-01-01T00:00:12Z,2,1,1.5,0.01,0\n"
    )
    (tmp_path / "val-log.csv").write_text(
        "tag,ts_utc,epoch,step,val_loss,val_metric\n"
        "sample,2026-01-01T00:00:10Z,1,2,1.0,0.4\n"
        "sample,2026-01-01T00:00:20Z,2,2,0.8,0.7\n"
    )

    env = os.environ.copy()
    env["RESULTS_DIR"] = str(tmp_path)
    subprocess.run([sys.executable, str(SCRIPT)], env=env, check=True)

    assert (tmp_path / "curves.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    card = json.loads((tmp_path / "model-card.json").read_text())
    assert card["tag"] == "sample"
    assert card["base_model"] == "yolo11s.pt"
    assert card["train_seconds"] == 12
    assert card["best_epoch"] == 2
    assert [item["name"] for item in card["files"]] == ["weights/best.pt", "train-config.json", "split.json"]
    best = card["files"][0]
    assert best["sha256"] == hashlib.sha256(b"best checkpoint").hexdigest()
    assert best["bytes"] == len(b"best checkpoint")
