# Prospective validation design

**Decision on 28 December 2026** — None of the screened public sources establishes an eligible independent cohort. This was a metadata review. No new outcomes were examined, no datasets were joined and no model was changed. A new provider would need to document the following gaps before intake.

## Source screening

| Source | Population and measurement | Decision |
|---|---|---|
| [UCI Iranian Churn](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset) | Iranian telecom snapshot, nine months of predictors, customer status at month twelve. CC BY 4.0 with attribution. The distributed CSV lacks usable customer keys and dates. | Reference only. Another download or shuffled mirror cannot establish new identities. |
| [IBM Cognos sample](https://www.ibm.com/docs/en/cognos-analytics/12.1.x?topic=samples-telco-customer-churn) and [enhanced edition](https://community.ibm.com/community/user/blogs/steven-macko/2019/07/11/telco-customer-churn-1113) | Fictional provider. The sample describes a last-month outcome. The enhanced edition describes California customers over a quarter. Service and billing attributes cannot reconstruct the nine-month call and SMS measures. | Reject. Even a quarter of observations cannot establish a prospective three-month gap, real customer identity or mature future outcomes. |
| [OpenML telephony churn, version 2, ID 41283](https://www.openml.org/search?exact_name=churn&order=asc&sort=version&status=any&type=data) | 5,000 accounts. The listing describes removal of the telephone number. The source description does not establish comparable cutoffs, feature semantics, stable longitudinal linkage or eligibility at prediction time. | Reject. Related versions may repeat customers. No verified protocol for deduplication across exports or matching the target. |
| [OpenML Churn Telco Europa, ID 44228](https://www.openml.org/search?id=44228&status=active&type=data) | 190,776 records. Regional voice and data fields, missing values and no substantive description in the catalog. An equivalent charge band, customer history, risk population and label calendar are unverified. | Reject. Sample size cannot resolve undocumented timing, identity, outcome definition or usage rights. |

For IBM and both OpenML sources, project-specific processing and redistribution permission remains unverified. Do not import or republish records on the basis of catalog availability.

## Evidence required before outcome access

1. Obtain provider permission for the intended geography, use, retention, deletion and reporting. Record any redistribution restrictions. Store customer linkage and raw exports outside Git.
2. Specify the sampling frame, at-risk status, plan mix, enrollment period, service interruptions, reactivations, missing follow-up and censoring rules. Month-twelve **status** need not equal first departure during the gap. Obtain provider confirmation of the exact target.
3. Verify customer independence using stable pseudonyms, a consistent key namespace, a complete prior-customer register and provider evidence of separation from the original cohort. The public snapshot cannot supply that register. File hashes alone cannot detect overlapping people.
4. Audit event and availability timestamps at the cutoff for all [nine inputs](data-card.md). Reconcile units, complaint recording, plan coding, charge code 10 and contact-count rules. Require nine months of documented observation and the outcome exactly three calendar months after prediction, using the last available day for shorter months. Record extraction time separately. Resolve out-of-domain inputs with the provider before scoring. Never silently clip values or drop inconvenient cases.
5. Before unblinding, register a new protocol, artifact digest, fixed threshold, primary endpoint, sample size, exclusion rules, subgroup analyses and failure criteria. Preserve independent approval evidence separately from the intake manifest. Apply the [Prefect review gate](pipeline.md). Its file checks cannot authenticate a provider or authorize promotion.
6. Report all exclusions and missing follow-up. Compare case mix, predictor distributions, prevalence and coverage to development data. Estimate uncertainty by independent sampling unit, preserving household or provider clusters when applicable. Keep confirmatory records separate from development. Changing the model requires a new evaluation cohort.

## How many customers would be needed?

The existing 200-record floor with at least 30 outcomes of each class is an intake screen. At 30 events the nominal 95% [Wilson interval](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm) for recall can span **33.7 percentage points**. A comparable issue arises for specificity with 30 non-events.

For planning, suppose a reviewer wants each of recall and specificity estimated separately with an interval half-width at most five percentage points at a fixed threshold. With independent customers, the worst-case Wilson half-width occurs at an observed proportion of 0.5 and equals `z / (2 sqrt(n + z²))` for the relevant class count n and z ≈ 1.96. This requires **381 events and 381 non-events**. These are marginal intervals, without a simultaneous coverage guarantee.

| Assumed churn proportion | Minimum complete customers for a 95% chance of meeting both counts |
|---:|---:|
| 5% | 8,257 |
| 10% | 4,120 |
| 15% | 2,741 |
| 20% | 2,051 |

Run `python scripts/cohort_size.py` and `python -m pytest -q tests/test_cohort_size.py` in the development environment. The [calculator](../scripts/cohort_size.py) finds the smallest N satisfying P(381 ≤ X ≤ N − 381) ≥ 0.95 for X binomial with N trials and the assumed prevalence. These are hypothetical rates. Planning assurance describes class counts, while confidence intervals quantify uncertainty in performance.

Select assumptions using independent provider estimates before enrollment. Inflate recruitment for expected attrition and simulate correlated outcomes when customers share households or accounts. Prespecify what happens if the fixed sample falls short. Do not extend collection after examining model performance. For average precision, calibration, subgroup precision or paired model comparisons, separately simulate the proposed endpoint with plausible score distributions and cluster patterns and use the most demanding justified design. This calculation provides no automatic promotion threshold.

## Reserve a prospective protocol before outcome access

Use a private directory outside Git on a trusted Linux host. Obtain an independently reviewed plan and approval file first. Keep the provider agreement and identity crosswalk separate. No outcome or customer file belongs in this command.

```bash
mkdir -m 700 "$HOME/churnops-studies"
python -m orchestration.register "$HOME/churnops-studies" plan.json candidate.json approval.pdf
```

The JSON object requires a lowercase study_id (3–64 letters, digits or hyphens, beginning with a letter), model_sha256 of the supplied candidate, threshold strictly between zero and one, horizon_months equal to 3 and an integer minimum_per_class of at least 30. Also require integer minimum_total of at least 200 and at least twice minimum_per_class. Set both from a prespecified sampling design. Thirty is only the screening floor. Include nonempty strings for sampling_frame, exclusions, subgroups, failure_rule, endpoint, permission_ref, linkage_ref and review_ref. Reject duplicate JSON keys and extra fields.

The [reservation tool](../orchestration/register.py) records the design, file digests and local UTC time with exclusive creation. It refuses a second reservation for the same ID. Preserve the receipt in independently controlled storage and verify signatures, cutoff chronology, enrollment size and actual eligibility separately. Local files can be changed by their owner. A receipt alone cannot prove approval, timing or independence. It never authorizes scoring, unblinding, training or promotion. An interrupted write requires independent reconciliation before reuse.

### Custodian check before routing to an independent reviewer

Record the receipt SHA-256 with an independent custodian before enrollment. The custodian must authenticate the chosen receipt, the provider's evidence and its association with the exact cohort. Require registration by the cutoff date in UTC and predictions strictly after cutoff. Older receipts without minimum_total fail this check. Preserve them unchanged. Require an independently reviewed new reservation before enrollment in a new study. Never retrofit a design to existing outcomes.

Only an authorized custodian with permission to access mature labels may run this step. Use the full nine-feature [intake format](pipeline.md) and a trusted digest retrieved separately from the study files. Supply the cutoff as an ISO calendar date.

```bash
python -m orchestration.precheck "$RECEIPT" "$TRUSTED_SHA256" plan.json candidate.json approval.pdf cohort.csv history.txt manifest.json "$CUTOFF"
```

The [study check](../orchestration/precheck.py) verifies the receipt, design, candidate and approval before opening cohort data. It applies the full prospective gate in one pass using both registered minima. A successful exit only routes to human review. The standalone Prefect intake screen retains its generic floors and cannot establish study readiness. Do not infer independent sampling units from unique IDs or treat the local timestamp as proof of sequence. Respect the registered stopping rule even if a sample falls short. No counts, predictions or metrics are printed.
