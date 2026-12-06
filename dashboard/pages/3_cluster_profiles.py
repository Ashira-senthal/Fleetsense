"""Cluster profiles, normalized feature comparison, and POI breakdown."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.load import (
    OUTPUTS_DIR,
    load_cluster_pois,
    load_cluster_profiles,
)
from utils.theme import (
    CHART_CONFIG,
    bar_trace,
    card,
    chart_legend,
    cluster_hex,
    item_head,
    note,
    stat_grid,
    style_chart,
)

# Must be the first Streamlit call of this page run: keeps the page fluid when it
# is served standalone as well as through the app shell.
st.set_page_config(
    page_title="Clusters · FleetSense",
    page_icon=":material/donut_small:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

profiles = load_cluster_profiles(OUTPUTS_DIR)
pois = load_cluster_pois(OUTPUTS_DIR)

merged = profiles.merge(pois[["cluster", "poi_per_cell", "poi_total"]], on="cluster", how="left")

note(
    "<b>Names are hypotheses, not ground truth:</b> every generated label is printed next to "
    "the measured numbers from <code>outputs/cluster_profiles.csv</code>.",
    accent=True,
)

# 1. Cluster summary: one column per cluster, measured numbers only.
with card(
    title="Cluster summary",
    hint="one behaviour cluster per column · measured, not assumed",
    key="fs-cluster-summary",
):
    cols = st.columns(len(merged), gap="large")
    poi_notes: list[str] = []
    for col, (_, row) in zip(cols, merged.iterrows()):
        cid = int(row["cluster"])
        with col:
            qualifier = str(row["label"]).replace(str(row["name"]), "").strip()
            sub = f"{qualifier} · " if qualifier else ""
            sub += (
                f"{int(row['n_cells'])} cells · {row['share_cells']:.0%} of the city "
                f"· peak {int(row['peak_hour']):02d}:00"
            )
            item_head(cluster_hex(cid), f"C{cid} · {row['name']}", sub)
            stat_grid(
                [
                    ("Mean speed", f"{row['speed_mean']:.1f} km/h"),
                    ("Slow steps", f"{row['slow_share']:.0%}"),
                    ("Speed CV", f"{row['speed_cv']:.2f}"),
                    ("Dwell", f"{row['dwell_s_per_visit']:.0f} s"),
                    ("Visits", f"{row['n_visits']:,.0f}"),
                    ("POIs", f"{row['poi_per_cell']:.1f}"),
                ],
                cols=2,
            )
            if row["poi_context"]:
                poi_notes.append(f"C{cid} {row['poi_context']}")

    # Kept outside the columns so one cluster's extra note cannot make its
    # column taller than the others.
    if poi_notes:
        st.caption("POI contrast · " + " · ".join(poi_notes))

# 2. Normalized feature comparison (grouped bars, one group per feature).
compare_features = {
    "speed_mean": "Mean speed",
    "slow_share": "Slow-step share",
    "speed_cv": "Stop-and-go CV",
    "dwell_s_per_visit": "Dwell / visit",
    "n_visits": "Visits / cell",
    "weekend_share": "Weekend share",
    "night_share": "Night share",
    "poi_per_cell": "POIs / cell",
}

norm_df = merged[["cluster", "name", "label"]].copy()
for col_name in compare_features:
    vals = merged[col_name].astype(float)
    span = vals.max() - vals.min()
    norm_df[col_name] = (vals - vals.min()) / span if span > 0 else 0.5

cats = list(compare_features.values())
keys = list(compare_features.keys())

fig_comp = go.Figure()
for _, row in norm_df.iterrows():
    cid = int(row["cluster"])
    fig_comp.add_trace(
        bar_trace(
            name=f"C{cid}",
            x=cats,
            y=[float(row[k]) for k in keys],
            color=cluster_hex(cid),
            hovertemplate=(
                f"<b>%{{x}}</b><br>C{cid} · {row['name']}<br>"
                "Normalised %{y:.2f}<extra></extra>"
            ),
        )
    )
style_chart(fig_comp, ytickformat=".1f")
fig_comp.update_yaxes(range=[0, 1.08])

with card(
    title="Feature comparison across clusters",
    hint="min–max normalised · 1 = highest cluster for that feature",
    key="fs-cluster-features",
):
    chart_legend(
        [
            (f"C{int(r['cluster'])} · {r['name']}", cluster_hex(int(r["cluster"])))
            for _, r in merged.iterrows()
        ]
    )
    with st.container(key="fs-chart-comp"):
        st.plotly_chart(
            fig_comp,
            use_container_width=True,
            height="stretch",
            config=CHART_CONFIG,
            key="fs_fig_comp",
            alt="Normalized comparison of speed, dwell, volume, time-of-week, and POI density across clusters",
        )

# 3. POI density + the measured profile table, side by side.
poi_cats = [
    c.replace("_per_cell", "")
    for c in pois.columns
    if c.endswith("_per_cell") and c not in ("poi_per_cell", "transport_per_cell")
]
poi_labels = [c.replace("_", " ").capitalize() for c in poi_cats]

fig_poi = go.Figure()
for _, row in merged.iterrows():
    cid = int(row["cluster"])
    prow = pois[pois["cluster"] == cid].iloc[0]
    fig_poi.add_trace(
        bar_trace(
            name=f"C{cid}",
            x=poi_labels,
            y=[float(prow[f"{c}_per_cell"]) for c in poi_cats],
            color=cluster_hex(cid),
            hovertemplate=(
                f"<b>%{{x}}</b><br>C{cid} · {row['name']}<br>"
                "%{y:.2f} POIs / cell<extra></extra>"
            ),
        )
    )
style_chart(fig_poi, ytickformat=".1f")

# Transposed so the four clusters sit side by side and the card reads as a table
# of comparable numbers rather than four wide rows.
profile_table = pd.DataFrame(
    {
        f"C{int(row['cluster'])}": {
            "Cells": f"{int(row['n_cells']):,}",
            "Share": f"{row['share_cells']:.0%}",
            "Visits/cell": f"{row['n_visits']:,.0f}",
            "Speed, km/h": f"{row['speed_mean']:.1f}",
            "Slow steps": f"{row['slow_share']:.0%}",
            "Speed CV": f"{row['speed_cv']:.2f}",
            "Dwell, s": f"{row['dwell_s_per_visit']:.0f}",
            "Weekend": f"{row['weekend_share']:.0%}",
            "POI/cell": f"{row['poi_per_cell']:.1f}",
        }
        for _, row in merged.iterrows()
    }
)
profile_table.index.name = "Metric"

legend_items = [
    (f"C{int(r['cluster'])} · {r['name']}", cluster_hex(int(r["cluster"])))
    for _, r in merged.iterrows()
]

with st.container(key="fs-row-clusters"):
    chart_col, table_col = st.columns([3, 2], gap="medium")

    with chart_col:
        with card(
            title="OpenStreetMap POI density",
            hint="POIs per H3 cell · bus stops excluded",
            key="fs-cluster-poi",
            stretch=True,
        ):
            chart_legend(legend_items)
            with st.container(key="fs-chart-poi"):
                st.plotly_chart(
                    fig_poi,
                    use_container_width=True,
                    height="stretch",
                    config=CHART_CONFIG,
                    key="fs_fig_poi",
                    alt="OpenStreetMap POI density per H3 cell across behaviour clusters",
                )
            st.caption(
                "Bus stops are excluded because they follow the road network "
                "and dominate all clusters."
            )

    with table_col:
        with card(
            title="Measured profile",
            hint="outputs/cluster_profiles.csv",
            key="fs-cluster-table",
            stretch=True,
        ):
            st.dataframe(
                profile_table,
                use_container_width=True,
                height="content",
                alt="Measured cluster profile values",
            )
