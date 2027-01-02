# Iranian Churn · snapshot and split contract

[Iranian Churn](https://doi.org/10.24432/C5JW3Z), UCI Machine Learning Repository (2020), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original CSV stays unchanged locally. Derived reports normalize whitespace and case and aggregate records. No subscriber IDs or dated transactions are provided.

## Decision time and field dictionary

[UCI](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset) describes a nine-month feature window and an outcome at month twelve. The three-month gap is a prediction horizon. A single cohort cannot test temporal generalization. Feature availability relies on the source description because individual capture times are absent. Reconfirm field timestamps and definitions with a provider before live use.

| Field | Meaning and checks | Role |
|---|---|---|
| call_failure | Failed calls, nonnegative count | Core |
| complains | Complaint flag, 0 or 1 | Core |
| subscription_length | Nonnegative tenure in months, may predate observation | Core, require month-nine snapshot |
| charge_amount | Ordinal charge band 0–10 in file | Core with exception below |
| seconds_of_use | Nonnegative duration in seconds | Core |
| frequency_of_use | Nonnegative call count | Core |
| frequency_of_sms | Nonnegative SMS count | Core |
| distinct_called_numbers | Nonnegative count of distinct contacts | Core |
| tariff_plan | 1 prepaid, 2 contractual | Core |
| age_group | Ordered code 1–5 | Diagnostic |
| age | Integer 1–120 by local guardrail | Diagnostic |
| status | 1 active, 2 inactive | Diagnostic, may proxy churn |
| customer_value | Nonnegative real, undocumented formula | Diagnostic, timing uncertain |
| churn | Month-twelve outcome, 1 churned, 0 retained | Label only |

All fields except customer_value require integers. Null, nonfinite and negative values fail validation. Seven charge codes equal 10 despite the documented maximum of 9. In 120 records the distinct number count exceeds use frequency. These may reflect different counting rules. Retain them and flag the discrepancies pending provider clarification. Each age group maps to one recorded age (15, 25, 30, 45, 55 respectively), so exact age cannot be assumed. Neither representation enters the core model.

Training-only Tukey counts use 1.5 times the interquartile range beyond each quartile. For example, 241 SMS counts are flagged. Skewed nonnegative usage may be legitimate. No rows were removed or clipped.

## Leakage audit · issue #1

The 3,150 rows include 300 additional exact matches. With the label excluded, 2,836 unique predictor vectors remain, including 14 groups with both labels. The nine core predictors yield 2,785 groups, including 18 with conflicting labels. No customer identifier establishes whether identical observations are duplicate people. Retain row frequencies, keep collisions together and use group-level uncertainty estimates.

Run `make data` then `python -m churnops.data` from the project root. For each row, join the first nine core fields in the table above as decimal integers separated by commas. Interpret the SHA-256 digest as an unsigned big-endian integer modulo five. Bucket zero goes to test, one to validation and the rest to training. This label-blind rule sacrifices exact stratification for stable assignments. The local manifest data/splits.csv links zero-based input indexes to hashes and assignments. [The audit](../reports/quality.json) pins both CSV and manifest digests.

Training has 1,909 rows including 304 churn events (15.9%). Validation has 640 and test 601. Structural collision checks use the full snapshot. Exploratory and selection analyses must leave holdout outcomes sealed. Every evaluated feature set includes the core, so matching vectors stay together in all five variants. If a core field is removed or collapsed, revisit grouping before running a new experiment.

## External cohort screening

[IBM Telco Customer Churn](https://www.ibm.com/docs/en/cognos-analytics/12.1.x?topic=samples-telco-customer-churn) describes a fictional provider and last-month churn. It cannot confirm this study’s month-nine to month-twelve target. Keep it separate. No compatible independent cohort has been verified. Require stable pseudonymous IDs, matching definitions, effective dates and permission evidence before a new prospective protocol.
