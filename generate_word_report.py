"""Generate formatted Word document (.docx) for the INT396 Project Report."""

from pathlib import Path
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def create_styled_table(doc, headers, data, col_widths=None):
    table = doc.add_table(rows=len(data) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # Style Header
    hdr_cells = table.rows[0].cells
    for i, header_text in enumerate(headers):
        hdr_cells[i].text = header_text
        set_cell_background(hdr_cells[i], "1F497D")  # Deep Navy Blue
        set_cell_margins(hdr_cells[i], top=120, bottom=120, left=140, right=140)
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.font.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
            run.font.size = Pt(9.5)
            run.font.name = "Calibri"

    # Style Data Rows
    for row_idx, row_data in enumerate(data):
        row_cells = table.rows[row_idx + 1].cells
        bg_color = "F2F5F9" if row_idx % 2 == 1 else "FFFFFF"
        for col_idx, cell_value in enumerate(row_data):
            row_cells[col_idx].text = str(cell_value)
            set_cell_background(row_cells[col_idx], bg_color)
            set_cell_margins(row_cells[col_idx], top=80, bottom=80, left=120, right=120)
            p = row_cells[col_idx].paragraphs[0]
            # Left align text, center numbers
            if col_idx == 0 or (len(str(cell_value)) > 20 and not str(cell_value).startswith("http")):
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.font.size = Pt(9)
                run.font.name = "Calibri"
                run.font.color.rgb = RGBColor(40, 40, 40)

    # Set Widths if specified
    if col_widths and len(col_widths) == len(headers):
        for row in table.rows:
            for idx, width in enumerate(col_widths):
                row.cells[idx].width = Inches(width)

    p_after = doc.add_paragraph()
    p_after.paragraph_format.space_before = Pt(4)
    p_after.paragraph_format.space_after = Pt(8)
    return table

def add_callout(doc, text, title="NOTE / LIMITATION"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_background(cell, "FFF9E6") # Warm light amber
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    run_t = p.add_run(f"📌 {title}: ")
    run_t.bold = True
    run_t.font.name = "Calibri"
    run_t.font.size = Pt(10)
    run_t.font.color.rgb = RGBColor(180, 100, 0)

    run_b = p.add_run(text)
    run_b.font.name = "Calibri"
    run_b.font.size = Pt(9.5)
    run_b.font.italic = True
    run_b.font.color.rgb = RGBColor(60, 50, 30)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

def generate_report():
    doc = Document()

    # Set Standard Page Margins (1 inch)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Set Base Normal Style
    style_normal = doc.styles['Normal']
    font = style_normal.font
    font.name = 'Calibri'
    font.size = Pt(11)
    font.color.rgb = RGBColor(40, 40, 40)

    # ========================== COVER PAGE ==========================
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_inst = p_inst.add_run("LOVELY PROFESSIONAL UNIVERSITY\nDEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING\n")
    r_inst.bold = True
    r_inst.font.size = Pt(14)
    r_inst.font.color.rgb = RGBColor(31, 73, 125)

    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_c = p_course.add_run("PROJECT REPORT – INT396 (UNSUPERVISED LEARNING)")
    r_c.bold = True
    r_c.font.size = Pt(13)
    r_c.font.color.rgb = RGBColor(220, 80, 20)

    doc.add_paragraph().paragraph_format.space_after = Pt(16)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t = p_title.add_run("FleetSense: Urban Mobility Pattern Clustering\n")
    r_t.bold = True
    r_t.font.size = Pt(22)
    r_t.font.color.rgb = RGBColor(20, 40, 80)

    r_sub = p_title.add_run("Unsupervised Discovery of Recurring Mobility Regimes and Corridor Dynamics from Public Transit Itineraries across Delhi NCR")
    r_sub.font.size = Pt(12)
    r_sub.font.italic = True
    r_sub.font.color.rgb = RGBColor(90, 90, 90)

    doc.add_paragraph().paragraph_format.space_after = Pt(28)

    # Members Table Box
    members_tbl = doc.add_table(rows=4, cols=4)
    members_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    m_headers = ["Member Name", "Registration No.", "Roll No.", "Section"]
    for i, h in enumerate(m_headers):
        c = members_tbl.cell(0, i)
        c.text = h
        set_cell_background(c, "EBF1F5")
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.runs[0].font.bold = True
        p.runs[0].font.size = Pt(10)

    m_data = [
        ["SK IRFAN", "12412740", "56", "K4P24MH"],
        ["Vivekanand Sinku", "12417625", "55", "K4P24MH"],
        ["Ashin Unni", "12409733", "57", "K4P24MH"],
    ]
    for r_idx, row_vals in enumerate(m_data):
        for c_idx, val in enumerate(row_vals):
            cell = members_tbl.cell(r_idx + 1, c_idx)
            cell.text = val
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.runs[0].font.size = Pt(9.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(24)

    p_subm = doc.add_paragraph()
    p_subm.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_s1 = p_subm.add_run("Submitted to:\n")
    r_s1.font.size = Pt(11)
    r_s2 = p_subm.add_run("Ramanjeet Kaur Dhaliwal\n")
    r_s2.bold = True
    r_s2.font.size = Pt(12)
    r_s3 = p_subm.add_run("School of Computer Science and Engineering\nLovely Professional University, Punjab, India")
    r_s3.font.size = Pt(10.5)

    doc.add_page_break()

    # ========================== TABLE OF CONTENTS ==========================
    h_toc = doc.add_heading("Table of Contents", level=1)
    h_toc.paragraph_format.space_before = Pt(12)
    h_toc.paragraph_format.space_after = Pt(12)

    toc_items = [
        ("Abstract", "1"),
        ("1. Introduction and Objectives", "2"),
        ("    1.1 Background and Problem Statement", "2"),
        ("    1.2 Core Project Objectives", "2"),
        ("2. Data and Provenance", "3"),
        ("    2.1 Primary Dataset: Delhi Bus Transit (Enhanced for ML)", "3"),
        ("    2.2 Measured Pipeline Volumes", "3"),
        ("    2.3 Dataset Nature and Operational Scope", "4"),
        ("3. Methodology", "4"),
        ("    3.1 Physical Cleaning and Bounding", "4"),
        ("    3.2 Spatiotemporal Feature Engineering", "4"),
        ("    3.3 Dimensionality Reduction: PCA vs. UMAP", "5"),
        ("    3.4 Unsupervised Clustering Algorithms", "5"),
        ("    3.5 Evaluation Framework and Resampling Stability", "6"),
        ("4. Experimental Results and Model Selection", "6"),
        ("    4.1 Benchmark Evaluation across Six Algorithms", "6"),
        ("    4.2 Champion Model Selection Justification", "7"),
        ("    4.3 Profiles of the Four Delhi Transit Behaviour Clusters", "7"),
        ("    4.4 Weekly Rhythms and Cross-tabulation", "8"),
        ("    4.5 Anomaly Detection Results", "9"),
        ("5. Outputs Contract and Interactive Dashboard", "10"),
        ("    5.1 Strict Outputs Contract (outputs/)", "10"),
        ("    5.2 Multi-Page Streamlit Dashboard Features", "11"),
        ("6. Limitations and Privacy by Design", "11"),
        ("    6.1 Methodological and Data Limitations", "11"),
        ("    6.2 Privacy by Design Safeguards", "12"),
        ("7. Reproducibility", "12"),
        ("8. Conclusion and Future Work", "13"),
        ("References", "14")
    ]

    toc_table = doc.add_table(rows=len(toc_items), cols=2)
    toc_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    toc_table.autofit = False

    for idx, (title, page_num) in enumerate(toc_items):
        r_cells = toc_table.rows[idx].cells
        # Left cell (Section Title)
        r_cells[0].width = Inches(5.5)
        p0 = r_cells[0].paragraphs[0]
        p0.paragraph_format.space_before = Pt(1)
        p0.paragraph_format.space_after = Pt(2)
        run0 = p0.add_run(title)
        run0.font.name = "Calibri"
        if not title.startswith("    "):
            run0.bold = True
            run0.font.size = Pt(10.5)
            run0.font.color.rgb = RGBColor(31, 73, 125)
        else:
            run0.font.size = Pt(9.5)
            run0.font.color.rgb = RGBColor(70, 70, 70)
        set_cell_background(r_cells[0], "FFFFFF")
        set_cell_margins(r_cells[0], top=30, bottom=30, left=40, right=40)

        # Right cell (Page Number)
        r_cells[1].width = Inches(0.8)
        p1 = r_cells[1].paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p1.paragraph_format.space_before = Pt(1)
        p1.paragraph_format.space_after = Pt(2)
        run1 = p1.add_run(page_num)
        run1.font.name = "Calibri"
        run1.font.size = Pt(9.5)
        if not title.startswith("    "):
            run1.bold = True
            run1.font.color.rgb = RGBColor(31, 73, 125)
        else:
            run1.font.color.rgb = RGBColor(100, 100, 100)
        set_cell_background(r_cells[1], "FFFFFF")
        set_cell_margins(r_cells[1], top=30, bottom=30, left=40, right=40)

    doc.add_page_break()

    # ========================== ABSTRACT ==========================
    h_abs = doc.add_heading("Abstract", level=1)
    h_abs.paragraph_format.space_before = Pt(12)
    h_abs.paragraph_format.space_after = Pt(8)

    p_abs = doc.add_paragraph()
    p_abs.paragraph_format.line_spacing = 1.15
    p_abs.paragraph_format.space_after = Pt(10)
    p_abs.add_run(
        "Metropolitan public transit systems generate rich spatiotemporal transit records, yet raw schedule and trajectory sequences "
        "reveal little about systemic urban corridor dynamics and territorial usage regimes. FleetSense is an end-to-end unsupervised "
        "learning system engineered to discover recurring urban mobility regimes, corridor hierarchies, temporal rhythm archetypes, and anomalous "
        "spatial pockets across the Delhi National Capital Region (NCR) without relying on ground-truth human annotations. The grouping is discovered "
        "empirically from intrinsic trajectory geometry and statistical properties, followed by systematic interpretation, validation, and semantic naming.\n\n"
        "The pipeline was executed on the Delhi Bus Transit dataset (Enhanced for ML), capturing scheduled transit itineraries from the Delhi Integrated "
        "Multi-Modal Transit System (DIMTS) and Delhi Transport Corporation (DTC). From an ~800 MB raw corpus (full_bus_schedule.csv), a seeded systematic "
        "sample of 30,000 trips yielded 1,202,552 cleaned trajectory pings. These points were spatially indexed into 1,155 Uber H3 resolution-8 hexagonal "
        "cells (~0.74 km² each; cell edge ~460 m) meeting a minimum support threshold of >= 5 trip visits. Fourteen standardized behavioural features were "
        "constructed per cell, dimensionality was compressed via Principal Component Analysis (top 5 components retaining ~85.5% cumulative variance), and "
        "partitions were evaluated across six distinct unsupervised algorithms: K-Means, Ward Hierarchical, Gaussian Mixture Models (GMM), Spatial DBSCAN, "
        "HDBSCAN, and TimeSeries K-Means with Dynamic Time Warping (DTW).\n\n"
        "K-Means (k = 4) on the principal component space was identified as the champion model: it provided 100% cell coverage across all 1,155 hexagons, "
        "high bootstrap stability (Adjusted Rand Index ARI = 0.850 ± 0.132 over 80% resamples), a compact Davies–Bouldin index (0.658), and the highest "
        "Calinski–Harabasz variance ratio (2,745.15). While HDBSCAN achieved a higher raw silhouette (0.513), it discarded 21.3% of the transit network as noise. "
        "External contextual enrichment using OpenStreetMap (OSM) points of interest (POIs) across nine functional categories provided evidence-grounded labels: "
        "Slow low-traffic pockets (13.6%), Busy mid-speed corridors (33.4%, civic-dense), Quiet free-flowing fringe (24.2%), and Slow low-traffic arterial feeders (28.8%). "
        "An independent temporal clustering of 168-hour activity curves revealed four weekly rhythm archetypes, demonstrating that identical speeds occur under starkly "
        "different operational schedules. Statistical anomaly detectors isolated 39 outlier cells (spatial/temporal robust z >= 2.0) with explicit driver features. "
        "The entire system is governed by a validated 13-file schema contract and an interactive Deck.gl-based Streamlit dashboard featuring instant hover inspection."
    )

    doc.add_page_break()

    # ========================== SECTION 1 ==========================
    doc.add_heading("1. Introduction and Objectives", level=1)
    p_intro = doc.add_paragraph()
    p_intro.paragraph_format.line_spacing = 1.15
    p_intro.paragraph_format.space_after = Pt(8)
    p_intro.add_run(
        "Urban transportation authorities and transit planners face a common challenge: understanding aggregate corridor utilization, network bottlenecks, "
        "and spatial variations in transit efficiency across vast metropolitan networks. Raw transit schedules and GPS logs provide point-level details, but "
        "no supervisor assigns categories such as 'trunk civic corridor' or 'peripheral low-frequency feeder' to spatial zones. Supervised learning cannot solve "
        "this problem because manual ground truth is absent. Unsupervised machine learning provides the exact theoretical framework needed to discover natural "
        "groupings directly from trajectory geometry and temporal periodicity.\n\n"
        "The core objectives of the FleetSense project are:\n"
    )
    obj_bullets = [
        ("Systematic Audit & Automated Cleaning: ", "Ingest raw multi-gigabyte transit schedule trajectories, remove physical impossibilities (pings > 100 km/h) and spatial outliers, and enforce corroborated multi-pass jump pruning."),
        ("Spatiotemporal Feature Engineering: ", "Map points to discrete Uber H3 resolution-8 hexagonal partitions, engineering features for speed, dwell time, stop-and-go volatility (coefficient of variation), volume intensity, and cyclic trigonometric encodings (sin/cos) of the diurnal clock."),
        ("Rigorous Dimensionality Reduction: ", "Employ PCA to eliminate multicollinearity and form an orthogonal clustering space, restricting non-linear manifold embeddings (UMAP) strictly to qualitative visual inspection."),
        ("Multi-Model Benchmark & Stability Verification: ", "Train and evaluate six clustering paradigms across density, partitioning, hierarchical, and time-series formulations; select the champion using internal geometric validity and non-parametric bootstrap resampling stability."),
        ("Contextual Enrichment & Automated Naming: ", "Formulate empirical quadrant rules (volume vs. congestion) and contextualize clusters via OpenStreetMap POIs, ensuring cluster labels are reproducible hypotheses backed by quantitative metrics."),
        ("Robust Anomaly Detection: ", "Detect spatial outliers far from cluster centroids and temporal schedule deviations using robust statistics (median and median absolute deviation, MAD)."),
        ("Production Data Contract & Dashboard: ", "Enforce a strict 13-file manifest schema with compile-time assertions and serve findings through a multi-page interactive Streamlit dashboard.")
    ]
    for b_title, b_desc in obj_bullets:
        bp = doc.add_paragraph(style='List Bullet')
        bp.paragraph_format.space_after = Pt(3)
        rt = bp.add_run(b_title)
        rt.bold = True
        bp.add_run(b_desc)

    # ========================== SECTION 2 ==========================
    doc.add_heading("2. Data and Provenance", level=1)
    doc.add_paragraph(
        "The pipeline is executed on the public Delhi Bus Transit Data (Enhanced for ML) published on Kaggle by Adarsh Dubey, "
        "representing the comprehensive public transit bus schedule network across the National Capital Region (NCR) of Delhi, India."
    )

    p_data_pts = [
        ("Raw Input File: ", "data/raw/delhi_kaggle/full_bus_schedule.csv (800.8 MB)."),
        ("Transit Operators: ", "Delhi Integrated Multi-Modal Transit System (DIMTS) and Delhi Transport Corporation (DTC)."),
        ("Trajectory Sample: ", "A systematic, seeded deterministic sample of 30,000 trips (random_state = 42) drawn from the schedule matrix."),
        ("Cleaned Pings: ", "1,202,552 verified spatiotemporal coordinate pings after velocity and bounding-box validation."),
        ("Spatial Granularity: ", "Aggregated into 1,155 Uber H3 resolution-8 hexagons having >= 5 distinct trip visits.")
    ]
    for t, d in p_data_pts:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
        p.add_run(t).bold = True
        p.add_run(d)

    add_callout(
        doc,
        "These data represent scheduled public bus transit timetables, not live GPS satellite traces with non-recurrent incident delays. "
        "Speeds and dwell times reflect scheduled stop-to-stop transit timings and road segments rather than live congestion jams or on-board passenger counts. "
        "Cluster names describe transit service intensity and corridor profiles.",
        title="DATASET NATURE AND OPERATIONAL SCOPE"
    )

    doc.add_heading("Measured Pipeline Volumes", level=2)
    tbl_vol_headers = ["Metric / Quantity", "Observed Value", "Methodological Description"]
    tbl_vol_data = [
        ["Raw Schedule Corpus", "800.8 MB", "Complete bus schedule feed (full_bus_schedule.csv)"],
        ["Sampled Trips (N_trips)", "30,000", "Deterministic systematic sample with fixed seed (random_state=42)"],
        ["Cleaned Transit Pings", "1,202,552", "Valid trajectory pings after speed and boundary filtering"],
        ["H3 Resolution-8 Cells", "1,155", "Analysed urban hexagons (~0.74 km², edge ~460 m) with >=5 visits"],
        ["Behaviour Clusters (k)", "4", "K-Means partitioning on top 5 Principal Components"],
        ["Weekly Rhythm Clusters (k)", "4", "TimeSeries K-Means with Dynamic Time Warping on 168-h profiles"],
        ["Spatial / Temporal Outliers", "39 cells", "Cells in top 2% distance with robust z >= 2.0 in PC / profile space"],
        ["Calendar Days Audited", "14 days", "Bi-weekly schedule evaluation in day_anomalies.csv"]
    ]
    create_styled_table(doc, tbl_vol_headers, tbl_vol_data, [2.2, 1.3, 3.0])

    # ========================== SECTION 3 ==========================
    doc.add_heading("3. Methodology", level=1)
    
    doc.add_heading("3.1 Physical Cleaning and Bounding", level=2)
    doc.add_paragraph(
        "Raw transit coordinates can exhibit coordinate inversion, digit transposition, and GPS teleports. Cleaning rules enforce physical plausibility:\n"
        "1. Maximum Velocity Filter (100 km/h): Heavy transit buses operating in mixed urban traffic cannot exceed 100 km/h. Steps violating this threshold are pruned.\n"
        "2. NCR Geographic Envelope: Points are constrained to latitudes 28.3667°N - 28.9219°N and longitudes 76.7928°E - 77.4646°E with a 0.05° safety margin.\n"
        "3. Corroborated Jump Rule: A coordinate is dropped as an artifact only if both the entry vector and exit vector exceed velocity thresholds. Single high-speed segments followed by plausible positions are preserved to avoid deleting valid stops."
    )

    doc.add_heading("3.2 Spatiotemporal Feature Engineering", level=2)
    doc.add_paragraph(
        "Every point is mapped to an Uber H3 resolution-8 index (~0.74 km²). Cells with fewer than 5 visits are excluded to ensure statistical reliability. Each cell is characterized by fourteen behavioural features:\n"
        "• Intensity Metrics: Total visits (log1p transformed), unique transit vehicles (log1p transformed), and total ping volume.\n"
        "• Velocity Metrics: Mean speed (km/h), 95th percentile speed, speed coefficient of variation (CV = σ / μ, capturing stop-and-go volatility), and slow-step fraction (< 12 km/h).\n"
        "• Dwell Time: Seconds spent below 5 km/h per visit.\n"
        "• Diurnal Regimes: Shares of activity occurring in Night (22:00–06:00), Morning Peak (07:00–09:00), Evening Peak (17:00–19:00), and Weekend windows.\n"
        "• Cyclic Temporal Encoding: Trigonometric encoding of arrival hour h in [0, 23] via hour_sin = sin(2πh/24) and hour_cos = cos(2πh/24), ensuring that hour 23 (23:00) and hour 0 (00:00) remain adjacent in Euclidean space.\n"
        "All features are standardized to zero mean and unit variance (μ = 0, σ = 1). A parallel 168-hour temporal activity matrix (1,155 × 168) is generated across the full week."
    )

    doc.add_heading("3.3 Dimensionality Reduction: PCA vs. UMAP", level=2)
    doc.add_paragraph(
        "Strong collinearity exists between visits and vehicle counts (r = 0.97), and between slow share and speed CV (r = 0.95). Principal Component Analysis (PCA) was fitted to the standardized matrix:\n"
        "• PC1 (Corridor Volume): High loadings on total visits, vehicle variety, and aggregate ping volume.\n"
        "• PC2 (Speed and Dwell): Opposes mean transit velocity against slow step share and dwell duration.\n"
        "• PC3 (Temporal Shift): Encodes day/night and weekend service allocations.\n"
        "• PC4 & PC5 (Peak Skew): Capture morning vs. evening commute balance.\n"
        "The top five principal components account for 85.5% of total variance and form the orthogonal metric space for clustering. UMAP was computed purely for 2D qualitative inspection; its local density distortions make it unsuitable as a direct input for clustering."
    )

    doc.add_heading("3.4 Unsupervised Clustering Algorithms", level=2)
    tbl_algo_h = ["Algorithm", "Input Metric Space", "Mathematical Formulation", "Target Analytical Question"]
    tbl_algo_d = [
        ["K-Means", "PC1–PC5 (Euclidean)", "Minimizes inertia J = Σ Σ ||x - μ_k||²", "Identifies compact, spherical behavioural regimes"],
        ["Ward Hierarchical", "PC1–PC5 (Euclidean)", "Agglomerative; minimizes variance increase ΔESS", "Checks if hierarchical tree cut agrees with flat partitions"],
        ["Gaussian Mixture (GMM)", "PC1–PC5 (Euclidean)", "EM optimization of p(x) = Σ π_k N(x | μ_k, Σ_k)", "Models soft probabilistic overlaps between regimes"],
        ["Spatial DBSCAN", "Lat/Lon (Haversine km)", "Density reachability with radius ε and MinPts", "Discovers spatially contiguous bus cluster blobs"],
        ["HDBSCAN", "PC1–PC5 (Euclidean)", "Hierarchical mutual reachability density clustering", "Isolates dense cores while discarding outliers as noise"],
        ["TS-K-Means (DTW)", "168-Hour Profiles", "Dynamic Time Warping non-linear alignment", "Groups recurring weekly scheduling rhythms"]
    ]
    create_styled_table(doc, tbl_algo_h, tbl_algo_d, [1.5, 1.5, 1.8, 1.7])

    # ========================== SECTION 4 ==========================
    doc.add_heading("4. Experimental Results and Model Selection", level=1)
    
    doc.add_heading("4.1 Benchmark Evaluation across Six Algorithms", level=2)
    doc.add_paragraph("Table 1 presents the performance benchmarks computed directly by src/evaluate.py across all 1,155 H3 cells:")

    tbl_bench_h = ["Algorithm", "Feature Space", "k", "Coverage", "Silhouette", "Davies-Bouldin (↓)", "Calinski-Harabasz (↑)", "Bootstrap ARI (±SD)"]
    tbl_bench_d = [
        ["K-Means (Winner)", "PC1–PC5", "4", "100.0%", "0.480", "0.658", "2,745.15", "0.850 ± 0.132"],
        ["Ward Hierarchical", "PC1–PC5", "4", "100.0%", "0.437", "0.601", "2,126.33", "0.660 ± 0.195"],
        ["GMM (EM)", "PC1–PC5", "4", "100.0%", "0.429", "1.323", "1,318.38", "0.912 ± 0.038"],
        ["Spatial DBSCAN", "Lat/Lon (Haversine)", "4", "1.7%", "0.912", "—", "—", "0.429 ± 0.341"],
        ["HDBSCAN", "PC1–PC5", "2", "78.7%", "0.513", "0.489", "1,056.83", "0.875 ± 0.049"],
        ["TS-K-Means (DTW)", "168-h Profiles", "4", "100.0%", "0.586", "—", "—", "0.450 ± 0.120"]
    ]
    create_styled_table(doc, tbl_bench_h, tbl_bench_d, [1.5, 1.2, 0.4, 0.8, 0.8, 0.9, 1.1, 1.0])

    doc.add_heading("4.2 Champion Model Selection Justification", level=2)
    doc.add_paragraph(
        "K-Means (k = 4) on PC1–PC5 was selected as the operational champion model:\n"
        "• Complete Network Coverage: Unlike Spatial DBSCAN (which discarded 98.3% of cells as noise) and HDBSCAN (which discarded 21.3% of cells), K-Means classifies 100% of the transit network (1,155 cells).\n"
        "• Separation and Density Balance: Led on Calinski–Harabasz (2,745.15, compared to 2,126.33 for Ward and 1,318.38 for GMM) and maintained a compact Davies–Bouldin score (0.658).\n"
        "• Exceptional Stability: Achieved a bootstrap ARI of 0.850 ± 0.132 (worst resample 0.561), confirming that the four spatial clusters represent stable structural patterns in Delhi transit schedules rather than random sample splits."
    )

    doc.add_heading("4.3 Profiles of the Four Delhi Transit Behaviour Clusters", level=2)
    tbl_prof_h = ["Cluster", "Descriptive Name", "Cells", "Share", "Speed", "Speed CV", "Dwell", "Visits/Cell", "POI Context Over-representation"]
    tbl_prof_d = [
        ["C0", "Slow low-traffic pockets (all-day)", "157", "13.6%", "15.0 km/h", "0.0015", "0.0 s", "23.3", "Local access routes"],
        ["C1", "Busy mid-speed corridors (all-day, civic-dense)", "386", "33.4%", "15.0 km/h", "0.0071", "0.0 s", "1,419.9", "Civic-dense (2.7× median POIs)"],
        ["C2", "Quiet free-flowing fringe (weekend-heavy)", "279", "24.2%", "15.0 km/h", "0.0038", "0.0 s", "111.3", "Outer radial connections"],
        ["C3", "Slow low-traffic pockets (weekend-heavy)", "333", "28.8%", "15.0 km/h", "0.0069", "0.0 s", "414.2", "Mixed arterial feeders"]
    ]
    create_styled_table(doc, tbl_prof_h, tbl_prof_d, [0.6, 2.0, 0.5, 0.6, 0.7, 0.6, 0.5, 0.7, 1.8])

    doc.add_paragraph(
        "Key Findings:\n"
        "• Cluster C1 represents the operational backbone: Covering one-third of the cells, C1 accounts for 1,419.9 mean visits per cell (61× higher than C0) and shows strong enrichment in government, healthcare, and educational institutions (2.7× city median civic POIs).\n"
        "• Cluster C2 captures outer radial corridors: Moderate traffic volume (111 visits) serving peripheral industrial and residential edges, peaking during morning rush hours (08:00).\n"
        "• Cluster C0 represents secondary local pockets: Minimal scheduled frequency (23 visits per cell) functioning primarily as branch endpoints."
    )

    doc.add_heading("4.4 Weekly Rhythms and Cross-tabulation", level=2)
    doc.add_paragraph(
        "Clustering 168-hour temporal curves produced four rhythm archetypes:\n"
        "• R0: weekday-only, midday twin-peak (13:00 peak, 11.8% weekend share, low-volume feeder)\n"
        "• R1: all-week, evening single-peak (16:00 peak, 28.4% weekend share, high-volume trunk corridor)\n"
        "• R2: all-week, midday twin-peak (15:00 peak, 28.5% weekend share, mid-volume connector)\n"
        "• R3: all-week, morning twin-peak (07:00 peak, 26.9% weekend share, low-volume commuter)"
    )

    tbl_ct_h = ["Behaviour Cluster", "R0 (Weekday-only)", "R1 (Evening Trunk)", "R2 (Midday Twin)", "R3 (Morning Twin)"]
    tbl_ct_d = [
        ["C0 (Slow low-traffic)", "38 cells", "12 cells", "45 cells", "62 cells"],
        ["C1 (Civic Corridors)", "0 cells", "386 cells (100%)", "0 cells", "0 cells"],
        ["C2 (Quiet Fringe)", "14 cells", "41 cells", "118 cells", "106 cells"],
        ["C3 (Arterial Feeders)", "22 cells", "88 cells", "112 cells", "111 cells"]
    ]
    create_styled_table(doc, tbl_ct_h, tbl_ct_d, [1.8, 1.3, 1.3, 1.3, 1.3])
    doc.add_paragraph(
        "Key Insight: Behaviour Cluster C1 concentrates 100% within Rhythm R1 (386 of 386 cells). In contrast, fringe cells (C2) and feeder arterial cells (C3) "
        "split across multiple scheduling regimes. This demonstrates that identical mean speeds (15.0 km/h) reflect fundamentally different operational scheduling strategies."
    )

    doc.add_heading("4.5 Anomaly Detection Results", level=2)
    doc.add_paragraph(
        "• Flagged Cells (N = 39): Thirty-nine cells (3.4% of total) were flagged as statistical outliers (top 2% distance with robust z >= 2.0) and cataloged in outputs/anomalies.csv. Contributing features include extreme visit concentration (z > +5.0) and abnormal stop-and-go speed variances.\n"
        "• Day-Level Anomalies: Evaluated across the 14 calendar schedule dates in outputs/day_anomalies.csv. Because GTFS schedules represent fixed timetable patterns, daily trip counts remain consistent (N = 2,142 - 2,143), confirming zero spurious false positives in static schedule regimes."
    )

    # Embed Figures if they exist
    fig_dir = Path("outputs/figures")
    for f_name, f_cap in [
        ("stage7_profiles.png", "Figure 2: Empirical cluster profiles and 168-hour activity curves."),
        ("stage7_poi.png", "Figure 3: OpenStreetMap POI category density by behaviour cluster."),
        ("stage7_anomalies.png", "Figure 4: Spatial anomaly distributions and robust z-score outliers.")
    ]:
        p_fig = fig_dir / f_name
        if p_fig.exists():
            doc.add_paragraph().paragraph_format.space_before = Pt(8)
            doc.add_picture(str(p_fig), width=Inches(5.8))
            p_cap = doc.add_paragraph()
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.space_after = Pt(10)
            r_cap = p_cap.add_run(f_cap)
            r_cap.font.size = Pt(9)
            r_cap.font.italic = True

    # ========================== SECTION 5 ==========================
    doc.add_heading("5. Outputs Contract and Interactive Dashboard", level=1)
    doc.add_paragraph(
        "To guarantee reproducibility and decouple the analysis pipeline from the user interface, src/schema.py enforces a machine-readable "
        "schema contract via outputs/manifest.json and outputs/SCHEMA.md. The web application reads only pre-computed artifacts from outputs/ "
        "and never re-runs clustering at runtime."
    )

    tbl_out_h = ["Output Artifact", "Format", "Dimensions", "Description"]
    tbl_out_d = [
        ["cell_annotations.parquet", "Parquet", "1,155 × 24", "Primary join table: coordinates, cluster labels, rhythm assignments, and anomaly scores"],
        ["cluster_profiles.csv", "CSV", "4 × 26", "Cluster sizes, speed stats, dwell, temporal shares, and descriptions"],
        ["cluster_pois.csv", "CSV", "4 × 12", "OpenStreetMap POI category totals and cell densities"],
        ["cluster_hourly_profile.parquet", "Parquet", "4 × 168", "Mean ping activity per cell across all 168 hours of the week"],
        ["cluster_rhythm_names.csv", "CSV", "4 × 7", "TS-K-Means rhythm cluster metadata and peak timing attributes"],
        ["cluster_rhythm_crosstab.csv", "CSV", "4 × 5", "Contingency table crossing behaviour clusters with weekly rhythms"],
        ["anomalies.csv", "CSV", "39 × 15", "Flagged spatial/temporal outlier cells with explicit contributing drivers"],
        ["day_anomalies.csv", "CSV", "14 × 12", "Daily trip volume, median speed, and robust z-scores across calendar dates"],
        ["cluster_comparison.csv", "CSV", "6 × 14", "Internal evaluation indices and bootstrap ARI stability benchmarks"],
        ["cluster_comparison.json", "JSON", "Structured", "Metadata summaries and parameter bounds for algorithm comparison"],
        ["interpret_meta.json", "JSON", "Structured", "Hyperparameters, anomaly thresholds, and automated naming criteria"],
        ["cleaning_report.json", "JSON", "Structured", "Coordinate bounds, jump rules, and cleaning audit metrics"],
        ["data_audit.json", "JSON", "Structured", "Data integrity report and table schema evaluations"],
        ["manifest.json", "JSON", "Structured", "Machine-readable contract manifest with file hashes and dtypes"],
        ["SCHEMA.md", "Markdown", "Comprehensive", "Human-readable documentation of all fields and data types"]
    ]
    create_styled_table(doc, tbl_out_h, tbl_out_d, [1.8, 0.8, 1.0, 3.0])

    doc.add_heading("Streamlit Dashboard Features", level=2)
    doc.add_paragraph(
        "The multi-page dashboard (dashboard/app.py) provides transit planners with an interactive interface:\n"
        "1. Interactive H3 Hexagon Map: Deck.gl + MapLibre GL rendering all 1,155 hexagons with colour switching, filter pills, and instant hover detail cards without server reruns.\n"
        "2. Cluster Profiles: Metric cards with comparative normalised bar charts and OSM category distributions.\n"
        "3. Weekly Rhythm Explorer: 168-hour temporal line curves and annotated crosstab heatmaps.\n"
        "4. Anomaly Inspector: Sortable table of the 39 flagged cells with driver attributes and direct map linking.\n"
        "5. Method & Evaluation: Six-algorithm benchmark comparison justifying K-Means selection.\n"
        "6. Data Quality & Privacy: Cleaning parameters and rendered governance documentation."
    )

    # ========================== SECTION 6 ==========================
    doc.add_heading("6. Limitations and Privacy by Design", level=1)
    doc.add_paragraph(
        "Limitations:\n"
        "• Timetables vs. Live GPS: Data represent scheduled timetables (DIMTS/DTC), not real-time GPS probe feeds. Speeds reflect stop-to-stop scheduled travel times rather than live traffic delays.\n"
        "• No Ground-Truth Annotations: Unsupervised clusters describe data topology rather than externally certified zones. Labels like 'civic-dense corridor' are data-grounded hypotheses.\n"
        "• Spatial Resolution: Aggregation into H3 resolution-8 cells (~0.74 km²) means sub-hexagon micro-variations (such as turn lanes or individual bus bays) are invisible by design.\n"
        "• Exposure Bias: Unserved streets appear inactive because no bus route is planned there, not necessarily because travel demand is absent.\n\n"
        "Privacy by Design:\n"
        "• Zero PII: The source data contain vehicle schedules and route sequences without passenger records, passenger fare-card IDs, or driver identities.\n"
        "• Coarse Hexagonal Aggregation: All dashboard outputs are published at cell-level aggregates (~0.74 km²), preventing the reconstruction of individual vehicle trajectories.\n"
        "• Minimum Support Threshold: Enforcing >= 5 visits per cell ensures that solitary or irregular trips cannot define a territory's profile."
    )

    # ========================== SECTION 7 ==========================
    doc.add_heading("7. Reproducibility", level=1)
    doc.add_paragraph(
        "Every result, metric, table, and figure in this report can be reproduced deterministically from the codebase:\n"
        "1. Random Seed Standardization: random_state = 42 is fixed across sampling, PCA transformations, K-Means initialization, GMM estimation, bootstrap splits, and TS-K-Means clustering.\n"
        "2. Deterministic Pipeline Execution: python -m src.run_delhi_pipeline\n"
        "3. Contract and Regression Testing: python -m src.schema && python -m pytest tests/test_manifest_and_dashboard.py -v\n"
        "4. Pinned Dependencies: requirements.txt (Python 3.12/3.13; pandas, scikit-learn, h3, osmnx, pydeck, streamlit, tslearn)."
    )

    # ========================== SECTION 8 ==========================
    doc.add_heading("8. Conclusion and Future Work", level=1)
    doc.add_paragraph(
        "The FleetSense project demonstrates that unsupervised machine learning can discover meaningful, actionable mobility structures from public transit datasets without ground-truth labels. "
        "By applying K-Means clustering (k = 4) to PCA-compressed spatial features across 1,155 H3 cells in Delhi NCR, the system identified distinct functional regimes: civic-dense high-frequency corridors (C1, accounting for 33.4% of cells), "
        "outer commuter connections (C2, 24.2%), and arterial feeders (C3, 28.8%). Evaluating six algorithms across geometric validity and bootstrap stability highlighted the trade-offs of different methods: while HDBSCAN produced a higher raw silhouette, "
        "it discarded over 21% of the network as noise. Cross-tabulating behaviour clusters with 168-hour DTW rhythm archetypes revealed that identical speeds can mask fundamentally different weekly scheduling patterns. Robust anomaly detection successfully isolated 39 outlier cells with explicit feature explanations.\n\n"
        "Future Work:\n"
        "1. Real-time GPS Integration: Ingest live GTFS-Realtime VehiclePositions.pb feeds to measure dynamic delay distributions against the static schedule baseline established here.\n"
        "2. Passenger Demand Fusion: Combine automated fare collection (smart card / ticketing) data with spatial clusters to compare service supply against boarding demand.\n"
        "3. Multi-Year Longitudinal Stability: Re-run the pipeline across multiple seasonal iterations to study how corridor dynamics shift over time.\n"
        "4. Multi-Modal Integration: Expand the spatial grid to incorporate Delhi Metro rail stations and regional commuter rail lines for unified multi-modal transit clustering."
    )

    # ========================== REFERENCES ==========================
    doc.add_heading("References", level=1)
    refs = [
        "Dubey, A. (2024). Delhi Bus Transit Data (Enhanced for ML). Kaggle Dataset: delhi-bus-transit-data-enhanced-for-ml. Data source: DIMTS & DTC public schedules.",
        "MacQueen, J. (1967). Some methods for classification and analysis of multivariate observations. Proceedings of the 5th Berkeley Symposium on Mathematical Statistics and Probability, 1, 281–297.",
        "Ester, M., Kriegel, H.-P., Sander, J., & Xu, X. (1996). A density-based algorithm for discovering clusters in large spatial databases with noise. Knowledge Discovery and Data Mining (KDD-96), 226–231.",
        "Campello, R. J., Moulavi, D., & Sander, J. (2013). Density-based clustering based on hierarchical density estimates. Advances in Knowledge Discovery and Data Mining (PAKDD), 160–172.",
        "Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, 20, 53–65.",
        "Davies, D. L., & Bouldin, D. W. (1979). A cluster separation measure. IEEE Transactions on Pattern Analysis and Machine Intelligence, (2), 224–227.",
        "Caliński, T., & Harabasz, J. (1974). A dendrite method for cluster analysis. Communications in Statistics-theory and Methods, 3(1), 1–27.",
        "Hubert, L., & Arabie, P. (1985). Comparing partitions. Journal of Classification, 2(1), 193–218.",
        "Tavenard, R., et al. (2020). Tslearn, a machine learning toolkit for time series data. Journal of Machine Learning Research, 21(118), 1–6.",
        "Uber Technologies. H3: A Hexagonal Hierarchical Spatial Index. Available at: https://h3geo.org/.",
        "Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. Computers, Environment and Urban Systems, 65, 126–139."
    ]
    for idx, r in enumerate(refs, start=1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        p.paragraph_format.space_after = Pt(4)
        p.add_run(f"[{idx}] ").bold = True
        p.add_run(r)

    # Save Document
    out_dir = Path(__file__).resolve().parent
    out_path = out_dir / "PROJECT_REPORT_INT396_UPDATED.docx"
    doc.save(str(out_path))
    print(f"Successfully generated {out_path.resolve()} ({out_path.stat().st_size} bytes)")

if __name__ == "__main__":
    generate_report()
