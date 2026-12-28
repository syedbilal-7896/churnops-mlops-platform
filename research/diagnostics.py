"""Run with python research/diagnostics.py from the root after ingestion."""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score as ap
from sklearn.metrics import brier_score_loss

from churnops.challenger import BUNDLE, Challenger, fit
from churnops.data import CORE, load

frozen = "d5165f33e4eef5da63e71f21aef4e40adb230df293db0d9d07ae6b948029b2b8"
model = Challenger(BUNDLE.read_bytes(), frozen)
df = load()
train = df.query("split=='train'")
val = df.query("split=='validation'").reset_index(drop=True)
x = val[CORE].to_numpy(float)
y = val.churn.to_numpy()
p = model.predict(x)
rng = np.random.default_rng(42)
terms = model.tree.predict(x, pred_contrib=True, num_threads=1) * model.a
np.testing.assert_allclose(terms.sum(axis=1) + model.b, np.log(p / (1 - p)), atol=1e-9)
importance = []
for j, col in enumerate(CORE):
    drops = []
    for repeat in range(20):
        copy = x.copy()
        copy[:, j] = rng.permutation(x[:, j])
        drops.append(ap(y, p) - ap(y, model.predict(copy)))
    importance.append([col, np.abs(terms[:, j]).mean(), np.mean(drops), np.std(drops)])
imp = pd.DataFrame(
    importance, columns=["feature", "mean_abs_shap_logit", "ap_drop", "sd"]
).sort_values("mean_abs_shap_logit")
imp.to_csv("reports/importance.csv", index=False)
sub = []
for field in ("age_group", "tariff_plan", "complains"):
    for key, block in val.groupby(field):
        ix = block.index
        sub.append(
            [
                field,
                key,
                len(ix),
                int(y[ix].sum()),
                brier_score_loss(y[ix], p[ix]),
                ap(y[ix], p[ix]) if block.churn.nunique() == 2 else None,
            ]
        )
pd.DataFrame(sub, columns=["field", "code", "rows", "events", "brier", "ap"]).to_csv(
    "reports/subgroups.csv", index=False
)
groups = rng.permutation(train.group.unique())
curve = []
for fraction in [0.2, 0.4, 0.6, 0.8, 1.0]:
    part = train[train.group.isin(groups[: round(len(groups) * fraction)])]
    clf = fit(part[CORE].to_numpy(float), part.churn.to_numpy(), 15, 80)
    curve.append([len(part), ap(y, clf.predict(x, num_threads=1))])
frac, avg = calibration_curve(y, p, n_bins=8, strategy="quantile")
fig, axes = plt.subplots(1, 3, figsize=(13, 4), layout="constrained")
for axis in axes:
    axis.spines[["top", "right"]].set_visible(False)
    axis.grid(axis="y", alpha=0.15)
axes[0].barh(
    imp.feature.str.replace("_", " "), imp.mean_abs_shap_logit, color="#087965"
)
axes[0].set(
    xlabel="Mean absolute contribution (log odds)", title="TreeSHAP contributions"
)
axes[1].plot([0, 1], [0, 1], "--", color="gray")
axes[1].plot(avg, frac, "o-", color="#087965")
axes[1].set(
    xlabel="Mean forecast",
    ylabel="Observed share",
    title="Calibration by risk quantile",
)
axes[2].plot(*zip(*curve), "o-", color="#083d67")
axes[2].set(
    xlabel="Training rows", ylabel="Average precision", title="Nested training groups"
)
fig.suptitle(
    "ChurnOps   /   LightGBM    •    640 validation rows",
    fontsize=16,
    fontweight="bold",
)
fig.savefig("reports/diagnostics.png", dpi=120)
print(imp.round(4).to_string(index=False))
print(curve)
print(json.dumps(dict(zip(CORE, terms[0, :-1].round(4).tolist(), strict=True))))
