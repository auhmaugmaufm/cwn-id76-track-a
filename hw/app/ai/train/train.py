"""Deterministic BCCD fine-tuning with batch and epoch CSV telemetry."""
import csv
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
RESULTS = Path(os.environ.get("RESULTS_DIR", "/workspace/cwn76-a/hw/results/train"))
TAG = os.environ.get("STUDENT_TAG", "hw-76a-vul8gd")
SEED, EPOCHS, IMGSZ, BATCH, LR = 2225652931, int(os.environ.get("EPOCHS", "50")), 640, int(os.environ.get("BATCH_SIZE", "16")), float(os.environ.get("LEARNING_RATE", "0.01"))
RUNS = RESULTS / "runs"


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def scalar(value):
    try:
        return float(value.item())
    except AttributeError:
        return float(value)


def main():
    if EPOCHS < 10 and os.environ.get("ALLOW_SHORT_REHEARSAL") != "1":
        raise ValueError("EPOCHS must be at least 10 (set ALLOW_SHORT_REHEARSAL=1 only for a local dry run)")
    RESULTS.mkdir(parents=True, exist_ok=True)
    for filename, columns in (("train-log.csv", ["tag", "ts_utc", "step", "epoch", "train_loss", "lr", "gpu_mem_mb"]),
                              ("val-log.csv", ["tag", "ts_utc", "epoch", "step", "val_loss", "val_metric"])):
        with (RESULTS / filename).open("w", newline="") as f:
            csv.DictWriter(f, fieldnames=columns).writeheader()
    model = YOLO("yolo11s.pt")

    state = {"step": 0}  # global optimizer-step counter (trainer.iter does not exist in current ultralytics)

    def on_batch_end(trainer):
        state["step"] += 1
        losses = trainer.tloss
        values = list(losses.values()) if isinstance(losses, dict) else list(losses)
        train_loss = sum(scalar(v) for v in values)
        lr = next(iter(trainer.optimizer.param_groups))['lr'] if trainer.optimizer is not None else 0.0
        gpu_memory = getattr(trainer, "gpu_memory", 0)
        try:
            mem = float(gpu_memory) * 1024
        except (TypeError, ValueError):
            # Ultralytics versions report this as a string such as "3.2G".
            try:
                mem = float(str(gpu_memory).rstrip("Gg")) * 1024
            except ValueError:
                mem = 0.0
        with (RESULTS / "train-log.csv").open("a", newline="") as f:
            csv.DictWriter(f, fieldnames=["tag", "ts_utc", "step", "epoch", "train_loss", "lr", "gpu_mem_mb"]).writerow(
                {"tag": TAG, "ts_utc": utc(), "step": state["step"], "epoch": trainer.epoch + 1, "train_loss": train_loss, "lr": lr, "gpu_mem_mb": mem})

    def on_fit_epoch_end(trainer):
        if trainer.epoch + 1 > trainer.epochs:  # final best.pt validation fires this callback once more; not a training epoch
            return
        metrics = trainer.metrics or {}
        parts = [metrics[k] for k in ("val/box_loss", "val/cls_loss", "val/dfl_loss") if k in metrics]
        val_loss = sum(scalar(v) for v in parts) if parts else ""
        metric = metrics.get("metrics/mAP50(B)", "")
        with (RESULTS / "val-log.csv").open("a", newline="") as f:
            csv.DictWriter(f, fieldnames=["tag", "ts_utc", "epoch", "step", "val_loss", "val_metric"]).writerow(
                {"tag": TAG, "ts_utc": utc(), "epoch": trainer.epoch + 1, "step": state["step"], "val_loss": val_loss, "val_metric": metric})

    def on_model_save(trainer):
        # on_fit_epoch_end runs BEFORE last.pt is written, so copy the baseline here (after the epoch-3 save)
        if trainer.epoch + 1 == 3:
            dst = RESULTS / "weights" / "baseline.pt"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(trainer.save_dir) / "weights" / "last.pt", dst)

    model.add_callback("on_train_batch_end", on_batch_end)
    model.add_callback("on_fit_epoch_end", on_fit_epoch_end)
    model.add_callback("on_model_save", on_model_save)
    model.train(data=str(RESULTS / "data.yaml"), epochs=EPOCHS, imgsz=IMGSZ, batch=BATCH, seed=SEED,
                deterministic=True, lr0=LR, workers=8, project=str(RUNS), name="bccd-yolo11s", exist_ok=True)
    run_weights = RUNS / "bccd-yolo11s" / "weights"
    weights = RESULTS / "weights"
    weights.mkdir(parents=True, exist_ok=True)
    shutil.copy2(run_weights / "best.pt", weights / "best.pt")
    config = {"tag": TAG, "base_model": "yolo11s.pt", "method": "finetune", "seed": SEED,
              "epochs": EPOCHS, "batch_size": BATCH, "learning_rate": LR, "image_size": IMGSZ,
              "gpus": 1, "conf_threshold": None, "selected_checkpoint": "weights/best.pt"}
    (RESULTS / "train-config.json").write_text(json.dumps(config, indent=2) + "\n")


if __name__ == "__main__":
    main()
