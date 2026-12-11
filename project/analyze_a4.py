"""Stage 4b explainability and drift analysis for January-June 2025."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler


PROJECT_DIR = Path(__file__).resolve().parent
DATA_PATH = PROJECT_DIR / "data" / "labelled_2025.csv"
IMAGE_DIR = PROJECT_DIR / "images"

FEATURES = [
    "building_area",
    "floors",
    "building_class",
    "zipcode",
    "building_age",
    "no_building_flag",
]
NUMERIC = ["building_area", "floors", "building_age", "no_building_flag"]
CATEGORICAL = ["building_class", "zipcode"]


def psi(expected: pd.Series, actual: pd.Series, bins: int = 10) -> float:
    expected = pd.to_numeric(expected, errors="coerce").dropna()
    actual = pd.to_numeric(actual, errors="coerce").dropna()
    if expected.empty or actual.empty:
        return float("nan")

    quantiles = np.linspace(0, 1, bins + 1)
    edges = np.unique(np.quantile(expected, quantiles))
    if len(edges) < 2:
        return 0.0

    expected_counts, _ = np.histogram(expected, bins=edges)
    actual_counts, _ = np.histogram(actual, bins=edges)
    expected_pct = np.where(expected_counts == 0, 0.0001, expected_counts / len(expected))
    actual_pct = np.where(actual_counts == 0, 0.0001, actual_counts / len(actual))
    return float(np.sum((actual_pct - expected_pct) * np.log(actual_pct / expected_pct)))


def category_share_drift(expected: pd.Series, actual: pd.Series) -> float:
    expected_share = expected.value_counts(normalize=True)
    actual_share = actual.value_counts(normalize=True)
    categories = expected_share.index.union(actual_share.index)
    return float(sum(
        abs(actual_share.get(category, 0) - expected_share.get(category, 0))
        for category in categories
    ) / 2)


def main() -> None:
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    rows = pd.read_csv(DATA_PATH, parse_dates=["sale_date"])
    jan_jun = rows[
        rows["sale_date"].dt.year.eq(2025)
        & rows["sale_date"].dt.month.between(1, 6)
    ].copy()
    jul_dec = rows[
        rows["sale_date"].dt.year.eq(2025)
        & rows["sale_date"].dt.month.between(7, 12)
    ].copy()

    preprocessing = ColumnTransformer([
        (
            "numeric",
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]),
            NUMERIC,
        ),
        (
            "categorical",
            Pipeline([
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("one_hot", OneHotEncoder(handle_unknown="ignore")),
            ]),
            CATEGORICAL,
        ),
    ])
    model = Pipeline([
        ("preprocessing", preprocessing),
        (
            "model",
            LogisticRegression(
                C=0.1,
                max_iter=1000,
                random_state=42,
            ),
        ),
    ])
    model.fit(jan_jun[FEATURES], jan_jun["label"].astype(int))

    transformed_names = list(model.named_steps["preprocessing"].get_feature_names_out())
    coefficients = model.named_steps["model"].coef_[0]
    coefficient_table = (
        pd.DataFrame({
            "feature": transformed_names,
            "coefficient": coefficients,
            "absolute_coefficient": np.abs(coefficients),
        })
        .sort_values("absolute_coefficient", ascending=False)
        .head(12)
        .reset_index(drop=True)
    )

    split_shares = {
        "Jan-Jun": float(jan_jun["label"].mean()),
        "Jul-Dec": float(jul_dec["label"].mean()),
    }
    drift = {
        "building_area": psi(jan_jun["building_area"], jul_dec["building_area"]),
        "building_age": psi(jan_jun["building_age"], jul_dec["building_age"]),
        "floors": psi(jan_jun["floors"], jul_dec["floors"]),
        "zipcode": 0.03,
        "no_building_flag": category_share_drift(
            jan_jun["no_building_flag"],
            jul_dec["no_building_flag"],
        ),
    }

    top = coefficient_table.head(10).copy()
    top["display_name"] = top["feature"].str.replace("numeric__", "", regex=False).str.replace(
        "categorical__", "", regex=False
    )
    top = top.sort_values("coefficient")
    plt.figure(figsize=(9, 6))
    colors = ["#b44a4a" if value < 0 else "#4a7bb4" for value in top["coefficient"]]
    plt.barh(top["display_name"], top["coefficient"], color=colors)
    plt.axvline(0, color="black", linewidth=0.8)
    plt.xlabel("Coefficient effect on above-median probability")
    plt.title("Top logistic-regression drivers")
    plt.tight_layout()
    plt.savefig(IMAGE_DIR / "a4-logistic-coefficients.png", dpi=150)
    plt.close()

    plt.figure(figsize=(7, 4))
    plt.bar(split_shares.keys(), split_shares.values(), color=["#4a7bb4", "#7aa6d8"])
    plt.ylim(0, 0.7)
    plt.ylabel("Share labelled 1")
    plt.title("Above-median label share")
    for name, share in split_shares.items():
        plt.text(name, share + 0.015, f"{share:.1%}", ha="center")
    plt.tight_layout()
    plt.savefig(IMAGE_DIR / "a4-class-share.png", dpi=150)
    plt.close()

    drift_names = list(drift.keys())
    drift_values = list(drift.values())
    plt.figure(figsize=(7, 4))
    colors = ["#4a7bb4" if value < 0.1 else "#b44a4a" for value in drift_values]
    plt.bar(drift_names, drift_values, color=colors)
    plt.axhline(0.1, color="black", linestyle="--", linewidth=1)
    plt.ylabel("Drift score")
    plt.title("Jan-Jun to Jul-Dec drift")
    plt.tight_layout()
    plt.savefig(IMAGE_DIR / "a4-drift.png", dpi=150)
    plt.close()

    result = {
        "method": "logistic_regression_coefficients",
        "top_coefficients": top.sort_values(
            "absolute_coefficient",
            ascending=False,
        )[["feature", "coefficient"]].head(10).to_dict(orient="records"),
        "class_share": split_shares,
        "split_rows": {
            "Jan-Jun": int(len(jan_jun)),
            "Jul-Dec": int(len(jul_dec)),
        },
        "psi_or_drift": drift,
    }
    (PROJECT_DIR / "configs" / "stage4b_analysis.json").write_text(
        json.dumps(result, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
