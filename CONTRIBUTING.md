# Contributing

Use the README setup. Branch from main, add regression tests and run make lint test. Use Conventional Commits. Include evidence, limitations and rollback notes in your PR. Merge only after relevant checks pass.

After the historical freeze, keep both model files, the protocol and the archived evaluation unchanged. Never execute the holdout evaluator. Use training or synthetic fixtures for new tests. When a dependency changes update the affected lock, verify all affected environments and inspect both pip-audit and Trivy. Record the exact commit and run URLs. A missing inventory blocks review. See [the release checklist](docs/release-readiness.md).
