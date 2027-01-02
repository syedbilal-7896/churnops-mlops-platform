# Browser lab · public educational demo

This is a small independent demonstration for a recruiter. The [12-section Streamlit dashboard](dashboard.md) remains available for a deeper local tour. [Open the public demo](https://syedbilal-7896.github.io/churnops-mlops-platform/). Only this static artifact is hosted.

## Run on a laptop

Use Python 3.12 and Node 22 or later for a source build. The browser needs neither. In a clean checkout from the repository root on Linux or macOS, choose a new output directory.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r locks/api.txt
.venv/bin/python -m pip check
PYTHONPATH=src .venv/bin/python -m scripts.lab dist-lab
```

Open dist-lab/index.html in Chromium. Alternatively download the matching Browser lab workflow artifact, extract it, and open index.html. Use synthetic inputs only. Start at 0.6%, select the low-usage example to see 78.9%, inspect the signed terms and reset. This example also changes complaint history. It cannot isolate the effect of usage. Entering 37 failed calls hides the prediction and displays a range error.

## Trust boundary

The [builder](../scripts/lab.py) checks the pinned linear artifact and threshold, takes field order and bounds from the API contract and writes exactly five files. Four reviewed files in demo/ plus generated model.js form the entire distribution. No external runtime packages, npm install, service credentials, CSV, cohort rows, research artifacts, monitoring binaries or server processes are required. The build uses the 15 scanned API pins, Python and Node. The workflow uses hosted-runner Node and records its version. Recheck tooling on each build.

Model parameters are public and inspectable. Client-side validation is for usability. Never use a browser result as a trusted decision. The document limits scripts and styles to local files and blocks network connections by default. The two attribution links open external sites when followed. Review all five files and compare their SHA-256 digests with a trusted workflow log before distribution. Digests alone cannot authenticate an untrusted build.

[Parity checks](../scripts/check-lab.cjs) compare the known smoke example, lower and upper bounds and 1,000 seeded synthetic records. Require identical labels, threshold, version and contributions and absolute probability error at most 1e-12. The measured maximum was 2.78e-16. This finite check cannot prove agreement for every floating-point input. No conversion or evaluation of the offline challenger occurs.

## Demonstration and delivery

Pin a profile and change one field. The delta is a difference in percentage points calculated before rounding. Contributions are signed log-odds terms relative to zero inputs. Neither comparison measures causal effects.

The initial Pages commit a834600 was verified over HTTPS against all five assets. Desktop and mobile Chromium exercised the retrieved bundle. The platform Assurance gate still applies to the full stack.

Run the read-only Browser lab workflow and check the matching source SHA, build log, independent static asset review and builder dependency inventory. Extract its trusted artifact to dist-lab. Never publish fork artifacts. Confirm the printed candidate tree against the reviewed build before providing it to the operator command. Use a clean authenticated clone with origin pointing to this repository and your own Git attribution.

```bash
bash scripts/pages-drill.sh dist-lab
bash scripts/pages.sh dist-lab "$APPROVED_TREE" "$LAST_VERIFIED_PAGES_COMMIT"
```

The operator starts delivery manually. The script verifies the previous revision over HTTPS, pushes only the five approved files, and checks each live file. Pages automatically builds from gh-pages. After 30 unsuccessful polls the script attempts a forward rollback and checks all five files again. A concurrent branch update prevents a non-fast-forward push. Exit 7 means recovery succeeded after a failed deployment. On any other failure inspect the branch and Pages logs before retrying. If interrupted after publication, compare the live assets manually and restore the last approved tree via a new commit if necessary. Verify the default, example, pin, reset and invalid input after delivery. The CI drill uses a disposable Git remote and simulated HTTP, not a live outage.
