"""Synthetic custodial data only. No model is loaded or scored."""

import json
from datetime import date

import pytest

from churnops.schema import Customer
from orchestration.gate import prospective
from orchestration.precheck import precheck
from orchestration.register import TEXT, digest, register


@pytest.fixture
def evidence(tmp_path):
    tmp_path.chmod(0o700)
    plan, model, approval, history, cohort, attestation = (
        tmp_path / name
        for name in ["plan", "model", "approval", "history", "cohort", "attestation"]
    )
    model.write_bytes(b"synthetic model")
    approval.write_bytes(b"synthetic approval")
    history.write_text("old")
    design = dict.fromkeys(TEXT, "synthetic")
    design.update(
        study_id="fixture",
        model_sha256=digest(model),
        threshold=0.25,
        horizon_months=3,
        minimum_per_class=100,
        minimum_total=250,
    )
    plan.write_text(json.dumps(design))
    receipt = register(tmp_path, plan, model, approval)

    def build(n=250, events=100):
        header = "id,feature_date,prediction_date,label_date,churn," + ",".join(
            Customer.model_fields
        )
        rows = [
            f"{i},2098-02-01,2098-02-02,2098-05-02,{int(i < events)},1,0,15,2,500,35,20,7,1"
            for i in range(n)
        ]
        cohort.write_text("\n".join([header, *rows]))
        cutoff = date(2098, 1, 1)
        attestation.write_text(
            json.dumps(
                {
                    "approved_for_review": True,
                    "cutoff": cutoff.isoformat(),
                    "cohort_sha256": digest(cohort),
                    "history_sha256": digest(history),
                    "prior_sha256": ["a" * 64],
                }
            )
        )
        return {
            "receipt": receipt,
            "trusted_sha256": digest(receipt),
            "protocol": plan,
            "artifact": model,
            "approval": approval,
            "cohort": cohort,
            "history": history,
            "attestation": attestation,
            "cutoff": cutoff,
            "today": date(2098, 6, 1),
        }

    return build


@pytest.mark.parametrize(
    "n,events,ok",
    [
        (250, 100, True),
        (250, 150, True),
        (249, 100, False),
        (250, 99, False),
        (250, 151, False),
    ],
)
def test_design_overrides_intake_floor(evidence, n, events, ok):
    result = precheck(**evidence(n, events))
    assert result.startswith("review required" if ok else "blocked: insufficient")


@pytest.mark.parametrize(
    "name",
    ["protocol", "receipt", "artifact", "approval", "history", "cohort", "attestation"],
)
def test_changed_evidence(evidence, name):
    args = evidence()
    path = args[name]
    path.write_bytes(path.read_bytes() + b"!")
    assert precheck(**args).startswith("blocked")


def test_late_registration(evidence):
    args = evidence()
    receipt = args["receipt"]
    data = json.loads(receipt.read_bytes())
    data["recorded_utc"] = "2098-02-03T00:00:00+00:00"
    receipt.write_text(json.dumps(data))
    args["trusted_sha256"] = digest(receipt)
    assert precheck(**args) == "blocked: reservation mismatch"


@pytest.mark.parametrize(
    "total,per_class", [(199, 30), (200, 29), (True, 30), (200, 30.0)]
)
def test_no_floor_relaxation(evidence, total, per_class):
    args = evidence()
    assert (
        prospective(
            **{
                k: args[k]
                for k in ("cohort", "history", "cutoff", "today", "attestation")
            },
            with_features=True,
            minimum_total=total,
            minimum_per_class=per_class,
        )
        == "blocked: invalid study limits"
    )
