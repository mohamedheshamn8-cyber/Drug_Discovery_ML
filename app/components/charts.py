"""Plotly chart builders for the dashboard and ranking pages."""
from __future__ import annotations

from typing import Dict, List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

NAVY = "#0b1f33"
TEAL = "#14b8a6"
BLUE = "#7dd3fc"
GREY = "#94a3b8"

BASE_LAYOUT = dict(
    margin=dict(l=10, r=10, t=40, b=10),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, system-ui, sans-serif", size=12, color=NAVY),
)


def class_distribution(n_active: int, n_inactive: int) -> go.Figure:
    """Donut chart of active versus inactive compounds."""
    figure = go.Figure(
        data=[
            go.Pie(
                labels=["Active", "Inactive"],
                values=[n_active, n_inactive],
                hole=0.62,
                marker=dict(colors=[TEAL, GREY]),
                textinfo="percent",
            )
        ]
    )
    figure.update_layout(title="Active vs inactive", height=300, **BASE_LAYOUT)
    return figure


def probability_histogram(probabilities: List[float], threshold: float = 0.5) -> go.Figure:
    """Distribution of predicted probabilities with the decision threshold marked."""
    frame = pd.DataFrame({"probability": probabilities})
    figure = px.histogram(frame, x="probability", nbins=30, color_discrete_sequence=[BLUE])
    figure.add_vline(x=threshold, line_dash="dash", line_color=TEAL,
                     annotation_text="threshold", annotation_position="top")
    figure.update_layout(
        title="Prediction confidence distribution",
        xaxis_title="Predicted probability of activity",
        yaxis_title="Compounds",
        height=320,
        **BASE_LAYOUT,
    )
    return figure


def top_ranked(frame: pd.DataFrame, smiles_column: str = "smiles", top_n: int = 10) -> go.Figure:
    """Horizontal bar chart of the highest-scoring compounds."""
    subset = frame.dropna(subset=["activity_probability"]).head(top_n).iloc[::-1]
    labels = [f"{row['compound_id']}" for _, row in subset.iterrows()]
    figure = go.Figure(
        go.Bar(
            x=subset["activity_probability"],
            y=labels,
            orientation="h",
            marker_color=TEAL,
            hovertemplate="%{y}<br>probability %{x:.3f}<extra></extra>",
        )
    )
    figure.update_layout(
        title=f"Top {min(top_n, len(subset))} ranked compounds",
        xaxis_title="Predicted probability of activity",
        yaxis_title="Compound",
        height=max(280, 26 * len(subset) + 120),
        **BASE_LAYOUT,
    )
    return figure


def property_scatter(frame: pd.DataFrame) -> go.Figure:
    """Molecular weight against LogP, coloured by predicted probability."""
    subset = frame.dropna(subset=["activity_probability", "molecular_weight", "logp"])
    figure = px.scatter(
        subset,
        x="molecular_weight",
        y="logp",
        color="activity_probability",
        color_continuous_scale=[[0, GREY], [1, TEAL]],
        hover_data=["compound_id", "predicted_class"],
        labels={"molecular_weight": "Molecular weight (g/mol)", "logp": "LogP"},
    )
    figure.update_layout(title="Compound property space", height=380, **BASE_LAYOUT)
    return figure


def property_distribution(values: List[float], label: str) -> go.Figure:
    """Histogram for a single molecular descriptor."""
    frame = pd.DataFrame({label: values})
    figure = px.histogram(frame, x=label, nbins=25, color_discrete_sequence=[BLUE])
    figure.update_layout(title=label, height=300, **BASE_LAYOUT)
    return figure


def roc_curve(fpr: Optional[List[float]], tpr: Optional[List[float]]) -> Optional[go.Figure]:
    """Placeholder helper: evaluation plots are rendered from saved figures, not recomputed."""
    if not fpr or not tpr:
        return None
    figure = go.Figure()
    figure.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines", line=dict(color=TEAL, width=2)))
    figure.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines",
                                line=dict(color=GREY, dash="dash")))
    figure.update_layout(title="ROC curve", height=360, **BASE_LAYOUT)
    return figure
