"""Pipeline training step: train the model and package it with its inference code."""
import shutil
import sys
import tarfile
from pathlib import Path

BASE = Path("/opt/ml/processing")
sys.path.insert(0, str(BASE / "code"))

import joblib  # noqa: E402
import pandas as pd  # noqa: E402
from train import train  # noqa: E402

work = Path("/tmp/package")
(work / "code").mkdir(parents=True, exist_ok=True)
joblib.dump(train(pd.read_csv(BASE / "train" / "tickets.csv")), work / "model.joblib")
shutil.copy(BASE / "code" / "inference.py", work / "code" / "inference.py")

out = BASE / "model"
out.mkdir(parents=True, exist_ok=True)
with tarfile.open(out / "model.tar.gz", "w:gz") as archive:
    archive.add(work / "model.joblib", arcname="model.joblib")
    archive.add(work / "code", arcname="code")
