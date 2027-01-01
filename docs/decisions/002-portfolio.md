# ADR 002 · Separate the browser demonstration from the local ML platform

**Decision.** Choose F, with E as its presentation layer. Use a static browser lab for synthetic examples of the frozen linear scorer. Retain FastAPI, Streamlit, observability and the research environment locally for technical inspection. This decision authorizes development only. All existing release, review, security and scientific gates stay in force.

## Forensic snapshot

- At [605146f](https://github.com/syedbilal-7896/churnops-mlops-platform/commit/605146f8e3ba4a542a8ac044af48a74a1409e3bb), the feature branch contained 21 commits beyond main at e63c783. The diff covered 117 files. Review [PR #5](https://github.com/syedbilal-7896/churnops-mlops-platform/pull/5) for later revisions. Main alone cannot substantiate feature-branch claims.
- Git history places the challenger at 4533da0, the protocol freeze at 6930a7f and the sole archived evaluation at cce644b. The [protocol](../experimental-protocol.md) distinguishes lgb-v1 at 0.28 from linear-v1 at 0.18. Preserve both identities. The historical split cannot support another model decision. The local registry exercise restores a sandbox alias.
- The seven [Assurance inventories](https://github.com/syedbilal-7896/churnops-mlops-platform/actions/runs/53084607245) retained the [earlier findings](../dependency-matrix.md). Four roles passed. Development flagged two packages and the dashboard flagged one of those same packages. Grafana had six high entries across five IDs in its signed plugin and 26 medium entries overall. All four images had zero critical entries. A browser-only bundle cannot clear these findings.
- Registry recheck found [LightGBM 4.7.0](https://pypi.org/pypi/lightgbm/json) and [Pillow 13.0.0](https://pypi.org/pypi/Pillow/json) without listed fixes. [Grafana 13.4.1](https://github.com/grafana/grafana/releases/latest) and [plugin 13.3.2](https://grafana.com/api/plugins/prometheus) remain the versions observed. The [patched standalone collector](../../monitoring/Dockerfile.prometheus) cannot update code compiled into Grafana. Preserve signature enforcement.
- The local receiver shares its host with the stack. A successful recovery drill establishes behavior on a disposable machine only. No independent on-call infrastructure, public endpoint or hosted rollback is evidenced by that drill.

## Options and weighting

Scores are design judgments. One means poor fit and five means strong fit for this constrained project. Multiply each rating by its column weight and divide the sum by 100. Deployment rates simplicity after approval. Security rates exposure of the proposed demonstration. Neither measures current release clearance. Completion rates the effort remaining. These scores do not express a completion percentage or an industry ranking.

| Option | Security 20 | Science 15 | Deployment 15 | Maintenance 15 | Portfolio 10 | Engineering 10 | Learning 5 | Cost 5 | Completion 5 | Weighted / 5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A · Current full stack online | 1 | 5 | 1 | 3 | 3 | 5 | 4 | 2 | 2 | 2.75 |
| B · Independently hosted components | 3 | 5 | 3 | 3 | 4 | 5 | 5 | 3 | 3 | 3.70 |
| C · React, TypeScript, Vite and API | 3 | 4 | 3 | 2 | 5 | 4 | 4 | 3 | 2 | 3.30 |
| D · Lightweight Python UI and API | 3 | 4 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3.15 |
| E · Static JavaScript inference alone | 5 | 4 | 5 | 4 | 4 | 2 | 3 | 5 | 5 | 4.20 |
| F · Lightweight demo and full local platform | 5 | 5 | 5 | 3 | 5 | 5 | 5 | 5 | 4 | 4.65 |

A exposes affected services and requires several always-on processes. B adds identity, cross-origin, availability and rollback coordination. C introduces a second build ecosystem and still needs a protected API. D requires another UI parity audit and a hosted Python process. E alone loses the operational demonstration. F preserves those exercises with a smaller public surface, at the cost of a second scoring implementation. Revisit B when hosted API experience becomes mandatory and all gates clear.

## Hosting evidence and operating boundary

| Candidate | Constraint and decision |
|---|---|
| [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) | Preferred static portfolio host after approval. Public repositories on GitHub Free qualify. Respect the [usage limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits), including 100 GB monthly soft bandwidth. Keep the site educational and avoid sensitive transactions or SaaS use. |
| [Cloudflare Pages](https://developers.cloudflare.com/pages/platform/limits/) | Static fallback with 500 builds per month on Free. Requires separate account and repository access. |
| [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview) | Static Spaces are free. Creating Docker Spaces requires a paid plan even though CPU Basic lists zero hourly cost. Exclude Docker hosting under this budget. |
| [Render Free](https://render.com/docs/free) | Potential later API demo subject to the [rollout controls](../deployment.md). The workspace shares 750 monthly free instance hours. Expect spin-down after 15 minutes without inbound traffic and ephemeral disk. |
| [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud) | Free app hosting requires a separate connection and Python deployment. Pillow remains in its runtime dependency path. |
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) | Extra provider enrollment offers no demonstrated benefit for this static portfolio. Reconfirm usage eligibility and quotas before reconsideration. |

No provider enrollment, billing, quota or recovery guarantee follows from documentation. Verify account eligibility, disabled paid overages, HTTPS and permissions before any activation. Publish only a reviewed allowlist of static files. Never include raw exports, tokens, monitoring endpoints, registry files or the research challenger. Anything sent to a browser is public. Keep inputs synthetic. Verify the model digest, feature order, probability, threshold, decision and explanation against Python fixtures. A static lab has no hosted Python API. Require direct public checks, an immutable prior bundle and a tested rollback before claiming delivery.

## Six independent acceptance decisions

| Scope | Decision at the audited revision | Required evidence |
|---|---|---|
| Academic ML | Historical study documented | Verify [frozen evidence](../reproducibility.md), group separation, limitations and uncertainty. Restrict conclusions to the historical cohort. |
| Professional portfolio | Local walkthrough available on PR | Demonstrate setup, scorer parity, failure recovery and personal understanding. Disclose AI assistance and branch status. |
| Public demo | Blocked | Pass security and review requirements, deploy an approved artifact and verify HTTPS, synthetic interactions and rollback. Track hosted API and dashboard separately. |
| Production-oriented MLOps reference | Local scope only | Preserve reproducible contracts, sandbox promotion, alert delivery and recovery checks. Document remaining hosted gaps. |
| Commercial production | Blocked | Clear [release gates](../release-readiness.md), privacy, access, capacity, independent incident response, recovery and customer-specific approval. |
| External validation | Blocked | Require a licensed independent cohort, verified timing, prospective registration, sufficient mature labels and independent review under the [study design](../external-validation.md). |

A pass in one scope cannot satisfy another. Preserve the [acceptance register](../../reports/acceptance.csv), [issue #4](https://github.com/syedbilal-7896/churnops-mlops-platform/issues/4) and [issue #6](https://github.com/syedbilal-7896/churnops-mlops-platform/issues/6). No merge, promotion, release or public deployment is granted by this record.
