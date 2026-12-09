"""Prediction-time feature builder for Queens 2025 sales."""

from datetime import date, datetime
from numbers import Real
from typing import Mapping


FEATURE_NAMES = (
    "building_area",
    "floors",
    "building_class",
    "zipcode",
    "building_age",
    "no_building_flag",
)


def _number(value):
    if value is None:
        return None
    if isinstance(value, Real):
        return float(value)
    try:
        text = str(value).strip()
        return float(text) if text else None
    except (TypeError, ValueError):
        return None


def build_features(
    lot_record: Mapping,
    sale_date,
) -> dict:
    """Build the A3 feature list from one PLUTO lot and a sale date."""
    if isinstance(sale_date, datetime):
        sale_date = sale_date.date()
    elif isinstance(sale_date, str):
        sale_date = date.fromisoformat(sale_date[:10])
    elif not isinstance(sale_date, date):
        raise TypeError("sale_date must be a date, datetime, or ISO date string")

    building_area = _number(lot_record.get("bldgarea"))
    if building_area is not None and (building_area <= 0 or building_area > 10_000):
        building_area = None

    floors = _number(lot_record.get("numfloors"))

    year_built = _number(lot_record.get("yearbuilt"))
    if year_built is not None:
        year_built = int(year_built)
    if not year_built or year_built <= 0:
        building_age = None
    else:
        building_age = sale_date.year - year_built

    raw_area = _number(lot_record.get("bldgarea"))
    no_building_flag = int(raw_area is not None and raw_area <= 0)

    return {
        "building_area": building_area,
        "floors": floors,
        "building_class": lot_record.get("bldgclass"),
        "zipcode": lot_record.get("zipcode"),
        "building_age": building_age,
        "no_building_flag": no_building_flag,
    }
