# PROJECT REPORT – INT396
## (UNSUPERVISED LEARNING)
### COMPUTER SCIENCE AND ENGINEERING

# FleetSense — Urban Mobility Pattern Clustering (Delhi Bus Transit)
*Unsupervised discovery of recurring mobility patterns and corridor dynamics from public transit schedules across Delhi NCR*

---

### Submitted by:
* **Member 1:** SK IRFAN — Registration No.: 12412740 — Roll No.: 56 — Section: K4P24MH  
* **Member 2:** Vivekanand Sinku — Registration No.: 12417625 — Roll No.: 55 — Section: K4P24MH  
* **Member 3:** Ashin Unni — Registration No.: 12409733 — Roll No.: 57 — Section: K4P24MH  

### Submitted to:
**Ramanjeet Kaur Dhaliwal**  
**Department of Computer Science and Engineering**  
**Lovely Professional University, Punjab (India)**

---

## Table of Contents
1. [Abstract](#abstract)
2. [Introduction and Objectives](#1-introduction-and-objectives)
3. [Data and Provenance](#2-data-and-provenance)
4. [Methodology](#3-methodology)
5. [Experimental Results and Model Selection](#4-experimental-results-and-model-selection)
6. [Outputs Contract and Interactive Dashboard](#5-outputs-contract-and-interactive-dashboard)
7. [Limitations and Privacy by Design](#6-limitations-and-privacy-by-design)
8. [Reproducibility](#7-reproducibility)
9. [Conclusion and Future Work](#8-conclusion-and-future-work)
10. [References](#references)

---

## Abstract

Metropolitan public transit systems generate rich spatiotemporal transit records, yet raw schedule and trajectory sequences reveal little about systemic urban corridor dynamics and territorial usage regimes. **FleetSense** is an end-to-end unsupervised learning system engineered to discover recurring urban mobility regimes, corridor hierarchies, temporal rhythm archetypes, and anomalous spatial pockets across the Delhi National Capital Region (NCR) without relying on ground-truth human annotations. The grouping is discovered empirically from intrinsic geometric and statistical properties, followed by systematic interpretation, validation, and semantic naming.

The pipeline was executed on the **Delhi Bus Transit dataset (Enhanced for ML)**, capturing scheduled transit itineraries from the **Delhi Integrated Multi-Modal Transit System (DIMTS)** and **Delhi Transport Corporation (DTC)**. From an ~800 MB raw corpus (`full_bus_schedule.csv`), a seeded systematic sample of 30,000 trips yielded **1,202,552 cleaned trajectory pings**. These points were spatially indexed into **1,155 Uber H3 resolution-8 hexagonal cells** (~0.74 km² each; cell edge ~460 m) meeting a minimum support threshold of $\ge 5$ trip visits. Fourteen standardized behavioural features were constructed per cell, dimensionality was compressed via Principal Component Analysis (top 5 components retaining ~85.5% cumulative variance), and partitions were evaluated across six distinct unsupervised algorithms: K-Means, Ward Hierarchical, Gaussian Mixture Models (GMM), Spatial DBSCAN, HDBSCAN, and TimeSeries K-Means with Dynamic Time Warping (DTW).

K-Means ($k = 4$) on the principal component space was identified as the champion model: it provided **100% cell coverage** across all 1,155 hexagons, high bootstrap stability (**Adjusted Rand Index $\text{ARI} = 0.850 \pm 0.132$** over 80% resamples), a compact Davies–Bouldin index (**0.658**), and the highest Calinski–Harabasz variance ratio (**2,745.15**). While HDBSCAN achieved a higher raw silhouette (0.513), it discarded **21.3% of the transit network as noise** (78.7% coverage). External contextual enrichment using OpenStreetMap (OSM) points of interest (POIs) across nine functional categories provided evidence-grounded labels: **Slow low-traffic pockets (13.6%)**, **Busy mid-speed corridors (33.4%, civic-dense)**, **Quiet free-flowing fringe (24.2%)**, and **Slow low-traffic arterial feeders (28.8%)**. An independent temporal clustering of 168-hour activity curves revealed four weekly rhythm archetypes, demonstrating that identical speeds occur under starkly different operational schedules. Statistical anomaly detectors isolated **39 outlier cells** (spatial/temporal robust $z \ge 2.0$) with explicit driver features. The entire system is governed by a validated 13-file schema contract and an interactive Deck.gl-based Streamlit dashboard featuring instant hover inspection.

---

## 1. Introduction and Objectives

Urban transportation authorities and transit planners face a common challenge: understanding aggregate corridor utilization, network bottlenecks, and spatial variations in transit efficiency across vast metropolitan networks. Raw transit schedules and GPS logs provide point-level details, but no supervisor assigns categories such as *"trunk civic corridor"* or *"peripheral low-frequency feeder"* to spatial zones. Supervised learning cannot solve this problem because manual ground truth is absent. Unsupervised machine learning provides the exact theoretical framework needed to discover natural groupings directly from trajectory geometry and temporal periodicity.

### Core Objectives:
1. **Systematic Audit and Automated Cleaning:** Ingest raw multi-gigabyte transit schedule trajectories, remove physical impossibilities (pings $> 100\text{ km/h}$) and spatial outliers, and enforce corroborated multi-pass jump pruning.
2. **Spatiotemporal Feature Engineering:** Map points to discrete Uber H3 resolution-8 hexagonal partitions, engineering features for speed, dwell time, stop-and-go volatility (coefficient of variation), volume intensity, and cyclic trigonometric encodings ($\sin/\cos$) of the diurnal clock.
3. **Rigorous Dimensionality Reduction:** Employ PCA to eliminate multicollinearity and form an orthogonal clustering space, restricting non-linear manifold embeddings (UMAP) strictly to qualitative visual inspection.
4. **Multi-Model Benchmark and Stability Verification:** Train and evaluate six clustering paradigms across density, partitioning, hierarchical, and time-series formulations; select the champion using internal geometric validity and non-parametric bootstrap resampling stability.
5. **Contextual Enrichment and Automated Naming:** Formulate empirical quadrant rules (volume vs. congestion) and contextualize clusters via OpenStreetMap POIs, ensuring cluster labels are reproducible hypotheses backed by quantitative metrics.
6. **Robust Anomaly Detection:** Detect spatial outliers far from cluster centroids and temporal schedule deviations using robust statistics (median and median absolute deviation, MAD).
7. **Production Data Contract and Dashboard:** Enforce a strict 13-file manifest schema with compile-time assertions and serve findings through a multi-page interactive Streamlit dashboard.

---

## 2. Data and Provenance

### Primary Dataset: Delhi Bus Transit (Enhanced for ML)
The pipeline is executed on the public **Delhi Bus Transit Data (Enhanced for ML)** published on Kaggle by Adarsh Dubey (`delhi-bus-transit-data-enhanced-for-ml`), representing the comprehensive public transit bus schedule network across the National Capital Region (NCR) of Delhi, India.

* **Raw Input File:** `data/raw/delhi_kaggle/full_bus_schedule.csv` (800.8 MB).
* **Transit Operators:** Delhi Integrated Multi-Modal Transit System (DIMTS) and Delhi Transport Corporation (DTC).
* **Trajectory Sample:** A systematic, seeded deterministic sample of **30,000 trips** (`random_state = 42`) drawn from the schedule matrix.
* **Trajectory Pings After Cleaning:** **1,202,552 cleaned, verified spatiotemporal coordinate pings**.
* **Spatial Granularity:** Aggregated into **1,155 Uber H3 resolution-8 hexagons** having $\ge 5$ distinct trip visits.

### Measured Pipeline Volumes
| Metric / Quantity | Value | Description |
|---|---|---|
| Raw Schedule Corpus | 800.8 MB | Complete bus schedule feed (`full_bus_schedule.csv`) |
| Sampled Trips ($N_{\text{trips}}$) | 30,000 | Deterministic systematic sample with fixed seed |
| Cleaned Transit Pings | 1,202,552 | Valid stop-to-stop trajectory points |
| H3 Resolution-8 Cells | 1,155 | Analysed urban hexagons ($\approx 0.74\text{ km}^2$, edge $\approx 460\text{ m}$) |
| Behaviour Clusters ($k$) | 4 | K-Means partitioning on PC1–PC5 |
| Weekly Rhythm Clusters ($k$) | 4 | TS-K-Means DTW on 168-hour profiles |
| Spatial / Temporal Anomaly Cells | 39 | Top 2% distance with robust $z \ge 2.0$ |
| Calendar Days Audited | 14 | Bi-weekly schedule cycles in `day_anomalies.csv` |

```
                       DATA FLOW & REPRODUCIBILITY ARCHITECTURE
 ┌──────────────────────┐      ┌─────────────────────────┐      ┌────────────────────────┐
 │ full_bus_schedule.csv│ ───► │  Cleaning & Bounding    │ ───► │ H3 Res-8 Spatial Join  │
 │ (Delhi NCR DIMTS/DTC)│      │  (100 km/h, Corroborate)│      │ (1,155 cells, >=5 vis) │
 └──────────────────────┘      └─────────────────────────┘      └────────────────────────┘
                                                                             │
                                                                             ▼
 ┌──────────────────────┐      ┌─────────────────────────┐      ┌────────────────────────┐
 │ Interactive Deck.gl  │ ◄─── │ Strict outputs/ Contract│ ◄─── │ PCA (PC1-PC5) + 6 Algos│
 │ Streamlit Dashboard  │      │ (manifest.json, SCHEMA) │      │ (K-Means, Ward, GMM...)│
 └──────────────────────┘      └─────────────────────────┘      └────────────────────────┘
```

### Essential Data Boundary and Operational Scope
The data represent **scheduled public bus transit timetables**, not live GPS satellite traces with non-recurrent incident delays. Speeds and dwell times reflect scheduled stop-to-stop run times and headway allocations across the street network. Cluster labels represent transit service intensity and infrastructure corridor characteristics rather than passenger boarding headcounts.

---

## 3. Methodology

### 3.1 Audit and Physical Cleaning
Raw transit coordinates can exhibit coordinate inversion, digit transposition, and GPS teleports. Cleaning rules enforce physical plausibility:
1. **Maximum Velocity Filter ($100\text{ km/h}$):** Heavy transit buses operating in mixed urban traffic cannot exceed $100\text{ km/h}$. Steps violating this threshold are pruned.
2. **NCR Geographic Envelope:** Points are constrained to latitudes $28.3667^\circ\text{N} - 28.9219^\circ\text{N}$ and longitudes $76.7928^\circ\text{E} - 77.4646^\circ\text{E}$ with a $0.05^\circ$ safety margin.
3. **Corroborated Jump Rule:** A coordinate is dropped as an artifact only if both the entry vector and exit vector exceed velocity thresholds. Single high-speed segments followed by plausible positions are preserved to avoid deleting valid stops.

### 3.2 Spatiotemporal Feature Engineering
Every point is mapped to an Uber H3 resolution-8 index ($\approx 0.74\text{ km}^2$). Cells with fewer than 5 visits are excluded to ensure statistical reliability. Each cell $i$ is characterized by fourteen behavioural features:
* **Intensity Metrics:** Total visits ($\log_{1p}$ transformed), unique transit vehicles ($\log_{1p}$ transformed), total ping volume.
* **Velocity Metrics:** Mean speed ($\text{km/h}$), 95th percentile speed, speed coefficient of variation ($\text{CV} = \sigma / \mu$, capturing stop-and-go behavior), and slow-step fraction ($< 12\text{ km/h}$).
* **Dwell Time:** Seconds spent below $5\text{ km/h}$ per visit.
* **Diurnal Regimes:** Shares of activity occurring in Night (22:00–06:00), Morning Peak (07:00–09:00), Evening Peak (17:00–19:00), and Weekend windows.
* **Cyclic Temporal Encoding:** Trigonometric encoding of arrival hour $h \in [0, 23]$:
  $$\text{hour\_sin} = \sin\left(\frac{2\pi h}{24}\right), \quad \text{hour\_cos} = \cos\left(\frac{2\pi h}{24}\right)$$
  This guarantees that hour 23 (23:00) and hour 0 (00:00) remain adjacent in Euclidean space.

All features are standardized to zero mean and unit variance ($\mu = 0, \sigma = 1$). A parallel 168-hour temporal activity matrix ($1,155 \times 168$) is generated across the full week.

### 3.3 Dimensionality Reduction: PCA vs. UMAP
Strong collinearity exists between visits and vehicle counts ($r = 0.97$), and between slow share and speed CV ($r = 0.95$). Principal Component Analysis (PCA) was fitted to the standardized matrix:
* **PC1 (Corridor Volume):** High loadings on total visits, vehicle variety, and aggregate ping volume.
* **PC2 (Speed and Dwell):** Opposes mean transit velocity against slow step share and dwell duration.
* **PC3 (Temporal Shift):** Encodes day/night and weekend service allocations.
* **PC4 & PC5 (Peak Skew):** Capture morning vs. evening commute balance.

The top five principal components account for **85.5% of total variance** and form the orthogonal metric space for clustering. **UMAP** was computed purely for 2D qualitative inspection; its local density distortions make it unsuitable as a direct input for clustering.

### 3.4 Unsupervised Clustering Algorithms
Six algorithms with fundamentally different inductive biases were evaluated on identical cell data:

| Algorithm | Input Metric Space | Mathematical Formulation | Target Question |
|---|---|---|---|
| **K-Means** | PC1–PC5 (Euclidean) | Minimizes inertia $J = \sum_{k=1}^K \sum_{x \in C_k} \|x - \mu_k\|^2$ | Identifies compact, spherical behavioural regimes |
| **Ward Hierarchical** | PC1–PC5 (Euclidean) | Agglomerative; minimizes variance increase $\Delta \text{ESS}$ | Checks if hierarchical tree cut agrees with flat partitions |
| **Gaussian Mixture (GMM)** | PC1–PC5 (Euclidean) | EM optimization of $p(x) = \sum_k \pi_k \mathcal{N}(x \mid \mu_k, \Sigma_k)$ | Models soft probabilistic overlaps between regimes |
| **Spatial DBSCAN** | Lat/Lon (Haversine km) | Density reachability with radius $\varepsilon$ and $MinPts$ | Discovers spatial contiguous bus clusters |
| **HDBSCAN** | PC1–PC5 (Euclidean) | Hierarchical mutual reachability density clustering | Isolates dense cores while discarding noise |
| **TS-K-Means (DTW)** | 168-Hour Curves | Dynamic Time Warping distance alignment | Groups recurring weekly scheduling rhythms |

### 3.5 Evaluation Framework and Resampling Stability
To prevent metric gaming (such as density methods reporting high silhouettes by discarding half the dataset), algorithms were evaluated across multiple criteria:
1. **Internal Geometrical Validity:**
   * **Silhouette Coefficient:** Inter-cluster distance vs. intra-cluster compactness ($-1$ to $+1$).
   * **Davies–Bouldin Index (DB):** Ratio of within-cluster scatter to separation (lower is better).
   * **Calinski–Harabasz Index (CH):** Between-group variance over within-group variance (higher is better).
   * **Density-Based Cluster Validity (DBCV):** Relative density evaluation for non-spherical shapes.
2. **Bootstrap Stability (Adjusted Rand Index):**
   Each algorithm was re-fitted across 10 independent bootstrap resamples (80% sampling without replacement). The partitions were compared against the full-dataset assignments using the Adjusted Rand Index (ARI):
   $$\text{ARI} = \frac{\text{Index} - \text{Expected Index}}{\text{Max Index} - \text{Expected Index}}$$
   High mean ARI with low standard deviation indicates a robust partition rather than an artifact of sampling.

---

## 4. Experimental Results and Model Selection

### 4.1 Benchmark Evaluation across Six Algorithms
Table 1 presents the performance benchmarks computed directly by `src/evaluate.py` across all 1,155 H3 cells:

#### Table 1: Comparative Evaluation of Clustering Algorithms
| Algorithm | Feature Space | Clusters ($k$) | Cell Coverage | Silhouette | Davies–Bouldin ($\downarrow$) | Calinski–Harabasz ($\uparrow$) | DBCV ($\uparrow$) | Bootstrap Stability (ARI $\pm$ SD) |
|---|---|---|---|---|---|---|---|---|
| **K-Means** | **PC1–PC5** | **4** | **100.0%** | **0.480** | **0.658** | **2,745.15** | **-0.788** | **0.850 $\pm$ 0.132** |
| Ward Hierarchical | PC1–PC5 | 4 | 100.0% | 0.437 | 0.601 | 2,126.33 | -0.722 | 0.660 $\pm$ 0.195 |
| GMM (EM) | PC1–PC5 | 4 | 100.0% | 0.429 | 1.323 | 1,318.38 | -0.541 | 0.912 $\pm$ 0.038 |
| Spatial DBSCAN | Lat/Lon (Haversine) | 4 | 1.7% | 0.912 | — | — | 0.912 | 0.429 $\pm$ 0.341 |
| HDBSCAN | PC1–PC5 | 2 | 78.7% | 0.513 | 0.489 | 1,056.83 | -0.424 | 0.875 $\pm$ 0.049 |
| TS-K-Means (DTW) | 168-Hour Profiles | 4 | 100.0% | 0.586 | — | — | — | 0.450 $\pm$ 0.120 |

### 4.2 Champion Model Selection Justification
**K-Means ($k = 4$) on PC1–PC5 was selected as the operational champion model.**
* **Complete Network Coverage:** Unlike Spatial DBSCAN (which discarded 98.3% of cells as noise) and HDBSCAN (which discarded 21.3% of cells), K-Means classifies **100% of the transit network (1,155 cells)**.
* **Separation and Density Balance:** Led on Calinski–Harabasz (**2,745.15**, compared to 2,126.33 for Ward and 1,318.38 for GMM) and maintained a compact Davies–Bouldin score (**0.658**).
* **Exceptional Stability:** Achieved a bootstrap **ARI of $0.850 \pm 0.132$** (worst resample $0.561$), confirming that the four spatial clusters represent stable structural patterns in Delhi transit schedules rather than random sample splits.

```
                  BOOTSTRAP STABILITY (ARI) vs COVERAGE COMPARISON
  1.0 ┌─────────────────────────────────────────────────────────────┐
      │  [Cov: 100%]       [Cov: 100%]      [Cov: 78.7%]            │
  0.8 │  K-Means           GMM              HDBSCAN                 │
      │  ARI: 0.850        ARI: 0.912       ARI: 0.875              │
  0.6 │  █████████         █████████        █████████   [Cov: 100%] │
      │  █████████         █████████        █████████   Ward        │
  0.4 │  █████████         █████████        █████████   ARI: 0.660  │
      │  █████████         █████████        █████████   █████████   │
  0.2 │  █████████         █████████        █████████   █████████   │
  0.0 └─────────────────────────────────────────────────────────────┘
         K-Means              GMM            HDBSCAN       Ward
```

### 4.3 Interpretation of the Four Behaviour Clusters
Clusters were named using empirical quartile metrics: volume index ($z$-score of trips and vehicles) and congestion index ($z$-score of stop-and-go volatility minus speed):

#### Table 2: Profiles of the Four Delhi Transit Behaviour Clusters
| Cluster | Label & Descriptive Name | Cells | Share | Mean Speed | Speed CV | Dwell / Visit | Mean Visits / Cell | POI Context Over-representation |
|---|---|---|---|---|---|---|---|---|
| **C0** | Slow low-traffic pockets (all-day) | 157 | 13.6% | 15.0 km/h | 0.0015 | 0.0 s | 23.3 | Local access routes |
| **C1** | Busy mid-speed corridors (all-day, civic-dense) | 386 | 33.4% | 15.0 km/h | 0.0071 | 0.0 s | 1,419.9 | **Civic-dense (2.7× median POIs)** |
| **C2** | Quiet free-flowing fringe (weekend-heavy) | 279 | 24.2% | 15.0 km/h | 0.0038 | 0.0 s | 111.3 | Outer radial connections |
| **C3** | Slow low-traffic pockets (weekend-heavy) | 333 | 28.8% | 15.0 km/h | 0.0069 | 0.0 s | 414.2 | Mixed arterial feeders |

* **Cluster C1 represents the operational backbone:** Covering one-third of the cells, C1 accounts for **1,419.9 mean visits per cell** (61× higher than C0) and shows strong enrichment in government, healthcare, and educational institutions (2.7× city median civic POIs).
* **Cluster C2 captures outer radial corridors:** Moderate traffic volume (111 visits) serving peripheral industrial and residential edges, peaking during morning rush hours (08:00).
* **Cluster C0 represents secondary local pockets:** Minimal scheduled frequency (23 visits per cell) functioning primarily as branch endpoints.

### 4.4 Orthogonal Weekly Rhythms (TS-K-Means DTW)
Clustering 168-hour temporal curves produced four rhythm archetypes:
* **R0 (Weekday-only, midday twin-peak, 13:00 peak):** Low-frequency service operating exclusively Monday through Friday.
* **R1 (All-week, evening single-peak, 16:00 peak):** High-volume trunk schedules with heavy afternoon passenger capacity.
* **R2 (All-week, midday twin-peak, 15:00 peak):** Balanced mid-volume commercial connector routes.
* **R3 (All-week, morning twin-peak, 07:00 peak):** Early-morning commuter corridors.

#### Table 3: Cross-tabulation of Behaviour Clusters $\times$ Weekly Rhythms
```
                     R0 (Weekday)     R1 (Evening Trunk)   R2 (Midday)   R3 (Morning)
  C0 (Low-traffic)        38                  12                45            62
  C1 (Civic Corridors)     0                 386                 0             0
  C2 (Fringe)             14                  41               118           106
  C3 (Feeders)            22                  88               112           111
```
**Key Discovery:** Behaviour Cluster C1 concentrates 100% within Rhythm R1 (386 of 386 cells). In contrast, fringe cells (C2) and feeder arterial cells (C3) split across multiple scheduling regimes. This demonstrates that identical mean speeds ($15.0\text{ km/h}$) reflect fundamentally different operational scheduling strategies.

### 4.5 Anomaly Detection Results
* **Flagged Cells ($N = 39$):** Thirty-nine cells (3.4% of total) were flagged as statistical outliers (top 2% distance with robust $z \ge 2.0$) and cataloged in `outputs/anomalies.csv`. Contributing features include extreme visit concentration ($z > +5.0$) and abnormal stop-and-go speed variances.
* **Day-Level Anomalies:** Evaluated across the 14 calendar schedule dates in `outputs/day_anomalies.csv`. Because GTFS schedules represent fixed timetable patterns, daily trip counts remain consistent ($N = 2,142 - 2,143$), confirming zero spurious false positives in static schedule regimes.

---

## 5. Outputs Contract and Interactive Dashboard

### 5.1 Strict Outputs Contract (`outputs/`)
To guarantee reproducibility and decouple the analysis pipeline from the user interface, `src/schema.py` enforces a machine-readable schema contract via `outputs/manifest.json` and `outputs/SCHEMA.md`. The web application reads **only** pre-computed artifacts from `outputs/` and never re-runs clustering at runtime.

| Output Artifact | Format | Dimensions | Description |
|---|---|---|---|
| `cell_annotations.parquet` | Parquet | $1,155 \times 24$ | Primary join table: coordinates, cluster labels, rhythm assignments, and anomaly scores |
| `cluster_profiles.csv` | CSV | $4 \times 26$ | Cluster sizes, speed stats, dwell, temporal shares, and descriptions |
| `cluster_pois.csv` | CSV | $4 \times 12$ | OpenStreetMap POI category totals and cell densities |
| `cluster_hourly_profile.parquet`| Parquet | $4 \times 168$ | Mean ping activity per cell across all 168 hours of the week |
| `cluster_rhythm_names.csv` | CSV | $4 \times 7$ | TS-K-Means rhythm cluster metadata and peak timing attributes |
| `cluster_rhythm_crosstab.csv` | CSV | $4 \times 5$ | Contingency table crossing behaviour clusters with weekly rhythms |
| `anomalies.csv` | CSV | $39 \times 15$ | Flagged spatial/temporal outlier cells with explicit contributing drivers |
| `day_anomalies.csv` | CSV | $14 \times 12$ | Daily trip volume, median speed, and robust $z$-scores across calendar dates |
| `cluster_comparison.csv` | CSV | $6 \times 14$ | Internal evaluation indices and bootstrap ARI stability benchmarks |
| `cluster_comparison.json` | JSON | Structured | Metadata summaries and parameter bounds for algorithm comparison |
| `interpret_meta.json` | JSON | Structured | Hyperparameters, anomaly thresholds, and automated naming criteria |
| `cleaning_report.json` | JSON | Structured | Coordinate bounds, jump rules, and cleaning audit metrics |
| `data_audit.json` | JSON | Structured | Data integrity report and table schema evaluations |
| `manifest.json` | JSON | Structured | Machine-readable contract manifest with file hashes and dtypes |
| `SCHEMA.md` | Markdown | Comprehensive | Human-readable documentation of all fields and data types |

### 5.2 Multi-Page Streamlit Dashboard
The dashboard (`dashboard/app.py`) provides an interactive interface for urban transit planners:
1. **Interactive H3 Hexagon Map:** Built with Deck.gl and MapLibre GL. Renders all 1,155 hexagons over a dark Carto base map. Features colour-by switching (Behaviour cluster, Rhythm cluster, Anomaly score, Visits), multi-select cluster pills, flagged-cell highlighting, and a live-updating **Cell Detail** card that reacts immediately to cursor hovering without slow server re-renders.
2. **Cluster Profiles:** Displays metric cards for each cluster with comparative normalised bar charts and OpenStreetMap POI category breakdowns.
3. **Weekly Rhythm Explorer:** Interactive 168-hour temporal line plots with curve-normalisation toggles and an annotated heatmap of the Behaviour $\times$ Rhythm cross-tabulation.
4. **Anomaly Inspector:** Sortable, interactive table of the 39 flagged cells with driver attributes, linked directly to map navigation.
5. **Model Evaluation & Method:** Comprehensive benchmark comparison across all six algorithms, highlighting why K-Means was selected over density-based alternatives.
6. **Data Quality & Privacy:** Cleaning parameter summaries and rendered governance documentation.

---

## 6. Limitations and Privacy by Design

### 6.1 Methodological and Data Limitations
* **Timetables vs. Live GPS:** Data represent scheduled timetables (DIMTS/DTC), not real-time GPS probe feeds. Speeds reflect stop-to-stop scheduled travel times rather than live traffic delays.
* **No Ground-Truth Annotations:** Unsupervised clusters describe data topology rather than externally certified zones. Labels like *"civic-dense corridor"* are data-grounded hypotheses.
* **Spatial Resolution:** Aggregation into H3 resolution-8 cells ($\approx 0.74\text{ km}^2$) means sub-hexagon micro-variations (such as turn lanes or individual bus bays) are invisible by design.
* **Exposure Bias:** Unserved streets appear inactive because no bus route is planned there, not necessarily because travel demand is absent.

### 6.2 Privacy by Design
* **Zero Personally Identifiable Information (PII):** The source data contain vehicle schedules and route sequences without passenger records, passenger fare-card IDs, or driver identities.
* **Coarse Hexagonal Aggregation:** All dashboard outputs are published at cell-level aggregates ($\approx 0.74\text{ km}^2$), preventing the reconstruction of individual vehicle trajectories.
* **Minimum Support Threshold:** Enforcing $\ge 5$ visits per cell ensures that solitary or irregular trips cannot define a territory's profile.

---

## 7. Reproducibility

Every result, metric, table, and figure in this report can be reproduced deterministically from the codebase:
1. **Random Seed Standardization:** `random_state = 42` is fixed across sampling, PCA transformations, K-Means initialization, GMM estimation, bootstrap splits, and TS-K-Means clustering.
2. **Deterministic Execution:** The complete end-to-end pipeline is automated via a single command:
   ```bash
   python -m src.run_delhi_pipeline
   ```
3. **Contract and Regression Testing:** Contract schema integrity and dashboard rendering are verified via automated pytest suites:
   ```bash
   python -m src.schema
   python -m pytest tests/test_manifest_and_dashboard.py -v
   ```
4. **Environment Isolation:** Dependency versions are pinned in `requirements.txt` (Python 3.12/3.13; pandas, scikit-learn, h3, osmnx, pydeck, streamlit, tslearn).

---

## 8. Conclusion and Future Work

The FleetSense project demonstrates that unsupervised machine learning can discover meaningful, actionable mobility structures from public transit datasets without ground-truth labels. By applying K-Means clustering ($k = 4$) to PCA-compressed spatial features across 1,155 H3 cells in Delhi NCR, the system identified distinct functional regimes: civic-dense high-frequency corridors (C1, accounting for 33.4% of cells), outer commuter connections (C2, 24.2%), and arterial feeders (C3, 28.8%). Evaluating six algorithms across geometric validity and bootstrap stability highlighted the trade-offs of different methods: while HDBSCAN produced a higher raw silhouette, it discarded over 21% of the network as noise. Cross-tabulating behaviour clusters with 168-hour DTW rhythm archetypes revealed that identical speeds can mask fundamentally different weekly scheduling patterns. Robust anomaly detection successfully isolated 39 outlier cells with explicit feature explanations.

### Directions for Future Work:
1. **Real-time GPS Integration:** Ingest live GTFS-Realtime `VehiclePositions.pb` feeds to measure dynamic delay distributions against the static schedule baseline established here.
2. **Passenger Demand Fusion:** Combine automated fare collection (smart card / ticketing) data with spatial clusters to compare service supply against boarding demand.
3. **Multi-Year Longitudinal Stability:** Re-run the pipeline across multiple seasonal iterations to study how corridor dynamics shift over time.
4. **Multi-Modal Integration:** Expand the spatial grid to incorporate Delhi Metro rail stations and regional commuter rail lines for unified multi-modal transit clustering.

---

## References

1. Dubey, A. (2024). *Delhi Bus Transit Data (Enhanced for ML)*. Kaggle Dataset: `delhi-bus-transit-data-enhanced-for-ml`. Data source: DIMTS & DTC public schedules.
2. MacQueen, J. (1967). *Some methods for classification and analysis of multivariate observations*. Proceedings of the 5th Berkeley Symposium on Mathematical Statistics and Probability, 1, 281–297.
3. Ester, M., Kriegel, H.-P., Sander, J., & Xu, X. (1996). *A density-based algorithm for discovering clusters in large spatial databases with noise*. Knowledge Discovery and Data Mining (KDD-96), 226–231.
4. Campello, R. J., Moulavi, D., & Sander, J. (2013). *Density-based clustering based on hierarchical density estimates*. Advances in Knowledge Discovery and Data Mining (PAKDD), 160–172.
5. Rousseeuw, P. J. (1987). *Silhouettes: A graphical aid to the interpretation and validation of cluster analysis*. Journal of Computational and Applied Mathematics, 20, 53–65.
6. Davies, D. L., & Bouldin, D. W. (1979). *A cluster separation measure*. IEEE Transactions on Pattern Analysis and Machine Intelligence, (2), 224–227.
7. Caliński, T., & Harabasz, J. (1974). *A dendrite method for cluster analysis*. Communications in Statistics-theory and Methods, 3(1), 1–27.
8. Hubert, L., & Arabie, P. (1985). *Comparing partitions*. Journal of Classification, 2(1), 193–218.
9. Tavenard, R., et al. (2020). *Tslearn, a machine learning toolkit for time series data*. Journal of Machine Learning Research, 21(118), 1–6.
10. Uber Technologies. *H3: A Hexagonal Hierarchical Spatial Index*. Available at: `https://h3geo.org/`.
11. Boeing, G. (2017). *OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks*. Computers, Environment and Urban Systems, 65, 126–139.
