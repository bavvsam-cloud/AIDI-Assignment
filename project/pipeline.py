"""Build the labelled 2025 Queens sales table for Assignment 4."""

import argparse
import json
from pathlib import Path

import pandas as pd

from features import FEATURE_NAMES, build_features


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
PLUTO_PATH = DATA_DIR / "nyc_pluto_24v2_csv" / "pluto_24v2.csv"
DEFAULT_OUTPUT = DATA_DIR / "labelled_2025.csv"

BOROUGH_CODES = {4: "QN"}
SALES_FILES = (
    ("2024_queens.xlsx", "Queens"),
    ("2025_queens.xlsx", "QUEENS"),
)


def read_sales(path: Path, sheet_name: str) -> pd.DataFrame:
    sales = pd.read_excel(path, sheet_name=sheet_name, header=6)
    sales = sales.dropna(subset=["BOROUGH", "BLOCK", "LOT", "SALE DATE", "SALE PRICE"])
    sales = sales.copy()
    sales["BOROUGH"] = pd.to_numeric(sales["BOROUGH"], errors="coerce")
    sales["BLOCK"] = pd.to_numeric(sales["BLOCK"], errors="coerce")
    sales["LOT"] = pd.to_numeric(sales["LOT"], errors="coerce")
    sales["SALE PRICE"] = pd.to_numeric(sales["SALE PRICE"], errors="coerce")
    sales["SALE DATE"] = pd.to_datetime(sales["SALE DATE"], errors="coerce")
    sales = sales.dropna(
        subset=["BOROUGH", "BLOCK", "LOT", "SALE DATE", "SALE PRICE"]
    )
    sales["category_code"] = (
        sales["BUILDING CLASS CATEGORY"].astype("string").str.strip().str[:2]
    )
    sales["eligible"] = (
        sales["BOROUGH"].isin(BOROUGH_CODES)
        & sales["category_code"].isin({"01", "02", "03"})
        & (sales["SALE PRICE"] >= 10_000)
    )
    sales["sale_year"] = sales["SALE DATE"].dt.year
    return sales


def read_pluto(path: Path) -> pd.DataFrame:
    pluto = pd.read_csv(path, usecols=[
        "borough",
        "block",
        "lot",
        "zipcode",
        "bldgclass",
        "bldgarea",
        "numfloors",
        "yearbuilt",
    ])
    pluto = pluto[pluto["borough"] == "QN"].copy()
    pluto["block"] = pd.to_numeric(pluto["block"], errors="coerce")
    pluto["lot"] = pd.to_numeric(pluto["lot"], errors="coerce")
    pluto["zipcode"] = pd.to_numeric(pluto["zipcode"], errors="coerce")
    pluto = pluto.dropna(subset=["block", "lot", "zipcode"])
    pluto = pluto.groupby(["block", "lot"], as_index=False).first()
    pluto["version"] = "24v2"
    return pluto


def join_sales_to_pluto(
    sales: pd.DataFrame,
    pluto: pd.DataFrame,
) -> pd.DataFrame:
    sales = sales[sales["eligible"]].copy()
    sales["borough_code"] = sales["BOROUGH"].map(BOROUGH_CODES)
    joined = sales.merge(
        pluto,
        left_on=["borough_code", "BLOCK", "LOT"],
        right_on=["borough", "block", "lot"],
        how="inner",
    )
    joined = joined[joined["zipcode"].notna()].copy()
    return joined


def label_2025_rows(
    sales_2025: pd.DataFrame,
    historical_sales: pd.DataFrame,
) -> pd.DataFrame:
    labelled_rows = []

    for _, row in sales_2025.iterrows():
        sale_date = row["SALE DATE"]
        start_date = sale_date - pd.DateOffset(years=1)

        comparisons = historical_sales[
            (historical_sales["zipcode"] == row["zipcode"])
            & (historical_sales["SALE DATE"] >= start_date)
            & (historical_sales["SALE DATE"] < sale_date)
        ]

        if len(comparisons) < 20:
            continue

        median_price = comparisons["SALE PRICE"].median()
        labelled_rows.append({
            "sale_date": sale_date,
            "address": row["ADDRESS"],
            "block": row["BLOCK"],
            "lot": row["LOT"],
            "sale_price": row["SALE PRICE"],
            "comparison_count": len(comparisons),
            "comparison_median": median_price,
            "label": int(row["SALE PRICE"] > median_price),
        })

    return pd.DataFrame(labelled_rows)


def attach_features(
    labelled: pd.DataFrame,
    sales_2025_joined: pd.DataFrame,
    pluto: pd.DataFrame,
) -> pd.DataFrame:
    pluto_by_lot = pluto.set_index(["block", "lot"])
    feature_records = []

    for row in labelled.itertuples(index=False):
        key = (row.block, row.lot)
        lot_record = pluto_by_lot.loc[key].to_dict() if key in pluto_by_lot.index else {}
        features = build_features(lot_record, row.sale_date)
        feature_records.append(features)

    feature_frame = pd.DataFrame(feature_records, columns=FEATURE_NAMES)
    return pd.concat([labelled.reset_index(drop=True), feature_frame], axis=1)


def build_pipeline(output_path: Path = DEFAULT_OUTPUT) -> tuple[pd.DataFrame, dict]:
    sales_frames = []
    for file_name, sheet_name in SALES_FILES:
        sales_frames.append(read_sales(DATA_DIR / file_name, sheet_name))

    all_sales = pd.concat(sales_frames, ignore_index=True)
    pluto = read_pluto(PLUTO_PATH)

    joined_sales = join_sales_to_pluto(all_sales, pluto)
    sales_2025_joined = joined_sales[joined_sales["sale_year"] == 2025].copy()
    labelled = label_2025_rows(sales_2025_joined, joined_sales)

    labelled = attach_features(labelled, sales_2025_joined, pluto)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    labelled.to_csv(output_path, index=False)

    jan_jun = labelled[labelled["sale_date"].dt.month <= 6]
    jul_dec = labelled[labelled["sale_date"].dt.month >= 7]
    report = {
        "eligible_2025_joined": int(len(sales_2025_joined)),
        "labelled_2025": int(len(labelled)),
        "jan_jun_rows": int(len(jan_jun)),
        "jan_jun_1_share": round(float(jan_jun["label"].mean()), 4),
        "jul_dec_rows": int(len(jul_dec)),
        "jul_dec_1_share": round(float(jul_dec["label"].mean()), 4),
    }
    return labelled, report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    labelled, report = build_pipeline(args.output)
    report_path = args.output.with_suffix(".report.json")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        "| Check | Expected | Actual | Status |\n"
        "|---|---:|---:|---|\n"
        f"| 2025 eligible sales joined to PLUTO | 7,908 | {report['eligible_2025_joined']} | "
        f"{'PASS' if report['eligible_2025_joined'] == 7908 else 'FAIL'} |\n"
        f"| Labelled 2025 rows | 7,894 | {report['labelled_2025']} | "
        f"{'PASS' if report['labelled_2025'] == 7894 else 'FAIL'} |\n"
        f"| Jan-Jun rows | 3,750 | {report['jan_jun_rows']} | "
        f"{'PASS' if report['jan_jun_rows'] == 3750 else 'FAIL'} |\n"
        f"| Jan-Jun share of 1s | 54.1% | {report['jan_jun_1_share']:.1%} | "
        f"{'PASS' if abs(report['jan_jun_1_share'] - 0.541) < 0.0005 else 'FAIL'} |\n"
        f"| Jul-Dec rows | 4,144 | {report['jul_dec_rows']} | "
        f"{'PASS' if report['jul_dec_rows'] == 4144 else 'FAIL'} |\n"
        f"| Jul-Dec share of 1s | 53.1% | {report['jul_dec_1_share']:.1%} | "
        f"{'PASS' if abs(report['jul_dec_1_share'] - 0.531) < 0.0005 else 'FAIL'} |"
    )


if __name__ == "__main__":
    main()
