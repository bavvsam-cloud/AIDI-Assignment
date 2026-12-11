# Decisions

Use [A3.md](../project/A3.md) for the full student-owned answers. Record here
only decisions confirmed by the student.

## A3 decisions

- Models: logistic regression and XGBoost.
- Benchmark: majority-class benchmark.
- Logistic reason: coefficients are easier to explain to home buyers.
- Preprocessing: median impute numeric values; most-frequent impute categories;
  scale numeric features; one-hot encode building class and ZIP for logistic
  regression.
- Outliers: building area of 0 or above 10,000 is missing; year built 0 is
  missing.
- Class balance: no SMOTE, undersampling, or class weights.
- Validation: Jan-Jun 2025 only, expanding and unshuffled monthly folds.
- Tuning: random search.
- Metrics: ROC AUC primary; Brier score secondary.
- Features: building area, floors, building class, ZIP, building age, and
  no-building flag.
- Explainability: coefficients for logistic regression; monitor drift with PSI
  or similar checks for A5.

## A4 decisions

- Selected model: logistic regression.
- Selection reason: tiny CV difference, and coefficients are easier to explain
  than XGBoost's complexity.
- Final holdout: score Jul-Dec once only after model selection.
- Threshold: 0.5; use it only to convert probability to class and justify it
  as the neutral cutoff for the nearly balanced labels.
- ZIP drift: use 0.03 in the agreed split summary.
- New comparisons: logistic regression without ZIP, logistic regression
  without no_building_flag, and log-transformed building area.
