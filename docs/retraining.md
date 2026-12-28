# Local candidate review

Run make register from the repository root after make data. The local SQLite MLflow store in mlruns/ tracks validation metrics, parameters, the input schema, CSV and model digests, and JSON artifacts. Repeating registration of the same model reuses its version. The candidate alias refers to a custom JSON bundle. Load via the validated application reader, not a pickle or a pyfunc loader. The API does not follow aliases automatically.

Do not replace an approved version because a simulation detects drift. Require new labeled cohorts, confirmed availability, a frozen protocol, improved AP without Brier regression, parity checks and a tested fallback. No automatic retraining, champion switch or alias rollback is enabled.
