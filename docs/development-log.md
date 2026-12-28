# Development log

## 2026-12-28 · Day 1

Verified UCI download, pinned CSV checksum and exercised atomic replacement. Python 3.12 locally passed Ruff and 7 tests with 44 of 45 statements covered. Real intake returned 3,150 rows and 300 repeats. See issue #1. GitHub Actions is tracked on the PR.

## Accelerated benchmark · December 28, 2026

Reproduced Day 1. Verified 2,785 core groups, 18 conflicting groups and zero cross-partition matches. Ran 40 validation comparisons, six tuning trials, 500 bootstrap draws and one calibrated demo. Local suite passed 27 tests at 97.63% package coverage. Exercised dashboard and localhost API. Holdout sealed.

Local SQLite MLflow registered version 1. Repeated registration, bundle contents and override rejection passed. Expanded suite passed 28 tests with 96.85% package coverage.

## December 28 · issue 4 review

Reproduced 28 tests and demo AP .74836. Compared calibrated LightGBM on the same 568 validation groups, verified parity on 640 rows, rehearsed MLflow rollback and ran 40 tests with 96.58% package coverage. Checked local DVC reproduction, a blocked Prefect cohort and simulated drift. Release blocked by dependency findings and independent review.

## Offline freeze and isolation

Verified 40 tests at 96.58% before edits. Recorded rank audit and protocol 3 in 6930a7f. Matched source, split and both model digests. Scored the reserved cohort once and archived aggregate results. No live promotion. Split the shared image into independent API and dashboard builds. The first Alpine scan reported four high package entries with fixes. Added package upgrade and retained both dependency and OS gates.
