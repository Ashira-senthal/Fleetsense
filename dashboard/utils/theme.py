"""Design tokens, shell styling, and shared theme helpers for the FleetSense dashboard.

Every colour, radius, shadow and motion value used by the dashboard is declared
once in :data:`TOKENS` and emitted as CSS custom properties. Components rendered
in isolated (shadow) roots reuse :func:`tokens_block` so the visual language is
defined in exactly one place.

Layout concept: a fixed icon rail, a floating list panel, a full-bleed map canvas
and a floating detail panel. Nothing uses the "header + body" page pattern.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import plotly.graph_objects as go
import streamlit as st

# --- data palettes (colourblind-safe, unchanged from the analysis stages) -----
BEHAVIOUR_HEX: dict[int, str] = {
    0: "#648FFF",  # Blue    — cluster 0
    1: "#FE6100",  # Orange  — cluster 1
    2: "#DC267F",  # Magenta — cluster 2
    3: "#009E73",  # Green   — cluster 3
}

RHYTHM_HEX: dict[int, str] = {
    0: "#0072B2",  # Deep blue
    1: "#E69F00",  # Amber
    2: "#785EF0",  # Violet
    3: "#CC79A7",  # Rose
}

FALLBACK_HEX = "#6E7781"

# --- design tokens ------------------------------------------------------------
TOKENS: dict[str, str] = {
    # surfaces
    "--fs-bg": "#EFEFEC",
    "--fs-surface": "#FFFFFF",
    "--fs-surface-soft": "#F5F5F3",
    "--fs-surface-sunken": "#EBEBE8",
    # ink
    "--fs-ink": "#111111",
    "--fs-ink-2": "#55554F",
    "--fs-ink-3": "#8A8A82",
    "--fs-on-ink": "#FFFFFF",
    # lines
    "--fs-line": "#E7E6E2",
    "--fs-line-strong": "#D5D4CE",
    # accents
    "--fs-accent": "#C6F432",
    "--fs-accent-ink": "#1E2A05",
    "--fs-accent-soft": "#EFFACB",
    "--fs-lavender": "#E9E4FB",
    "--fs-lavender-ink": "#4B3B9E",
    # radii
    "--fs-radius-xl": "26px",
    "--fs-radius-lg": "22px",
    "--fs-radius-md": "16px",
    "--fs-radius-sm": "12px",
    "--fs-pill": "999px",
    # elevation
    "--fs-shadow": "0 24px 60px -32px rgba(17, 17, 17, 0.38), 0 2px 10px rgba(17, 17, 17, 0.05)",
    "--fs-shadow-soft": "0 14px 34px -24px rgba(17, 17, 17, 0.34), 0 1px 4px rgba(17, 17, 17, 0.04)",
    "--fs-shadow-inset": "inset 0 0 0 1px rgba(17, 17, 17, 0.04)",
    # type
    "--fs-font": "'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif",
    "--fs-mono": "'JetBrains Mono', ui-monospace, 'SFMono-Regular', monospace",
    "--fs-label-size": "12px",
    # motion
    "--fs-dur": "200ms",
    "--fs-dur-fast": "150ms",
    "--fs-dur-slow": "240ms",
    "--fs-ease": "cubic-bezier(0.22, 0.61, 0.36, 1)",
    # metrics
    "--fs-rail-w": "72px",
    "--fs-panel-w": "400px",
    "--fs-gap": "16px",
}

TAXI_CAVEAT = (
    "**Taxi GPS trajectories, not buses:** no fixed stops, timetable or passenger counts. "
    "“Dwell” means below walking pace (kerbside waiting, parking, traffic)."
)


def tokens_block(selector: str = ":root") -> str:
    """Return the token declarations as a CSS rule for ``selector``."""
    body = "".join(f"{key}:{value};" for key, value in TOKENS.items())
    return f"{selector}{{{body}}}"


def hex_to_rgb(hex_color: str, alpha: int = 215) -> list[int]:
    """Convert a #RRGGBB hex string into an [R, G, B, A] list for pydeck/deck.gl."""
    h = hex_color.lstrip("#")
    return [int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha]


def cluster_hex(cluster_id: int) -> str:
    """Return consistent colourblind-safe hex colour for a behaviour cluster id."""
    return BEHAVIOUR_HEX.get(int(cluster_id), FALLBACK_HEX)


def cluster_rgb(cluster_id: int, alpha: int = 210) -> list[int]:
    """Return RGBA list for a behaviour cluster id."""
    return hex_to_rgb(cluster_hex(cluster_id), alpha=alpha)


def rhythm_hex(rhythm_id: int) -> str:
    """Return consistent colourblind-safe hex colour for a rhythm cluster id."""
    return RHYTHM_HEX.get(int(rhythm_id), FALLBACK_HEX)


def rhythm_rgb(rhythm_id: int, alpha: int = 210) -> list[int]:
    """Return RGBA list for a rhythm cluster id."""
    return hex_to_rgb(rhythm_hex(rhythm_id), alpha=alpha)


def continuous_rgb(value: float, vmin: float, vmax: float, alpha: int = 210) -> list[int]:
    """Map a scalar value onto a colourblind-safe Viridis-like 4-stop ramp."""
    if vmax <= vmin:
        t = 0.5
    else:
        t = max(0.0, min(1.0, (float(value) - vmin) / (vmax - vmin)))
    stops = [
        (68, 1, 84),
        (49, 104, 142),
        (53, 183, 121),
        (253, 231, 37),
    ]
    scaled = t * (len(stops) - 1)
    idx = min(int(scaled), len(stops) - 2)
    frac = scaled - idx
    r0, g0, b0 = stops[idx]
    r1, g1, b1 = stops[idx + 1]
    return [
        int(r0 + (r1 - r0) * frac),
        int(g0 + (g1 - g0) * frac),
        int(b0 + (b1 - b0) * frac),
        alpha,
    ]


def is_dark_theme() -> bool:
    """Detect whether Streamlit's active UI theme is dark."""
    try:
        return st.context.theme.type == "dark"
    except Exception:
        return False


def plotly_template() -> str:
    """Return Plotly template name matching the active Streamlit theme."""
    return "plotly_dark" if is_dark_theme() else "plotly_white"


# --- charts -------------------------------------------------------------------
# One chart look for every secondary page: frameless white card, dashed
# horizontal grid only, rounded bars, muted tick labels, ink hover tooltip.
CHART_CONFIG: dict[str, bool] = {"displayModeBar": False, "responsive": True}


def style_chart(
    fig: go.Figure,
    *,
    height: int | None = None,
    showlegend: bool = False,
    ytitle: str = "",
    ytickformat: str | None = None,
    hovermode: str = "closest",
    grid: bool = True,
) -> go.Figure:
    """Apply the shared chart styling (call last, after traces/layout are set)."""
    ink = TOKENS["--fs-ink"]
    ink2 = TOKENS["--fs-ink-2"]
    ink3 = TOKENS["--fs-ink-3"]
    line = TOKENS["--fs-line"]

    fig.update_layout(
        # No fixed height by default: the chart fills the fluid wrapper set in CSS.
        autosize=True,
        # The card behind every chart is white, so the light template always applies.
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=TOKENS["--fs-font"], size=12.5, color=ink2),
        margin=dict(t=10, b=34, l=6, r=6),
        bargap=0.3,
        bargroupgap=0.08,
        showlegend=showlegend,
        hovermode=hovermode,
        hoverlabel=dict(bgcolor=ink, bordercolor=ink, font=dict(color="#FFFFFF", size=12.5)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    if height is not None:
        fig.update_layout(height=height)
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        showline=True,
        linecolor=line,
        linewidth=1,
        ticks="",
        tickfont=dict(size=12, color=ink3),
        automargin=True,
        title=None,
    )
    fig.update_yaxes(
        showgrid=grid,
        gridcolor=line,
        griddash="dash",
        gridwidth=1,
        zeroline=False,
        showline=False,
        ticks="",
        tickfont=dict(size=12, color=ink3),
        automargin=True,
        tickformat=ytickformat,
        title=dict(text=ytitle, font=dict(size=11.5, color=ink3)) if ytitle else None,
    )
    return fig


def bar_trace(
    name: str,
    x: list,
    y: list,
    color: str,
    hovertemplate: str | None = None,
) -> go.Bar:
    """Return one rounded bar trace; legends are rendered as HTML chips instead."""
    return go.Bar(
        name=name,
        x=list(x),
        y=list(y),
        marker=dict(color=color, cornerradius=5),
        hovertemplate=hovertemplate,
        showlegend=False,
    )


# --- cards --------------------------------------------------------------------
@contextmanager
def card(*, title: str = "", hint: str = "", key: str, stretch: bool = False) -> Iterator[None]:
    """Render a white card container with an optional heading.

    ``stretch`` makes two cards in neighbouring columns share one height.
    """
    # Streamlit 1.67 renders `border=True` on the vertical block itself and exposes
    # the key as an `st-key-*` class, so the card styling hangs off that class.
    slug = key[3:] if key.startswith("fs-") else key
    card_key = f"fs-card-{slug}"
    with st.container(border=True, key=card_key, height="stretch" if stretch else "content"):
        if title:
            card_title(title, hint)
        yield


def card_title(title: str, hint: str = "") -> None:
    """Render a card heading with an optional muted hint on the right."""
    hint_html = f"<span>{hint}</span>" if hint else ""
    st.markdown(
        f'<div class="fs-card-head"><h3>{title}</h3>{hint_html}</div>',
        unsafe_allow_html=True,
    )


def chart_legend(items: list[tuple[str, str]]) -> None:
    """Render a wrapping legend row of colour chips above a chart."""
    chips = "".join(
        f'<span class="fs-legend-item"><i style="background:{hex_color}"></i>{label}</span>'
        for label, hex_color in items
    )
    st.markdown(f'<div class="fs-legend">{chips}</div>', unsafe_allow_html=True)


def item_head(hex_color: str, title: str, sub: str = "") -> None:
    """Render a colour chip, a bold item title and an optional muted sub-line."""
    sub_html = f"<span>{sub}</span>" if sub else ""
    st.markdown(
        f'<div class="fs-item-head"><span class="fs-chip" style="background:{hex_color}"></span>'
        f"<div><b>{title}</b>{sub_html}</div></div>",
        unsafe_allow_html=True,
    )


def stat_grid(items: list[tuple[str, str]], cols: int = 2) -> None:
    """Render hairline-separated label/value stats, ``cols`` per row."""
    cells = "".join(
        f'<div class="fs-stat"><span>{label}</span><b>{value}</b></div>' for label, value in items
    )
    st.markdown(
        f'<div class="fs-stats" style="--fs-stat-cols:{cols}">{cells}</div>',
        unsafe_allow_html=True,
    )


# --- shell CSS ----------------------------------------------------------------
_SHELL_CSS = """
*, *::before, *::after { box-sizing: border-box; }

/* Document / app frame ------------------------------------------------------ */
html, body, [data-testid="stApp"] {
  background: var(--fs-bg) !important;
  color: var(--fs-ink);
  font-family: var(--fs-font);
  -webkit-font-smoothing: antialiased;
}
[data-testid="stAppViewContainer"] { background: var(--fs-bg) !important; }
[data-testid="stHeader"] { display: none !important; }
section[data-testid="stSidebar"] { display: none !important; }
/* Fluid page frame: no fixed max-width anywhere. Padding scales with the
   viewport, so the content keeps filling the window at any size or zoom. */
[data-testid="stMainBlockContainer"],
.block-container {
  width: 100% !important;
  max-width: 100% !important;
  padding: 2rem clamp(1rem, 3vw, 4rem) 3rem
    calc(var(--fs-rail-w) + clamp(1rem, 3vw, 4rem)) !important;
  font-family: var(--fs-font);
}
[data-testid="stMain"],
[data-testid="stAppViewContainer"],
[data-testid="stApp"] { overflow-x: hidden; }
[data-testid="stMain"] { background: var(--fs-bg) !important; }
#MainMenu, footer { visibility: hidden; }

/* The map page owns the whole viewport: one full-bleed component ------------ */
[data-testid="stMainBlockContainer"]:has(.st-key-fs-fullbleed) {
  padding: 0 !important;
  max-width: none !important;
  height: 100vh;
  overflow: hidden;
}
[data-testid="stMain"]:has(.st-key-fs-fullbleed) { overflow: hidden !important; }
/* Pin the shell to the viewport so Streamlit's container offsets cannot clip it. */
.st-key-fs-fullbleed {
  position: fixed !important;
  inset: 0 !important;
  height: 100vh !important;
  z-index: 1;
}
.st-key-fs-fullbleed, .st-key-fs-fullbleed > div { height: 100vh; }
.st-key-fs-fullbleed [data-testid="stElementContainer"],
.st-key-fs-fullbleed [data-testid="stVerticalBlock"] { height: 100vh; }
.st-key-fs-fullbleed [data-testid="stBidiComponentIsolated"] { height: 100vh; display: block; }

/* Icon rail ----------------------------------------------------------------- */
.st-key-fs-rail {
  position: fixed;
  left: 0;
  top: 0;
  bottom: 0;
  width: var(--fs-rail-w);
  padding: 14px 0 16px;
  background: var(--fs-surface);
  border-right: 1px solid var(--fs-line);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-start;
  gap: 6px;
  z-index: 60;
  box-shadow: 0 0 0 1px rgba(17, 17, 17, 0.01);
}
/* Every wrapper Streamlit inserts between the rail and a nav target is made
   full-width, so the 46px targets land on the rail's centre line instead of
   being stacked against its left edge. Streamlit's own -6px margins are reset
   here as well, otherwise the icon spacing is uneven. */
.st-key-fs-rail > [data-testid="stElementContainer"],
.st-key-fs-rail > [data-testid="stLayoutWrapper"],
.st-key-fs-rail [data-testid="stLayoutWrapper"] {
  width: 100% !important;
  margin: 0 !important;
  display: flex;
  justify-content: center;
}
.st-key-fs-rail [data-testid="stVerticalBlock"] {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0;
  width: 100%;
  height: auto;
}
.st-key-fs-rail [data-testid="stElementContainer"] {
  width: 100% !important;
  margin: 0 !important;
  padding: 0 !important;
  display: flex !important;
  justify-content: center !important;
}
.st-key-fs-rail [data-testid="stMarkdownContainer"] { display: flex; justify-content: center; }
/* The glossary button is pushed to the bottom of the rail. */
.st-key-fs-rail > [data-testid="stLayoutWrapper"]:last-child { margin-top: auto !important; }

.fs-brand {
  flex: 0 0 auto;
  width: 40px;
  height: 40px;
  border-radius: 14px;
  background: var(--fs-ink);
  color: var(--fs-accent);
  display: grid;
  place-items: center;
  font-size: 19px;
  line-height: 1;
  margin: 2px 0 12px;
  box-shadow: var(--fs-shadow-soft);
  user-select: none;
}
.fs-brand svg { width: 20px; height: 20px; }
.fs-rail-divider { width: 22px; height: 1px; background: var(--fs-line); margin: 4px 0; }

.st-key-fs-rail [data-testid="stPageLink"],
.st-key-fs-rail [data-testid="stPageLink"] > div {
  width: 100% !important;
  display: flex !important;
  justify-content: center !important;
}
.st-key-fs-rail a[data-testid="stPageLink-NavLink"] {
  position: relative;
  flex: 0 0 auto;
  margin: 0 auto !important;
  width: 46px;
  height: 46px;
  padding: 0 !important;
  border-radius: 15px;
  display: flex !important;
  align-items: center;
  justify-content: center;
  gap: 0 !important;
  color: var(--fs-ink-2) !important;
  background: transparent;
  transition: background var(--fs-dur) var(--fs-ease), color var(--fs-dur) var(--fs-ease),
    transform var(--fs-dur-fast) var(--fs-ease);
}
.st-key-fs-rail a[data-testid="stPageLink-NavLink"]:hover {
  background: var(--fs-surface-soft);
  color: var(--fs-ink) !important;
  transform: translateY(-1px);
}
.st-key-fs-rail a[data-testid="stPageLink-NavLink"]:hover [data-testid="stIconMaterial"] {
  color: var(--fs-ink) !important;
}
.st-key-fs-rail a[data-testid="stPageLink-NavLink"] > span:first-child { display: flex; }
/* Material Symbols are drawn inside a fixed 16x16 box by Streamlit; at 22px the
   glyph is clipped. Give the icon a box that matches its type size. */
.st-key-fs-rail a[data-testid="stPageLink-NavLink"] [data-testid="stIconMaterial"] {
  width: 24px !important;
  height: 24px !important;
  font-size: 24px !important;
  line-height: 24px !important;
  display: grid !important;
  place-items: center;
  overflow: visible;
  color: var(--fs-ink-2) !important;
}
/* Active state is set from Python via a keyed wrapper: StPageLink never emits
   aria-current, and its href is relative, so neither can identify the page. */
.st-key-fs-rail [class*="fs-rail-active"] a[data-testid="stPageLink-NavLink"] {
  background: var(--fs-ink);
  color: var(--fs-accent) !important;
  box-shadow: var(--fs-shadow-soft);
}
.st-key-fs-rail [class*="fs-rail-active"] a[data-testid="stPageLink-NavLink"] [data-testid="stIconMaterial"] {
  color: var(--fs-accent) !important;
}
.st-key-fs-rail [class*="fs-rail-"] { width: 100%; display: flex; justify-content: center; }
.st-key-fs-rail a[data-testid="stPageLink-NavLink"]:focus-visible {
  outline: 2px solid var(--fs-ink);
  outline-offset: 3px;
}

/* Rail tooltips: the label stays in the DOM (accessible name) and is re-used
   as the hover/focus tooltip, so the text can never drift from the page. */
.st-key-fs-rail a[data-testid="stPageLink-NavLink"] > span:last-child {
  position: absolute;
  left: 54px;
  top: 50%;
  transform: translateY(-50%) translateX(-4px);
  background: var(--fs-ink);
  color: var(--fs-on-ink);
  padding: 6px 10px;
  border-radius: 8px;
  white-space: nowrap;
  opacity: 0;
  pointer-events: none;
  transition: opacity var(--fs-dur-fast) var(--fs-ease), transform var(--fs-dur-fast) var(--fs-ease);
  z-index: 90;
  box-shadow: var(--fs-shadow-soft);
}
.st-key-fs-rail a[data-testid="stPageLink-NavLink"] > span:last-child p,
.st-key-fs-rail a[data-testid="stPageLink-NavLink"] > span:last-child p * {
  margin: 0;
  font-size: 11.5px !important;
  line-height: 1.3 !important;
  font-weight: 500 !important;
  color: var(--fs-on-ink) !important;
  white-space: nowrap;
  overflow: visible !important;
  text-overflow: clip !important;
}
.st-key-fs-rail a[data-testid="stPageLink-NavLink"]:hover > span:last-child,
.st-key-fs-rail a[data-testid="stPageLink-NavLink"]:focus-visible > span:last-child {
  opacity: 1;
  transform: translateY(-50%) translateX(0);
}

/* Round the rail's glossary popover button into an icon button -------------- */
.st-key-fs-rail [data-testid="stPopover"] { width: 100%; display: flex; justify-content: center; }
.st-key-fs-rail [data-testid="stPopoverButton"] {
  width: 46px !important;
  height: 46px !important;
  min-height: 46px !important;
  margin: 0 auto !important;
  padding: 0 !important;
  border-radius: 15px;
  border: 1px solid transparent !important;
  background: transparent !important;
  color: var(--fs-ink-2) !important;
  display: grid;
  place-items: center;
  font-size: 0;
}
/* Only the help glyph belongs in the rail button: hide its label and the
   dropdown chevron Streamlit renders next to it. */
.st-key-fs-rail [data-testid="stPopoverButton"] [data-testid="stMarkdownContainer"],
.st-key-fs-rail [data-testid="stPopoverButton"] div[aria-hidden="true"] { display: none !important; }
.st-key-fs-rail [data-testid="stPopoverButton"] [data-testid="stIconMaterial"] {
  width: 22px !important;
  height: 22px !important;
  font-size: 22px !important;
  line-height: 22px !important;
  display: grid !important;
  place-items: center;
  color: var(--fs-ink-2) !important;
}
.st-key-fs-rail [data-testid="stPopoverButton"]:hover {
  border-color: var(--fs-line) !important;
  background: var(--fs-surface-soft) !important;
  color: var(--fs-ink) !important;
}
.st-key-fs-rail [data-testid="stPopoverButton"]:hover [data-testid="stIconMaterial"] {
  color: var(--fs-ink) !important;
}

/* Page furniture ------------------------------------------------------------ */
.fs-topbar {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
  margin: 2px 0 16px;
}
.fs-topbar h1 {
  font-size: clamp(1.5rem, 1.15rem + 0.9vw, 2.1rem);
  line-height: 1.15;
  font-weight: 700;
  letter-spacing: -0.02em;
  margin: 0 0 6px;
  color: var(--fs-ink);
}
.fs-topbar p {
  margin: 0;
  color: var(--fs-ink-2);
  font-size: clamp(0.875rem, 0.82rem + 0.2vw, 1rem);
  line-height: 1.55;
  max-width: 70ch;
}
.fs-kicker {
  font-size: var(--fs-label-size);
  letter-spacing: 0.12em;
  line-height: 1.3;
  text-transform: uppercase;
  color: var(--fs-ink-3);
  font-weight: 600;
  margin-bottom: 6px;
}
.fs-kpis {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  grid-auto-rows: 1fr;
  gap: 10px;
  margin-bottom: 20px;
}
.fs-kpi {
  min-width: 0;
  background: var(--fs-surface);
  border-radius: var(--fs-radius-md);
  padding: 14px 16px;
  box-shadow: var(--fs-shadow-soft);
  /* Flex column so a wrapped label cannot push its value out of line. */
  display: flex;
  flex-direction: column;
}
.fs-kpi span {
  display: block;
  font-size: var(--fs-label-size);
  letter-spacing: 0.05em;
  line-height: 1.25;
  text-transform: uppercase;
  color: var(--fs-ink-3);
  font-weight: 600;
  margin-bottom: 4px;
}
.fs-kpi b {
  margin-top: auto;
  font-size: clamp(1.25rem, 1.1rem + 0.5vw, 1.6rem);
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.15;
  color: var(--fs-ink);
}
.fs-kpi.is-accent { background: var(--fs-ink); }
.fs-kpi.is-accent span { color: rgba(255, 255, 255, 0.6); }
.fs-kpi.is-accent b { color: var(--fs-accent); }

.fs-section {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 14px;
  margin: 26px 0 12px;
}
.fs-section h2 {
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.02em;
  margin: 0;
  color: var(--fs-ink);
}
.fs-section span { font-size: 13px; color: var(--fs-ink-3); }

.fs-note {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  background: var(--fs-lavender);
  color: var(--fs-lavender-ink);
  border-radius: var(--fs-radius-md);
  padding: 13px 16px;
  font-size: 14px;
  line-height: 1.55;
  margin: 0 0 14px;
}
.fs-note.is-accent { background: var(--fs-accent-soft); color: var(--fs-accent-ink); }
.fs-note > div { min-width: 0; }
.fs-note b { font-weight: 700; }
.fs-note code {
  background: rgba(255, 255, 255, 0.55);
  border-radius: 6px;
  padding: 1px 5px;
  font-family: var(--fs-mono);
  font-size: 12.5px;
  color: inherit;
}

/* Cards -------------------------------------------------------------------- */
[data-testid="stVerticalBlock"][class*="st-key-fs-card-"] {
  background: var(--fs-surface);
  border-radius: var(--fs-radius-lg) !important;
  border: none !important;
  box-shadow: var(--fs-shadow-soft) !important;
  padding: 18px 20px;
}
.fs-card-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 4px 16px;
  margin: 0 0 2px;
}
.fs-card-head h3 {
  margin: 0;
  font-size: clamp(0.95rem, 0.9rem + 0.2vw, 1.05rem);
  line-height: 1.25;
  font-weight: 700;
  letter-spacing: -0.015em;
  color: var(--fs-ink);
}
.fs-card-head > span {
  font-size: 12px;
  line-height: 1.4;
  color: var(--fs-ink-3);
  text-align: right;
}
.fs-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 18px;
  margin: 6px 0 -6px;
}
.fs-legend-item {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-size: 12.5px;
  font-weight: 500;
  line-height: 1.3;
  color: var(--fs-ink-2);
}
.fs-legend-item i { display: block; width: 11px; height: 11px; border-radius: 3px; }

.fs-item-head { display: flex; align-items: flex-start; gap: 9px; min-width: 0; }
.fs-chip { flex: 0 0 auto; width: 11px; height: 11px; border-radius: 3px; margin-top: 5px; }
/* The heading reserves the tallest label + sub-line it can hold at 4-up, so the
   stat grids of neighbouring columns start on the same line. */
.fs-item-head > div { min-width: 0; min-height: 56px; }
.fs-item-head b {
  display: block;
  /* Small enough that "C1 · Busy mid-speed corridors" stays on one line at 4-up,
     so every column's stat rows start at the same height. */
  font-size: 13.5px;
  line-height: 1.35;
  font-weight: 700;
  letter-spacing: -0.005em;
  color: var(--fs-ink);
}
.fs-item-head span:not(.fs-chip) {
  display: block;
  margin-top: 3px;
  font-size: 12px;
  line-height: 1.45;
  color: var(--fs-ink-3);
}
.fs-stats {
  display: grid;
  grid-template-columns: repeat(var(--fs-stat-cols, 2), minmax(0, 1fr));
  gap: 0 16px;
  margin-top: 12px;
}
.fs-stat { min-width: 0; padding: 8px 0; border-top: 1px solid var(--fs-line); }
.fs-stat span {
  display: block;
  font-size: 11px;
  letter-spacing: 0.06em;
  line-height: 1.3;
  text-transform: uppercase;
  color: var(--fs-ink-3);
  font-weight: 600;
  margin-bottom: 3px;
}
.fs-stat b {
  display: block;
  font-size: 16.5px;
  line-height: 1.25;
  font-weight: 700;
  letter-spacing: -0.015em;
  color: var(--fs-ink);
}

.fs-rhythm-list { margin: 6px 0 0; }
.fs-rhythm { padding: 13px 0; border-top: 1px solid var(--fs-line); }
.fs-rhythm:first-child { border-top: none; padding-top: 4px; }
.fs-rhythm-top { display: flex; align-items: flex-start; gap: 9px; }
.fs-rhythm-top .fs-chip { margin-top: 5px; }
.fs-rhythm-top b {
  font-size: 13.5px;
  line-height: 1.4;
  font-weight: 700;
  color: var(--fs-ink);
}
.fs-rhythm-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 4px 10px;
  margin: 8px 0 0 20px;
}
.fs-rhythm-stats span {
  font-size: 13.5px;
  font-weight: 600;
  line-height: 1.3;
  color: var(--fs-ink);
}
.fs-rhythm-stats i {
  display: block;
  font-style: normal;
  font-size: 10.5px;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  font-weight: 600;
  color: var(--fs-ink-3);
  margin-bottom: 2px;
}

/* Rows reflow to a single column on narrow screens instead of squeezing. */
.st-key-fs-card-cluster-summary [data-testid="stColumn"] { min-width: 0 !important; }

@media (max-width: 1150px) {
  /* 45% (not 50%) so two columns plus the row gap still fit on one line. */
  .st-key-fs-card-cluster-summary [data-testid="stColumn"] {
    flex: 1 1 45% !important;
  }
  .fs-rhythm-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

/* Below 900px every side-by-side row becomes a stack. Streamlit already makes
   horizontal blocks wrap; the columns are forced to one per line. */
@media (max-width: 900px) {
  [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
  [data-testid="stColumn"] { min-width: 100% !important; }
  .st-key-fs-row-clusters [data-testid="stColumn"],
  .st-key-fs-card-cluster-summary [data-testid="stColumn"],
  [data-testid="stHorizontalBlock"]:has(.st-key-fs-card-rhythm-crosstab) > [data-testid="stColumn"],
  [data-testid="stHorizontalBlock"]:has(.st-key-fs-card-anom-daily) > [data-testid="stColumn"] {
    flex: 1 1 100% !important;
  }
  .fs-item-head > div { min-height: 0; }
}

@media (max-width: 700px) {
  [data-testid="stVerticalBlock"][class*="st-key-fs-card-"] { padding: 14px; }
}

/* Streamlit primitives restyled to the token language ---------------------- */
[data-testid="stMetric"] {
  background: var(--fs-surface);
  border-radius: var(--fs-radius-md);
  padding: 12px 14px;
  box-shadow: var(--fs-shadow-soft);
}
[data-testid="stMetricLabel"] p {
  font-size: var(--fs-label-size) !important;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--fs-ink-3) !important;
  font-weight: 600 !important;
}
[data-testid="stMetricValue"] { font-size: 24px !important; font-weight: 700 !important; color: var(--fs-ink) !important; }
[data-testid="stCaptionContainer"] p { font-size: 13px !important; line-height: 1.5; }
[data-testid="stExpander"] details {
  background: var(--fs-surface);
  border-radius: var(--fs-radius-md) !important;
  border: none !important;
  box-shadow: var(--fs-shadow-soft);
}
[data-testid="stExpander"] summary { font-size: 14px; font-weight: 600; color: var(--fs-ink); }
[data-testid="stAlert"] {
  border-radius: var(--fs-radius-md);
  border: none;
  font-size: 14px;
  line-height: 1.55;
}
/* Tables: always full width, never wider than their card. The two long tables
   take their height from the viewport instead of a fixed pixel value, so a
   taller window shows more rows. They scroll inside their card. */
[data-testid="stDataFrame"] {
  border-radius: var(--fs-radius-md);
  overflow: hidden;
  width: 100% !important;
  max-width: 100%;
}
/* Table wrappers take their height from the viewport, so a taller window shows
   more rows. The table itself is stretched to fill the wrapper. */
.st-key-fs-table-cells,
.st-key-fs-table-days {
  flex: 0 0 auto !important;
  min-height: 0 !important;
  height: clamp(320px, 55vh, 820px) !important;
}
[data-testid="stPlotlyChart"] {
  width: 100% !important;
  max-width: 100%;
}

/* Charts scale with the viewport height instead of a fixed pixel height. The
   wrapper is a flex item with flex-basis 0, so the basis is released first -
   otherwise the main-axis size ignores `height` entirely. */
.st-key-fs-chart-comp,
.st-key-fs-chart-poi,
.st-key-fs-chart-crosstab,
.st-key-fs-chart-days,
.st-key-fs-chart-rhythm {
  flex: 0 0 auto !important;
  min-height: 0 !important;
}
.st-key-fs-chart-comp,
.st-key-fs-chart-poi,
.st-key-fs-chart-crosstab,
.st-key-fs-chart-days {
  height: clamp(300px, 40vh, 640px) !important;
}
.st-key-fs-chart-rhythm { height: clamp(320px, 46vh, 700px) !important; }
.stButton > button, .stDownloadButton > button {
  border-radius: var(--fs-pill) !important;
  font-weight: 600;
  font-size: 14px;
}
[data-testid="stBaseButton-primary"] {
  background: var(--fs-ink) !important;
  color: var(--fs-on-ink) !important;
  border: none !important;
}
[data-testid="stBaseButton-secondary"] {
  background: var(--fs-surface) !important;
  color: var(--fs-ink) !important;
  border: 1px solid var(--fs-line-strong) !important;
}
.st-key-fs-rail [data-testid="stBaseButton-secondary"] { border: none !important; }
/* Pills and segmented controls both render as a radiogroup of buttons. */
[data-testid="stButtonGroup"] button { font-size: 13.5px; font-weight: 600; }
[data-testid="stButtonGroup"] button[data-variant="pills"] { border-radius: var(--fs-pill) !important; }
[data-testid="stButtonGroup"] button[aria-pressed="true"],
[data-testid="stButtonGroup"] button[aria-checked="true"],
[data-testid="stButtonGroup"] button[data-selected="true"] {
  background: var(--fs-ink) !important;
  color: var(--fs-on-ink) !important;
  border-color: var(--fs-ink) !important;
}
[data-testid="stButtonGroup"] button[aria-pressed="true"] p,
[data-testid="stButtonGroup"] button[aria-checked="true"] p,
[data-testid="stButtonGroup"] button[data-selected="true"] p {
  color: var(--fs-on-ink) !important;
}
h1, h2, h3, h4, h5 { color: var(--fs-ink); letter-spacing: -0.01em; }
[data-testid="stMarkdownContainer"] p {
  color: var(--fs-ink-2);
  font-size: clamp(0.875rem, 0.82rem + 0.2vw, 1rem);
  line-height: 1.6;
}
[data-testid="stWidgetLabel"] p { color: var(--fs-ink-2); font-size: 13.5px; font-weight: 600; }
a { color: var(--fs-ink); }
:focus-visible { outline: 2px solid var(--fs-ink); outline-offset: 2px; border-radius: 6px; }

/* Responsive: rail becomes a bottom tab bar --------------------------------- */
@media (max-width: 820px) {
  .st-key-fs-rail {
    left: 0;
    right: 0;
    top: auto;
    bottom: 0;
    width: auto;
    height: 66px;
    padding: 6px 10px calc(6px + env(safe-area-inset-bottom, 0px));
    border-right: none;
    border-top: 1px solid var(--fs-line);
    flex-direction: row;
    justify-content: center;
    gap: 4px;
  }
  .st-key-fs-rail [data-testid="stVerticalBlock"] { flex-direction: row; justify-content: space-around; gap: 2px; width: auto; }
  .st-key-fs-rail > [data-testid="stElementContainer"],
  .st-key-fs-rail > [data-testid="stLayoutWrapper"],
  .st-key-fs-rail [data-testid="stLayoutWrapper"],
  .st-key-fs-rail [data-testid="stElementContainer"] { width: auto !important; }
  .st-key-fs-rail > [data-testid="stLayoutWrapper"]:last-child { margin-top: 0 !important; }
  .fs-brand { display: none; }
  .st-key-fs-rail a[data-testid="stPageLink-NavLink"] > span:last-child { display: none; }
  [data-testid="stMainBlockContainer"] {
    padding: 18px 16px calc(84px + env(safe-area-inset-bottom, 0px)) 16px;
  }
  [data-testid="stMainBlockContainer"]:has(.st-key-fs-fullbleed) { padding: 0 !important; }
  .fs-topbar h1 { font-size: 21px; }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition-duration: 1ms !important; animation-duration: 1ms !important; }
}
"""


def inject_theme() -> None:
    """Inject design tokens and shell CSS. Call once per rerun, before page content."""
    st.markdown(
        f"<style>{tokens_block()}{_SHELL_CSS}</style>",
        unsafe_allow_html=True,
    )


def page_header(kicker: str, title: str, subtitle: str) -> None:
    """Render the compact page header used by the secondary pages."""
    st.markdown(
        f"""<div class="fs-topbar"><div>
        <div class="fs-kicker">{kicker}</div>
        <h1>{title}</h1>
        <p>{subtitle}</p>
        </div></div>""",
        unsafe_allow_html=True,
    )


def kpi_strip(items: list[tuple[str, str]], accent_first: bool = False) -> None:
    """Render a row of compact KPI cards (label, value)."""
    cards = "".join(
        f'<div class="fs-kpi{" is-accent" if accent_first and idx == 0 else ""}">'
        f"<span>{label}</span><b>{value}</b></div>"
        for idx, (label, value) in enumerate(items)
    )
    st.markdown(f'<div class="fs-kpis">{cards}</div>', unsafe_allow_html=True)


def section_title(title: str, hint: str = "") -> None:
    """Render a section heading with an optional muted hint on the right."""
    st.markdown(
        f'<div class="fs-section"><h2>{title}</h2><span>{hint}</span></div>',
        unsafe_allow_html=True,
    )


def note(text: str, accent: bool = False) -> None:
    """Render an inline informational note in the token language.

    The body is wrapped in one element: the note is a flex row, so raw text plus
    inline ``<code>`` would otherwise each become a separate column.
    """
    cls = "fs-note is-accent" if accent else "fs-note"
    st.markdown(f'<div class="{cls}"><div>{text}</div></div>', unsafe_allow_html=True)


def render_taxi_caveat(compact: bool = False) -> None:
    """Render the mandatory data-limitation notice."""
    if compact:
        st.caption(
            ":material/local_taxi: **Taxi GPS, not buses:** no fixed stops, timetable "
            "or passenger counts. Cluster names are hypotheses, not ground truth."
        )
    else:
        st.warning(TAXI_CAVEAT, icon=":material/local_taxi:")


def render_jargon_popover() -> None:
    """Render a plain-language glossary popover explaining H3, DBCV, and ARI."""
    with st.popover("Glossary: H3, DBCV, ARI", icon=":material/help:"):
        st.markdown(
            """
            * **H3 (resolution 8):** Uber's hexagonal spatial grid. Each cell covers
              roughly **0.74 km²** (~460 m edge), avoiding arbitrary rectangular grid artifacts.
            * **DBCV (Density-Based Clustering Validation):** Measures cluster quality for
              density-based methods (DBSCAN/HDBSCAN) without assuming spherical shapes
              (`-1` to `+1`; higher is better).
            * **ARI (Adjusted Rand Index):** Measures how consistently two clusterings
              agree across bootstrap resamples (`0` = random, `1` = identical).
            * **Robust z-score:** `(value − median) / (1.4826 × MAD)`. Uses median and MAD
              instead of mean and SD so extreme outliers do not distort the baseline.
            """
        )
