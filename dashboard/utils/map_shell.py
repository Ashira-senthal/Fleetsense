"""Full-bleed dashboard shell: floating cell list, hexagon canvas, detail panel.

One Custom Component v2 renders the whole map screen so the canvas can sit
behind floating cards without fighting Streamlit's flow layout:

* left list panel with pill tabs, compact rows and a single expandable card
* full-bleed greyscale basemap with the H3 hexagons on top
* floating bottom panel with the selected cell's key facts
* floating controls: search, filter popover (colour-by, clusters, flags, export)

All data is precomputed in ``outputs/``; this module never computes clusters.
"""

from __future__ import annotations

import streamlit as st

from utils.theme import tokens_block

_HTML = """
<div class="fs-shell">
  <div id="fs-map" class="fs-map"></div>
  <div class="fs-shade" aria-hidden="true"></div>

  <div class="fs-loading" id="fs-loading"><div class="fs-loading-card">Loading hexagon canvas…</div></div>

  <header class="fs-title">
    <span class="fs-pin" aria-hidden="true">
      <svg viewBox="0 0 24 24"><path d="M12 21s7-6.1 7-11a7 7 0 1 0-14 0c0 4.9 7 11 7 11Z"/><circle cx="12" cy="10" r="2.6"/></svg>
    </span>
    <span class="fs-title-text">
      <h1 id="fs-title-text">Delhi</h1>
      <small id="fs-title-sub">H3 resolution 8 · every analysed hexagon</small>
    </span>
  </header>

  <div class="fs-controls">
    <div class="fs-search" id="fs-search-wrap">
      <button type="button" class="fs-ctrl" id="fs-search-btn" aria-label="Search cells" aria-expanded="false">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
      </button>
      <input id="fs-search" type="search" placeholder="Search cell ID or cluster" aria-label="Search cells" />
    </div>
    <button type="button" class="fs-ctrl" id="fs-filter-btn" aria-label="Filters and legend" aria-expanded="false">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/></svg>
    </button>
    <div class="fs-popover" id="fs-popover" role="dialog" aria-label="Filters and legend"></div>
  </div>

  <div class="fs-kpis" id="fs-kpis" aria-label="Summary statistics"></div>

  <section class="fs-panel" aria-label="Cell list">
    <div class="fs-panel-head">
      <div>
        <h2>Cells</h2>
        <span id="fs-count">—</span>
      </div>
      <div class="fs-menu-wrap">
        <button type="button" class="fs-dots" id="fs-dots" aria-label="Panel options" aria-expanded="false">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="5" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="12" cy="19" r="1.5"/></svg>
        </button>
        <div class="fs-menu" id="fs-menu" role="menu" aria-label="Panel options"></div>
      </div>
    </div>
    <div class="fs-tabs" id="fs-tabs" role="tablist" aria-label="Cell filters"></div>
    <div class="fs-list" id="fs-list" role="list"></div>
  </section>

  <section class="fs-detail" id="fs-detail" aria-label="Selected cell facts" aria-live="polite"></section>
  <div class="fs-toast" id="fs-toast" role="status" aria-live="polite"></div>
</div>
"""

_CSS = (
    tokens_block(":host")
    + tokens_block(".fs-shell")
    + """
/* The component paints inside a shadow root, which does not inherit the host
   page's box model: without this reset every padded card is wider than the
   width tokens declare and the panels collide. */
*, *::before, *::after { box-sizing: border-box; }

.fs-shell {
  position: relative;
  width: 100%;
  height: 100vh;
  min-height: 480px;
  overflow: hidden;
  background: var(--fs-bg);
  color: var(--fs-ink);
  font-family: var(--fs-font);
  font-size: 15px;
  -webkit-font-smoothing: antialiased;
}
.fs-shell button { font-family: inherit; }
.fs-shell :focus-visible { outline: 2px solid var(--fs-ink); outline-offset: 2px; }

/* canvas ------------------------------------------------------------------ */
.fs-map { position: absolute; inset: 0; background: #E9E9E5; }
.fs-map .maplibregl-canvas { filter: grayscale(0.92) contrast(0.92) brightness(1.04); }
.fs-map canvas { outline: none; }
.fs-shade {
  position: absolute; inset: 0; pointer-events: none;
  background: radial-gradient(115% 80% at 64% 34%, rgba(239,239,236,0) 38%, rgba(239,239,236,0.62) 100%);
}
.fs-loading { position: absolute; inset: 0; display: grid; place-items: center; pointer-events: none; z-index: 30; }
.fs-loading-card {
  background: rgba(255,255,255,0.92); border-radius: var(--fs-radius-pill);
  padding: 11px 18px; font-size: 13px; color: var(--fs-ink-2);
  box-shadow: var(--fs-shadow-soft); backdrop-filter: blur(6px);
}
.fs-maplibregl-ctrl-attrib, .maplibregl-ctrl-attrib { font-size: 10px; }

/* map title --------------------------------------------------------------- */
.fs-title {
  position: absolute; z-index: 4; pointer-events: none;
  left: calc(var(--fs-rail-w) + var(--fs-panel-w) + var(--fs-gap) * 2.4);
  top: 20px; display: flex; align-items: flex-start; gap: 10px;
  max-width: min(30vw, 420px);
}
.fs-pin { color: var(--fs-ink); margin-top: 4px; }
.fs-pin svg { width: 30px; height: 30px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linejoin: round; }
.fs-title-text { min-width: 0; }
.fs-title h1 {
  margin: 0; font-size: 31px; line-height: 1.04; font-weight: 700; letter-spacing: -0.035em;
  text-shadow: 0 1px 0 rgba(255,255,255,0.55);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.fs-title small {
  display: block; margin-top: 6px; font-size: 13px; font-weight: 500; color: var(--fs-ink-2);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}

/* floating controls ------------------------------------------------------- */
.fs-controls { position: absolute; right: var(--fs-gap); top: var(--fs-gap); display: flex; gap: 8px; z-index: 8; }
.fs-ctrl {
  width: 46px; height: 46px; border-radius: 50%; border: 0; background: var(--fs-surface);
  box-shadow: var(--fs-shadow-soft); display: grid; place-items: center; cursor: pointer; color: var(--fs-ink);
  transition: transform var(--fs-dur-fast) var(--fs-ease), background var(--fs-dur-fast) var(--fs-ease);
}
.fs-ctrl:hover { transform: translateY(-1px); background: var(--fs-surface-soft); }
.fs-ctrl svg, .fs-dots svg, .fs-icon-btn svg, .fs-link svg {
  width: 19px; height: 19px; fill: none; stroke: currentColor; stroke-width: 1.7;
  stroke-linecap: round; stroke-linejoin: round;
}
.fs-dots svg { width: 18px; height: 18px; }
.fs-search {
  display: flex; align-items: center; background: var(--fs-surface); border-radius: var(--fs-pill);
  box-shadow: var(--fs-shadow-soft); transition: box-shadow var(--fs-dur) var(--fs-ease);
}
.fs-search.is-open { box-shadow: var(--fs-shadow); }
.fs-search input {
  width: 0; opacity: 0; border: 0; background: transparent; font: inherit; font-size: 13.5px;
  padding: 0; color: var(--fs-ink); transition: width var(--fs-dur) var(--fs-ease), opacity var(--fs-dur) var(--fs-ease);
}
.fs-search input::-webkit-search-cancel-button { display: none; }
.fs-search.is-open input { width: 208px; opacity: 1; padding: 0 12px 0 2px; }

/* KPI cards ---------------------------------------------------------------
   Hidden until the canvas is wide enough to hold them beside the map title,
   so the title never runs underneath the cards. */
.fs-kpis { position: absolute; right: var(--fs-gap); top: 74px; display: none; gap: 8px; z-index: 4; }
.fs-kpi {
  background: rgba(255,255,255,0.94); backdrop-filter: blur(8px);
  border-radius: var(--fs-radius-md); padding: 10px 12px; min-width: 104px;
  box-shadow: var(--fs-shadow-soft);
}
.fs-kpi span {
  display: block; font-size: 11px; font-weight: 700; letter-spacing: 0.07em; text-transform: uppercase;
  color: var(--fs-ink-3); margin-bottom: 3px;
}
.fs-kpi b { display: block; font-size: 19px; font-weight: 700; letter-spacing: -0.02em; }
@media (min-width: 1440px) {
  .fs-kpis { display: flex; }
  .fs-title { max-width: min(560px, calc(100vw - var(--fs-rail-w) - var(--fs-panel-w) - 560px)); }
  .fs-title h1 { font-size: 30px; }
}
.fs-kpi.is-accent { background: var(--fs-ink); }
.fs-kpi.is-accent span { color: rgba(255,255,255,0.58); }
.fs-kpi.is-accent b { color: var(--fs-accent); }

/* list panel -------------------------------------------------------------- */
.fs-panel {
  position: absolute; z-index: 6;
  left: calc(var(--fs-rail-w) + var(--fs-gap)); top: var(--fs-gap); bottom: var(--fs-gap);
  width: var(--fs-panel-w); display: flex; flex-direction: column;
  background: var(--fs-surface); border-radius: var(--fs-radius-xl);
  box-shadow: var(--fs-shadow); padding: 16px 14px 8px;
}
.fs-panel-head { flex: 0 0 auto; display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; padding: 2px 4px 0; }
.fs-panel-head h2 { margin: 0; font-size: 19px; font-weight: 700; letter-spacing: -0.02em; }
.fs-panel-head span { font-size: 12.5px; color: var(--fs-ink-3); }
.fs-menu-wrap { position: relative; }
.fs-dots {
  width: 32px; height: 32px; border-radius: 10px; border: 0; background: transparent;
  color: var(--fs-ink-2); display: grid; place-items: center; cursor: pointer;
}
.fs-dots:hover { background: var(--fs-surface-soft); color: var(--fs-ink); }
.fs-menu {
  position: absolute; right: 0; top: 36px; width: 208px; z-index: 24; display: none;
  background: var(--fs-surface); border-radius: var(--fs-radius-md); box-shadow: var(--fs-shadow); padding: 6px;
}
.fs-menu.is-open { display: block; }
.fs-menu button {
  display: flex; align-items: center; gap: 8px; width: 100%; padding: 9px 10px; border: 0;
  border-radius: 10px; background: none; font-size: 13.5px; color: var(--fs-ink); cursor: pointer; text-align: left;
}
.fs-menu button:hover { background: var(--fs-surface-soft); }
.fs-menu button[aria-checked="true"] { font-weight: 700; }
.fs-menu hr { border: none; border-top: 1px solid var(--fs-line); margin: 5px 2px; }

.fs-tabs {
  flex: 0 0 auto;
  display: flex; gap: 4px; margin: 12px 0 8px; padding: 0 2px;
  overflow-x: auto; scrollbar-width: none;
}
.fs-tabs::-webkit-scrollbar { display: none; }
.fs-tab {
  flex: 0 0 auto; border: 0; background: transparent; border-radius: var(--fs-pill); padding: 9px 14px;
  font-size: 13.5px; font-weight: 600; color: var(--fs-ink-2); cursor: pointer;
  transition: background var(--fs-dur-fast) var(--fs-ease), color var(--fs-dur-fast) var(--fs-ease);
}
.fs-tab:hover { color: var(--fs-ink); background: var(--fs-surface-soft); }
.fs-tab[aria-selected="true"] { background: var(--fs-ink); color: var(--fs-on-ink); }
.fs-tab .fs-tab-n { opacity: 0.55; margin-left: 5px; font-weight: 500; }

.fs-list {
  flex: 1 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain;
  padding: 2px 4px 10px 2px; scrollbar-gutter: stable;
}
.fs-list::-webkit-scrollbar { width: 6px; }
.fs-list::-webkit-scrollbar-thumb { background: #DCDBD5; border-radius: 99px; }
.fs-empty { padding: 28px 10px; text-align: center; color: var(--fs-ink-3); font-size: 13.5px; }

.fs-item { list-style: none; }
/* Two-line grid: the title keeps its column, the badge sits opposite it, and
   the metadata line spans the full row so it is not squeezed by the badge. */
.fs-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  column-gap: 10px;
  row-gap: 3px;
  width: 100%;
  padding: 11px 8px; border: 0; border-radius: 14px; background: none; text-align: left; cursor: pointer;
  transition: background var(--fs-dur-fast) var(--fs-ease);
}
.fs-row:hover { background: var(--fs-surface-soft); }
.fs-row-main { flex: 1 1 auto; min-width: 0; }
.fs-row-title {
  grid-column: 1; grid-row: 1;
  display: block; font-size: 15px; font-weight: 650; letter-spacing: -0.012em; color: var(--fs-ink);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%;
}
.fs-row > .fs-chip { grid-column: 2; grid-row: 1; justify-self: end; }
.fs-row-sub {
  grid-column: 1 / -1; grid-row: 2;
  display: block; font-size: 12px; color: var(--fs-ink-3);
  font-family: var(--fs-mono); letter-spacing: -0.01em;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%;
}

.fs-card {
  border: 1px solid var(--fs-line-strong); border-radius: 18px; background: var(--fs-surface);
  padding: 14px 14px 10px; margin: 4px 1px 10px;
  box-shadow: 0 14px 28px -22px rgba(17,17,17,0.55);
  animation: fs-card-in var(--fs-dur) var(--fs-ease);
}
@keyframes fs-card-in { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
.fs-card-head {
  display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; width: 100%;
  border: 0; background: none; padding: 0; text-align: left; cursor: pointer;
}
.fs-card-head .fs-row-main { flex: 1 1 auto; min-width: 0; }
.fs-progress { position: relative; height: 4px; border-radius: var(--fs-pill); background: var(--fs-surface-sunken); margin: 12px 2px 5px; }
.fs-progress > i { position: absolute; left: 0; top: 0; bottom: 0; border-radius: var(--fs-pill); background: var(--fs-accent); }
.fs-progress > u {
  position: absolute; top: 50%; width: 7px; height: 7px; border-radius: 50%; background: var(--fs-ink);
  box-shadow: 0 0 0 2px #fff; transform: translate(-50%, -50%);
}
.fs-progress-cap { display: flex; justify-content: space-between; font-size: 11px; color: var(--fs-ink-3); padding: 0 2px; }
.fs-meta { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; margin: 12px 0 10px; }
.fs-meta span { display: block; font-size: 11.5px; color: var(--fs-ink-3); letter-spacing: 0.01em; }
.fs-meta b { display: block; margin-top: 3px; font-size: 14px; font-weight: 650; color: var(--fs-ink); }
.fs-person { display: flex; align-items: center; gap: 8px; padding: 10px 0 4px; border-top: 1px solid var(--fs-line); margin-top: 8px; }
.fs-avatar {
  width: 32px; height: 32px; border-radius: 50%; display: grid; place-items: center; flex: 0 0 auto;
  font-size: 11.5px; font-weight: 700; color: #fff; box-shadow: 0 0 0 2px #fff, 0 0 0 3px var(--fs-line);
}
.fs-person-text { flex: 1 1 auto; min-width: 0; }
.fs-person-text b { display: block; font-size: 14px; font-weight: 650; }
.fs-person-text span { display: block; font-size: 12px; color: var(--fs-ink-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.fs-icon-btn {
  width: 32px; height: 32px; border-radius: 50%; border: 1px solid var(--fs-line-strong);
  background: var(--fs-surface); color: var(--fs-ink); display: grid; place-items: center; cursor: pointer;
  transition: background var(--fs-dur-fast) var(--fs-ease), color var(--fs-dur-fast) var(--fs-ease);
}
.fs-icon-btn svg { width: 14px; height: 14px; }
.fs-icon-btn:hover { background: var(--fs-ink); color: #fff; border-color: var(--fs-ink); }
.fs-link {
  display: flex; align-items: center; gap: 6px; width: 100%; padding: 9px 0 4px; border: 0;
  background: none; font-size: 12.5px; font-weight: 600; color: var(--fs-ink-2); cursor: pointer;
}
.fs-link:hover { color: var(--fs-ink); }
.fs-link svg { width: 14px; height: 14px; transition: transform var(--fs-dur) var(--fs-ease); }
.fs-link[aria-expanded="true"] svg { transform: rotate(180deg); }
.fs-details { display: grid; gap: 6px; margin: 2px 0 4px; padding-top: 8px; border-top: 1px solid var(--fs-line); }
.fs-details[hidden] { display: none; }
.fs-details > div { display: flex; justify-content: space-between; gap: 10px; font-size: 12.5px; }
.fs-details span { color: var(--fs-ink-3); flex: 0 0 auto; }
.fs-details b { font-weight: 600; text-align: right; word-break: break-word; }

/* chips ------------------------------------------------------------------- */
.fs-chip {
  display: inline-flex; align-items: center; flex: 0 0 auto;
  height: 25px; padding: 0 10px; border-radius: var(--fs-pill);
  font-size: 10.5px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; white-space: nowrap;
}
.fs-chip.is-high { background: var(--fs-accent); color: var(--fs-accent-ink); }
.fs-chip.is-mid { background: var(--fs-lavender); color: var(--fs-lavender-ink); }
.fs-chip.is-low { color: var(--fs-ink-2); box-shadow: inset 0 0 0 1px var(--fs-line-strong); }

/* bottom detail panel ----------------------------------------------------- */
.fs-detail {
  position: absolute; z-index: 6;
  left: calc(var(--fs-rail-w) + var(--fs-panel-w) + var(--fs-gap) * 2);
  right: var(--fs-gap); bottom: var(--fs-gap);
  background: var(--fs-surface); border-radius: var(--fs-radius-xl); box-shadow: var(--fs-shadow);
  padding: 18px 22px 20px;
}
.fs-detail-head { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; row-gap: 10px; }
.fs-detail-id { min-width: 0; }
.fs-detail-id span { display: block; font-size: 11.5px; font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase; color: var(--fs-ink-3); }
.fs-detail-id h2 {
  margin: 2px 0 0; font-size: 19px; font-weight: 700; letter-spacing: -0.02em; font-family: var(--fs-mono);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.fs-detail-head .fs-primary { margin-left: auto; }
.fs-kv { display: grid; grid-template-columns: repeat(auto-fit, minmax(122px, 1fr)); gap: 12px 16px; margin-top: 16px; }
.fs-kv span { display: block; font-size: 11.5px; color: var(--fs-ink-3); margin-bottom: 4px; }
.fs-kv b { display: block; font-size: 14.5px; font-weight: 650; line-height: 1.35; letter-spacing: -0.01em; }
.fs-detail-empty { padding: 8px 0; color: var(--fs-ink-3); font-size: 14px; }
.fs-primary {
  border: 0; border-radius: var(--fs-pill); background: var(--fs-ink); color: var(--fs-on-ink);
  font-size: 13.5px; font-weight: 650; padding: 12px 20px; cursor: pointer;
  transition: transform var(--fs-dur-fast) var(--fs-ease), background var(--fs-dur-fast) var(--fs-ease);
}
.fs-primary:hover { transform: translateY(-1px); background: #000; }
.fs-primary.is-accent { background: var(--fs-accent); color: var(--fs-accent-ink); }

/* popover ----------------------------------------------------------------- */
.fs-popover {
  position: absolute; right: 0; top: 56px; width: 324px; z-index: 26; display: none;
  background: var(--fs-surface); border-radius: var(--fs-radius-lg); box-shadow: var(--fs-shadow);
  padding: 18px; animation: fs-card-in var(--fs-dur) var(--fs-ease);
}
.fs-popover.is-open { display: block; }
.fs-pop-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
.fs-pop-head h3 { margin: 0; font-size: 15.5px; font-weight: 700; }
.fs-pop-head button { border: 0; background: none; cursor: pointer; color: var(--fs-ink-3); font-size: 20px; line-height: 1; padding: 4px; }
.fs-pop-label { margin: 14px 0 7px; font-size: 11.5px; font-weight: 700; letter-spacing: 0.07em; text-transform: uppercase; color: var(--fs-ink-3); }
.fs-seg { display: flex; flex-wrap: wrap; gap: 4px; }
.fs-seg button {
  border: 1px solid var(--fs-line-strong); background: var(--fs-surface); border-radius: var(--fs-pill);
  padding: 7px 12px; font-size: 12.5px; font-weight: 600; color: var(--fs-ink-2); cursor: pointer;
}
.fs-seg button[aria-pressed="true"] { background: var(--fs-ink); border-color: var(--fs-ink); color: #fff; }
.fs-chiprow { display: flex; flex-wrap: wrap; gap: 5px; }
.fs-chiprow button {
  display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--fs-line-strong);
  background: var(--fs-surface); border-radius: var(--fs-pill); padding: 6px 11px; font-size: 12.5px;
  font-weight: 600; color: var(--fs-ink-2); cursor: pointer;
}
.fs-chiprow button[aria-pressed="false"] { opacity: 0.45; }
.fs-chiprow i { width: 8px; height: 8px; border-radius: 50%; display: block; }
.fs-switch { display: flex; align-items: center; gap: 8px; margin: 14px 0 4px; font-size: 13px; cursor: pointer; }
.fs-switch input { accent-color: #111; width: 16px; height: 16px; }
.fs-legend { display: grid; gap: 6px; margin: 12px 0 14px; padding-top: 10px; border-top: 1px solid var(--fs-line); }
.fs-legend div { display: flex; align-items: flex-start; gap: 7px; font-size: 12px; line-height: 1.4; color: var(--fs-ink-2); }
.fs-legend i { width: 9px; height: 9px; border-radius: 50%; flex: 0 0 auto; margin-top: 4px; }
.fs-legend em { color: var(--fs-ink-3); font-style: normal; margin-left: auto; padding-left: 8px; }
.fs-popover .fs-primary { width: 100%; display: inline-flex; align-items: center; justify-content: center; gap: 7px; }
/* The button's icon is stroke-drawn: without these it paints in the default
   fill and disappears against the dark button. */
.fs-primary svg {
  width: 15px; height: 15px; flex: 0 0 auto;
  fill: none; stroke: currentColor; stroke-width: 1.8;
  stroke-linecap: round; stroke-linejoin: round;
}

/* toast ------------------------------------------------------------------- */
.fs-toast {
  position: absolute; left: 50%; bottom: 28px; transform: translate(-50%, 10px); z-index: 40;
  background: var(--fs-ink); color: #fff; border-radius: var(--fs-pill); padding: 10px 17px; font-size: 13.5px;
  opacity: 0; pointer-events: none; transition: opacity var(--fs-dur) var(--fs-ease), transform var(--fs-dur) var(--fs-ease);
}
.fs-toast.is-on { opacity: 1; transform: translate(-50%, 0); }

/* responsive -------------------------------------------------------------- */
@media (max-width: 1439px) {
  .fs-kv { grid-template-columns: repeat(auto-fit, minmax(118px, 1fr)); }
}
@media (max-width: 1240px) {
  .fs-title h1 { font-size: 28px; }
}
/* Below this width the panel narrows and the map title gets an explicit budget
   of the remaining canvas, so it can never slide underneath the floating
   controls or the list panel. */
@media (max-width: 1100px) {
  .fs-panel { width: 360px; }
  .fs-detail { left: calc(var(--fs-rail-w) + 360px + var(--fs-gap) * 2); }
  /* The detail card is only ~420px wide here: drop the duplicate badge, keep
     the facts in at most two rows. */
  .fs-detail-head .fs-chip { display: none; }
  .fs-kv { grid-template-columns: repeat(auto-fit, minmax(104px, 1fr)); }
  /* Four fact columns do not fit a 360px panel: use a 2x2 block instead of
     letting "Mean speed" and "15.0 km/h" each wrap onto two lines. */
  .fs-meta { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px 12px; }
  .fs-title {
    left: calc(var(--fs-rail-w) + 360px + var(--fs-gap) * 2.4);
    max-width: calc(100vw - var(--fs-rail-w) - 360px - var(--fs-gap) * 2.4 - 140px);
    align-items: flex-start;
  }
  /* Wrap rather than clip the cluster name on narrow canvases. */
  .fs-title h1 {
    font-size: 24px; white-space: normal;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
  }
  .fs-title small {
    font-size: 12px; white-space: normal;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
  }
}
@media (max-width: 860px) {
  .fs-shell { height: calc(100vh - 0px); }
  .fs-panel {
    left: 12px; right: 12px; width: auto; top: auto; bottom: 78px; max-height: 58vh;
    border-radius: var(--fs-radius-xl);
    transform: translateY(calc(100% - 104px));
    transition: transform var(--fs-dur-slow) var(--fs-ease);
  }
  .fs-panel.is-open { transform: none; }
  .fs-detail { display: none; }
  .fs-title { left: 14px; top: 12px; max-width: calc(100vw - 148px); }
  .fs-title h1 { font-size: 24px; }
  .fs-pin svg { width: 24px; height: 24px; }
  .fs-title small { font-size: 12px; }
  .fs-controls { top: 12px; right: 12px; }
  .fs-search.is-open input { width: 130px; }
  .fs-popover { width: min(304px, calc(100vw - 32px)); }
}
"""
)

_JS = r"""
const fmt = (n, d) => {
  const v = Number(n);
  if (!Number.isFinite(v)) return "—";
  return v.toLocaleString("en-US", { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
};
const esc = (s) =>
  String(s === null || s === undefined ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

const ICON = {
  chevron: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
  copy: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="3"/><path d="M15 5.5A2.5 2.5 0 0 0 12.5 3H7a4 4 0 0 0-4 4v5.5A2.5 2.5 0 0 0 5.5 15"/></svg>',
  link: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7 0l2-2a5 5 0 0 0-7-7l-1 1"/><path d="M14 11a5 5 0 0 0-7 0l-2 2a5 5 0 0 0 7 7l1-1"/></svg>',
  download: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v10m0 0 4-4m-4 4-4-4"/><path d="M5 19h14"/></svg>',
};

const COLOUR_MODES = [
  ["cluster", "Cluster"],
  ["rhythm", "Rhythm"],
  ["score", "Anomaly"],
  ["visits", "Visits"],
];

const dashSegments = (from, to, count) => {
  const segs = [];
  const n = count || 11;
  for (let i = 0; i < n; i += 1) {
    const t0 = i / n;
    const t1 = t0 + 0.56 / n;
    segs.push({
      path: [
        [from[0] + (to[0] - from[0]) * t0, from[1] + (to[1] - from[1]) * t0],
        [from[0] + (to[0] - from[0]) * t1, from[1] + (to[1] - from[1]) * t1],
      ],
    });
  }
  return segs;
};

const loadScript = (src) =>
  new Promise((resolve, reject) => {
    const existing = document.querySelector(`script[src="${src}"]`);
    if (existing) {
      if (existing.dataset.loaded === "1") { resolve(); return; }
      existing.addEventListener("load", () => resolve(), { once: true });
      existing.addEventListener("error", reject, { once: true });
      return;
    }
    const s = document.createElement("script");
    s.src = src;
    s.async = true;
    s.onload = () => { s.dataset.loaded = "1"; resolve(); };
    s.onerror = reject;
    document.head.appendChild(s);
  });

const ensureLibs = () => {
  if (!window.__fsLibsPromise) {
    window.__fsLibsPromise = (async () => {
      await loadScript("https://unpkg.com/h3-js@3.7.2/dist/h3-js.umd.js");
      await loadScript("https://unpkg.com/maplibre-gl@3.6.2/dist/maplibre-gl.js");
      await loadScript("https://unpkg.com/deck.gl@8.9.35/dist.min.js");
    })();
  }
  return window.__fsLibsPromise;
};

const ensureMapLibreCss = (root) => {
  if (root.querySelector("#fs-maplibre-css")) return;
  const link = document.createElement("link");
  link.id = "fs-maplibre-css";
  link.rel = "stylesheet";
  link.href = "https://unpkg.com/maplibre-gl@3.6.2/dist/maplibre-gl.css";
  root.appendChild(link);
};

export default function (component) {
  const { data, parentElement } = component;
  if (!data || !Array.isArray(data.cells)) return;

  const q = (sel) => parentElement.querySelector(sel);
  const cells = data.cells;
  const byId = new Map(cells.map((c) => [c.id, c]));
  const clusterKeys = Object.keys(data.clusters);

  const el = {
    map: q("#fs-map"), list: q("#fs-list"), tabs: q("#fs-tabs"), count: q("#fs-count"),
    detail: q("#fs-detail"), title: q("#fs-title-text"), sub: q("#fs-title-sub"),
    kpis: q("#fs-kpis"), popover: q("#fs-popover"), menu: q("#fs-menu"), dots: q("#fs-dots"),
    search: q("#fs-search"), searchWrap: q("#fs-search-wrap"), searchBtn: q("#fs-search-btn"),
    filterBtn: q("#fs-filter-btn"), loading: q("#fs-loading"), toast: q("#fs-toast"),
    panel: q(".fs-panel"),
  };

  ensureMapLibreCss(parentElement);

  const state = {
    tab: "all",
    query: "",
    colour: "cluster",
    on: new Set(clusterKeys),
    flaggedOnly: false,
    sort: "flagged",
    selectedId: data.selected && byId.has(data.selected) ? data.selected : (cells[0] ? cells[0].id : null),
    detailsOpen: false,
    hoveredId: null,
    deck: null,
    lastTheme: null,
  };

  /* ---- selection helpers ------------------------------------------------- */
  const matches = (c) => {
    if (!state.on.has(String(c.cluster))) return false;
    if (state.flaggedOnly && !c.flag) return false;
    if (state.tab === "busy" && !c.busy) return false;
    if (state.tab === "flagged" && !c.flag) return false;
    if (state.query) {
      const t = state.query.toLowerCase();
      const hay = `${c.id} ${c.label} ${c.short} ${c.rhythm_name}`.toLowerCase();
      if (!hay.includes(t)) return false;
    }
    return true;
  };

  const visible = () => {
    const arr = cells.filter(matches);
    if (state.sort === "id") arr.sort((a, b) => String(a.id).localeCompare(String(b.id)));
    else if (state.sort === "flagged") arr.sort((a, b) => Number(b.flag) - Number(a.flag) || b.visits - a.visits);
    else arr.sort((a, b) => b.visits - a.visits);
    return arr;
  };

  const chip = (tier) => {
    const map = { 2: ["is-high", "High activity"], 1: ["is-mid", "Steady"], 0: ["is-low", "Quiet"] };
    const [cls, label] = map[tier] || map[0];
    return `<span class="fs-chip ${cls}">${label}</span>`;
  };

  const toast = (msg) => {
    if (!el.toast) return;
    el.toast.textContent = msg;
    el.toast.classList.add("is-on");
    clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(() => el.toast.classList.remove("is-on"), 1800);
  };

  const copyText = async (text, msg) => {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) await navigator.clipboard.writeText(text);
      toast(msg);
    } catch (err) {
      toast("Copy blocked by the browser");
    }
  };

  const shareLink = (id) => {
    const url = new URL(window.location.href);
    url.searchParams.set("cell", id);
    return url.toString();
  };

  // Selection stays inside the shell on purpose: a Streamlit round-trip would
  // remount the canvas (losing camera position) for what is a local UI action.
  const selectCell = (id) => {
    state.selectedId = id;
    state.detailsOpen = false;
    renderAll();
  };

  const clearSelection = () => {
    state.selectedId = null;
    state.detailsOpen = false;
    renderAll();
  };

  /* ---- tabs -------------------------------------------------------------- */
  const TABS = [
    ["all", "All cells"],
    ["busy", "Busiest"],
    ["flagged", "Flagged"],
  ];

  const renderTabs = () => {
    if (!el.tabs) return;
    el.tabs.innerHTML = TABS.map(([key, label]) => {
      const n = cells.filter((c) => {
        if (key === "busy") return c.busy;
        if (key === "flagged") return c.flag;
        return true;
      }).length;
      return `<button type="button" class="fs-tab" role="tab" data-tab="${key}"
        aria-selected="${state.tab === key}" tabindex="${state.tab === key ? 0 : -1}">
        ${label}<span class="fs-tab-n">${fmt(n)}</span></button>`;
    }).join("");
  };

  /* ---- list -------------------------------------------------------------- */
  const rowHtml = (c) => {
    if (c.id !== state.selectedId) {
      return `<li class="fs-item"><button type="button" class="fs-row" data-id="${esc(c.id)}" aria-expanded="false">
        <span class="fs-row-title">${esc(c.short)}</span>${chip(c.tier)}
        <span class="fs-row-sub">${esc(c.id)} · ${fmt(c.visits)} visits${c.flag ? " · flagged" : ""}</span>
      </button></li>`;
    }

    const pct = Math.max(3, Math.min(100, ((Number(c.peak) || 0) / 24) * 100));
    const details = state.detailsOpen;
    return `<li class="fs-item is-open">
      <div class="fs-card">
        <button type="button" class="fs-card-head" data-id="${esc(c.id)}" aria-expanded="true" aria-controls="fs-card-${esc(c.id)}">
          <span class="fs-row-main">
            <span class="fs-row-title">${esc(c.short)}</span>
            <span class="fs-row-sub">${esc(c.id)}</span>
          </span>${chip(c.tier)}
        </button>
        <div class="fs-progress" role="img" aria-label="Peak hour ${esc(c.peak_str)} of the day">
          <i style="width:${pct.toFixed(1)}%"></i><u style="left:${pct.toFixed(1)}%"></u>
        </div>
        <div class="fs-progress-cap"><span>00:00</span><span>Peak ${esc(c.peak_str)}</span><span>24:00</span></div>
        <div class="fs-meta">
          <div><span>Cluster</span><b>C${esc(c.cluster)}</b></div>
          <div><span>Mean speed</span><b>${fmt(c.speed, 1)} km/h</b></div>
          <div><span>Slow steps</span><b>${fmt(c.slow, 0)}%</b></div>
          <div><span>Visits</span><b>${fmt(c.visits)}</b></div>
        </div>
        <div class="fs-person">
          <span class="fs-avatar" style="background:${esc(c.rhythm_hex)}" aria-hidden="true">R${esc(c.rhythm)}</span>
          <span class="fs-person-text">
            <b>Rhythm R${esc(c.rhythm)}</b>
            <span>${esc(c.rhythm_name)}</span>
          </span>
          <button type="button" class="fs-icon-btn" data-act="copy" data-id="${esc(c.id)}" aria-label="Copy H3 cell ID" title="Copy cell ID">${ICON.copy}</button>
          <button type="button" class="fs-icon-btn" data-act="link" data-id="${esc(c.id)}" aria-label="Copy a link to this cell" title="Copy deep link">${ICON.link}</button>
        </div>
        <button type="button" class="fs-link" data-act="details" data-id="${esc(c.id)}" aria-expanded="${details}" aria-controls="fs-card-${esc(c.id)}-details">
          Details &amp; history ${ICON.chevron}
        </button>
        <div class="fs-details" id="fs-card-${esc(c.id)}-details" ${details ? "" : "hidden"}>
          <div><span>Flag</span><b>${esc(c.flag ? c.flag_type : "none")}</b></div>
          <div><span>Spatial z</span><b>${c.z_sp === null || c.z_sp === undefined ? "—" : fmt(c.z_sp, 2)}</b></div>
          <div><span>Temporal z</span><b>${c.z_tmp === null || c.z_tmp === undefined ? "—" : fmt(c.z_tmp, 2)}</b></div>
          <div><span>Distance to cluster centroid</span><b>${fmt(c.dist, 2)}</b></div>
          <div><span>Drivers</span><b>${esc(c.drivers || "—")}</b></div>
        </div>
      </div>
    </li>`;
  };

  const renderList = () => {
    if (!el.list) return;
    const rows = visible();
    if (el.count) {
      const sortLabel = { visits: "by visits", id: "by cell ID", flagged: "flagged first" }[state.sort] || "";
      el.count.textContent = `${fmt(rows.length)} of ${fmt(cells.length)} cells · ${sortLabel}`;
    }
    if (!rows.length) {
      el.list.innerHTML = '<div class="fs-empty">No cells match this filter. Widen the cluster or tab selection.</div>';
      return;
    }
    el.list.innerHTML = rows.map(rowHtml).join("");
  };

  /* ---- bottom panel + title --------------------------------------------- */
  const renderDetail = () => {
    if (!el.detail) return;
    const c = state.selectedId ? byId.get(state.selectedId) : null;
    if (!c) {
      el.detail.innerHTML = `<div class="fs-detail-empty">No cell selected — click a hexagon on the canvas or a row in the list.</div>`;
      return;
    }
    el.detail.innerHTML = `
      <div class="fs-detail-head">
        <div class="fs-detail-id">
          <span>Cell ID</span>
          <h2>#${esc(c.id)}</h2>
        </div>
        ${chip(c.tier)}
        <button type="button" class="fs-primary" data-act="clear">Clear selection</button>
      </div>
      <div class="fs-kv">
        <div><span>Cluster</span><b>C${esc(c.cluster)} · ${esc(c.short)}</b></div>
        <div><span>Rhythm</span><b>R${esc(c.rhythm)}</b></div>
        <div><span>Mean speed</span><b>${fmt(c.speed, 1)} km/h</b></div>
        <div><span>Slow steps</span><b>${fmt(c.slow, 0)}%</b></div>
        <div><span>Visits (sample)</span><b>${fmt(c.visits)}</b></div>
        <div><span>Peak hour</span><b>${esc(c.peak_str)}</b></div>
      </div>`;
  };

  const renderTitle = () => {
    const c = state.selectedId ? byId.get(state.selectedId) : null;
    if (el.title) el.title.textContent = c ? c.short : data.city;
    if (el.sub) {
      el.sub.textContent = c
        ? `Cell ${c.id} · ${fmt(c.visits)} visits · peak ${c.peak_str}`
        : `H3 resolution 8 · ${fmt(cells.length)} analysed hexagons`;
    }
  };

  /* ---- KPI cards --------------------------------------------------------- */
  const renderKpis = () => {
    if (!el.kpis) return;
    el.kpis.innerHTML = (data.kpis || [])
      .map(
        (k, i) =>
          `<div class="fs-kpi${i === 0 ? " is-accent" : ""}"><span>${esc(k.label)}</span><b>${esc(k.value)}</b></div>`
      )
      .join("");
  };

  /* ---- popover (filters + legend) --------------------------------------- */
  const renderPopover = () => {
    if (!el.popover) return;
    const segs = COLOUR_MODES.map(
      ([key, label]) =>
        `<button type="button" data-colour="${key}" aria-pressed="${state.colour === key}">${label}</button>`
    ).join("");

    const chips = clusterKeys
      .map((key) => {
        const meta = data.clusters[key];
        return `<button type="button" data-cluster="${esc(key)}" aria-pressed="${state.on.has(key)}">
          <i style="background:${esc(meta.hex)}"></i>C${esc(key)}</button>`;
      })
      .join("");

    let legend = "";
    if (state.colour === "cluster" || state.colour === "rhythm") {
      const source = state.colour === "cluster" ? data.clusters : data.rhythms;
      legend = Object.keys(source)
        .map((key) => {
          const meta = source[key];
          const n = cells.filter((c) => String(c[state.colour === "cluster" ? "cluster" : "rhythm"]) === key).length;
          return `<div><i style="background:${esc(meta.hex)}"></i>${esc(meta.label)}<em>${fmt(n)}</em></div>`;
        })
        .join("");
    } else {
      legend = `<div><i style="background:linear-gradient(90deg,#440154,#31b678,#fde725)"></i>
        ${state.colour === "score" ? "Anomaly score (low → high)" : "Visits, log scale (low → high)"}</div>`;
    }

    el.popover.innerHTML = `
      <div class="fs-pop-head"><h3>Filters &amp; legend</h3>
        <button type="button" data-act="close-pop" aria-label="Close filters">×</button></div>
      <p class="fs-pop-label">Colour hexagons by</p>
      <div class="fs-seg" role="group" aria-label="Colour hexagons by">${segs}</div>
      <p class="fs-pop-label">Behaviour clusters</p>
      <div class="fs-chiprow" role="group" aria-label="Behaviour clusters">${chips}</div>
      <label class="fs-switch">
        <input type="checkbox" data-act="flagged" ${state.flaggedOnly ? "checked" : ""} />
        <span>Show flagged cells only</span>
      </label>
      <div class="fs-legend">${legend}</div>
      <button type="button" class="fs-primary" data-act="export">${ICON.download} Export filtered cells (CSV)</button>`;
  };

  const renderMenu = () => {
    if (!el.menu) return;
    el.menu.innerHTML = `
      <button type="button" role="menuitemradio" aria-checked="${state.sort === "flagged"}" data-sort="flagged">Flagged first</button>
      <button type="button" role="menuitemradio" aria-checked="${state.sort === "visits"}" data-sort="visits">Sort by visits</button>
      <button type="button" role="menuitemradio" aria-checked="${state.sort === "id"}" data-sort="id">Sort by cell ID</button>
      <hr />
      <button type="button" role="menuitem" data-act="export">Export filtered cells (CSV)</button>
      <button type="button" role="menuitem" data-act="clear">Clear selection</button>`;
  };

  /* ---- CSV export -------------------------------------------------------- */
  const exportCsv = () => {
    const cols = [
      "h3_cell", "cluster", "cluster_name", "rhythm_cluster", "rhythm_name", "anomaly_type",
      "is_anomaly", "anomaly_z_spatial", "anomaly_z_temporal", "drivers", "lat_centroid",
      "lon_centroid", "peak_hour", "speed_mean", "slow_share", "n_visits",
    ];
    const rows = visible().map((c) => [
      c.id, c.cluster, c.label, c.rhythm, c.rhythm_name, c.flag_type || "", c.flag ? "True" : "False",
      c.z_sp === null || c.z_sp === undefined ? "" : c.z_sp,
      c.z_tmp === null || c.z_tmp === undefined ? "" : c.z_tmp,
      c.drivers || "", c.lat, c.lon, c.peak, c.speed, c.slow, c.visits,
    ]);
    const quote = (v) => `"${String(v).replace(/"/g, '""')}"`;
    const csv = [cols.join(","), ...rows.map((r) => r.map(quote).join(","))].join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = "fleetsense_filtered_cells.csv";
    a.rel = "noopener";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
    toast(`${fmt(rows.length)} cells exported`);
  };

  /* ---- deck.gl canvas ---------------------------------------------------- */
  const hexLayers = () => {
    const vis = visible();
    const highlight = state.hoveredId || state.selectedId;
    const layers = [
      new window.deck.H3HexagonLayer({
        id: "fs-hexagons",
        data: vis,
        pickable: true,
        extruded: false,
        stroked: true,
        filled: true,
        getHexagon: (d) => d.id,
        getFillColor: (d) => d.colors[state.colour] || d.colors.cluster,
        getLineColor: (d) => (d.id === highlight ? [17, 17, 17, 235] : [255, 255, 255, 40]),
        getLineWidth: (d) => (d.id === highlight ? 2.5 : 0.6),
        lineWidthUnits: "pixels",
        opacity: 0.8,
        updateTriggers: {
          getFillColor: [state.colour],
          getLineColor: [highlight],
          getLineWidth: [highlight],
        },
        onHover: (info) => {
          const id = info && info.object ? info.object.id : null;
          if (id !== state.hoveredId) {
            state.hoveredId = id;
            if (state.deck) state.deck.setProps({ layers: hexLayers() });
          }
        },
        onClick: (info) => {
          if (info && info.object) selectCell(info.object.id);
        },
      }),
    ];

    const sel = state.selectedId ? byId.get(state.selectedId) : null;
    const clusterMeta = sel ? data.clusters[String(sel.cluster)] : null;
    if (sel && clusterMeta) {
      layers.push(
        new window.deck.PathLayer({
          id: "fs-route-solid",
          data: [{ path: [[data.core.lon, data.core.lat], [clusterMeta.lon, clusterMeta.lat]] }],
          getPath: (d) => d.path,
          getColor: [17, 17, 17, 220],
          getWidth: 2.6,
          widthUnits: "pixels",
          capRounded: true,
          jointRounded: true,
          pickable: false,
        }),
        new window.deck.PathLayer({
          id: "fs-route-dash",
          data: dashSegments([clusterMeta.lon, clusterMeta.lat], [sel.lon, sel.lat]),
          getPath: (d) => d.path,
          getColor: [17, 17, 17, 205],
          getWidth: 2.2,
          widthUnits: "pixels",
          pickable: false,
        }),
        new window.deck.ScatterplotLayer({
          id: "fs-nodes",
          data: [
            { pos: [clusterMeta.lon, clusterMeta.lat], kind: "cluster" },
            { pos: [sel.lon, sel.lat], kind: "cell" },
          ],
          getPosition: (d) => d.pos,
          radiusUnits: "pixels",
          getRadius: (d) => (d.kind === "cell" ? 7 : 4.5),
          getFillColor: (d) => (d.kind === "cell" ? [17, 17, 17, 255] : [255, 255, 255, 255]),
          getLineColor: [17, 17, 17, 255],
          stroked: true,
          lineWidthUnits: "pixels",
          getLineWidth: (d) => (d.kind === "cell" ? 3 : 2),
          pickable: false,
        })
      );
    }
    return layers;
  };

  const refreshLayers = () => {
    if (state.deck) state.deck.setProps({ layers: hexLayers() });
  };

  const mountDeck = () => {
    if (!el.map) return;
    const mapStyle = data.is_dark
      ? "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"
      : "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json";

    if (state.deck && state.lastTheme === data.is_dark) {
      refreshLayers();
      return;
    }
    if (state.deck) {
      state.deck.finalize();
      state.deck = null;
    }
    state.lastTheme = data.is_dark;
    state.deck = new window.deck.DeckGL({
      container: el.map,
      map: window.maplibregl,
      mapStyle,
      initialViewState: {
        longitude: data.view.lon,
        latitude: data.view.lat,
        zoom: data.view.zoom,
        pitch: 0,
        bearing: 0,
      },
      controller: { dragRotate: false, touchRotate: false },
      getTooltip: (info) => {
        const o = info && info.object;
        if (!o || !o.id) return null;
        return {
          text: `${o.short}\n${o.id}\n${fmt(o.speed, 1)} km/h · ${fmt(o.visits)} visits`,
          style: {
            backgroundColor: "#111",
            color: "#fff",
            fontSize: "11.5px",
            lineHeight: "1.5",
            borderRadius: "10px",
            padding: "8px 10px",
            fontFamily: "Inter, system-ui, sans-serif",
            boxShadow: "0 12px 30px -12px rgba(0,0,0,.5)",
          },
        };
      },
      layers: hexLayers(),
    });
  };

  /* ---- render ------------------------------------------------------------ */
  const renderAll = () => {
    renderTabs();
    renderList();
    renderDetail();
    renderTitle();
    renderKpis();
    renderPopover();
    renderMenu();
    refreshLayers();
  };

  /* ---- events ------------------------------------------------------------ */
  if (el.list) {
    el.list.addEventListener("click", (event) => {
      const btn = event.target.closest("[data-id]");
      if (!btn) return;
      const id = btn.getAttribute("data-id");
      const act = btn.getAttribute("data-act");
      if (act === "copy") { copyText(id, "Cell ID copied"); return; }
      if (act === "link") { copyText(shareLink(id), "Link copied"); return; }
      if (act === "details") {
        state.detailsOpen = !state.detailsOpen;
        renderList();
        return;
      }
      if (id && id !== state.selectedId) selectCell(id);
    });
    el.list.addEventListener("keydown", (event) => {
      if (event.key !== "Escape") return;
      if (state.selectedId) clearSelection();
    });
  }

  if (el.tabs) {
    el.tabs.addEventListener("click", (event) => {
      const btn = event.target.closest("[data-tab]");
      if (!btn) return;
      state.tab = btn.getAttribute("data-tab");
      renderAll();
    });
    el.tabs.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      const order = TABS.map((t) => t[0]);
      const idx = order.indexOf(state.tab);
      const next = order[(idx + (event.key === "ArrowRight" ? 1 : order.length - 1)) % order.length];
      state.tab = next;
      renderAll();
      const btn = el.tabs.querySelector(`[data-tab="${next}"]`);
      if (btn) btn.focus();
    });
  }

  if (el.detail) {
    el.detail.addEventListener("click", (event) => {
      const btn = event.target.closest("[data-act]");
      if (!btn) return;
      if (btn.getAttribute("data-act") === "clear") clearSelection();
    });
  }

  if (el.searchBtn && el.searchWrap && el.search) {
    el.searchBtn.addEventListener("click", () => {
      const open = el.searchWrap.classList.toggle("is-open");
      el.searchBtn.setAttribute("aria-expanded", String(open));
      if (open) el.search.focus();
      else el.search.blur();
    });
    let timer = null;
    el.search.addEventListener("input", (event) => {
      const value = event.target.value;
      clearTimeout(timer);
      timer = setTimeout(() => {
        state.query = value.trim();
        renderList();
        refreshLayers();
      }, 130);
    });
    el.search.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        el.search.value = "";
        state.query = "";
        el.searchWrap.classList.remove("is-open");
        renderList();
        refreshLayers();
      }
    });
  }

  if (el.filterBtn && el.popover) {
    el.filterBtn.addEventListener("click", () => {
      const open = el.popover.classList.toggle("is-open");
      el.filterBtn.setAttribute("aria-expanded", String(open));
      if (el.menu) el.menu.classList.remove("is-open");
    });
    el.popover.addEventListener("click", (event) => {
      const colourBtn = event.target.closest("[data-colour]");
      if (colourBtn) {
        state.colour = colourBtn.getAttribute("data-colour");
        renderPopover();
        refreshLayers();
        return;
      }
      const clusterBtn = event.target.closest("[data-cluster]");
      if (clusterBtn) {
        const key = clusterBtn.getAttribute("data-cluster");
        if (state.on.has(key)) state.on.delete(key);
        else state.on.add(key);
        renderAll();
        return;
      }
      const actBtn = event.target.closest("[data-act]");
      if (!actBtn) return;
      const act = actBtn.getAttribute("data-act");
      if (act === "close-pop") {
        el.popover.classList.remove("is-open");
        el.filterBtn.setAttribute("aria-expanded", "false");
      } else if (act === "export") {
        exportCsv();
      }
    });
    el.popover.addEventListener("change", (event) => {
      if (event.target.getAttribute("data-act") === "flagged") {
        state.flaggedOnly = event.target.checked;
        renderAll();
      }
    });
  }

  if (el.dots && el.menu) {
    el.dots.addEventListener("click", () => {
      const open = el.menu.classList.toggle("is-open");
      el.dots.setAttribute("aria-expanded", String(open));
      if (el.popover) el.popover.classList.remove("is-open");
    });
    el.menu.addEventListener("click", (event) => {
      const sortBtn = event.target.closest("[data-sort]");
      if (sortBtn) {
        state.sort = sortBtn.getAttribute("data-sort");
        el.menu.classList.remove("is-open");
        renderAll();
        return;
      }
      const actBtn = event.target.closest("[data-act]");
      if (!actBtn) return;
      const act = actBtn.getAttribute("data-act");
      el.menu.classList.remove("is-open");
      if (act === "export") exportCsv();
      if (act === "clear") clearSelection();
    });
  }

  // Outside clicks are handled inside the component root: a document-level
  // listener would see the retargeted shadow host and close the popover at once.
  const closePopover = () => {
    if (el.popover) el.popover.classList.remove("is-open");
    if (el.filterBtn) el.filterBtn.setAttribute("aria-expanded", "false");
  };

  parentElement.addEventListener("click", (event) => {
    if (el.menu && !event.target.closest(".fs-menu-wrap")) el.menu.classList.remove("is-open");
    if (!el.popover) return;
    // composedPath() still contains the popover even after an inner re-render
    // detached the clicked button, which is what keeps filter clicks from closing it.
    const path = typeof event.composedPath === "function" ? event.composedPath() : [];
    const inside = path.includes(el.popover) || el.popover.contains(event.target);
    if (!inside && !event.target.closest("#fs-filter-btn")) closePopover();
  });

  parentElement.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    closePopover();
    if (el.menu) el.menu.classList.remove("is-open");
  });

  if (el.panel) {
    el.panel.addEventListener("click", (event) => {
      if (window.matchMedia("(max-width: 860px)").matches && event.target.closest(".fs-panel-head")) {
        el.panel.classList.toggle("is-open");
      }
    });
  }

  /* ---- boot -------------------------------------------------------------- */
  renderAll();

  ensureLibs()
    .then(() => {
      if (el.loading) el.loading.style.display = "none";
      mountDeck();
    })
    .catch((err) => {
      if (el.loading) el.loading.textContent = `Could not load the hexagon canvas: ${err && err.message ? err.message : err}`;
    });
}
"""

_MAP_SHELL = st.components.v2.component(
    "fleetsense_map_shell",
    html=_HTML,
    css=_CSS,
    js=_JS,
)


def render_map_shell(
    *,
    cells: list[dict],
    clusters: dict[str, dict],
    rhythms: dict[str, dict],
    core: dict,
    view: dict,
    city: str,
    kpis: list[dict],
    selected_h3_cell: str | None,
    is_dark: bool,
    key: str = "fleetsense_map_shell",
) -> None:
    """Render the full-viewport cell explorer (list panel, canvas, detail panel).

    ``selected_h3_cell`` is the inbound selection channel (deep link or another
    page's hand-off); the shell keeps subsequent selection changes local so the
    canvas is never remounted mid-interaction.
    """
    return _MAP_SHELL(
        data={
            "cells": cells,
            "clusters": clusters,
            "rhythms": rhythms,
            "core": core,
            "view": view,
            "city": city,
            "kpis": kpis,
            "selected": selected_h3_cell,
            "is_dark": is_dark,
        },
        key=key,
        width="stretch",
    )
