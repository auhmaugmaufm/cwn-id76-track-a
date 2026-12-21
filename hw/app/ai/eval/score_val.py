"""Validation metrics for BCCD predictions."""
import json
from pathlib import Path


def status(a):
    if a is None:
        return "ERROR"
    r, w, p = a["rbc"], a["wbc"], a["plt"]
    total = r + w + p
    if total == 0 or total > 40:
        return "INVALID"
    if w >= 3 or r < 5:
        return "ALERT"
    if w == 2 or p >= 4 or 5 <= r <= 7:
        return "WARN"
    return "OK"


def score(rows):
    n = len(rows)
    if not n:
        raise ValueError("cannot score an empty validation set")
    out = {"status_agreement": round(100 * sum(status(r.get("answer")) == status(r["truth"]) for r in rows) / n, 1),
           "acc_wbc": round(100 * sum((r.get("answer") or {}).get("wbc", 0) == r["truth"]["wbc"] for r in rows) / n, 1)}
    for cls, key in (("rbc", "rbc"), ("wbc", "wbc"), ("plt", "plt")):
        denom = sum(r["truth"][key] for r in rows)
        out[f"wape_{cls}"] = round(100 * sum(abs((r.get("answer") or {}).get(key, 0) - r["truth"][key]) for r in rows) / denom, 1) if denom else 0.0
    return out


def load_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def select_threshold(rows):
    """Choose the threshold with best status agreement on validation only."""
    best = None
    for i in range(17):  # 0.10 through 0.90, inclusive, in 0.05 steps
        threshold = round(0.10 + i * 0.05, 2)
        adjusted = []
        for row in rows:
            raw = row.get("raw")
            answer = None
            if raw is not None:
                answer = {"rbc": 0, "wbc": 0, "plt": 0}
                names = {"RBC": "rbc", "WBC": "wbc", "Platelets": "plt"}
                for box in raw.get("boxes", []):
                    if box.get("cls") in names and float(box.get("conf", 0)) >= threshold:
                        answer[names[box["cls"]]] += 1
            adjusted.append({**row, "answer": answer})
        metric = score(adjusted)["status_agreement"]
        candidate = (metric, -threshold)
        if best is None or candidate > best[0]:
            best = (candidate, threshold)
    return best[1]


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("predictions", type=Path)
    args = p.parse_args()
    print(json.dumps(score(load_jsonl(args.predictions)), indent=2))
