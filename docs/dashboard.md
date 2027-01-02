# Retention lab

Run `streamlit run dashboard/app.py` from the repository root with the development environment activated. Open the local URL printed by Streamlit. The dashboard reads the same model JSON and uses the same scoring function as the API. It does not require an API server.

- **Executive overview and customer intelligence** summarize the training partition by tenure and by complaint, tariff, age band or charge code respectively. Counts and observed rates are available for download.
- **Individual prediction and explainable AI** start with a synthetic record. Change one value and inspect the additive log-odds terms. The two screens share the current synthetic record.
- **Batch prediction** accepts synthetic CSV files up to 500 KB and 500 rows. Use UTF-8, the exact template order and one to five ASCII digits per integer in the API ranges. Each row is validated before any scoring. Blank rows, formulas, extra fields and identifiers are rejected. The upload widget accepts up to 1 MB and the parser enforces a stricter 500,000-byte limit. Downloads contain row numbers, scores and alert flags.
- **Segmentation and data quality** show training diagnostics only. Use **Model performance** for validation results and **Model information** to inspect raw coefficients.
- **Business scenario simulator** estimates a hypothetical margin under user-specified assumptions. It cannot measure campaign effects.
- **Monitoring and drift** compares historical usage with a simulated shift. It does not read live telemetry.
- **About** links the source dataset and repository.

If data is missing, run `make data`. A missing artifact disables prediction. Verify the trusted artifact checksum and schema if loading fails. No uploads are written to disk by the dashboard code. Keep access local and use synthetic records only.

Run `python -m pytest -q tests/test_dashboard.py` for headless navigation and interaction checks. These tests do not establish browser-level rendering quality.

## Browser exercise · 1 January 2027

A local Chromium session opened all twelve sections at 1440 × 990 without a rendered Streamlit exception. An invalid one-column CSV produced the template-header error. Downloading the synthetic template, uploading it and downloading predictions yielded one row with probability 0.00577246 and alert false. Captured a second overview at 390 × 844. This checks one browser and one synthetic example. Screen readers and real mobile devices require separate review.

## Keyboard and chart access

Tab to the Workspace radio group, then use the arrow keys to move between pages. The focused label has a three-pixel outline. Use the expandable text below the charts for group counts, model average precision and signed contributions. The risk histogram also reports its median and review threshold in text. The simulated drift overlay keeps its legend.

In a 1440 × 990 Chromium session, Tab reached the selected workspace and eleven ArrowDown presses traversed the remaining sections. Each changed the main heading and retained focus in the group. The computed focus outline on the label changed from none to solid. The accessibility tree exposed separate plot labels and rates but omitted the hover counts. A Streamlit test now checks the paired counts and rates with a synthetic fixture, plus text for model comparisons and all nine contributions. This is a limited keyboard and content check. A screen reader review and formal accessibility audit remain open.
