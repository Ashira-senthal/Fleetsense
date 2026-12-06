"""Weekly rhythm explorer: 168-hour profiles and behaviour x rhythm crosstab."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.load import (
    OUTPUTS_DIR,
    load_cluster_profiles,
    load_hourly_profile,
    load_rhythm_crosstab,
    load_rhythm_names,
)
from utils.theme import (
    CHART_CONFIG,
    TOKENS,
    card,
    chart_legend,
    cluster_hex,
    note,
    rhythm_hex,
    style_chart,
)

# Must be the first Streamlit call of this page run (also covers standalone runs).
st.set_page_config(
    page_title="Weekly rhythm · FleetSense",
    page_icon=":material/schedule:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

hourly = load_hourly_profile(OUTPUTS_DIR)
profiles = load_cluster_profiles(OUTPUTS_DIR)
rhythms = load_rhythm_names(OUTPUTS_DIR)
crosstab = load_rhythm_crosstab(OUTPUTS_DIR)

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
HOUR_RANGE = list(range(168))
HOUR_LABELS = [f"{DAYS[h // 24]} {h % 24:02d}:00" for h in range(168)]
TICK_VALS = list(range(0, 168, 12))
TICK_TEXT = [HOUR_LABELS[h] for h in TICK_VALS]

cluster_names = {int(r["cluster"]): f"C{int(r['cluster'])}: {r['label']}" for _, r in profiles.iterrows()}
cluster_short = {int(r["cluster"]): str(r["name"]) for _, r in profiles.iterrows()}

cluster_means = hourly.mean(axis=1)
top_cid = int(cluster_means.idxmax())
top_avg = float(cluster_means.max())
other_avg = float(cluster_means.drop(index=top_cid).mean()) if len(cluster_means) > 1 else top_avg

# 1. Weekly profile: one wide card, controls and chart in the same card.
with card(
    title="Weekly activity profile",
    hint="168 hours · mean pings per cell per hour",
    key="fs-rhythm-profile",
):
    ctrl1, ctrl2 = st.columns([2.8, 1.4], vertical_alignment="center")
    with ctrl1:
        selected_clusters = st.pills(
            "Clusters to display",
            options=sorted(cluster_names.keys()),
            default=sorted(cluster_names.keys()),
            selection_mode="multi",
            format_func=lambda c: f"C{c}",
            key="rhythm_clusters_select",
        )

    with ctrl2:
        normalise_curves = st.toggle(
            "Normalise each curve (share of peak)",
            value=True,
            help=(
                f"Cluster {top_cid} averages ~{top_avg:.0f} pings/cell/h vs "
                f"~{other_avg:.0f} for others; normalising reveals shape differences."
            ),
            key="rhythm_normalise",
        )

    if not selected_clusters:
        note("Select at least one cluster above to plot its weekly profile.")
    else:
        fig_line = go.Figure()
        for cid in sorted(selected_clusters):
            vals = hourly.loc[cid, HOUR_RANGE].to_numpy(dtype=float)
            if normalise_curves and vals.max() > 0:
                vals = vals / vals.max()
            fig_line.add_trace(
                go.Scatter(
                    x=HOUR_RANGE,
                    y=vals,
                    mode="lines",
                    name=f"C{cid}",
                    line=dict(color=cluster_hex(cid), width=2.4),
                    customdata=HOUR_LABELS,
                    hovertemplate=(
                        f"<b>%{{customdata}}</b><br>C{cid} · {cluster_short[cid]}"
                        "<br>%{y:.2f}<extra></extra>"
                    ),
                )
            )

        style_chart(fig_line, hovermode="x unified" if len(selected_clusters) else "closest")
        fig_line.update_xaxes(tickmode="array", tickvals=TICK_VALS, ticktext=TICK_TEXT)
        if normalise_curves:
            fig_line.update_yaxes(range=[0, 1.08], tickformat=".1f")
        # Day boundaries, so a 168-point axis stays readable.
        for day_idx in range(1, 7):
            fig_line.add_vline(
                x=day_idx * 24,
                line_width=1,
                line_dash="dot",
                line_color=TOKENS["--fs-line-strong"],
            )

        chart_legend(
            [
                (f"C{cid} · {cluster_short[cid]}", cluster_hex(cid))
                for cid in sorted(selected_clusters)
            ]
        )
        with st.container(key="fs-chart-rhythm"):
            st.plotly_chart(
                fig_line,
                use_container_width=True,
                height="stretch",
                config=CHART_CONFIG,
                key="fs_fig_rhythm",
                alt="Hourly taxi activity lines by behaviour cluster across the 168-hour week",
            )

# 2. Crosstab heatmap + rhythm cluster detail, side by side.
rhythm_cols = [int(c) for c in crosstab.columns if c != "kmeans_cluster"]
ct_matrix = crosstab.set_index("kmeans_cluster").copy()
ct_matrix.columns = rhythm_cols

fig_ct = px.imshow(
    ct_matrix.to_numpy(),
    x=[f"R{rid}" for rid in rhythm_cols],
    y=[f"C{int(cid)}" for cid in ct_matrix.index],
    text_auto=True,
    aspect="auto",
    # A light stop at the top keeps the printed counts readable on every cell.
    color_continuous_scale=[
        (0.0, "#FCFCFA"),
        (0.3, "#E4EAFB"),
        (0.7, "#B3C6F8"),
        (1.0, "#7E9BF7"),
    ],
    labels=dict(x="Weekly rhythm cluster", y="Behaviour cluster", color="Cells"),
)
style_chart(fig_ct, grid=False)
fig_ct.update_layout(
    coloraxis_showscale=False,
    # The 2px gaps between cells show this fill, so it draws the grid rules.
    plot_bgcolor=TOKENS["--fs-line"],
    paper_bgcolor="rgba(0,0,0,0)",
)
fig_ct.update_traces(
    xgap=2, ygap=2, textfont=dict(size=14, color=TOKENS["--fs-ink"])
)
fig_ct.update_xaxes(tickangle=0, type="category")
fig_ct.update_yaxes(tickangle=0, type="category")

chart_col, list_col = st.columns([3, 2], gap="medium")

with chart_col:
    with card(
        title="Behaviour × rhythm crosstab",
        hint="cells per behaviour × rhythm pair",
        key="fs-rhythm-crosstab",
        stretch=True,
    ):
        with st.container(key="fs-chart-crosstab"):
            st.plotly_chart(
                fig_ct,
                use_container_width=True,
                height="stretch",
                config=CHART_CONFIG,
                key="fs_fig_crosstab",
                alt="Annotated heatmap crossing behaviour clusters with weekly rhythm clusters",
            )
        st.caption(
            "Rows: "
            + " · ".join(f"C{cid} {cluster_short[cid]}" for cid in ct_matrix.index)
        )

with list_col:
    with card(
        title="Weekly rhythm clusters",
        hint="TS-K-Means · a separate label set from behaviour",
        key="fs-rhythm-clusters",
        stretch=True,
    ):
        rows_html = []
        for _, rrow in rhythms.iterrows():
            rid = int(rrow["rhythm_cluster"])
            cells_n = int(ct_matrix[rid].sum()) if rid in ct_matrix.columns else 0
            rows_html.append(
                f'<div class="fs-rhythm">'
                f'<div class="fs-rhythm-top">'
                f'<span class="fs-chip" style="background:{rhythm_hex(rid)}"></span>'
                f'<b>R{rid} · {rrow["rhythm_name"]}</b>'
                f"</div>"
                f'<div class="fs-rhythm-stats">'
                f"<span><i>Peak hour</i>{int(rrow['peak_hour']):02d}:00</span>"
                f"<span><i>Weekend</i>{rrow['weekend_share']:.1%}</span>"
                f"<span><i>Activity</i>{rrow['mean_total_activity']:,.0f}</span>"
                f"<span><i>Cells</i>{cells_n:,}</span>"
                f"</div></div>"
            )
        st.markdown(f'<div class="fs-rhythm-list">{"".join(rows_html)}</div>', unsafe_allow_html=True)
