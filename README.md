# ChurnOps
**Production-Grade Customer Churn Prediction and Automated Machine Learning Lifecycle Management**

Which subscribers might leave within the next three months? ChurnOps is building a reproducible benchmark to evaluate that question before serving predictions.

**Current milestone** · Verified ingestion on CPU. No trained model or hosted service yet.

[Architecture](docs/architecture/README.md) · [Data decision](docs/decisions/001-source.md) · [Roadmap](ROADMAP.md) · [Progress](PROGRESS.md)

## Run the benchmark intake

Use Python 3.12, Make and a POSIX shell from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
make install
make lint test
make data
```

The tests use synthetic fixtures offline. The final command downloads the UCI archive, verifies the CSV digest, checks shape, blanks and labels, then writes data/raw/churn.csv atomically. A changed snapshot fails before replacement. The JSON output includes the source and checksum.

| Observed on the verified snapshot | Count |
| --- | ---: |
| Customer records | 3,150 |
| Predictors | 13 |
| Additional exact row matches | 300 |

Repeated measurements can represent different subscribers. [Issue #1](https://github.com/syedbilal-7896/churnops-mlops-platform/issues/1) tracks how to prevent matching inputs from crossing evaluation splits.

## Attribution

Syed Bilal Hussain · [MIT for original code](LICENSE)

[Iranian Churn](https://doi.org/10.24432/C5JW3Z), UCI Machine Learning Repository (2020), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The downloader preserves the CSV unchanged. Data is excluded from Git.
