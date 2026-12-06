"""Anomalies page: flagged H3 cells (click to highlight on map) and flagged calendar days."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from utils.load import (
    KNOWN_HOLIDAYS,
    OUTPUTS_DIR,
    load_anomalies,
    load_day_anomalies,
    load_json_output,
)
from utils.theme import (
    CHART_CONFIG,
    TOKENS,
    card,
    chart_legend,
    note,
    render_taxi_caveat,
    style_chart,
)

# Must be the first Streamlit call of this page run (also covers standalone runs).
st.set_page_config(
    page_title="Anomalies · FleetSense",
    page_icon=":material/warning:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

anom = load_anomalies(OUTPUTS_DIR)
days = load_day_anomalies(OUTPUTS_DIR)
meta = load_json_output("interpret_meta.json", OUTPUTS_DIR)

note(
    "<b>Anomalies are rule-based candidates for inspection, not proven incidents.</b> "
    f"Cell rule: <code>{meta.get('anomaly_rules', {}).get('spatial', '')}</code>. "
    f"Day rule: <code>{meta.get('anomaly_rules', {}).get('daily', '')}</code>."
)
render_taxi_caveat(compact=True)

# --- Part 1: Flagged cells ----------------------------------------------------
filtered_anom = anom.reset_index(drop=True)

display_cols = [
    "h3_cell",
    "cluster_name",
    "anomaly_type",
    "anomaly_z_spatial",
    "anomaly_z_temporal",
    "speed_mean",
    "n_visits",
    "drivers",
]

with card(
    title="Flagged H3 cells",
    hint=f"{len(filtered_anom):,} candidates · select a row to highlight it on the map",
    key="fs-anom-cells",
):
    event = None
    with st.container(key="fs-table-cells"):
        event = st.dataframe(
            filtered_anom[display_cols],
            height="stretch",
            column_config={
                "h3_cell": st.column_config.TextColumn("H3 cell"),
                "cluster_name": st.column_config.TextColumn("Behaviour cluster"),
                "anomaly_type": st.column_config.TextColumn("Type"),
                "anomaly_z_spatial": st.column_config.NumberColumn("Spatial z", format="%.2f"),
                "anomaly_z_temporal": st.column_config.NumberColumn("Temporal z", format="%.2f"),
                "speed_mean": st.column_config.NumberColumn("Mean speed", format="%.1f km/h"),
                "n_visits": st.column_config.NumberColumn("Visits", format="%d"),
                "drivers": st.column_config.TextColumn("Drivers"),
            },
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            key="anom_table",
            use_container_width=True,
            alt="Sortable table of flagged anomalous H3 cells",
        )

    selected_rows = event.selection.rows if hasattr(event, "selection") else []
    if selected_rows:
        chosen = filtered_anom.iloc[selected_rows[0]]
        chosen_id = str(chosen["h3_cell"])
        st.session_state["selected_h3_cell"] = chosen_id
        with st.container(horizontal=True, vertical_alignment="center"):
            st.success(f"Selected cell `{chosen_id}` ({chosen['anomaly_type']}): {chosen['drivers']}")
            if st.button("Open on cluster map", icon=":material/map:", type="primary"):
                st.switch_page("pages/2_cluster_map.py")

    st.download_button(
        "Download flagged cell anomalies (CSV)",
        data=filtered_anom.to_csv(index=False).encode("utf-8"),
        file_name="fleetsense_cell_anomalies.csv",
        mime="text/csv",
        icon=":material/download:",
    )

# --- Part 2: Calendar / Daily anomalies --------------------------------------
def build_day_figure(signal: str | None) -> tuple[go.Figure, str, str, str]:
    """Return the daily z-score figure plus (y column, flag column, axis label)."""
    volume = signal == "Volume z-score (quasi-Poisson)" or not signal
    y_col = "volume_z" if volume else "speed_robust_z"
    flag_col = "is_anomaly_volume" if volume else "is_anomaly_speed"
    z_label = "Volume z" if volume else "Speed z"

    fig_days = go.Figure()
    normal_days = days[~days[flag_col]]
    flagged_days = days[days[flag_col]]

    fig_days.add_trace(
        go.Scatter(
            x=normal_days["date_dt"],
            y=normal_days[y_col],
            mode="lines+markers",
            name="Normal day",
            line=dict(color=TOKENS["--fs-ink-3"], width=1.4),
            marker=dict(size=4, color=TOKENS["--fs-ink-3"]),
            customdata=normal_days[["n_trips", "median_speed", "day_of_week"]],
            hovertemplate=(
                "<b>%{x|%Y-%m-%d}</b> (%{customdata[2]})<br>"
                "z: %{y:.2f}<br>Trips: %{customdata[0]} · Median speed: %{customdata[1]} km/h"
                "<extra></extra>"
            ),
        )
    )

    fig_days.add_trace(
        go.Scatter(
            x=flagged_days["date_dt"],
            y=flagged_days[y_col],
            mode="markers",
            name="Flagged day",
            marker=dict(size=11, color="#DC267F", symbol="diamond"),
            customdata=flagged_days[["n_trips", "median_speed", "anomaly_kind", "holiday"]],
            hovertemplate=(
                "<b>%{x|%Y-%m-%d}</b> %{customdata[3]}<br>"
                "Flag: %{customdata[2]} · z: %{y:.2f}<br>"
                "Trips: %{customdata[0]} · Median speed: %{customdata[1]} km/h<extra></extra>"
            ),
        )
    )

    fig_days.add_hline(y=2.5, line_dash="dash", line_color="#FE6100", annotation_text="+2.5")
    fig_days.add_hline(y=-2.5, line_dash="dash", line_color="#FE6100", annotation_text="-2.5")

    # Annotate holidays present in the dataset
    for h_date, h_name in KNOWN_HOLIDAYS.items():
        match = days[days["date"] == h_date]
        if not match.empty:
            r = match.iloc[0]
            fig_days.add_annotation(
                x=r["date_dt"],
                y=float(r[y_col]),
                text=h_name,
                showarrow=True,
                arrowhead=2,
                ay=-28 if float(r[y_col]) >= 0 else 28,
                font=dict(size=11, color=TOKENS["--fs-ink-3"]),
                arrowcolor=TOKENS["--fs-line-strong"],
            )

    style_chart(fig_days)
    fig_days.update_yaxes(title=None)
    fig_days.update_layout(margin=dict(t=10, b=30, l=6, r=12))
    return fig_days, y_col, flag_col, z_label


chart_col, table_col = st.columns([3, 2], gap="medium")

with chart_col:
    with card(
        title="Daily volume & speed anomalies",
        hint="dispersion-corrected z-scores · |z| ≥ 2.5 flagged",
        key="fs-anom-daily",
        stretch=True,
    ):
        signal = st.segmented_control(
            "Z-score signal",
            options=["Volume z-score (quasi-Poisson)", "Speed robust z-score"],
            default="Volume z-score (quasi-Poisson)",
            key="day_anom_signal",
            label_visibility="collapsed",
        )
        fig_days, y_col, _flag_col, z_label = build_day_figure(signal)

        chart_legend([("Normal day", TOKENS["--fs-ink-3"]), ("Flagged day", "#DC267F")])
        with st.container(key="fs-chart-days"):
            st.plotly_chart(
                fig_days,
                use_container_width=True,
                height="stretch",
                config=CHART_CONFIG,
                key="fs_fig_days",
                alt="Time series of daily z-scores with flagged anomalies and holidays annotated",
            )

with table_col:
    with card(
        title=f"Flagged days · {z_label}",
        hint=f"{len(days[days['is_anomaly']]):,} flagged of {len(days):,} days",
        key="fs-anom-days",
        stretch=True,
    ):
        show_only_flagged_days = st.toggle(
            "Show flagged days only",
            value=bool(days["is_anomaly"].any()),
            key="day_anom_only",
        )
        day_table = days[days["is_anomaly"]] if show_only_flagged_days else days
        with st.container(key="fs-table-days"):
            st.dataframe(
                day_table[["date", "day_of_week", "n_trips", y_col, "anomaly_kind"]],
                height="stretch",
                column_config={
                    "date": st.column_config.TextColumn("Date"),
                    "day_of_week": st.column_config.TextColumn("Day"),
                    "n_trips": st.column_config.NumberColumn("Trips", format="%d"),
                    "volume_z": st.column_config.NumberColumn("Volume z", format="%.2f"),
                    "speed_robust_z": st.column_config.NumberColumn("Speed z", format="%.2f"),
                    "anomaly_kind": st.column_config.TextColumn("Flagged signal"),
                },
                hide_index=True,
                use_container_width=True,
                alt="Table of daily volume and speed anomaly checks",
            )
