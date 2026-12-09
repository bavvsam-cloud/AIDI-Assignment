"""Score the saved logistic model on the final holdout one time only."""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import brier_score_loss, roc_auc_score


PROJECT_DIR = Path(__file__).resolve().parent
MODEL_DIR = PROJECT_DIR / "models"
MODEL_PATH = MODEL_DIR / "queens_logistic_regression.joblib"
METADATA_PATH = MODEL_DIR / "metadata.json"
DATA_PATH = PROJECT_DIR / "data" / "labelled_2025.csv"
RESULT_PATH = PROJECT_DIR / "configs" / "logistic_regression.holdout.results.json"


def main() -> None:
    if RESULT_PATH.exists():
        raise FileExistsError(
            f"Holdout result already exists; refusing to score again: {RESULT_PATH}"
        )

    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    if metadata["trained_date_range"] != {
        "start": "2025-01-01",
        "end": "2025-06-30",
    }:
        raise ValueError("Saved model metadata does not show January-June training")

    rows = pd.read_csv(DATA_PATH, parse_dates=["sale_date"])
    holdout = rows[
        rows["sale_date"].dt.year.eq(2025)
        & rows["sale_date"].dt.month.between(7, 12)
    ].copy()
    if len(holdout) != 4144:
        raise ValueError(f"Expected 4,144 holdout rows, found {len(holdout)}")

    model = joblib.load(MODEL_PATH)
    features = metadata["feature_list"]
    probabilities = model.predict_proba(holdout[features])[:, 1]
    labels = holdout["label"].astype(int)

    result = {
        "model": metadata["model_type"],
        "model_version": metadata["model_version"],
        "trained_date_range": metadata["trained_date_range"],
        "scored_date_range": {
            "start": holdout["sale_date"].min().date().isoformat(),
            "end": holdout["sale_date"].max().date().isoformat(),
        },
        "holdout_rows": int(len(holdout)),
        "holdout_scored_once": True,
        "roc_auc": float(roc_auc_score(labels, probabilities)),
        "brier_score": float(brier_score_loss(labels, probabilities)),
    }

    RESULT_PATH.write_text(
        json.dumps(result, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Saved one-time holdout result: {RESULT_PATH}")
    print(f"Holdout ROC AUC: {result['roc_auc']:.6f}")
    print(f"Holdout Brier score: {result['brier_score']:.6f}")


if __name__ == "__main__":
    main()
