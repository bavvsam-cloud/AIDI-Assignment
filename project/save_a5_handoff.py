"""Train the chosen model on January-June and save the A5 handoff files."""

import json
from pathlib import Path

import joblib
import pandas as pd

from features import FEATURE_NAMES, build_features
from pipeline import PLUTO_PATH, read_pluto
from run_experiment import build_model


PROJECT_DIR = Path(__file__).resolve().parent
LABELLED_PATH = PROJECT_DIR / "data" / "labelled_2025.csv"
CONFIG_PATH = PROJECT_DIR / "configs" / "logistic_regression.json"
MODEL_DIR = PROJECT_DIR / "models"
MODEL_PATH = MODEL_DIR / "queens_logistic_regression.joblib"
METADATA_PATH = MODEL_DIR / "metadata.json"
EXAMPLE_PATH = MODEL_DIR / "example_prediction.json"
TRAINING_FEATURES = list(FEATURE_NAMES)


def main() -> None:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    rows = pd.read_csv(LABELLED_PATH, parse_dates=["sale_date"])
    training = rows[
        rows["sale_date"].dt.year.eq(2025)
        & rows["sale_date"].dt.month.between(1, 6)
    ].copy()

    model = build_model(config)
    model.set_params(model__C=0.1)
    model.fit(training[TRAINING_FEATURES], training["label"].astype(int))

    pluto = read_pluto(PLUTO_PATH)
    candidates = training.sort_values("sale_date")
    selected = None
    lot_record = None
    for row in candidates.itertuples(index=False):
        match = pluto[
            pluto["block"].eq(row.block)
            & pluto["lot"].eq(row.lot)
        ]
        if not match.empty:
            candidate_record = match.iloc[0].to_dict()
            candidate_features = build_features(candidate_record, row.sale_date)
            if all(value is not None for value in candidate_features.values()):
                selected = row
                lot_record = candidate_record
                break

    if selected is None or lot_record is None:
        raise RuntimeError("Could not find a January-June sale with complete PLUTO features")

    sale_date = selected.sale_date.date().isoformat()
    features = build_features(lot_record, sale_date)
    feature_frame = pd.DataFrame([features], columns=TRAINING_FEATURES)
    probability = float(model.predict_proba(feature_frame)[0, 1])
    prediction = {
        "class": int(probability >= 0.5),
        "probability": probability,
    }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    metadata = {
        "model_version": "a4-logistic-regression-v1",
        "model_type": "logistic_regression",
        "trained_date_range": {
            "start": "2025-01-01",
            "end": "2025-06-30",
        },
        "training_rows": int(len(training)),
        "pluto_version": "24v2",
        "feature_list": TRAINING_FEATURES,
        "decision_threshold": 0.5,
        "threshold_used": True,
        "selected_hyperparameters": {
            "C": 0.1,
        },
    }
    METADATA_PATH.write_text(
        json.dumps(metadata, indent=2) + "\n",
        encoding="utf-8",
    )

    raw_inputs = {
        key: lot_record[key]
        for key in [
            "borough",
            "block",
            "lot",
            "zipcode",
            "bldgclass",
            "bldgarea",
            "numfloors",
            "yearbuilt",
            "version",
        ]
    }
    example = {
        "sale_date": sale_date,
        "raw_pluto_inputs": raw_inputs,
        "features": features,
        "prediction": prediction,
    }
    EXAMPLE_PATH.write_text(
        json.dumps(example, indent=2, default=str) + "\n",
        encoding="utf-8",
    )

    print(f"Trained on {len(training)} January-June rows.")
    print(f"Saved model: {MODEL_PATH}")
    print(f"Saved metadata: {METADATA_PATH}")
    print(f"Saved example: {EXAMPLE_PATH}")


if __name__ == "__main__":
    main()
