# Queens sales glossary

These terms follow the [assignment handout](../project/Assignment3.md). They
describe fixed assignment rules, not the student's model or feature choices.

| Term | Meaning |
|---|---|
| Subject property | The Queens property identified by the requested address. |
| Eligible sale | A sale in building-class categories `01`–`03`, with a recorded price of at least `$10,000`, matched to a PLUTO lot with a valid ZIP. |
| Comparison window | The 12 months before a proposed sale date, ending the day before that date. |
| Comparison sales | Eligible sales in the subject property's PLUTO ZIP during its comparison window. At least 20 are required to label a sale. |
| Above-median label | `1` when the sale price is strictly above the comparison-sales median; `0` when it is equal to or below the median. |
| Prediction-time feature | A value the A5 service can build using the submitted address, proposed sale date, and available reference data. The student chooses which features to use. |
