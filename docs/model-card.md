# linear-v1 · research demonstration

Score a single historical cohort with nine integer inputs specified in the data card. The API does not serve the LightGBM comparison. A standardized logistic fit on 1,909 training rows uses six Optuna trials and three grouped folds. The fitted sigmoid on out-of-fold logits and scaling are folded into raw coefficients. Contributions are exact additive terms in log odds relative to zero, which can be outside the valid input domain. They are neither SHAP values nor effects of an intervention.

The F2 threshold of 0.18 was chosen on validation. There were 431 true negatives, 105 false alarms, 11 missed churn events and 93 true positives. A 500-draw group bootstrap gives a 95% validation AP interval of 0.664–0.818 conditional on this fit. This excludes refitting uncertainty. Calibration did not improve Brier against untuned logistic. Do not treat scores as reliable individual probabilities without prospective validation.

At a hypothetical $5 per contact, 198 alerts cost $990. Saving 10% of 93 true positives at $100 each would yield $930 before contact costs, a $60 loss. The data cannot establish response to outreach. No customer decisions should be automated from this benchmark.

## Frozen offline comparison

See [the final evaluation](final-evaluation.md). The local scorer remains linear-v1. The LightGBM bundle is a research artifact, excluded from both runtime images. Its historical test results cannot justify production promotion.
