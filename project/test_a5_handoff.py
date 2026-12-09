"""Check the saved model, metadata, and reusable example as a simple script."""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from features import build_features


PROJECT_DIR = Path(__file__).resolve().parent
MODEL_DIR = PROJECT_DIR / "models"


def main() -> None:
    metadata = json.loads((MODEL_DIR / "metadata.json").read_text(encoding="utf-8"))
    example = json.loads(
        (MODEL_DIR / "example_prediction.json").read_text(encoding="utf-8")
    )
    model = joblib.load(MODEL_DIR / "queens_logistic_regression.joblib")

    assert metadata["pluto_version"] == "24v2"
    assert metadata["feature_list"]

    rebuilt_features = build_features(
        example["raw_pluto_inputs"],
        example["sale_date"],
    )
    assert rebuilt_features == example["features"]

    feature_frame = pd.DataFrame(
        [rebuilt_features],
        columns=metadata["feature_list"],
    )
    probability = float(model.predict_proba(feature_frame)[0, 1])
    predicted_class = int(probability >= metadata["decision_threshold"])

    assert predicted_class == example["prediction"]["class"]
    assert np.isclose(
        probability,
        example["prediction"]["probability"],
        rtol=0,
        atol=1e-12,
    )

    print("PASS: model and metadata loaded.")
    print("PASS: features.py rebuilt the saved example features.")
    print("PASS: saved model prediction matches the example.")


if __name__ == "__main__":
    main()
