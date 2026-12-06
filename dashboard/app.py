"""FleetSense Streamlit dashboard entrypoint.

Reads precomputed outputs from ``outputs/`` only and validates the data contract
against ``outputs/manifest.json`` before rendering any page.

Shell: a fixed icon rail (this file), then the page. The map page owns the whole
viewport (floating cards over a full-bleed canvas); the remaining pages render
inside the same token system on an off-white surface.
"""

from __future__ import annotations

import streamlit as st

from utils.load import (
    OUTPUTS_DIR,
    get_overview_kpis,
    load_cluster_profiles,
    load_json_output,
    validate_manifest,
)
from utils.theme import inject_theme, kpi_strip, page_header, render_jargon_popover

st.set_page_config(
    page_title="FleetSense: Delhi taxi mobility patterns",
    page_icon=":material/local_taxi:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Design tokens + shell CSS (single source of truth: utils/theme.py).
inject_theme()

# Startup contract validation — fail loudly if any declared file or column is missing.
validation = validate_manifest(OUTPUTS_DIR)
if not validation.passed:
    st.error(
        "Startup validation against `outputs/manifest.json` failed:\n\n"
        + "\n".join(f"- {err}" for err in validation.errors),
        title="Missing or invalid output files",
        icon=":material/error:",
    )
    st.stop()

# Shared cross-page session state.
# st.session_state.setdefault("selected_h3_cell", None)

map_page = st.Page("pages/2_cluster_map.py", title="Map", icon=":material/map:", default=True)
cluster_page = st.Page("pages/3_cluster_profiles.py", title="Clusters", icon=":material/donut_small:")
rhythm_page = st.Page("pages/4_weekly_rhythms.py", title="Weekly rhythm", icon=":material/schedule:")
anomaly_page = st.Page("pages/5_anomalies.py", title="Anomalies", icon=":material/warning:")
# st.Page("pages/6_model_comparison.py", title="Method", icon=":material/compare:")
# st.Page("pages/7_data_quality.py", title="Data quality", icon=":material/verified_user:")

pages = [map_page, cluster_page, rhythm_page, anomaly_page]

# The rail replaces Streamlit's own navigation widgets entirely.
page = st.navigation(pages, position="hidden")

with st.container(key="fs-rail"):
    st.markdown(
        '<div class="fs-brand" aria-hidden="true">'
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
        'stroke-linejoin="round"><path d="M12 3.2 20 7.6v8.8L12 20.8 4 16.4V7.6z"/></svg>'
        "</div>",
        unsafe_allow_html=True,
    )

    def _rail_link(target: st.Page, label: str, icon: str, slug: str) -> None:
        """Render one icon-only rail link; the current page gets a filled highlight."""
        state = "active" if target is page else "idle"
        with st.container(key=f"fs-rail-{state}-{slug}"):
            st.page_link(target, label=label, icon=icon)

    _rail_link(map_page, "Map", ":material/map:", "map")
    _rail_link(cluster_page, "Clusters", ":material/donut_small:", "clusters")
    _rail_link(rhythm_page, "Weekly rhythm", ":material/schedule:", "rhythm")
    _rail_link(anomaly_page, "Anomalies", ":material/warning:", "anomalies")
    render_jargon_popover()

if page is not map_page:
    kpis = get_overview_kpis(OUTPUTS_DIR)
    meta = load_json_output("interpret_meta.json", OUTPUTS_DIR)
    profiles = load_cluster_profiles(OUTPUTS_DIR)

    page_header(
        kicker="FleetSense · unsupervised mobility patterns",
        title="Delhi taxi mobility patterns",
        subtitle=(
            "Which parts of Delhi behave alike, and when? Taxi GPS pings grouped into "
            "H3 hexagons and clustered without labels."
        ),
    )
    kpi_strip(
        [
            ("trips sampled", f"{kpis['trips_sampled']:,}"),
            ("pings in analysed cells", f"{kpis['pings_analysed'] / 1_000_000:.2f}M"),
            ("cells analysed", f"{kpis['cells_analysed']:,}"),
            ("behaviour clusters", f"{kpis['behaviour_clusters']}"),
            ("flagged cells", f"{kpis['flagged_cells']:,}"),
            ("flagged days", f"{kpis['flagged_days']:,}"),
        ]
    )

    example_label = (
        str(profiles.iloc[min(1, len(profiles) - 1)]["label"]) if not profiles.empty else "Cluster 1"
    )
    with st.expander("How to read this dashboard"):
        st.markdown(
            f"""
            1. **Two independent axes:** Every analysed H3 hexagon (~0.74 km²) receives a
               **behaviour cluster** (`K-Means, k={kpis['behaviour_clusters']}` on speed, dwell,
               stop-and-go CV, and volume) and a **weekly rhythm cluster** (`TS-K-Means, k={kpis['rhythm_clusters']}`
               on 168-hour activity profiles). Keeping them separate lets you see when the same
               traffic behaviour occurs at different times of week.
            2. **Names are hypotheses, not facts:** Labels like *"{example_label}"* are
               generated from measured z-scores and OpenStreetMap POI ratios. Always read the
               measured numbers alongside each name.
            3. **Anomalies are candidates, not proven incidents:** Cell and day flags come from
               explicit statistical rules (`{meta.get('anomaly_rules', {}).get('spatial', '')}`).
            4. **Taxis, not buses:** {meta.get('limitation_text', '')}
            """
        )

page.run()
