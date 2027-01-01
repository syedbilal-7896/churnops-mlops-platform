# Release candidate review · no tag authorized

This is an internal engineering assessment. Only the [educational scoring lab](https://syedbilal-7896.github.io/churnops-mlops-platform/) is public. Platform release, commercial deployment and production promotion remain blocked.

| Priority and reviewer | Evidence | Required acceptance | Status |
|---|---|---|---|
| P0 Security | [Audit](security-audit.md) and issue 6 | Clean dependency checks, no high or critical image entries, reviewed residual risk | Blocked |
| P0 Data science | One closed historical cohort, missing effective dates and identities | [Independent licensed cohort](external-validation.md), consistent feature cutoffs and mature outcomes before operational claims | Blocked |
| P1 ML engineering | [Validation](challenger.md), [review](independent-review.md), JSON parity and sandbox rollback | Preserve candidate identity and require independent approval before changing any alias | Local rehearsal verified, live promotion deferred |
| P1 Operations | [Telemetry](observability.md), [incident response](incident-response.md) | Protected scrape, tested alerts and hosted recovery evidence | Local alert receiver tested, external routing and hosted recovery pending |
| P1 Delivery | No public API or Streamlit URL | Approved free hosting, edge controls, CI-gated rollout and remote rollback | Blocked |
| P1 QA | 210 tests, 96.15% of 571 package statements locally | Require exact-head CI and assurance before merge | Local pass, security blocked |
| P2 Reliability | [Performance](performance-report.md), 624 synthetic requests | Repeat on isolated hardware and verify service objectives | Local measurements only |
| P2 Reproduction | Locked dependencies, DVC and local MLflow | Verify install and checksums on target platform, archive immutable images and backups | Partial |
| P3 Recruiter | [Dashboard](dashboard.md) and scoring walkthrough | Confirm accessible desktop and mobile flows | Chromium keyboard navigation passed, formal accessibility review pending |
| P3 Graduate reviewer | Protocol and paired intervals | Independent replication with fresh data and timestamp audit | Deferred |

## Candidate notes

Changes include a historical challenger study, protected linear service, CSV validation, prospective cohort checks and expanded inventories. Linux x86-64 and Python 3.12 are the tested environment. Follow the [setup](../README.md) and [reproduction notes](reproducibility.md). Historical evaluation remains closed. See [frozen hashes](../reports/holdout.json).

Before tagging, review the exact branch head and all gates, merge via PR, rerun CI and assurance on main, verify deployed health and rollback, and attach checksums and SBOMs for the approved build. Do not create a release from this checklist.

[Outstanding work register](../reports/acceptance.csv) · [Current mitigation decisions](security-remediation.md) · [Notification contract](alerting.md)

Verification commands in the register exercise local controls or locate workflow evidence. Passing them alone cannot establish external acceptance. Retain independent sign-off, source-specific approvals and exact deployment evidence separately.

## Scope decision

Use the [six-level assessment](decisions/002-portfolio.md) for portfolio communication. The [browser artifact](browser-lab.md) is a separate local deliverable. Fresh data is required for new confirmatory or operational decisions. No repository-wide check or approval requirement has been removed. External validation is future work for the educational demo.
