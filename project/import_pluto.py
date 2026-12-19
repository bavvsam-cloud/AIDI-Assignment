import argparse
import re
from datetime import date
from pathlib import Path

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
DEFAULT_INPUT = DATA_DIR / "nyc_pluto_24v2_csv" / "pluto_24v2.csv"
DEFAULT_OUTPUT = DATA_DIR / "imported_pluto.csv"
DEFAULT_REJECTS = DATA_DIR / "pluto_rejects.csv"

CLEAN_COLUMNS = [
    "bbl",
    "borough",
    "block",
    "lot",
    "zipcode",
    "address",
    "normalized_address",
    "lotarea",
    "bldgarea",
    "numfloors",
    "bldgclass",
    "yearbuilt",
    "appdate",
    "version",
    "latitude",
    "longitude",
]


def normalize_address(address) -> str:
    text = "" if pd.isna(address) else str(address).upper()
    text = re.sub(r"[^A-Z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_bbl(value) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    if re.match(r"^\d+\.0+$", text):
        text = text.split(".", 1)[0]
    return text.zfill(10) if text.isdigit() else text


def parse_appdate(value) -> str:
    if pd.isna(value) or str(value).strip() == "":
        return ""
    parsed = pd.to_datetime(str(value).strip(), format="mixed", errors="coerce")
    if pd.isna(parsed):
        return ""
    return parsed.strftime("%Y-%m-%d")


def validate_record(row: pd.Series) -> list[str]:
    reasons = []

    bbl = normalize_bbl(row.get("bbl"))
    if not re.fullmatch(r"\d{10}", bbl):
        reasons.append("invalid BBL")

    zipcode = str(row.get("zipcode")).strip()
    zipcode_number = pd.to_numeric(zipcode, errors="coerce")
    if not re.fullmatch(r"\d{5}", zipcode) or pd.isna(zipcode_number) or not 11000 <= zipcode_number <= 11697:
        reasons.append("invalid five-digit ZIP")

    lotarea = pd.to_numeric(row.get("lotarea"), errors="coerce")
    if pd.isna(lotarea) or lotarea < 0:
        reasons.append("negative or missing lot area")

    appdate = row.get("appdate")
    if not pd.isna(appdate) and str(appdate).strip() != "":
        parsed = pd.to_datetime(str(appdate).strip(), format="mixed", errors="coerce")
        if pd.isna(parsed):
            reasons.append("invalid date")

    address = normalize_address(row.get("address"))
    if not address:
        reasons.append("missing address")

    return reasons


def import_pluto(
    input_path: Path = DEFAULT_INPUT,
    output_path: Path = DEFAULT_OUTPUT,
    rejects_path: Path = DEFAULT_REJECTS,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    columns = [
        "bbl",
        "borough",
        "block",
        "lot",
        "zipcode",
        "address",
        "lotarea",
        "bldgarea",
        "numfloors",
        "bldgclass",
        "yearbuilt",
        "appdate",
        "version",
        "latitude",
        "longitude",
    ]
    frame = pd.read_csv(input_path, usecols=lambda name: name in columns)

    for column in ("latitude", "longitude"):
        if column not in frame.columns:
            frame[column] = pd.NA

    frame = frame[frame["borough"].astype(str).str.strip().str.upper().eq("QN")].copy()
    frame["bbl"] = pd.to_numeric(frame["bbl"], errors="coerce")
    frame["bbl"] = frame["bbl"].map(
        lambda value: "" if pd.isna(value) else str(int(value)).zfill(10)
    )
    frame["normalized_address"] = frame["address"].map(normalize_address)
    frame["zipcode"] = pd.to_numeric(frame["zipcode"], errors="coerce")
    frame["zipcode"] = frame["zipcode"].map(
        lambda value: "" if pd.isna(value) else str(int(value)).zfill(5)
    )
    frame["lotarea"] = pd.to_numeric(frame["lotarea"], errors="coerce")
    frame["latitude"] = pd.to_numeric(frame["latitude"], errors="coerce")
    frame["longitude"] = pd.to_numeric(frame["longitude"], errors="coerce")
    frame["appdate"] = frame["appdate"].map(parse_appdate)

    bbl_valid = frame["bbl"].str.fullmatch(r"\d{10}", na=False)
    zip_numbers = pd.to_numeric(frame["zipcode"], errors="coerce")
    zip_valid = frame["zipcode"].str.fullmatch(r"\d{5}", na=False) & zip_numbers.ge(11000) & zip_numbers.le(11697)
    lotarea_valid = frame["lotarea"].notna() & frame["lotarea"].ge(0)
    address_valid = frame["normalized_address"].ne("")

    raw_appdates = pd.read_csv(input_path, usecols=["appdate"])["appdate"]
    raw_appdates = raw_appdates.reindex(frame.index)
    appdate_valid = raw_appdates.isna() | raw_appdates.astype(str).str.strip().eq("")
    appdate_valid |= pd.to_datetime(
        raw_appdates.astype(str).str.strip(),
        format="mixed",
        errors="coerce",
    ).notna()

    valid = bbl_valid & zip_valid & lotarea_valid & address_valid & appdate_valid
    clean = frame.loc[valid].copy()
    if clean.empty:
        clean = pd.DataFrame(columns=CLEAN_COLUMNS)
    else:
        clean = clean[CLEAN_COLUMNS].drop_duplicates(subset=["bbl"], keep="first")

    reject_frame = frame.loc[~valid].copy()
    reject_frame["reason"] = ""
    reasons = []
    for index, row in reject_frame.iterrows():
        row_reasons = []
        if not bbl_valid.loc[index]:
            row_reasons.append("invalid BBL")
        if not zip_valid.loc[index]:
            row_reasons.append("invalid five-digit ZIP")
        if not lotarea_valid.loc[index]:
            row_reasons.append("negative or missing lot area")
        if not appdate_valid.loc[index]:
            row_reasons.append("invalid date")
        if not address_valid.loc[index]:
            row_reasons.append("missing address")
        reasons.append("; ".join(row_reasons))
    reject_frame["reason"] = reasons

    rejects = reject_frame
    if rejects.empty:
        rejects = pd.DataFrame(columns=CLEAN_COLUMNS + ["reason"])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(output_path, index=False)
    rejects.to_csv(rejects_path, index=False)

    return clean, rejects


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--rejects", type=Path, default=DEFAULT_REJECTS)
    args = parser.parse_args()

    clean, rejects = import_pluto(args.input, args.output, args.rejects)
    print(f"Clean rows: {len(clean)}")
    print(f"Rejected rows: {len(rejects)}")
    print(f"Clean CSV: {args.output}")
    print(f"Rejects CSV: {args.rejects}")


if __name__ == "__main__":
    main()
