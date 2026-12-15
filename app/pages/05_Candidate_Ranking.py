"""Candidate ranking and shortlisting from the current session results."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from app.components import charts, metrics, sidebar
from app.services import screening_service

sidebar.inject_theme()
sidebar.render_sidebar()

st.title("Candidate ranking")
st.caption("Rank, filter and shortlist compounds from the current session.")

results = st.session_state.get("last_results")
if results is None or results.empty:
    metrics.empty_state(
        "Nothing to rank yet",
        "Run a prediction from **Single Prediction** or **Batch Screening** first. Ranking works "
        "only on compounds actually scored in this session - it never invents candidates.",
    )
    st.stop()

valid = results[results["validation_status"] == "valid"].copy()
if valid.empty:
    st.warning("Every structure in the last run was invalid, so there is nothing to rank.")
    st.stop()

metrics.disclaimer(
    "High predicted activity does not make a compound a drug candidate. These are ranked "
    "predictions, not confirmed hits, and they say nothing about safety, selectivity, or clinical "
    "effectiveness."
)

st.subheader("Filters")

# A session with a single compound gives identical min and max values, which
# Streamlit rejects. Widen the bounds by one step in that case.
mw_min = int(valid["molecular_weight"].min())
mw_max = int(valid["molecular_weight"].max())
if mw_max <= mw_min:
    mw_max = mw_min + 1

logp_min = float(valid["logp"].min())
logp_max = float(valid["logp"].max())
if logp_max <= logp_min:
    logp_max = logp_min + 0.1

left, middle, right = st.columns(3)
with left:
    minimum = st.slider("Minimum predicted probability", 0.0, 1.0, 0.5, 0.05)
with middle:
    max_mw = st.slider("Maximum molecular weight", mw_min, mw_max, mw_max, 10)
with right:
    logp_range = st.slider("LogP range", logp_min, logp_max, (logp_min, logp_max), 0.1)

shortlist = valid[
    (valid["activity_probability"] >= minimum)
    & (valid["molecular_weight"] <= max_mw)
    & (valid["logp"].between(logp_range[0], logp_range[1]))
].sort_values("activity_probability", ascending=False).reset_index(drop=True)
shortlist = shortlist.drop(columns=["rank"], errors="ignore")
shortlist.insert(0, "rank", range(1, len(shortlist) + 1))

st.write(f"**{len(shortlist):,} of {len(valid):,} valid compounds** meet the current filters.")

if shortlist.empty:
    st.info("No compounds match these filters. Loosen the probability threshold or the property ranges.")
    st.stop()

metrics.stat_row(
    [
        ("Shortlisted", f"{len(shortlist):,}", "after filtering"),
        ("Top probability", f"{shortlist['activity_probability'].max():.3f}", "highest score"),
        ("Median probability", f"{shortlist['activity_probability'].median():.3f}", "middle of the shortlist"),
        ("Median MW", f"{shortlist['molecular_weight'].median():.0f}", "g/mol"),
    ]
)

st.write("")
st.plotly_chart(charts.top_ranked(shortlist, top_n=12), width="stretch")

st.subheader("Shortlist")
st.dataframe(shortlist, width="stretch", hide_index=True)

st.download_button(
    "Export shortlist as CSV",
    data=screening_service.to_csv_bytes(shortlist),
    file_name="shortlist.csv",
    mime="text/csv",
)

st.divider()
st.subheader("Compare compounds")
if len(shortlist) < 2:
    st.info("Add at least two compounds to the shortlist to compare them.")
else:
    options = shortlist.apply(lambda row: f"{row['compound_id']} ({row['activity_probability']:.3f})", axis=1).tolist()
    chosen = st.multiselect("Select up to four compounds", options, default=options[:2], max_selections=4)
    if len(chosen) >= 2:
        indices = [options.index(item) for item in chosen]
        comparison = shortlist.iloc[indices][
            [
                "compound_id",
                "smiles",
                "predicted_class",
                "activity_probability",
                "molecular_weight",
                "logp",
                "h_bond_donors",
                "h_bond_acceptors",
                "ring_count",
                "tpsa",
            ]
        ]
        st.dataframe(comparison.T, width="stretch")
