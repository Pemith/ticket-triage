"""Score a model on the hand-written holdout set and apply the release gate."""
import json
import os
import tarfile

import joblib
import pandas as pd
from sklearn.metrics import f1_score, recall_score

MIN_MACRO_F1 = 0.80
MIN_SECURITY_RECALL = 0.90  # a missed security ticket is the costliest error


def evaluate(model, frame):
    predicted = model.predict(frame["text"])
    macro_f1 = float(f1_score(frame["team"], predicted, average="macro"))
    security_recall = float(
        recall_score(frame["team"], predicted, labels=["security"], average="macro")
    )
    passed = macro_f1 >= MIN_MACRO_F1 and security_recall >= MIN_SECURITY_RECALL
    return {"macro_f1": macro_f1, "security_recall": security_recall, "passed": passed}


def main(base="/opt/ml/processing"):
    with tarfile.open(f"{base}/model/model.tar.gz") as archive:
        archive.extract("model.joblib", path="/tmp/model")
    model = joblib.load("/tmp/model/model.joblib")
    report = evaluate(model, pd.read_csv(f"{base}/test/holdout.csv"))
    os.makedirs(f"{base}/evaluation", exist_ok=True)
    with open(f"{base}/evaluation/evaluation.json", "w") as f:
        json.dump(report, f)
    print(report)


if __name__ == "__main__":
    main()
