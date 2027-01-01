# Browser lab · educational preview

This is a small independent demonstration for a recruiter. The [12-section Streamlit dashboard](dashboard.md) remains available for a deeper local tour. No hosting or new release policy has been activated.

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

## Proposed deployment procedure · approval required

The [packaging workflow](../.github/workflows/lab.yml) has read-only repository permissions. It cannot deploy. Keep the existing full Assurance requirement. A proposed exception would allow only the five-file educational artifact to be considered for Pages while unrelated inventories remain red. It would require separate owner approval, trusted revision review, clean builder dependency checks and independent inspection of the artifact and browser tests. It would never approve an affected Python environment, the full PR, operational model promotion or a platform release.

After applicable approvals, configure a protected Pages environment for an approved revision and restrict deployment permissions to a separate trusted job. Never promote a fork artifact. Publish only the verified output directory. Compare all five HTTPS asset digests to the approved manifest, verify mobile and desktop examples and invalid inputs, check for unexpected traffic and retain the previous verified artifact. On failure restore the prior approved artifact and repeat checks, or unpublish if none exists. Until that drill succeeds the public demonstration remains pending.
