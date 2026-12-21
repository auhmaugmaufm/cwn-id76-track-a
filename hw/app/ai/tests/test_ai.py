import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval"))
from score_val import score, select_threshold


def test_seed_from_nonce():
    assert int(hashlib.sha256(b"vul8gdtpa6yj").hexdigest()[:8], 16) == 2225652931


def test_problem_example_metrics():
    truth = [{"rbc": 12, "wbc": 1, "plt": 1}, {"rbc": 9, "wbc": 2, "plt": 0},
             {"rbc": 6, "wbc": 1, "plt": 4}, {"rbc": 15, "wbc": 1, "plt": 2}]
    answers = [{"rbc": 11, "wbc": 1, "plt": 1}, {"rbc": 8, "wbc": 1, "plt": 0},
               {"rbc": 7, "wbc": 1, "plt": 3}, {"rbc": 15, "wbc": 1, "plt": 4}]
    rows = [{"truth": t, "answer": a} for t, a in zip(truth, answers)]
    assert score(rows) == {"status_agreement": 50.0, "acc_wbc": 75.0,
                           "wape_rbc": 7.1, "wape_wbc": 20.0, "wape_plt": 42.9}


def test_threshold_scan_includes_bounds_and_returns_grid_value():
    row = {"truth": {"rbc": 1, "wbc": 0, "plt": 0},
           "raw": {"boxes": [{"cls": "RBC", "conf": 0.5}]}}
    assert select_threshold([row]) in {round(0.10 + i * 0.05, 2) for i in range(17)}
