"""Run one config-driven A4 experiment on January-June 2025 only."""

import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import ParameterSampler
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler
from sklearn.preprocessing import FunctionTransformer
import numpy as np
from xgboost import XGBClassifier


PROJECT_DIR = Path(__file__).resolve().parent
LABELLED_PATH = PROJECT_DIR / "data" / "labelled_2025.csv"


def load_config(config_path: Path) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    development_months = config["cv"]["development_months"]
    if development_months != [1, 2, 3, 4, 5, 6]:
        raise ValueError("Development must use January-June only")
    if config["cv"].get("shuffle", False):
        raise ValueError("Time-ordered cross-validation must not shuffle")
    return config


FEATURE_COLUMNS = [
    "building_area",
    "floors",
    "building_class",
    "zipcode",
    "building_age",
    "no_building_flag",
]


def build_model(config: dict):
    model_name = config["model"]
    if model_name == "majority_class":
        return DummyClassifier(strategy="most_frequent")
    if model_name == "logistic_regression":
        numeric = ["building_area", "floors", "building_age", "no_building_flag"]
        numeric = [name for name in numeric if name in config["feature_set"]]
        categorical = ["building_class", "zipcode"]
        categorical = [name for name in categorical if name in config["feature_set"]]
        numeric_steps = [
            ("imputer", SimpleImputer(strategy="median")),
        ]
        if config.get("building_area_transform") == "log1p":
            numeric_steps.append(("log", FunctionTransformer(np.log1p, validate=False)))
        numeric_steps.append(("scaler", StandardScaler()))
        preprocessing = ColumnTransformer(
            [
                (
                    "numeric",
                    Pipeline(numeric_steps),
                    numeric,
                ),
                (
                    "categorical",
                    Pipeline([
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("one_hot", OneHotEncoder(handle_unknown="ignore")),
                    ]),
                    categorical,
                ),
            ]
        )
        return Pipeline([
            ("preprocessing", preprocessing),
            (
                "model",
                LogisticRegression(
                    max_iter=1000,
                    class_weight=None,
                    random_state=config["random_seed"],
                ),
            ),
        ])
    if model_name == "xgboost":
        features = config["feature_set"]
        numeric = [
            name for name in ["building_area", "floors", "building_age", "no_building_flag"]
            if name in features
        ]
        categorical = [
            name for name in ["building_class", "zipcode"]
            if name in features
        ]
        transformers = []
        if numeric:
            transformers.append(("numeric", "passthrough", numeric))
        if categorical:
            transformers.append((
                "categorical",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("ordinal", OrdinalEncoder(
                        handle_unknown="use_encoded_value",
                        unknown_value=-1,
                    )),
                ]),
                categorical,
            ))
        preprocessing = ColumnTransformer(
            transformers
        )
        return Pipeline([
            ("preprocessing", preprocessing),
            (
                "model",
                XGBClassifier(
                    objective="binary:logistic",
                    eval_metric="logloss",
                    random_state=config["random_seed"],
                    n_jobs=1,
                ),
            ),
        ])
    raise ValueError(f"Unsupported model: {model_name}")


def load_development_rows() -> pd.DataFrame:
    rows = pd.read_csv(LABELLED_PATH, parse_dates=["sale_date"])
    development = rows[
        rows["sale_date"].dt.year.eq(2025)
        & rows["sale_date"].dt.month.between(1, 6)
    ].copy()
    development = development.sort_values("sale_date").reset_index(drop=True)
    return development


def cross_validate(config: dict, rows: pd.DataFrame) -> dict:
    y = rows["label"].astype(int)
    fold_results = []
    tuning_result = None

    splits = []
    for validation_month in range(2, 7):
        train_mask = rows["sale_date"].dt.month < validation_month
        validation_mask = rows["sale_date"].dt.month.eq(validation_month)
        splits.append((train_mask, validation_mask))

    if config["model"] in {"logistic_regression", "xgboost"}:
        tuning = config["tuning"]
        if tuning["method"] != "random_search":
            raise ValueError("A3 requires random-search tuning")

        raw_parameters = tuning["parameters"]
        if config["model"] == "logistic_regression":
            distributions = {
                "model__C": raw_parameters["C"],
            }
        else:
            distributions = {
                "model__max_depth": raw_parameters["max_depth"],
                "model__learning_rate": raw_parameters["learning_rate"],
                "model__n_estimators": raw_parameters["n_estimators"],
                "model__min_child_weight": raw_parameters["min_child_weight"],
            }

        candidates = list(ParameterSampler(
            distributions,
            n_iter=tuning["iterations"],
            random_state=config["random_seed"],
        ))
        candidate_scores = []

        for candidate in candidates:
            fold_scores = []
            for train_mask, validation_mask in splits:
                features = config["feature_set"]
                X_train = rows.loc[train_mask, features]
                X_validation = rows.loc[validation_mask, features]
                y_train = y.loc[train_mask]
                y_validation = y.loc[validation_mask]

                model = build_model(config)
                model.set_params(**candidate)
                model.fit(X_train, y_train)
                probabilities = model.predict_proba(X_validation)[:, 1]
                fold_scores.append(float(roc_auc_score(y_validation, probabilities)))

            candidate_scores.append({
                "parameters": candidate,
                "roc_auc_mean": float(pd.Series(fold_scores).mean()),
            })

        candidate_scores.sort(
            key=lambda candidate: candidate["roc_auc_mean"],
            reverse=True,
        )
        best = candidate_scores[0]
        selected_parameters = best["parameters"]
        tuning_result = {
            "method": "random_search",
            "iterations": tuning["iterations"],
            "best_parameters": selected_parameters,
            "best_cv_roc_auc": best["roc_auc_mean"],
        }
    else:
        splits = []
        for validation_month in range(2, 7):
            train_mask = rows["sale_date"].dt.month < validation_month
            validation_mask = rows["sale_date"].dt.month.eq(validation_month)
            splits.append((train_mask, validation_mask))
        selected_parameters = None

    for validation_month, (train_mask, validation_mask) in zip(
        range(2, 7),
        splits,
    ):
        if config["model"] in {"logistic_regression", "xgboost"}:
            features = config["feature_set"]
            X_train = rows.loc[train_mask, features]
            X_validation = rows.loc[validation_mask, features]
        else:
            X_train = rows.loc[train_mask].drop(columns=["label", "sale_date"])
            X_validation = rows.loc[validation_mask].drop(columns=["label", "sale_date"])
        y_train = y.loc[train_mask]
        y_validation = y.loc[validation_mask]

        if y_validation.nunique() < 2:
            raise ValueError(
                f"Validation month {validation_month} has only one observed class"
            )

        model = build_model(config)
        if selected_parameters is not None:
            model.set_params(**selected_parameters)
        if config["model"] in {"logistic_regression", "xgboost"}:
            model.fit(X_train, y_train)
            probabilities = model.predict_proba(X_validation)[:, 1]
        else:
            model.fit(X_train.select_dtypes(include=["number"]), y_train)
            probabilities = model.predict_proba(
                X_validation.select_dtypes(include=["number"])
            )[:, 1]
        fold_results.append({
            "validation_month": validation_month,
            "train_rows": int(train_mask.sum()),
            "validation_rows": int(validation_mask.sum()),
            "roc_auc": float(roc_auc_score(y_validation, probabilities)),
            "brier_score": float(brier_score_loss(y_validation, probabilities)),
        })

    roc_auc_values = [fold["roc_auc"] for fold in fold_results]
    brier_values = [fold["brier_score"] for fold in fold_results]

    result = {
        "config_name": config["name"],
        "model": config["model"],
        "development_range": "2025-01-01 through 2025-06-30",
        "holdout_used": False,
        "folds": fold_results,
        "roc_auc_mean": float(pd.Series(roc_auc_values).mean()),
        "roc_auc_std": float(pd.Series(roc_auc_values).std(ddof=1)),
        "brier_score_mean": float(pd.Series(brier_values).mean()),
        "brier_score_std": float(pd.Series(brier_values).std(ddof=1)),
    }
    if tuning_result is not None:
        result["tuning"] = tuning_result
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("config", type=Path)
    args = parser.parse_args()

    config_path = args.config.resolve()
    config = load_config(config_path)
    rows = load_development_rows()
    result = cross_validate(config, rows)

    result_path = config_path.with_name(config_path.stem + ".results.json")
    result_path.write_text(
        json.dumps(result, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Config: {config_path}")
    print(f"Results: {result_path}")
    print("| Validation month | Train rows | Validation rows | ROC AUC | Brier |")
    print("|---:|---:|---:|---:|---:|")
    for fold in result["folds"]:
        print(
            f"| {fold['validation_month']} | {fold['train_rows']} | "
            f"{fold['validation_rows']} | {fold['roc_auc']:.4f} | "
            f"{fold['brier_score']:.4f} |"
        )
    print(
        f"| Mean | - | - | {result['roc_auc_mean']:.4f} "
        f"(SD {result['roc_auc_std']:.4f}) | "
        f"{result['brier_score_mean']:.4f} "
        f"(SD {result['brier_score_std']:.4f}) |"
    )


if __name__ == "__main__":
    main()
