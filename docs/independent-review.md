# Review of the frozen LightGBM benchmark

**Decision: proceed with a single offline holdout evaluation after checking the frozen inputs below. Keep serving unchanged.** This is a separate AI-assisted review of feature timing and model selection. The reviewer also implemented the registry rehearsal. This is neither external human approval nor an audit of the telecom provider. No holdout labels were accessed for this review.

## Feature availability

[UCI Iranian Churn](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset) attributes all predictors to months 1–9 and the outcome to month 12. That supports the following assumptions for this static benchmark.

- Call failure, seconds of use, frequency of use, SMS frequency and distinct called numbers summarize usage. Require completed event logs through month nine. The [audit](../reports/quality.json) flags 120 rows with more distinct contacts than calls. Confirm counting rules before operational use.
- Complaints must reflect information recorded by the cutoff. Complaint resolution dates cannot be substituted.
- Subscription length and tariff plan must reflect the month-nine account snapshot. Tenure can include earlier service. Neither field has an independent effective date.
- Charge amount assumes billing is available at cutoff. Preserve the seven observed code-10 records under the existing rule, but resolve the discrepancy with UCI's stated 0–9 bands before transfer.

Exclude status and customer value given uncertainty around inactivity and calculation timing. Exclude redundant age encodings. No customer identifiers, timestamped snapshots or proof that everyone was still at risk at month nine are available. Interpret this as predicting month-12 status, without claiming incident churn among active customers.

## Selection and evidence

[Protocol 2](experimental-protocol.md) matches the [selection code](../src/churnops/challenger.py). The four settings used identical training-only group folds. The winning 15-leaf, 80-round setting averaged 0.8871 AP. Calibration used its out-of-fold margins. The same folds informed selection, so calibration is not independently validated. Retain the validation F2 threshold 0.28 and the linear comparator at 0.18.

The [validation report](../reports/challenger.json) covers 640 rows in 568 groups. AP improved from 0.7484 to 0.9163 and Brier fell from 0.0756 to 0.0399. Paired group bootstrap 95% intervals for candidate minus baseline were [0.1134, 0.2311] and [−0.0473, −0.0257] respectively. They condition on fixed fits and reused validation data. They cannot measure selection uncertainty or future-cohort performance. Brier alone does not establish calibration. Reload parity passed per the report. Compute latency excludes HTTP.

## One-shot boundary

Verified local SHA-256 values against the reports before review sign-off.

| Input | SHA-256 |
|---|---|
| Challenger | d5165f33e4eef5da63e71f21aef4e40adb230df293db0d9d07ae6b948029b2b8 |
| Baseline | 4099156b50740e196240d1048b21fc341d9165d0c69b069485bf1a72b3a69a10 |
| Split manifest | 337e31414e356321560f1b5d7c9b43096a9010cf4245c3c2363f15e7164d8a0a |

Before evaluating, match those digests and the pinned source, verify disjoint group membership and check for any prior evaluation. Stop on mismatch. The existing full-cohort collision audit used aggregate label information, so the holdout is reserved for performance evaluation rather than literally unread. Hash grouping protects identical core vectors only. Use AP as primary, report Brier and fixed-threshold errors, and retain paired group intervals. Record the outcome even if unfavorable. Never refit, change thresholds or swap winners based on this holdout. Require a new dated cohort for operational validation.
