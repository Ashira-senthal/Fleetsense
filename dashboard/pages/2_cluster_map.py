"""Map page: full-bleed cell explorer (list panel, hexagon canvas, detail panel).

The page builds a single payload from ``outputs/`` and hands it to the Custom
Component v2 shell in :mod:`utils.map_shell`. No clustering happens here.

Data mapping (design translation of the analysis outputs):

* one list row per analysed H3 cell, titled by its behaviour cluster
* status badge = activity tier (high / steady / quiet) from sampled visits
* tabs = quick filters over the same cell set (all / busiest / flagged)
* expanded card = quick glance (speed, slow steps, visits, rhythm, flags)
* bottom panel = key facts for the same selection
* canvas = the H3 grid itself, with the selected cell's offset from its cluster
  centroid drawn as a dashed route and the core-to-cluster link drawn solid
"""

from __future__ import annotations

import math

import streamlit as st

from utils.load import (
    OUTPUTS_DIR,
    get_overview_kpis,
    load_cell_annotations,
    load_cluster_profiles,
    load_rhythm_names,
)
from utils.map_shell import render_map_shell
from utils.theme import (
    cluster_hex,
    cluster_rgb,
    continuous_rgb,
    is_dark_theme,
    rhythm_hex,
    rhythm_rgb,
)

CELLS = load_cell_annotations(OUTPUTS_DIR)
PROFILES = load_cluster_profiles(OUTPUTS_DIR)
RHYTHMS = load_rhythm_names(OUTPUTS_DIR)
KPIS = get_overview_kpis(OUTPUTS_DIR)


def _num(value: object) -> float | None:
    """Return a float for finite numbers, else None (keeps JSON clean)."""
    try:
        out = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


# --- cluster / rhythm legends -------------------------------------------------
CLUSTERS: dict[str, dict] = {
    str(int(row["cluster"])): {
        "label": str(row["label"]),
        "short": str(row["name"]),
        "hex": cluster_hex(int(row["cluster"])),
        "lat": float(row["lat_centroid"]),
        "lon": float(row["lon_centroid"]),
    }
    for _, row in PROFILES.iterrows()
}

RHYTHM_META: dict[str, dict] = {
    str(int(row["rhythm_cluster"])): {
        "label": f"R{int(row['rhythm_cluster'])} · {row['rhythm_name']}",
        "name": str(row["rhythm_name"]),
        "hex": rhythm_hex(int(row["rhythm_cluster"])),
    }
    for _, row in RHYTHMS.iterrows()
}

# --- thresholds (stable across filters, so a badge never changes meaning) -----
_visits = CELLS["n_visits"].astype(float)
TIER_MID = float(_visits.quantile(0.33))
TIER_HIGH = float(_visits.quantile(0.66))
BUSY_CUT = float(_visits.quantile(0.80))

_score_lo = float(CELLS["anomaly_score"].min())
_score_hi = float(CELLS["anomaly_score"].max())
_log_visits = _visits.map(math.log1p)
_log_lo = float(_log_visits.min())
_log_hi = float(_log_visits.max())

PAYLOAD: list[dict] = []
for rec in CELLS.to_dict("records"):
    cluster_id = int(rec["cluster"])
    rhythm_id = int(rec["rhythm_cluster"])
    visits = float(rec["n_visits"])
    score = float(rec["anomaly_score"])
    tier = 2 if visits >= TIER_HIGH else (1 if visits >= TIER_MID else 0)
    peak_hour = int(rec["peak_hour"])

    PAYLOAD.append(
        {
            "id": str(rec["h3_cell"]),
            "cluster": cluster_id,
            "label": str(rec["cluster_name"]),
            "short": CLUSTERS[str(cluster_id)]["short"],
            "rhythm": rhythm_id,
            "rhythm_name": str(rec["rhythm_name"]),
            "rhythm_hex": rhythm_hex(rhythm_id),
            "speed": round(float(rec["speed_mean"]), 2),
            "slow": round(float(rec["slow_share"]) * 100, 1),
            "visits": int(visits),
            "peak": peak_hour,
            "peak_str": f"{peak_hour:02d}:00",
            "flag": bool(rec["is_anomaly"]),
            "flag_type": str(rec["anomaly_type"]),
            "z_sp": _num(rec["anomaly_z_spatial"]),
            "z_tmp": _num(rec["anomaly_z_temporal"]),
            "dist": round(float(rec["distance_to_centroid"]), 2),
            "drivers": str(rec["drivers"]),
            "lat": round(float(rec["lat_centroid"]), 6),
            "lon": round(float(rec["lon_centroid"]), 6),
            "tier": tier,
            "busy": bool(visits >= BUSY_CUT),
            "colors": {
                "cluster": cluster_rgb(cluster_id, 208),
                "rhythm": rhythm_rgb(rhythm_id, 208),
                "score": continuous_rgb(score, _score_lo, _score_hi, 220),
                "visits": continuous_rgb(math.log1p(visits), _log_lo, _log_hi, 220),
            },
        }
    )

# --- selection (deep link ?cell=… or a selection handed over by another page) --
_ids = {cell["id"] for cell in PAYLOAD}
_query_cell = st.query_params.get("cell")
if isinstance(_query_cell, list):
    _query_cell = _query_cell[0] if _query_cell else None
_session_cell = st.session_state.get("selected_h3_cell")

SELECTED: str | None = next(
    (cand for cand in (_session_cell, _query_cell) if cand and cand in _ids),
    None,
)
if SELECTED is None:
    # Default view: the busiest cell, so the screen opens on real facts.
    SELECTED = max(PAYLOAD, key=lambda cell: cell["visits"])["id"]
st.session_state["selected_h3_cell"] = SELECTED

_focus = next(cell for cell in PAYLOAD if cell["id"] == SELECTED)
VIEW = {"lat": _focus["lat"], "lon": _focus["lon"], "zoom": 10.9}
CORE = {
    "lat": round(sum(cell["lat"] for cell in PAYLOAD) / len(PAYLOAD), 6),
    "lon": round(sum(cell["lon"] for cell in PAYLOAD) / len(PAYLOAD), 6),
}

KPI_CARDS = [
    {"label": "cells analysed", "value": f"{KPIS['cells_analysed']:,}"},
    {"label": "flagged cells", "value": f"{KPIS['flagged_cells']:,}"},
    {"label": "trips sampled", "value": f"{KPIS['trips_sampled']:,}"},
    {"label": "clusters", "value": str(KPIS["behaviour_clusters"])},
]


with st.container(key="fs-fullbleed"):
    render_map_shell(
        cells=PAYLOAD,
        clusters=CLUSTERS,
        rhythms=RHYTHM_META,
        core=CORE,
        view=VIEW,
        city="Delhi",
        kpis=KPI_CARDS,
        selected_h3_cell=SELECTED,
        is_dark=is_dark_theme(),
        key="fleetsense_map_shell",
    )
