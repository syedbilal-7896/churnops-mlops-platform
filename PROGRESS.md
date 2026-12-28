# Release checkpoint

PR #5 is blocked by issue #6. The historical test was consumed under protocol 3. Never rerun it. See docs/final-evaluation.md. Resolve dependency and OS advisories, verify clean assurance and CI, then review the PR. No public deployment or release until all gates pass. Future research requires fresh data.

The 9343bbd checkpoint added 64 passing tests in total, the prospective evidence gate and UI captures. See [release review](docs/release-readiness.md) for acceptance criteria. Check current Assurance artifacts against [the inventory](reports/security-9343bbd.csv) and recheck supported upstream builds. Do not use the archived cohort for new model decisions.
