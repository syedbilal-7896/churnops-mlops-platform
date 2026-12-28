"""ChurnOps · training cohort explorer and local inference desk."""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from churnops.api import Customer, read_model, score

PAGES = [
    "Executive overview",
    "Customer intelligence",
    "Individual churn prediction",
    "Batch prediction",
    "Customer risk segmentation",
    "Explainable AI",
    "Model performance",
    "Business scenario simulator",
    "Data quality",
    "Monitoring and drift",
    "Model information",
    "About the project",
]
DEMO = {
    "call_failure": 2,
    "complains": 0,
    "subscription_length": 24,
    "charge_amount": 2,
    "seconds_of_use": 2400,
    "frequency_of_use": 65,
    "frequency_of_sms": 17,
    "distinct_called_numbers": 14,
    "tariff_plan": 1,
}


def chart(fig):
    fig.update_layout(
        height=360, margin={"l": 12, "t": 25, "b": 15, "r": 12}, showlegend=False
    )
    st.plotly_chart(fig, width="stretch")


def metrics(*pairs):
    for col, (label, value) in zip(st.columns(len(pairs)), pairs, strict=True):
        col.metric(label, value, border=True)


def results(df):
    st.dataframe(df, width="stretch", hide_index=True)
    st.download_button(
        "Download report", df.to_csv(index=False), "churnops.csv", "text/csv"
    )


def run():
    st.set_page_config(page_title="ChurnOps · Retention", page_icon="📶", layout="wide")
    st.sidebar.title("ChurnOps")
    st.sidebar.caption("TELECOM   /   RETENTION LAB")
    page = st.sidebar.radio("Workspace", PAGES)
    i = PAGES.index(page)
    st.caption(f"CHURNOPS    /    {i + 1:02}    /    3-MONTH HORIZON")
    st.title(page)
    if i == 11:
        st.markdown(
            "**Syed Bilal Hussain** · [ChurnOps on GitHub](https://github.com/syedbilal-7896/churnops-mlops-platform)"
        )
        st.write(
            "The UCI Iranian Churn cohort uses nine months of activity to study churn at month twelve. This historical cohort cannot establish future performance or the effect of contacting a subscriber."
        )
        st.markdown(
            "[Iranian Churn, UCI (2020)](https://doi.org/10.24432/C5JW3Z) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)"
        )
        return
    if i == 6:
        path = Path("reports/models.csv")
        if not path.exists():
            st.info("Run the model comparison to populate this view.")
            return
        df = pd.read_csv(path)
        key = st.selectbox("Feature scenario", df.scenario.unique())
        view = df[df.scenario == key].sort_values("ap")
        st.caption("Validation comparison · higher average precision is better.")
        chart(
            px.bar(
                view,
                x="ap",
                y="model",
                orientation="h",
                color_discrete_sequence=["#078579"],
                labels={"ap": "Average precision", "model": ""},
            )
        )
        results(view)
        return
    if i == 7:
        st.info(
            "Hypothetical campaign. Change assumptions to test sensitivity. Risk scores cannot establish a retention effect."
        )
        a, b = st.columns(2)
        n = a.number_input("Contact capacity", 1, 100000, 1000)
        risk = a.slider("Expected churn among contacts (%)", 0, 100, 30)
        lift = a.slider("Share of churn prevented (%)", 0, 100, 10)
        value = b.number_input("Retained margin per subscriber ($)", 0, 10000, 150)
        cost = b.number_input("Cost per contact ($)", 0, 10000, 5)
        saved = n * risk * lift / 10000
        metrics(
            ("Expected saves", f"{saved:,.1f}"),
            ("Contact expense", f"${n * cost:,.0f}"),
            ("Expected net", f"${saved * value - n * cost:,.0f}"),
        )
        st.caption(
            "Net = capacity × (churn probability × prevention fraction × retained margin − contact cost)."
        )
        return
    if i in (0, 1, 4, 8, 9):
        if not Path("data/raw/churn.csv").exists():
            st.info("Run make data to load the UCI snapshot.")
            return
        from churnops.data import load

        with st.spinner("Checking the training partition"):
            df = load()
            df = df[df.split == "train"].copy()
        st.caption(
            "Training partition only · historical records · no live customer feed"
        )
        if i in (0, 1):
            metrics(
                ("Records", f"{len(df):,}"),
                ("Observed churn", f"{df.churn.mean():.1%}"),
                ("Median tenure", f"{df.subscription_length.median():g} mo"),
            )
            field = st.selectbox(
                "Compare cohorts",
                ["complains", "tariff_plan", "age_group", "charge_amount"],
            )
            view = (
                df.groupby(field).churn.agg(records="size", rate="mean").reset_index()
            )
            view[field] = view[field].astype(str)
            st.caption(
                "Complaints use 0 for no and 1 for yes. Tariff 1 means pay as you go and 2 means contract."
            )
            chart(
                px.bar(
                    view,
                    x=field,
                    y="rate",
                    hover_data=["records"],
                    labels={
                        "rate": "Observed churn",
                        field: field.replace("_", " ").title(),
                    },
                    color_discrete_sequence=["#078579"],
                ).update_yaxes(tickformat=".0%")
            )
            results(view)
            return
        if i == 8:
            metrics(
                ("Missing cells", df.isna().sum().sum()),
                ("Repeated rows", df.duplicated().sum()),
                ("Predictor groups", df.group.nunique()),
            )
            st.write(
                "Repeated profiles may represent different customers. Repeats stay together during splitting."
            )
            results(df[list(DEMO)].describe().T.reset_index())
            return
        if i == 9:
            st.warning(
                "Simulation only. No production drift observations are available."
            )
            shift = st.slider("Simulated call usage increase (%)", 0, 200, 25)
            x = df.seconds_of_use
            chart(
                px.histogram(
                    pd.DataFrame({"Observed": x, "Simulated": x * (1 + shift / 100)}),
                    barmode="overlay",
                    opacity=0.7,
                    color_discrete_sequence=["#078579", "#D88325"],
                    labels={"value": "Seconds of use"},
                ).update_layout(showlegend=True)
            )
            st.write(
                f"Mean usage changes from {x.mean():,.0f} to {x.mean() * (1 + shift / 100):,.0f} seconds. Teal shows observed usage and orange shows simulated usage."
            )
            return
    path = Path("artifacts/model.json")
    if not path.exists():
        st.info("Generate artifacts/model.json before using this view.")
        return
    m = read_model(path)
    if m is None:
        st.error("Incompatible model or failed integrity check.")
        return
    features = m["features"]
    weights = np.asarray(m["coef"])
    st.caption(
        f"Local logistic model · {m['version']} · alert threshold {m['threshold']:.1%}"
    )
    if i == 10:
        st.write(
            f"Intercept in log odds = {m['intercept']:.3f}. Coefficients use raw units and should not be compared as importance scores."
        )
        results(pd.DataFrame({"feature": features, "coefficient": weights}))
        return
    if i in (2, 5):
        st.write("Synthetic customer · edit any field to rescore.")
        cols = st.columns(3)
        row = {}
        for j, k in enumerate(features):
            row[k] = cols[j % 3].number_input(
                k.replace("_", " ").title(),
                Customer.model_json_schema()["properties"][k]["minimum"],
                Customer.model_json_schema()["properties"][k]["maximum"],
                value=st.session_state.get("customer", DEMO)[k],
                key=f"{i}_{k}",
            )
        st.session_state.customer = row
        df = pd.DataFrame([row])
    if i == 3:
        st.write(
            "Use synthetic records only. Supply 1–500 rows of whole numbers with the exact template headers."
        )
        st.download_button(
            "Download synthetic template",
            pd.DataFrame([DEMO])[features].to_csv(index=False),
            "template.csv",
            "text/csv",
        )
        upload = st.file_uploader("Customer CSV", type="csv")
        if not upload:
            return
        if upload.size > 500000:
            st.error("File exceeds 500 KB.")
            return
        try:
            df = pd.read_csv(upload, nrows=501)
            if set(df.columns) != set(features) or not 1 <= len(df) <= 500:
                raise ValueError
            for record in df.to_dict("records"):
                Customer.model_validate(record)
        except (ValueError, TypeError, pd.errors.ParserError):
            st.error("Check row count, template headers and integer domains.")
            return
    predictions = [score(record, m) for record in df[features].to_dict("records")]
    terms = pd.DataFrame([item["contributions"] for item in predictions])
    p = pd.Series([item["probability"] for item in predictions])
    flags = p >= m["threshold"]
    if i == 3:
        results(
            pd.DataFrame(
                {"row": range(1, len(p) + 1), "probability": p, "alert": flags}
            )
        )
    elif i == 4:
        st.caption(
            "In-sample scores for illustration. Use validation results for performance."
        )
        metrics(
            ("Flagged records", int(flags.sum())),
            ("Review share", f"{flags.mean():.1%}"),
        )
        chart(
            px.histogram(
                x=p,
                nbins=25,
                labels={"x": "Churn probability"},
                color_discrete_sequence=["#078579"],
            ).add_vline(x=m["threshold"], line_dash="dash")
        )
    else:
        metrics(
            ("Churn probability", f"{p.iloc[0]:.1%}"),
            ("Decision", "Review" if flags.iloc[0] else "Below threshold"),
        )
        st.subheader("What moved this score?")
        st.caption(
            f"Add each term to the intercept ({m['intercept']:.3f}) to recover log odds. These associations do not establish cause."
        )
        view = terms.iloc[0].sort_values()
        chart(
            px.bar(
                x=view.values,
                y=view.index,
                orientation="h",
                labels={"x": "Log-odds contribution", "y": ""},
                color=view.values > 0,
                color_discrete_map={True: "#D88325", False: "#078579"},
            )
        )


run()
