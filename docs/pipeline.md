# Optional local pipeline

Use Python 3.12. Install the application normally. Run the following from a disposable repository copy with the benchmark model and demo report present. Keep orchestration packages isolated from the application. Leave the application environment activated so DVC subprocesses can import churnops.

```bash
python -m venv /tmp/churn-tools
/tmp/churn-tools/bin/pip install -r locks/orchestration.txt
/tmp/churn-tools/bin/dvc init --no-scm
/tmp/churn-tools/bin/dvc repro challenger
```

The first run downloads and validates UCI data, produces a local split manifest and runs the challenger against the frozen reference. DVC records file digests in dvc.lock locally. Preserve that lock with the run records. Later unchanged stages can skip execution. No remote storage is configured. No holdout evaluation is invoked.

## Prefect review gate

The only Prefect path calls `prospective`. The legacy three-column `review` helper remains for count-only compatibility tests and cannot authorize intake. Old files are blocked by the prospective gate. There is no active schedule, retraining, registry write, deployment or promotion here.

For an approved future cohort, supply absolute paths to a CSV, a separately maintained history of every prior pseudonymous customer ID (one per line), the last approved cutoff and an independently reviewed JSON attestation. Avoid direct identifiers and sensitive paths. Prefect may log parameter metadata.

```bash
PYTHONPATH=src PREFECT_SERVER_ANALYTICS_ENABLED=false /tmp/churn-tools/bin/python -m orchestration.review "$COHORT" "$HISTORY" "$CUTOFF" "$ATTESTATION"
```

Require the exact CSV header `id,feature_date,prediction_date,label_date,churn,call_failure,complains,subscription_length,charge_amount,seconds_of_use,frequency_of_use,frequency_of_sms,distinct_called_numbers,tariff_plan`. IDs are canonical case-sensitive ASCII letters and digits. Each must be unique and unseen. Dates are YYYY-MM-DD. The latest feature availability must precede or equal prediction, prediction must follow the cutoff, and the binary outcome must be observed exactly three calendar months later and by the local run date. Month ends clamp to the last valid day. At least 200 records and 30 examples of each class are provisional filters, without a power guarantee.

The attestation contains exactly these keys.

- `approved_for_review` must be boolean true and applies only to human review.
- `cohort_sha256` and `history_sha256` are lowercase SHA-256 hex digests of exact file bytes.
- `prior_sha256` is a nonempty list of previously reviewed cohort digests. A matching cohort is rejected.
- `cutoff` matches the CLI cutoff.

An authorized data steward must protect and approve the manifest and ensure the prior ledger is complete. Hashes detect changes relative to that manifest but do not authenticate its author or prove permission. No unsigned self-approval is appropriate. The static UCI benchmark cannot establish historical identity or timing. Missing evidence blocks intake. Even a successful result requires independent human review of provenance, permission and feature availability. The CLI prints the decision. A successful flow execution can still mean a blocked cohort.

Run `python -m pytest -q tests/test_orchestration.py` for synthetic positive and negative controls. The month-end example uses November 30 prediction and February 28 maturity in a nonleap year.

## Full-contract intake

The Prefect entry point always sets with_features=True. It validates the same strict integer fields and input bounds as the API using churnops.schema.Customer. Use decimal digits with no leading zeroes except zero itself. The label date represents the target date, not the later date on which a file was delivered. The older metadata-only function remains for preliminary checks and cannot approve an actual cohort. The UTF-8 CSV and ASCII history are bounded at 16 MiB each, the JSON manifest at 1 MiB. The digest covers every field, including predictors. Test with synthetic data only.

Two isolated Prefect executions rejected 199 synthetic rows and routed 200 valid synthetic rows to human review. Neither fitted a model. The reviewer must separately validate the nine-month observation window, individual feature timestamps, customer identity mapping, population change, consent and legal basis. The source benchmark lacks subscriber keys. Exact predictor grouping cannot prove independence from that cohort.

For a registered prospective study, also require the [custodian check](external-validation.md) with a separately trusted receipt digest. A generic Prefect result cannot waive either registered sample minimum.
