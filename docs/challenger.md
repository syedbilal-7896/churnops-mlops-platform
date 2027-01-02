# Review record · lgb-v1

[Protocol](experimental-protocol.md) · [Frozen metrics](../reports/challenger.json) · [Registry rehearsal](promotion.md)

On the same 640 validation rows (568 groups), AP improved from .7484 to .9163. The paired group bootstrap 95% interval for the difference is +.1134 to +.2311. Brier fell from .0756 to .0399, with a difference interval of −.0473 to −.0257. These are conditional on fitted models. Reuse of validation during development limits inference. The prior default LightGBM reached .9284 AP and .0390 Brier, so tuning did not improve on that diagnostic run. Do not switch candidates retrospectively on those numbers.

The selected configuration used 15 leaves and 80 rounds. The sigmoid was fitted on out-of-fold margins. At the validation-selected threshold .28 there were 97 true alerts, 26 false alerts and seven misses. Warm median and p95 scoring including row validation were .042 and .080 ms versus .0066 and .0070 ms for the baseline on one local run. No HTTP transport or concurrency was included.

The reviewed artifact SHA-256 is d5165f33e4eef5da63e71f21aef4e40adb230df293db0d9d07ae6b948029b2b8. Compare the checksum against an independently trusted revision before loading. This is an integrity fingerprint, not a digital signature. Never load a user-provided tree. The local service remains linear. Operational feature approval and security remediation are outstanding. The 601 rows were excluded from fitting and selection and consumed once in the [historical evaluation](final-evaluation.md). Never rerun that evaluation.

![Validation diagnostics](../reports/diagnostics.png)

LightGBM native TreeSHAP terms are scaled by the calibration slope. Including the scaled tree bias and calibration intercept reconstructs the calibrated logit. Usage frequency leads mean absolute attribution. Complaints cause the largest AP drop when shuffled across validation rows (20 repeats). Shuffling correlated variables can yield unrealistic records. Neither statistic measures intervention effects.

The learning curve uses a single nested group ordering and fixed settings. It is descriptive. In the youngest coded group no events occurred and the oldest had one. The contractual tariff group contains three events. Treat subgroup rankings as unstable. See [counts](../reports/subgroups.csv) and [importance](../reports/importance.csv).

Run make data validate, make drill and make diagnostics in the pinned environment. Use make challenger in a disposable copy to regenerate the challenger. Training does not replace the serving artifact. The alias drill uses an isolated SQLite database. Only the known local artifact is eligible for these diagnostics.
