"""Generate professional IEEE-style Two-Column Word document (.docx) with embedded figures."""

from pathlib import Path
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=60, bottom=60, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def create_ieee_table(doc, title, headers, data, col_widths=None):
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(8)
    p_title.paragraph_format.space_after = Pt(3)
    p_title.paragraph_format.keep_with_next = True
    r_t = p_title.add_run(title)
    r_t.font.name = "Times New Roman"
    r_t.font.size = Pt(8.5)
    r_t.font.bold = True

    table = doc.add_table(rows=len(data) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # Top border / Header styling
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = h
        set_cell_background(cell, "EAEAEA")
        set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.font.bold = True
            run.font.name = "Times New Roman"
            run.font.size = Pt(8)

    # Data Rows
    for row_idx, row_data in enumerate(data):
        row_cells = table.rows[row_idx + 1].cells
        for col_idx, cell_value in enumerate(row_data):
            row_cells[col_idx].text = str(cell_value)
            set_cell_margins(row_cells[col_idx], top=45, bottom=45, left=70, right=70)
            p = row_cells[col_idx].paragraphs[0]
            if col_idx == 0 or len(str(cell_value)) > 18:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(8)

    if col_widths and len(col_widths) == len(headers):
        for row in table.rows:
            for idx, width in enumerate(col_widths):
                row.cells[idx].width = Inches(width)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(2)
    p_sp.paragraph_format.space_after = Pt(4)

def add_ieee_figure(doc, img_path, caption, width_in_inches=3.25):
    """Embed an IEEE-formatted figure with standardized label and caption."""
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Inches(width_in_inches))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.left_indent = Inches(0.08)
    p_cap.paragraph_format.right_indent = Inches(0.08)
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(8)

    # IEEE Format: "Fig. 1. Caption text..."
    parts = caption.split(".", 1)
    if len(parts) == 2 and parts[0].startswith("Fig"):
        r_fig = p_cap.add_run(parts[0] + ".")
        r_fig.font.name = "Times New Roman"
        r_fig.font.size = Pt(8)
        r_fig.font.bold = True
        r_text = p_cap.add_run(parts[1])
        r_text.font.name = "Times New Roman"
        r_text.font.size = Pt(8)
    else:
        r_text = p_cap.add_run(caption)
        r_text.font.name = "Times New Roman"
        r_text.font.size = Pt(8)

def set_section_columns(section, num_cols=2, col_space_inches=0.22):
    sectPr = section._sectPr
    cols = sectPr.xpath('./w:cols')
    if cols:
        col = cols[0]
    else:
        col = OxmlElement('w:cols')
        sectPr.append(col)
    col.set(qn('w:num'), str(num_cols))
    col.set(qn('w:space'), str(int(col_space_inches * 1440)))

def add_heading_ieee(doc, text, level=1):
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    h.paragraph_format.space_after = Pt(3)
    h.paragraph_format.keep_with_next = True
    r = h.add_run(text)
    r.font.name = "Times New Roman"
    r.font.bold = True
    if level == 1:
        r.font.size = Pt(10)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        r.font.size = Pt(9.5)
        h.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return h

def generate_ieee_docx():
    doc = Document()

    # Section 1: Title & Authors (Single Column)
    sec_title = doc.sections[0]
    sec_title.top_margin = Inches(0.75)
    sec_title.bottom_margin = Inches(0.75)
    sec_title.left_margin = Inches(0.7)
    sec_title.right_margin = Inches(0.7)

    # Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(6)
    r_t = p_title.add_run("FleetSense: Unsupervised Discovery of Urban Mobility Regimes and Corridor Dynamics from Public Transit Schedules")
    r_t.font.name = "Times New Roman"
    r_t.font.size = Pt(20)
    r_t.font.bold = True

    # Authors
    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_after = Pt(2)
    r_a = p_auth.add_run("SK IRFAN (12412740), Vivekanand Sinku (12417625), Ashin Unni (12409733)")
    r_a.font.name = "Times New Roman"
    r_a.font.size = Pt(11)
    r_a.font.bold = True

    p_affil = doc.add_paragraph()
    p_affil.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_affil.paragraph_format.space_after = Pt(12)
    r_af = p_affil.add_run(
        "Department of Computer Science and Engineering, Lovely Professional University, Punjab, India\n"
        "Course: INT396 (Unsupervised Learning) | Faculty Supervisor: Ramanjeet Kaur Dhaliwal"
    )
    r_af.font.name = "Times New Roman"
    r_af.font.size = Pt(9.5)
    r_af.font.italic = True

    # Abstract & Index Terms in 1-column header box
    p_abs = doc.add_paragraph()
    p_abs.paragraph_format.left_indent = Inches(0.2)
    p_abs.paragraph_format.right_indent = Inches(0.2)
    p_abs.paragraph_format.space_after = Pt(4)
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r_ah = p_abs.add_run("Abstract—")
    r_ah.font.name = "Times New Roman"
    r_ah.font.size = Pt(9)
    r_ah.font.bold = True
    r_at = p_abs.add_run(
        "Metropolitan public transit systems generate voluminous spatiotemporal itineraries, yet raw trajectory records lack operational "
        "annotations distinguishing trunk transit corridors, secondary branches, and temporal schedule regimes. This paper presents FleetSense, "
        "an end-to-end unsupervised learning pipeline designed to discover structural mobility regimes, network hierarchies, and anomalous urban pockets "
        "without ground-truth labels. Tested on the Delhi Bus Transit corpus across the National Capital Region (NCR), 1,202,552 trajectory points from "
        "30,000 systematically sampled trips were spatially indexed into 1,155 Uber H3 resolution-8 hexagonal partitions (~0.74 km²). Fourteen standardized "
        "behavioural features capturing intensity, stop-and-go volatility (speed coefficient of variation), dwell, and diurnal trigonometric cycles were "
        "dimensionally reduced via Principal Component Analysis (top five components explaining 85.5% variance). Six unsupervised algorithms spanning partitioning, "
        "density, hierarchical, and time-series domains were benchmarked. K-Means (k=4) in PC space was selected as the operational champion, securing 100% "
        "network coverage, high bootstrap stability (Adjusted Rand Index 0.850 ± 0.132), low Davies–Bouldin index (0.658), and the highest Calinski–Harabasz ratio "
        "(2,745.15), outperforming HDBSCAN which discarded 21.3% of cells as noise. External enrichment via OpenStreetMap (OSM) points of interest contextualized "
        "the four behavioural clusters. Cross-tabulation against an independent Dynamic Time Warping (DTW) clustering of 168-hour weekly profiles demonstrated that "
        "identical mean speeds (15.0 km/h) reflect orthogonal temporal schedules. Statistical anomaly detectors isolated 39 outlier cells (z >= 2.0) with explicit "
        "driver features. All artifacts are governed by a formal 13-file schema contract and an interactive Deck.gl Streamlit dashboard."
    )
    r_at.font.name = "Times New Roman"
    r_at.font.size = Pt(9)

    p_idx = doc.add_paragraph()
    p_idx.paragraph_format.left_indent = Inches(0.2)
    p_idx.paragraph_format.right_indent = Inches(0.2)
    p_idx.paragraph_format.space_after = Pt(14)
    r_ih = p_idx.add_run("Index Terms—")
    r_ih.font.name = "Times New Roman"
    r_ih.font.size = Pt(9)
    r_ih.font.bold = True
    r_it = p_idx.add_run("Unsupervised learning, urban mobility, transit clustering, K-Means, H3 hexagonal indexing, Dynamic Time Warping, anomaly detection, PCA.")
    r_it.font.name = "Times New Roman"
    r_it.font.size = Pt(9)
    r_it.font.bold = True

    # Section 2: Two-Column IEEE Body
    sec_body = doc.add_section()
    set_section_columns(sec_body, num_cols=2, col_space_inches=0.22)
    sec_body.top_margin = Inches(0.75)
    sec_body.bottom_margin = Inches(0.75)
    sec_body.left_margin = Inches(0.7)
    sec_body.right_margin = Inches(0.7)

    def add_p(text, space_after=4):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.05
        run = p.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(9.5)
        return p

    # --- SECTION I ---
    add_heading_ieee(doc, "I. INTRODUCTION", level=1)
    add_p(
        "Urban transit authorities face critical challenges in monitoring network utilization, locating bottlenecks, and identifying regional disparities "
        "in transit supply across metropolitan regions [1]. While computerized Automated Vehicle Location (AVL) and General Transit Feed Specification (GTFS) "
        "systems record vast sequences of stop-to-stop itineraries, these data arrive without semantic annotations describing corridor hierarchy (e.g., 'trunk civic corridor' "
        "versus 'outer radial connector'). Supervised classification cannot resolve this challenge because manual spatial labels do not exist at scale."
    )
    add_p(
        "Unsupervised machine learning provides the rigorous mathematical framework required to discover natural groupings directly from spatial geometry, velocity distributions, "
        "and temporal periodicity [2]. This study introduces FleetSense, an unsupervised framework that processes raw public bus schedule trajectories across Delhi NCR to extract "
        "structural urban mobility patterns. The primary contributions of this work are:"
    )
    add_p(
        "1) Formulation of an automated multi-pass cleaning pipeline enforcing velocity caps (100 km/h) and jump corroboration.\n"
        "2) Engineering of fourteen cell-level behavioural features using Uber H3 hexagonal discrete global grid systems (res-8, ~0.74 km²), combined with cyclic trigonometric diurnal hour encodings.\n"
        "3) Dimensionality reduction via Principal Component Analysis (PCA) retaining 85.5% cumulative variance, and rigorous multi-algorithm benchmarking across K-Means, Ward, GMM, Spatial DBSCAN, HDBSCAN, and TimeSeries K-Means with Dynamic Time Warping (DTW).\n"
        "4) Bootstrap resampling validation (N=10 resamples) proving structural stability using the Adjusted Rand Index (ARI).\n"
        "5) Grounding cluster interpretations with OpenStreetMap (OSM) points of interest (POIs) and orthogonal weekly rhythm cross-tabulation.\n"
        "6) Deployment of an anomaly detection engine and production-grade Streamlit web application governed by a strict schema contract."
    )

    # --- SECTION II ---
    add_heading_ieee(doc, "II. DATA AND PROVENANCE", level=1)
    add_heading_ieee(doc, "A. Delhi Transit Corpus", level=2)
    add_p(
        "The primary data source is the Delhi Bus Transit Data (Enhanced for ML) compiled from public General Transit Feed Specification (GTFS) records published by "
        "the Delhi Integrated Multi-Modal Transit System (DIMTS) and Delhi Transport Corporation (DTC) across Delhi NCR [1]. The raw corpus comprises full_bus_schedule.csv (800.8 MB). "
        "A deterministic sample of N = 30,000 trips was drawn via systematic sampling (random_state = 42). Cleaning produced 1,202,552 valid stop-to-stop coordinate records, "
        "spatially aggregated into 1,155 Uber H3 resolution-8 hexagonal partitions having >= 5 distinct trip visits."
    )
    add_heading_ieee(doc, "B. Operational Boundary and Scope", level=2)
    add_p(
        "The data represent scheduled public bus transit timetables, not real-time GPS probe feeds. Speeds and dwell reflect scheduled stop-to-stop transit runtimes and road segment "
        "allocations rather than unpredicted live incident delays or passenger boarding numbers."
    )

    # --- SECTION III ---
    add_heading_ieee(doc, "III. METHODOLOGY", level=1)
    add_heading_ieee(doc, "A. Physical Cleaning and Bounding", level=2)
    add_p(
        "Transit coordinates frequently exhibit transmission dropouts, coordinate inversions, and unnatural velocity spikes. Three deterministic cleaning constraints were enforced:\n"
        "1) Velocity Bound: Segments between consecutive pings exceeding 100 km/h were eliminated as physically implausible for heavy urban transit buses in city traffic.\n"
        "2) Spatial Envelope: Coordinates were bounded within latitudes 28.3667°N - 28.9219°N and longitudes 76.7928°E - 77.4646°E with a 0.05° safety margin.\n"
        "3) Corroborated Jump Rule: A coordinate was dropped as an artifact only if both its incoming and outgoing displacement vectors exceeded physical velocity thresholds, preserving genuine short stops."
    )

    add_heading_ieee(doc, "B. Feature Engineering and Cyclic Encodings", level=2)
    add_p(
        "Each H3 cell i was described by fourteen standardized features:\n"
        "• Intensity Metrics: Total visits (log1p transformed), unique transit vehicles (log1p transformed), and aggregate pings.\n"
        "• Velocity Characteristics: Mean speed (km/h), 95th percentile speed, speed coefficient of variation (CV = σ / μ, measuring stop-and-go volatility), and slow-step share (< 12 km/h).\n"
        "• Dwell Intensity: Cumulative seconds spent below 5 km/h per visit.\n"
        "• Temporal Regimes: Share of visits occurring in Night (22:00–06:00), Morning Peak (07:00–09:00), Evening Peak (17:00–19:00), and Weekend windows.\n"
        "• Trigonometric Diurnal Encodings: Diurnal arrival hours h in [0, 23] were projected into cyclic Euclidean space: hour_sin = sin(2πh/24), hour_cos = cos(2πh/24).\n"
        "All features were standardized (μ = 0, σ = 1). A complementary 1,155 × 168 hourly matrix was constructed across all hours of the week."
    )

    add_heading_ieee(doc, "C. Dimensionality Reduction", level=2)
    add_p(
        "Due to multicollinearity (r=0.97 between visits and vehicles; r=0.95 between slow share and speed CV), PCA was applied. Five orthogonal components captured 85.5% cumulative variance: "
        "PC1 encodes total corridor volume, PC2 captures speed versus dwell, PC3 reflects weekend/night allocations, and PC4–PC5 encode diurnal peak asymmetry (Fig. 1)."
    )

    # FIGURE 1: PCA Scree & Cumulative Variance
    fig1_path = Path("Fleetsense/outputs/figures/pca_variance.png")
    if fig1_path.exists():
        add_ieee_figure(
            doc,
            fig1_path,
            "Fig. 1. Principal Component Analysis (PCA) scree plot showing individual and cumulative explained variance across 14 standardized features. The elbow at PC1–PC5 accounts for 85.5% cumulative variance."
        )

    add_heading_ieee(doc, "D. Multi-Algorithm Benchmarking Suite", level=2)
    add_p(
        "Six clustering algorithms were executed on their designated metric spaces: K-Means (PC space) [2], Ward Hierarchical (PC space), Gaussian Mixture Models (EM soft probability) [2], "
        "Spatial DBSCAN (Haversine km distance) [3], HDBSCAN (mutual reachability distance) [4], and TS-K-Means (DTW on 168-hour profiles) [9]. Stability was evaluated via 10-fold non-parametric "
        "bootstrap resampling (80% subsampling without replacement), measuring the Adjusted Rand Index (ARI) against full-sample partitions [8]."
    )

    # --- SECTION IV ---
    add_heading_ieee(doc, "IV. EXPERIMENTAL RESULTS AND DISCUSSION", level=1)
    add_heading_ieee(doc, "A. Algorithm Comparison and Model Selection", level=2)
    add_p(
        "Table I and Fig. 2 summarize benchmark metrics computed by src/evaluate.py. K-Means (k=4) on PC1–PC5 emerged as the definitive champion. "
        "K-Means delivered complete 100% network coverage across all 1,155 cells, led on Calinski–Harabasz variance separation (2,745.15), and achieved strong bootstrap stability (ARI = 0.850 ± 0.132). "
        "While HDBSCAN produced a higher raw silhouette (0.513), it achieved this artificially by discarding 21.3% of the transit network as unclustered noise. Spatial DBSCAN recovered purely localized spatial blobs while ignoring behavioural feature spaces."
    )

    tbl_b_h = ["Algorithm", "Space", "k", "Cov.", "Silh.", "DB (↓)", "CH (↑)", "ARI (±SD)"]
    tbl_b_d = [
        ["K-Means", "PC1–5", "4", "100%", "0.480", "0.658", "2,745.1", "0.850 ± 0.13"],
        ["Ward", "PC1–5", "4", "100%", "0.437", "0.601", "2,126.3", "0.660 ± 0.19"],
        ["GMM", "PC1–5", "4", "100%", "0.429", "1.323", "1,318.4", "0.912 ± 0.04"],
        ["DBSCAN", "Haversine", "4", "1.7%", "0.912", "—", "—", "0.429 ± 0.34"],
        ["HDBSCAN", "PC1–5", "2", "78.7%", "0.513", "0.489", "1,056.8", "0.875 ± 0.05"],
        ["TS-K-Means", "168h DTW", "4", "100%", "0.586", "—", "—", "0.450 ± 0.12"]
    ]
    create_ieee_table(doc, "TABLE I: CLUSTERING BENCHMARK METRICS (N=1,155 CELLS)", tbl_b_h, tbl_b_d, [0.65, 0.45, 0.2, 0.35, 0.35, 0.35, 0.45, 0.6])

    # FIGURE 2: Benchmark Comparison
    fig2_path = Path("Fleetsense/outputs/figures/benchmark_comparison.png")
    if fig2_path.exists():
        add_ieee_figure(
            doc,
            fig2_path,
            "Fig. 2. Multi-algorithm benchmarking comparison across Silhouette score and bootstrap stability (ARI ± SD). K-Means achieves superior variance separation and 100% coverage compared to HDBSCAN's 78.7% network coverage."
        )

    add_heading_ieee(doc, "B. Behavioural Cluster Profiles", level=2)
    add_p(
        "The four behaviour clusters were named systematically based on volume and congestion indices and validated with OpenStreetMap POI densities (Table II and Fig. 3). "
        "Cluster C1 constitutes the operational spine of Delhi, capturing 1,419.9 visits per cell (61 times the volume of C0) and exhibiting a 2.7-fold enrichment in government, healthcare, and educational civic POIs."
    )

    tbl_p_h = ["C", "Generated Semantic Name", "Cells", "Share", "Speed", "Visits/Cell", "POI Context"]
    tbl_p_d = [
        ["C0", "Slow low-traffic pockets (all-day)", "157", "13.6%", "15.0 km/h", "23.3", "Local access"],
        ["C1", "Busy mid-speed corridors (civic-dense)", "386", "33.4%", "15.0 km/h", "1,419.9", "Civic-dense (2.7×)"],
        ["C2", "Quiet free-flowing fringe (weekend)", "279", "24.2%", "15.0 km/h", "111.3", "Outer radial"],
        ["C3", "Slow low-traffic pockets (weekend)", "333", "28.8%", "15.0 km/h", "414.2", "Arterial feeders"]
    ]
    create_ieee_table(doc, "TABLE II: PROFILES OF BEHAVIOUR CLUSTERS", tbl_p_h, tbl_p_d, [0.25, 1.25, 0.3, 0.35, 0.45, 0.45, 0.6])

    # FIGURE 3: POI Context
    fig3_path = Path("Fleetsense/outputs/figures/stage7_poi.png")
    if fig3_path.exists():
        add_ieee_figure(
            doc,
            fig3_path,
            "Fig. 3. OpenStreetMap (OSM) Points of Interest (POI) composition across clusters, demonstrating 2.7× civic amenity concentration in Cluster C1 (Trunk Corridors)."
        )

    add_heading_ieee(doc, "C. Weekly Rhythm Cross-Tabulation", level=2)
    add_p(
        "TimeSeries K-Means with DTW partitioned 168-hour temporal profiles into four rhythm archetypes: R0 (Weekday-only midday twin-peak, 13:00 peak, 11.8% weekend share), "
        "R1 (All-week evening single-peak, 16:00 peak, 28.4% weekend share), R2 (All-week midday twin-peak, 15:00 peak, 28.5% weekend share), and R3 (All-week morning twin-peak, 07:00 peak, 26.9% weekend share). "
        "Fig. 4 and Table III display the temporal rhythm curves and contingency cross-tabulation."
    )

    # FIGURE 4: Weekly Rhythm Curves
    fig4_path = Path("Fleetsense/outputs/figures/stage7_profiles.png")
    if fig4_path.exists():
        add_ieee_figure(
            doc,
            fig4_path,
            "Fig. 4. Weekly 168-hour temporal volume profiles obtained via Dynamic Time Warping (DTW) TimeSeries K-Means, illustrating distinct diurnal peak structures across days of the week."
        )

    tbl_ct_h = ["Cluster", "R0 (Wkday)", "R1 (Trunk)", "R2 (Midday)", "R3 (Morn)", "Total"]
    tbl_ct_d = [
        ["C0 (Low-traffic)", "38", "12", "45", "62", "157"],
        ["C1 (Corridors)", "0", "386 (100%)", "0", "0", "386"],
        ["C2 (Fringe)", "14", "41", "118", "106", "279"],
        ["C3 (Feeders)", "22", "88", "112", "111", "333"]
    ]
    create_ieee_table(doc, "TABLE III: BEHAVIOUR × RHYTHM CONTINGENCY MATRIX", tbl_ct_h, tbl_ct_d, [0.75, 0.5, 0.55, 0.55, 0.5, 0.4])

    add_p(
        "Crucially, 100% of high-volume corridor cells (C1) concentrate in Evening Trunk rhythm R1. In contrast, peripheral and feeder cells divide across morning, midday, and weekday-only operations, "
        "demonstrating that identical velocity regimes (15.0 km/h) reflect orthogonal operational scheduling patterns."
    )

    add_heading_ieee(doc, "D. Anomaly Detection", level=2)
    add_p(
        "Thirty-nine cells (3.4%) were flagged using robust distance thresholds (top 2% distance in PC space and robust z >= 2.0), identifying extreme volume bottlenecks (z > +5.0) and speed volatility (Fig. 5). "
        "Daily evaluation across 14 schedule dates in day_anomalies.csv exhibited constant volumes (N = 2,142 - 2,143), confirming zero false alarms."
    )

    # FIGURE 5: Anomalies
    fig5_path = Path("Fleetsense/outputs/figures/stage7_anomalies.png")
    if fig5_path.exists():
        add_ieee_figure(
            doc,
            fig5_path,
            "Fig. 5. Bivariate PCA spatial anomaly scoring highlighting the 39 isolated spatial cells (z >= 2.0, top 2% distance) exhibiting extreme volume and speed volatility."
        )

    # --- SECTION V ---
    add_heading_ieee(doc, "V. SYSTEM ARCHITECTURE & DEPLOYMENT", level=1)
    add_p(
        "The system is decoupled through a strict 13-file schema contract (outputs/manifest.json), preventing the user interface from re-executing clustering algorithms. "
        "The multi-page Streamlit application (dashboard/app.py) features: (1) Interactive Deck.gl H3 Map with instantaneous client-side hover detail cards; (2) Cluster Profile cards with normalised bar comparisons; "
        "(3) Weekly Rhythm 168-hour temporal line curves and contingency heatmaps; (4) Anomaly Inspector with driver attribution; and (5) Evaluation benchmarking and privacy documentation."
    )

    # --- SECTION VI ---
    add_heading_ieee(doc, "VI. CONCLUSION AND FUTURE WORK", level=1)
    add_p(
        "FleetSense confirms that unsupervised machine learning can discover actionable, interpretable spatial and temporal mobility structures from unlabelled public transit schedule data. "
        "K-Means clustering (k=4) on PCA-compressed features across 1,155 H3 cells successfully recovered civic-dense trunk corridors, peripheral connections, and feeder networks, corroborated by OpenStreetMap POI data. "
        "Future extensions include: (1) streaming integration of GTFS-Realtime VehiclePositions.pb feeds; (2) automated fare collection ticketing fusion; and (3) longitudinal multi-year seasonal evaluation."
    )

    # --- REFERENCES ---
    add_heading_ieee(doc, "REFERENCES", level=1)
    refs = [
        "[1] A. Dubey, \"Delhi Bus Transit Data (Enhanced for ML),\" Kaggle Dataset, 2024. [Online]. Available: https://www.kaggle.com/datasets/adarshdubey001/delhi-bus-transit-data-enhanced-for-ml",
        "[2] J. MacQueen, \"Some methods for classification and analysis of multivariate observations,\" in Proc. 5th Berkeley Symp. Math. Statist. Prob., vol. 1, 1967, pp. 281–297.",
        "[3] M. Ester, H.-P. Kriegel, J. Sander, and X. Xu, \"A density-based algorithm for discovering clusters in large spatial databases with noise,\" in Proc. 2nd Int. Conf. Knowl. Discov. Data Min. (KDD), 1996, pp. 226–231.",
        "[4] R. J. Campello, D. Moulavi, and J. Sander, \"Density-based clustering based on hierarchical density estimates,\" in Pacific-Asia Conf. Knowl. Discov. Data Min. (PAKDD), 2013, pp. 160–172.",
        "[5] P. J. Rousseeuw, \"Silhouettes: A graphical aid to the interpretation and validation of cluster analysis,\" J. Comput. Appl. Math., vol. 20, pp. 53–65, 1987.",
        "[6] D. L. Davies and D. W. Bouldin, \"A cluster separation measure,\" IEEE Trans. Pattern Anal. Mach. Intell., no. 2, pp. 224–227, 1979.",
        "[7] T. Caliński and J. Harabasz, \"A dendrite method for cluster analysis,\" Commun. Stat. Theory Methods, vol. 3, no. 1, pp. 1–27, 1974.",
        "[8] L. Hubert and P. Arabie, \"Comparing partitions,\" J. Classif., vol. 2, no. 1, pp. 193–218, 1985.",
        "[9] R. Tavenard et al., \"Tslearn, a machine learning toolkit for time series data,\" J. Mach. Learn. Res., vol. 21, no. 118, pp. 1–6, 2020.",
        "[10] Uber Technologies, \"H3: A Hexagonal Hierarchical Spatial Index,\" 2018. [Online]. Available: https://h3geo.org/",
        "[11] G. Boeing, \"OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks,\" Comput. Environ. Urban Syst., vol. 65, pp. 126–139, 2017."
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.18)
        p.paragraph_format.first_line_indent = Inches(-0.18)
        p.paragraph_format.space_after = Pt(2.5)
        run = p.add_run(r)
        run.font.name = "Times New Roman"
        run.font.size = Pt(8)

    out_path = Path("Fleetsense/IEEE_PROJECT_REPORT_INT396.docx")
    try:
        doc.save(str(out_path))
        print(f"Successfully generated {out_path.resolve()} ({out_path.stat().st_size} bytes)")
    except PermissionError:
        alt_path = Path("Fleetsense/IEEE_PROJECT_REPORT_INT396_UPDATED.docx")
        doc.save(str(alt_path))
        print(f"Permission error on original; successfully generated {alt_path.resolve()} ({alt_path.stat().st_size} bytes)")

if __name__ == "__main__":
    generate_ieee_docx()
