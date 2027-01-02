"""ChurnOps · training cohort explorer and local inference desk."""

import csv
import io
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


LABELS = {
    "call_failure": "Failed calls",
    "complains": "Complaint filed",
    "subscription_length": "Tenure (months)",
    "charge_amount": "Charge band",
    "seconds_of_use": "Call time (seconds)",
    "frequency_of_use": "Calls",
    "frequency_of_sms": "Text messages",
    "distinct_called_numbers": "Distinct numbers called",
    "tariff_plan": "Tariff plan",
    "age_group": "Age band",
}
CODES = {
    "complains": {0: "No complaint", 1: "Complaint filed"},
    "tariff_plan": {1: "Pay as you go", 2: "Contract"},
}


def parse_batch(raw: bytes) -> pd.DataFrame:
    """Parse a strict UTF-8 table without implicit index inference or type coercion."""
    if len(raw) > 500_000:
        raise ValueError("File exceeds 500 KB.")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    names = next(reader, [])
    if names != list(Customer.model_fields):
        raise ValueError("Use the exact nine headers in template order.")
    rows = []
    for n, row in enumerate(reader, 1):
        if n > 500:
            raise ValueError("Supply at most 500 data rows.")
        if len(row) != len(names) or any(
            not v.isascii() or not v.isdecimal() or len(v) > 5 for v in row
        ):
            raise ValueError(
                f"Record {n} needs nine unsigned whole numbers of at most five digits."
            )
        try:
            rows.append(
                Customer.model_validate(
                    dict(zip(names, map(int, row), strict=True))
                ).model_dump()
            )
        except ValueError:
            raise ValueError(f"Record {n} falls outside the allowed ranges.") from None
    if not rows:
        raise ValueError("Supply at least one data row.")
    return pd.DataFrame(rows)


def chart(fig):
    fig.update_layout(
        height=325,
        margin={"l": 12, "t": 25, "b": 15, "r": 12},
        showlegend=bool(fig.layout.showlegend),
    )
    st.plotly_chart(
        fig, width="stretch", config={"displaylogo": False, "scrollZoom": False}
    )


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
    st.html("""<style>
    [data-testid="stMainBlockContainer"] {max-width:1200px;padding-top:4rem}
    [data-testid="stSidebar"] [role="radiogroup"] label {padding:4px 8px;border-radius:8px}
    [data-testid="stSidebar"] label:has(input:checked){background:rgba(22,170,148,.15)}
    [data-testid="stSidebar"] label:has(input:focus-visible){outline:3px solid currentColor;outline-offset:1px}
    [data-testid="stMetric"] {border-top:3px solid #1ba391}
    .co-hero{background:linear-gradient(115deg,#102c3b,#104a50);border-radius:16px;padding:20px 26px;color:white}
    .co-hero small{font-weight:700;letter-spacing:.13em;color:#8ce8d4}
    .co-hero h1{font-size:clamp(1.65rem,3vw,2.2rem);padding:.35rem 0;color:white;letter-spacing:-.03em}
    .co-hero p{color:#d8ebee;margin:0;font-size:.95rem}
    @media(max-width:700px){.co-hero{padding:16px}[data-testid="stMainBlockContainer"]{padding:3.8rem 1rem 3rem}}
    </style>""")
    st.sidebar.markdown("## ChurnOps")
    st.sidebar.caption("TELECOM    /    RETENTION LAB")
    page = st.sidebar.radio("Workspace", PAGES)
    i = PAGES.index(page)
    context = [
        "Historical training cohort",
        "Historical training cohort",
        "Local scoring · synthetic input",
        "Local scoring · synthetic inputs",
        "In-sample scores",
        "Local explanation · synthetic input",
        "Archived validation",
        "Hypothetical campaign",
        "Training partition",
        "Simulated shift",
        "Local artifact",
        "Research benchmark",
    ][i]
    st.html(f"""<div class="co-hero"><small>CHURNOPS &nbsp; / &nbsp; {i + 1:02} OF 12</small>
    <h1>{page}</h1><p>{context} &nbsp; · &nbsp; 3-month horizon</p></div>""")
    st.sidebar.caption("Offline benchmark · No live telemetry")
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
        try:
            df = pd.read_csv(path)
            if (
                df.empty
                or not {"model", "scenario", "ap"}.issubset(df.columns)
                or not pd.to_numeric(df.ap).between(0, 1).all()
            ):
                raise ValueError
        except (ValueError, OSError):
            st.error(
                "Validation report unavailable. Restore the verified models.csv snapshot."
            )
            return
        scenarios = list(df.scenario.unique())
        key = st.selectbox(
            "Feature scenario",
            scenarios,
            index=scenarios.index("core") if "core" in scenarios else 0,
        )
        st.write(
            "The demo row describes the calibrated logistic model at its recorded threshold. Tree models are research comparisons. Changing the local threshold does not change this archive."
        )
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
        with st.expander("Read average precision by model"):
            for row in view.itertuples():
                st.text(f"{row.model} — average precision {row.ap:.4f}")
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
            try:
                df = load()
            except (OSError, ValueError):
                st.error(
                    "Snapshot failed validation. Run make data to restore the pinned file."
                )
                return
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
            if i == 0:
                st.subheader("Where does churn concentrate?")
                df["tenure"] = pd.cut(
                    df.subscription_length,
                    [0, 12, 24, 36, 48],
                    labels=["1–12", "13–24", "25–36", "37–48"],
                )
                field = "tenure"
                label = "Subscription length (months)"
            else:
                field = st.selectbox(
                    "Compare cohorts",
                    ["complains", "tariff_plan", "age_group", "charge_amount"],
                    format_func=LABELS.get,
                )
                label = LABELS[field]
            view = (
                df.groupby(field, observed=True)
                .churn.agg(records="size", churned="sum", rate="mean")
                .reset_index()
            )
            if field in CODES:
                view[field] = view[field].map(CODES[field])
            view[field] = view[field].astype(str)
            fig = px.bar(
                view,
                x=field,
                y="rate",
                text="rate",
                custom_data=["records", "churned"],
                labels={"rate": "Observed churn", field: label},
                color_discrete_sequence=["#087c73"],
            )
            fig.update_traces(
                texttemplate="%{y:.1%}",
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{x}<br>%{customdata[1]} of %{customdata[0]} records churned<extra></extra>",
            )
            fig.update_yaxes(
                tickformat=".0%",
                rangemode="tozero",
                range=[0, min(1, view.rate.max() * 1.25)],
            )
            fig.add_hline(y=df.churn.mean(), line_dash="dot", line_color="#d29337")
            chart(fig)
            st.caption(
                "The dotted line shows overall training churn. Expand the counts below for details. Differences between cohorts do not establish cause."
            )
            if i == 0:
                st.write(
                    "Open **Customer intelligence** for complaint and tariff breakdowns, or **Individual churn prediction** to try a synthetic record."
                )
            with st.expander("Read churn counts by group"):
                for group, records, churned, rate in view.itertuples(
                    index=False, name=None
                ):
                    st.write(
                        f"{label} {group} — {churned:,} of {records:,} records churned ({rate:.1%})."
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
        st.write(
            "Edit any field to rescore a synthetic subscriber. Calls and texts cover nine months. Charge band is an ordinal code, not a currency amount."
        )
        cols = st.columns(3)
        row = {}
        schema = Customer.model_json_schema()["properties"]
        for j, k in enumerate(features):
            if k in CODES:
                opts = list(CODES[k])
                row[k] = cols[j % 3].selectbox(
                    LABELS[k],
                    opts,
                    index=opts.index(st.session_state.get("customer", DEMO)[k]),
                    format_func=CODES[k].get,
                    key=f"{i}_{k}",
                )
                continue
            row[k] = cols[j % 3].number_input(
                LABELS[k],
                schema[k]["minimum"],
                schema[k]["maximum"],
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
        with st.expander("Required columns and ranges"):
            spec = Customer.model_json_schema()["properties"]
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Column": k,
                            "Meaning": LABELS[k],
                            "Min": spec[k]["minimum"],
                            "Max": spec[k]["maximum"],
                        }
                        for k in features
                    ]
                ),
                hide_index=True,
            )
            st.write(
                "Complaint codes are 0 for no and 1 for yes. Tariff codes are 1 for pay as you go and 2 for contract."
            )
        upload = st.file_uploader(
            "Synthetic customer CSV · UTF-8 · 500 KB maximum",
            type="csv",
            max_upload_size=1,
        )
        if not upload:
            return
        try:
            df = parse_batch(upload.getvalue())
        except (csv.Error, UnicodeError):
            st.error("Unreadable CSV. Use UTF-8 with comma separators.")
            return
        except ValueError as error:
            st.error(str(error))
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
        st.caption(
            f"Median score {p.median():.1%}. The dashed line marks the review threshold of {m['threshold']:.1%}."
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
        st.progress(
            float(p.iloc[0]),
            text=f"Review at {m['threshold']:.1%} or above. A flag suggests human review only.",
        )
        if i == 2:
            st.write(
                "Open **Explainable AI** to inspect this record’s log-odds contributions."
            )
            return
        st.subheader("What moved this score?")
        st.caption(
            f"Add each term to the intercept ({m['intercept']:.3f}) to recover log odds. These associations do not establish cause."
        )
        view = terms.iloc[0].sort_values()
        chart(
            px.bar(
                x=view.values,
                y=[LABELS[k] for k in view.index],
                orientation="h",
                labels={"x": "Log-odds contribution", "y": ""},
                color=view.values > 0,
                color_discrete_map={True: "#D88325", False: "#078579"},
            )
        )

        with st.expander("Read all nine log-odds contributions"):
            for feature, term in view.items():
                st.text(f"{LABELS[feature]} — {term:+.5f} log odds")


if __name__ == "__main__":
    run()
