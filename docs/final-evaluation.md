# One-time offline evaluation · December 28, 2026

[Protocol freeze](https://github.com/syedbilal-7896/churnops-mlops-platform/commit/6930a7fbaa293f26f88209ed1c75124660c08c02) · [Feature review](independent-review.md) · [Aggregate results](../reports/holdout.json)

The test partition has been consumed. Do not use it for tuning, selection, promotion or a second evaluation. The original structural audit examined aggregate conflicts including labels. Performance remained reserved until the freeze. All four input digests, the exact manifest, thresholds and group separation passed preflight. The evaluator refuses to overwrite the result. No predictions or customer rows were published.

## Outcome on 601 records in 536 groups

| Measure | Linear at 0.18 | LightGBM at 0.28 |
|---|---:|---:|
| Average precision | .7403 | .9052 |
| ROC AUC | .9186 | .9781 |
| Brier loss | .0651 | .0379 |
| Precision | .4611 | .7080 |
| Recall | .8851 | .9195 |
| True positives | 77 | 80 |
| Misses | 10 | 7 |
| False alarms | 90 | 33 |

The fixed challenger flagged 113 people, 54 fewer than the linear demo, while identifying three additional events. The paired AP difference was +.1649 (95% interval +.1004 to +.2346). Brier difference was −.0272 (−.0395 to −.0160). The challenger AP interval was .8425–.9540. These are percentile intervals from 2,000 resamples of whole groups using seed 42. They condition on fixed models. They do not cover refitting uncertainty, temporal shift or treatment effects.

## Why the earlier validation AP was higher

[Fixed comparison](../reports/rank-audit.json) on validation only. The reference used 31 leaves, 100 rounds and learning rate .10. The development search chose 15 leaves, 80 rounds and .08. The default configuration was outside this grid. Their order changed for 578 of 55,744 positive-negative pairs, counting ties. The candidate's sigmoid slope was positive (.9914). Calibration changed no pair orderings, leaving AP at .9163 while improving Brier from .04068 to .03985. The AP gap from .9284 therefore came from the different fitted trees. This comparison cannot attribute it to any one hyperparameter. The default run was not evaluated on the holdout.

## Limits

This is a split within one historical cohort. UCI documents aggregate observation windows without subscriber IDs or effective timestamps. Exact input matches are grouped but repeated people cannot be ruled out. The endpoint is month-12 status. Deployment requires verified field timing, a new dated cohort and remediation of issue #6. No production model was selected from these results.
