import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evaluate import evaluate  # noqa: E402
from train import train  # noqa: E402

TRAIN = pd.read_csv(ROOT / "data" / "tickets.csv")
HOLDOUT = pd.read_csv(ROOT / "data" / "holdout.csv")


def test_good_model_passes_gate():
    assert evaluate(train(TRAIN), HOLDOUT)["passed"]


def test_bad_model_is_rejected():
    shuffled = TRAIN.assign(team=TRAIN["team"].sample(frac=1, random_state=1).values)
    report = evaluate(train(shuffled), HOLDOUT)
    print(report)
    assert not report["passed"]
