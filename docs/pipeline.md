# Optional local pipeline

Use Python 3.12. Install the application normally. Run the following from a disposable repository copy with the benchmark model and demo report present. Keep orchestration packages isolated from the application. Leave the application environment activated so DVC subprocesses can import churnops.

```bash
python -m venv /tmp/churn-tools
/tmp/churn-tools/bin/pip install dvc==3.68.0 prefect==3.9.9 socksio
/tmp/churn-tools/bin/dvc init --no-scm
/tmp/churn-tools/bin/dvc repro challenger
```

The first run downloads and validates UCI data, produces a local split manifest and runs the challenger against the frozen reference. DVC records file digests in dvc.lock locally. Preserve that lock with the run records. Later unchanged stages can skip execution. No remote storage is configured. No holdout evaluation is invoked.

## Prefect review gate

For a controlled synthetic smoke test from the repository root:

```bash
mkdir -p data
printf 'prior\n' > data/demo-history.txt
printf 'id,label_date,churn\n' > data/demo-labels.csv
/tmp/churn-tools/bin/python -m orchestration.review data/demo-labels.csv data/demo-history.txt 2026-01-01
```

Expect a block for insufficient evidence. A drift alert or external scheduler can request this same local flow. No trigger is provisioned. Provide an immutable reviewed history of pseudonymous alphanumeric identifiers, one per line, plus a cutoff date from the last reviewed cohort. Use only approved local paths and avoid names or sensitive identifiers. Prefect may log run metadata.

The provisional gate requires at least 200 distinct unseen IDs with binary labels after the cutoff through today, with at least 30 examples per class. These are engineering guardrails without a statistical power guarantee. Eligibility only requests human review. Before retraining verify source integrity, feature times, label maturity and cohort overlap against actual historical records. UCI provides no customer IDs, so the benchmark itself cannot satisfy that provenance requirement. This flow cannot update any model, alias or service.
