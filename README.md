# ChurnOps
**Customer churn prediction and ML lifecycle management** · Historical research and local demonstration

**[Open the live scoring lab](https://syedbilal-7896.github.io/churnops-mlops-platform/)** · [Build and verification](docs/browser-lab.md) · Change a fictional subscriber’s usage, inspect nine score contributions and see whether the model flags the profile. No server is needed after extraction. [Architecture decision](docs/decisions/002-portfolio.md) · [Test scope](docs/test-audit.md)

A telecom team has limited outreach capacity. How many customers would a model flag, how many churners would it miss, and how certain is that estimate?

**Serving** · FastAPI and Streamlit use the same calibrated logistic scorer. The research model stays offline. Only the static lab is public. No operational alias is active.

**Engineering** · 210 tests passed locally with 96.15% package statement coverage. [Alert delivery](docs/alerting.md) · [Prospective cohort design](docs/external-validation.md) · [Release gates](docs/release-readiness.md) · [Security audit](docs/security-audit.md) · [Protected HTTP benchmark](docs/performance-report.md) · [Mobile view](reports/mobile.png)

**Offline result** · The frozen LightGBM challenger identified 80 of 87 churn cases with 33 false alarms on 601 held-out records. [Evaluation and limitations](docs/final-evaluation.md) · [Security review](https://github.com/syedbilal-7896/churnops-mlops-platform/issues/6)

| Frozen historical test · 536 groups | AP | ROC AUC | Recall | False alarms |
|---|---:|---:|---:|---:|
| Logistic demo | .7403 | .9186 | 88.51% | 90 |
| LightGBM research challenger | .9052 | .9781 | 91.95% | 33 |

The challenger’s 95% group bootstrap interval for AP was .8425–.9540. These 601 records come from one historical cohort. Independent prospective evaluation needs new records and verified feature timestamps.

**Local research demo** · Python 3.12 · CPU · [CI](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/workflows/ci.yml) · [Roadmap](ROADMAP.md)

![Streamlit overview of training records by tenure](reports/dashboard.png)

**[Try the live ChurnOps demo](https://syedbilal-7896.github.io/churnops-mlops-platform/)** · Use fictional values only. The calibrated logistic model scores each example in your browser.

## What changes when features are uncertain?

A telecom retention team needs to score customers before they leave. In this snapshot, a subscriber's status could already reflect their exit. The conservative comparison excludes status, calculated value and both age columns.

Across 640 validation rows, LightGBM reached **0.9284 average precision** with nine predictors. The portable API demo uses a separate calibrated logistic model. It caught 93 of 104 churn events but flagged 105 customers who stayed. A high recall target has a real review cost.

| Model on nine inputs | Average precision | ROC AUC | Brier ↓ |
|---|---:|---:|---:|
| Prior | .1625 | .5000 | .1361 |
| Logistic | .7495 | .9239 | .0749 |
| Extra Trees | .9013 | .9756 | .0450 |
| XGBoost | .9041 | .9767 | .0470 |
| LightGBM | .9284 | .9830 | .0390 |
| Calibrated API demo | .7484 | .9224 | .0756 |

[All 40 comparisons and demo](reports/models.csv) · [Executed notebook](notebooks/01_cohort_and_validation.ipynb) · [Protocol](docs/experimental-protocol.md) · [Model card](docs/model-card.md)

## Reproduce

From the repository root on Linux with Python 3.12 and Make, run the following. UCI access is required for intake. The full tests fit models in temporary storage.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
make install data validate lint test
make evaluate
```

Run `make serve` and `make dashboard` in separate activated terminals. See the [API examples](docs/api-guide.md) and [dashboard walkthrough](docs/dashboard.md). For Compose use `make docker-up` after intake and `make docker-down` to stop. Use `make train` only in a working copy to rebuild reports and replace the local demo. The one-time evaluation is complete. Do not rerun it.

```mermaid
flowchart TD
  A[UCI snapshot] --> B[Digest and schema audit]
  B --> C[Group by nine inputs]
  C --> D[Training folds]
  C --> E[Validation]
  C --> F[Archived evaluation]
  D --> G[Candidate comparison]
  E --> G
  D --> H[Calibrated linear model]
  H --> I[JSON scoring function]
  I --> J[FastAPI]
  I --> K[Streamlit]
```

[Data card and duplicate audit](docs/data-card.md) · [Reproduction notes](docs/reproducibility.md) · [Limitations](docs/known-issues.md)

Syed Bilal Hussain · [MIT for original code](LICENSE). [Iranian Churn](https://doi.org/10.24432/C5JW3Z), UCI Machine Learning Repository (2020), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Reports summarize normalized fields. Raw records stay local.

## Operations

[Local deployment](docs/deployment.md) · [Diagnostics](docs/monitoring.md) · [MLflow candidate registration](docs/retraining.md)

## Challenger review

[Validation findings](docs/challenger.md) · [MLflow rehearsal](docs/promotion.md) · [Pipeline](docs/pipeline.md) · [Observability](docs/observability.md)

![Validation attribution, calibration and learning curve](reports/diagnostics.png)

The calibrated review candidate reached .9163 validation AP. It beat the portable baseline but fell short of the earlier default LightGBM experiment. Serving remains unchanged and the holdout evaluation is archived.
