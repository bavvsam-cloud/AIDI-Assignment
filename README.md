# AIDI-Assignment

## Setup

```powershell
py -3 -m pip install -r requirements.txt
```

## Data downloads

Place the downloaded files in `project/data/`:

- [2024 Queens sales workbook](https://home4.nyc.gov/assets/finance/downloads/pdf/rolling_sales/annualized-sales/2024/2024_queens.xlsx) -> `project/data/2024_queens.xlsx`
- [2025 Queens sales workbook](https://home4.nyc.gov/assets/finance/downloads/pdf/rolling_sales/annualized-sales/2025/2025_queens.xlsx) -> `project/data/2025_queens.xlsx`
- [PLUTO 24v2](https://s-media.nyc.gov/agencies/dcp/assets/files/zip/data-tools/bytes/pluto/nyc_pluto_24v2_csv.zip) -> extract to `project/data/nyc_pluto_24v2_csv/`, ending at `project/data/nyc_pluto_24v2_csv/pluto_24v2.csv`

The `data/` and `A3_data/` directories are gitignored.

## Rebuild the labelled table

```powershell
py -3 project/pipeline.py
```

This writes `project/data/labelled_2025.csv` and `project/data/labelled_2025.report.json`.

## Rerun model experiments

Run each January-June development configuration:

```powershell
py -3 project/run_experiment.py project/configs/benchmark_majority.json
py -3 project/run_experiment.py project/configs/logistic_regression.json
py -3 project/run_experiment.py project/configs/xgboost.json
py -3 project/run_experiment.py project/configs/xgboost_without_zip.json
py -3 project/run_experiment.py project/configs/logistic_regression_without_zip.json
py -3 project/run_experiment.py project/configs/logistic_regression_without_no_building_flag.json
py -3 project/run_experiment.py project/configs/logistic_regression_log_area.json
```

Each command writes its result next to the config.

## Final holdout

The holdout has already been scored once for logistic regression. The guarding command is:

```powershell
py -3 project/score_holdout_once.py
```

Do not use the holdout for development choices. The script refuses to score again when the saved holdout result already exists.
