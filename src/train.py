"""Train the ticket classifier. Runs locally and as a SageMaker training job."""
import argparse
import os

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline


def train(frame):
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english"),
        LogisticRegression(max_iter=1000, C=5.0),
    )
    model.fit(frame["text"], frame["team"])
    return model


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", default=os.environ.get("SM_CHANNEL_TRAIN", "data"))
    parser.add_argument("--model-dir", default=os.environ.get("SM_MODEL_DIR", "model"))
    args = parser.parse_args()
    os.makedirs(args.model_dir, exist_ok=True)
    data = pd.read_csv(os.path.join(args.train, "tickets.csv"))
    joblib.dump(train(data), os.path.join(args.model_dir, "model.joblib"))
