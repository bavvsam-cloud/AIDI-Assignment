import json
from datetime import date
from pathlib import Path
import re

import joblib
import pandas as pd

try:
    from .features import build_features
except ImportError:
    from features import build_features


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
IMPORT_PATH = DATA_DIR / "imported_pluto.csv"
MODEL_DIR = PROJECT_DIR / "models"
MODEL_PATH = MODEL_DIR / "queens_logistic_regression.joblib"
METADATA_PATH = MODEL_DIR / "metadata.json"


class AddressNotFoundError(LookupError):
    pass


class AmbiguousAddressError(LookupError):
    pass


def normalize_address(address: str) -> str:
    text = re.sub(r"[^A-Z0-9]+", " ", str(address).upper())
    return re.sub(r"\s+", " ", text).strip()


def load_imported_lots() -> pd.DataFrame:
    return pd.read_csv(IMPORT_PATH, dtype={"bbl": str, "zipcode": str})


def lookup_lot(address: str, lots: pd.DataFrame = None) -> dict:
    normalized = normalize_address(address)
    if lots is None:
        lots = load_imported_lots()

    if re.fullmatch(r"\d{10}", normalized.replace(" ", "")):
        bbl = normalized.replace(" ", "")
        matches = lots[lots["bbl"].astype(str).str.zfill(10).eq(bbl)]
    else:
        matches = lots[lots["normalized_address"].eq(normalized)]

    if matches.empty:
        raise AddressNotFoundError(address)
    if len(matches) > 1:
        raise AmbiguousAddressError(address)
    return matches.iloc[0].to_dict()


def optional_coordinate(value, minimum: float, maximum: float):
    coordinate = pd.to_numeric(value, errors="coerce")
    if pd.isna(coordinate) or not minimum <= coordinate <= maximum:
        return None
    return float(coordinate)


def predict_lot(address: str, sale_date: date) -> dict:
    lot = lookup_lot(address)

    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    model = joblib.load(MODEL_PATH)
    features = build_features(lot, sale_date)
    feature_frame = pd.DataFrame([features], columns=metadata["feature_list"])

    probability = float(model.predict_proba(feature_frame)[0, 1])
    predicted_class = int(probability >= metadata["decision_threshold"])

    return {
        "probability": probability,
        "class": predicted_class,
        "model_version": metadata["model_version"],
        "pluto_version": metadata["pluto_version"],
        "lot_bbl": str(lot["bbl"]).zfill(10),
        "features": features,
        "latitude": optional_coordinate(lot.get("latitude"), -90, 90),
        "longitude": optional_coordinate(lot.get("longitude"), -180, 180),
    }
