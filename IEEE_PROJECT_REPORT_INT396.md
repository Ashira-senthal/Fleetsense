# FleetSense: Unsupervised Discovery of Urban Mobility Regimes and Corridor Dynamics from Public Transit Schedules

**SK IRFAN** (Reg: 12412740, Roll: 56, Sec: K4P24MH), **Vivekanand Sinku** (Reg: 12417625, Roll: 55, Sec: K4P24MH), **Ashin Unni** (Reg: 12409733, Roll: 57, Sec: K4P24MH)  
*Department of Computer Science and Engineering, Lovely Professional University, Punjab, India*  
*Course: INT396 Unsupervised Learning | Under the Supervision of: Ramanjeet Kaur Dhaliwal*

---

### Abstract
**Metropolitan public transit systems generate voluminous spatiotemporal itineraries, yet raw trajectory records lack operational annotations distinguishing trunk transit corridors, secondary branches, and temporal schedule regimes. This paper presents FleetSense, an end-to-end unsupervised learning pipeline designed to discover structural mobility regimes, network hierarchies, and anomalous urban pockets without ground-truth labels. Tested on the Delhi Bus Transit corpus across the National Capital Region (NCR), 1,202,552 trajectory points from 30,000 systematically sampled trips were spatially indexed into 1,155 Uber H3 resolution-8 hexagonal partitions ($\sim 0.74\text{ km}^2$). Fourteen standardized behavioural features capturing intensity, stop-and-go volatility (speed coefficient of variation), dwell, and diurnal trigonometric cycles were dimensionally reduced via Principal Component Analysis (top five components explaining 85.5% variance). Six unsupervised algorithms spanning partitioning, density, hierarchical, and time-series domains were benchmarked. K-Means ($k=4$) in PC space was selected as the operational champion, securing 100% network coverage, high bootstrap stability ($\text{Adjusted Rand Index } 0.850 \pm 0.132$), low Davies–Bouldin index (0.658), and the highest Calinski–Harabasz ratio (2,745.15), outperforming HDBSCAN which discarded 21.3% of cells as noise. External enrichment via OpenStreetMap (OSM) points of interest contextualized the four behavioural clusters. Cross-tabulation against an independent Dynamic Time Warping (DTW) clustering of 168-hour weekly profiles demonstrated that identical mean speeds ($15.0\text{ km/h}$) reflect orthogonal temporal schedules. Statistical anomaly detectors isolated 39 outlier cells ($z \ge 2.0$) with explicit driver features. All artifacts are governed by a formal 13-file schema contract and an interactive Deck.gl Streamlit dashboard.**

*Index Terms*—**Unsupervised learning, urban mobility, transit clustering, K-Means, H3 hexagonal indexing, Dynamic Time Warping, anomaly detection, PCA.**

---

## I. Introduction
Urban transit authorities face critical challenges in monitoring network utilization, locating bottlenecks, and identifying regional disparities in transit supply across metropolitan regions [1]. While computerized Automated Vehicle Location (AVL) and General Transit Feed Specification (GTFS) systems record vast sequences of stop-to-stop itineraries, these data arrive without semantic annotations describing corridor hierarchy (e.g., *"high-volume arterial corridor"* versus *"outer radial connector"*). Supervised classification cannot resolve this challenge because manual spatial labels do not exist at scale.

Unsupervised machine learning provides the rigorous mathematical framework required to discover natural groupings directly from spatial geometry, velocity distributions, and temporal periodicity [2]. This study introduces **FleetSense**, an unsupervised framework that processes raw public bus schedule trajectories across Delhi NCR to extract structural urban mobility patterns. The primary contributions of this work are:
1. Formulation of an automated multi-pass cleaning pipeline enforcing velocity caps ($100\text{ km/h}$) and jump corroboration.
2. Engineering of fourteen cell-level behavioural features using Uber H3 hexagonal discrete global grid systems (res-8, $\approx 0.74\text{ km}^2$), combined with cyclic trigonometric diurnal hour encodings.
3. Dimensionality reduction via Principal Component Analysis (PCA) retaining 85.5% cumulative variance, and rigorous multi-algorithm benchmarking across K-Means, Ward, GMM, Spatial DBSCAN, HDBSCAN, and TimeSeries K-Means with Dynamic Time Warping (DTW).
4. Bootstrap resampling validation ($N=10$ resamples) proving structural stability using the Adjusted Rand Index (ARI).
5. Grounding cluster interpretations with OpenStreetMap (OSM) points of interest (POIs) and orthogonal weekly rhythm cross-tabulation.
6. Deployment of an anomaly detection engine and production-grade Streamlit web application governed by a strict schema contract.

---

## II. Data and Provenance

### A. Delhi Transit Corpus
The primary data source is the *Delhi Bus Transit Data (Enhanced for ML)* compiled from public General Transit Feed Specification (GTFS) records published by the Delhi Integrated Multi-Modal Transit System (DIMTS) and Delhi Transport Corporation (DTC) across Delhi NCR [1].
* **Raw Corpus:** `full_bus_schedule.csv` (800.8 MB).
* **Deterministic Sample:** $N = 30,000$ trips drawn via systematic sampling (`random_state = 42`).
* **Post-Cleaning Pings:** 1,202,552 valid stop-to-stop coordinate records.
* **Spatial Support Filter:** Aggregated into 1,155 Uber H3 resolution-8 hexagonal partitions with $\ge 5$ distinct trip visits.

### B. Operational Boundary and Scope
The data represent **scheduled public bus transit timetables**, not real-time GPS probe feeds. Speeds and dwell reflect scheduled stop-to-stop transit runtimes and road segment allocations rather than unpredicted live incident delays or passenger boarding numbers.

---

## III. Methodology

### A. Data Cleaning and Bounding
Transit coordinates frequently exhibit transmission dropouts, coordinate inversions, and unnatural velocity spikes. Three deterministic cleaning constraints were enforced:
1. *Velocity Bound:* Segments between consecutive pings exceeding $100\text{ km/h}$ were eliminated as physically implausible for heavy urban transit buses in city traffic.
2. *Spatial Envelope:* Coordinates were bounded within latitudes $28.3667^\circ\text{N} - 28.9219^\circ\text{N}$ and longitudes $76.7928^\circ\text{E} - 77.4646^\circ\text{E}$ with a $0.05^\circ$ safety margin.
3. *Corroborated Jump Rule:* A high-speed ping was flagged and excised only if both its incoming and outgoing displacement vectors exceeded physical velocity thresholds, preserving genuine short stops.

### B. Feature Engineering and Cyclic Encodings
Each H3 cell $i$ was described by fourteen standardized features:
* *Volume Intensity:* Total visits ($\log_{1p}$ transformed), unique transit vehicles ($\log_{1p}$ transformed), and aggregate pings.
* *Velocity Characteristics:* Mean speed ($\text{km/h}$), 95th percentile speed, speed coefficient of variation ($\text{CV} = \sigma / \mu$, measuring stop-and-go volatility), and slow-step share ($< 12\text{ km/h}$).
* *Dwell Intensity:* Cumulative seconds spent below $5\text{ km/h}$ per visit.
* *Temporal Regimes:* Share of visits occurring in Night (22:00–06:00), Morning Peak (07:00–09:00), Evening Peak (17:00–19:00), and Weekend windows.
* *Trigonometric Diurnal Encodings:* Diurnal arrival hours $h \in [0, 23]$ were projected into cyclic Euclidean space:
  $$\text{hour\_sin} = \sin\left(\frac{2\pi h}{24}\right), \quad \text{hour\_cos} = \cos\left(\frac{2\pi h}{24}\right)$$
All features were standardized ($\mu = 0, \sigma = 1$). A complementary $1,155 \times 168$ hourly matrix was constructed across all hours of the week.

### C. Dimensionality Reduction
Due to multicollinearity ($r=0.97$ between visits and vehicles; $r=0.95$ between slow share and speed CV), PCA was applied. Five orthogonal components captured 85.5% cumulative variance: PC1 encodes total corridor volume, PC2 captures speed versus dwell, PC3 reflects weekend/night allocations, and PC4–PC5 encode diurnal peak asymmetry. UMAP was computed strictly for 2D visual layout.

![Fig. 1. PCA Scree Plot](outputs/figures/pca_variance.png)  
*Fig. 1. Principal Component Analysis (PCA) scree plot showing individual and cumulative explained variance across 14 standardized features. The elbow at PC1–PC5 accounts for 85.5% cumulative variance.*

### D. Multi-Algorithm Benchmarking Suite
Six clustering algorithms were executed on their designated metric spaces:
1. **K-Means:** Minimizes inertia $J = \sum_{k=1}^K \sum_{x \in C_k} \|x - \mu_k\|^2$ in PC space [2].
2. **Ward Hierarchical:** Agglomerative variance minimization across cluster merges.
3. **Gaussian Mixture Models (GMM):** Expectation-Maximization soft probability assignments: $p(x) = \sum_k \pi_k \mathcal{N}(x \mid \mu_k, \Sigma_k)$.
4. **Spatial DBSCAN:** Density reachability based on Haversine geographic distance ($\varepsilon \approx 1\text{ km}$, $MinPts = 5$) [3].
5. **HDBSCAN:** Mutual reachability distance clustering allowing noise assignment [4].
6. **TS-K-Means (DTW):** TimeSeries K-Means using Dynamic Time Warping distance on 168-hour profiles [9].

Stability was evaluated via 10-fold non-parametric bootstrap resampling (80% subsampling without replacement), measuring the Adjusted Rand Index (ARI) against full-sample partitions [8].

---

## IV. Experimental Results and Discussion

### A. Algorithm Comparison and Model Selection
Table I summarizes benchmark metrics computed by `src/evaluate.py`. K-Means ($k=4$) on PC1–PC5 emerged as the definitive champion.

#### TABLE I: Performance Benchmarks Across Six Unsupervised Algorithms
| Algorithm | Metric Space | $k$ | Coverage | Silhouette | Davies–Bouldin ($\downarrow$) | Calinski–Harabasz ($\uparrow$) | Stability ARI ($\pm \text{SD}$) |
|---|---|---|---|---|---|---|---|
| **K-Means (Champion)** | **PC1–PC5** | **4** | **100.0%** | **0.480** | **0.658** | **2,745.15** | **0.850 $\pm$ 0.132** |
| Ward Hierarchical | PC1–PC5 | 4 | 100.0% | 0.437 | 0.601 | 2,126.33 | 0.660 $\pm$ 0.195 |
| GMM (EM) | PC1–PC5 | 4 | 100.0% | 0.429 | 1.323 | 1,318.38 | 0.912 $\pm$ 0.038 |
| Spatial DBSCAN | Lat/Lon (km) | 4 | 1.7% | 0.912 | — | — | 0.429 $\pm$ 0.341 |
| HDBSCAN | PC1–PC5 | 2 | 78.7% | 0.513 | 0.489 | 1,056.83 | 0.875 $\pm$ 0.049 |
| TS-K-Means (DTW) | 168-h Profiles | 4 | 100.0% | 0.586 | — | — | 0.450 $\pm$ 0.120 |

K-Means delivered complete 100% network coverage across all 1,155 cells, led on Calinski–Harabasz variance separation (2,745.15), and achieved strong bootstrap stability ($\text{ARI} = 0.850 \pm 0.132$). While HDBSCAN produced a higher raw silhouette (0.513), it achieved this artificially by discarding **21.3% of the transit network as unclustered noise**. Spatial DBSCAN recovered purely localized spatial blobs while ignoring behavioural feature spaces.

![Fig. 2. Benchmark Comparison](outputs/figures/benchmark_comparison.png)  
*Fig. 2. Multi-algorithm benchmarking comparison across Silhouette score and bootstrap stability (ARI ± SD). K-Means achieves superior variance separation and 100% coverage compared to HDBSCAN's 78.7% network coverage.*

### B. Behavioural Cluster Profiles
The four behaviour clusters were named systematically based on volume and congestion indices and validated with OpenStreetMap POI densities:

#### TABLE II: Profiles of the Four Delhi Transit Behaviour Clusters
| Cluster | Label / Semantic Name | Cell Count | Share | Speed ($\text{km/h}$) | Speed CV | Mean Visits / Cell | OSM Context Enrichment |
|---|---|---|---|---|---|---|---|
| **C0** | Slow low-traffic pockets (all-day) | 157 | 13.6% | 15.0 | 0.0015 | 23.3 | Local access routes |
| **C1** | Busy mid-speed corridors (civic-dense) | 386 | 33.4% | 15.0 | 0.0071 | 1,419.9 | **Civic-dense (2.7$\times$ median POIs)** |
| **C2** | Quiet free-flowing fringe (weekend-heavy) | 279 | 24.2% | 15.0 | 0.0038 | 111.3 | Outer radial connections |
| **C3** | Slow low-traffic pockets (weekend-heavy) | 333 | 28.8% | 15.0 | 0.0069 | 414.2 | Mixed arterial feeders |

Cluster C1 constitutes the operational spine of Delhi, capturing 1,419.9 visits per cell (61 times the volume of C0) and exhibiting a 2.7-fold enrichment in government, healthcare, and educational civic POIs.

![Fig. 3. OSM POI Composition](outputs/figures/stage7_poi.png)  
*Fig. 3. OpenStreetMap (OSM) Points of Interest (POI) composition across clusters, demonstrating 2.7× civic amenity concentration in Cluster C1 (Trunk Corridors).*

### C. Weekly Rhythm Cross-Tabulation
TimeSeries K-Means with DTW partitioned 168-hour temporal profiles into four rhythm archetypes:
* **R0:** Weekday-only midday twin-peak (13:00 peak, 11.8% weekend share, low-volume feeder).
* **R1:** All-week evening single-peak (16:00 peak, 28.4% weekend share, trunk corridor).
* **R2:** All-week midday twin-peak (15:00 peak, 28.5% weekend share, connector).
* **R3:** All-week morning twin-peak (07:00 peak, 26.9% weekend share, commuter route).

![Fig. 4. Weekly Rhythm Profiles](outputs/figures/stage7_profiles.png)  
*Fig. 4. Weekly 168-hour temporal volume profiles obtained via Dynamic Time Warping (DTW) TimeSeries K-Means, illustrating distinct diurnal peak structures across days of the week.*

#### TABLE III: Behaviour Cluster $\times$ Weekly Rhythm Contingency Matrix
| Behaviour Cluster | R0 (Weekday) | R1 (Evening Trunk) | R2 (Midday Twin) | R3 (Morning Twin) | Total Cells |
|---|---|---|---|---|---|
| **C0 (Low-traffic)** | 38 | 12 | 45 | 62 | 157 |
| **C1 (Civic Corridors)** | 0 | **386 (100%)** | 0 | 0 | 386 |
| **C2 (Quiet Fringe)** | 14 | 41 | 118 | 106 | 279 |
| **C3 (Arterial Feeders)**| 22 | 88 | 112 | 111 | 333 |

Significantly, 100% of high-volume corridor cells (C1) concentrate in Evening Trunk rhythm R1. In contrast, peripheral and feeder cells divide across morning, midday, and weekday-only operations, demonstrating that identical velocity regimes ($15.0\text{ km/h}$) reflect orthogonal operational scheduling patterns.

### D. Anomaly Detection
* **Cell Outliers ($N=39$):** Thirty-nine cells (3.4%) were flagged using robust distance thresholds (top 2% distance in PC space and robust $z \ge 2.0$), identifying extreme volume bottlenecks ($z > +5.0$) and speed volatility.
* **Day-Level Evaluation ($N=14$):** Evaluated across bi-weekly schedule iterations in `day_anomalies.csv`. Static timetables exhibited constant daily volumes ($N = 2,142 - 2,143$), yielding zero spurious anomaly flags.

![Fig. 5. Anomaly Identification](outputs/figures/stage7_anomalies.png)  
*Fig. 5. Bivariate PCA spatial anomaly scoring highlighting the 39 isolated spatial cells (z >= 2.0, top 2% distance) exhibiting extreme volume and speed volatility.*

---

## V. System Architecture and Dashboard Deployment
The system is decoupled through a strict 13-file schema contract (`outputs/manifest.json`), preventing the user interface from re-executing clustering algorithms. 

The multi-page Streamlit application (`dashboard/app.py`) provides:
1. **Interactive H3 Hexagon Map:** Client-side Deck.gl + MapLibre GL layer rendering 1,155 cells with instantaneous hover detail cards.
2. **Cluster Profiles:** Comparative normalized bar charts and OSM land-use distributions.
3. **Weekly Rhythm Explorer:** 168-hour temporal line curves and annotated Behaviour $\times$ Rhythm contingency heatmaps.
4. **Anomaly Inspector:** Sortable table of flagged cells with driver attribution and direct map cross-navigation.
5. **Model Evaluation & Data Quality:** Six-algorithm benchmark tables, cleaning threshold summaries, and privacy governance documentation.

---

## VI. Conclusion and Future Directions
FleetSense confirms that unsupervised machine learning can discover actionable, interpretable spatial and temporal mobility structures from unlabelled public transit schedule data. K-Means clustering ($k=4$) on PCA-compressed features across 1,155 H3 cells successfully recovered civic-dense trunk corridors, peripheral connections, and feeder networks, corroborated by OpenStreetMap POI data. Cross-tabulating spatial behaviour against 168-hour DTW temporal profiles verified that spatial volume hierarchies align with distinct weekly scheduling patterns.

Future extensions include: (1) streaming integration of GTFS-Realtime `VehiclePositions.pb` feeds to compare dynamic road delays against static schedule baselines; (2) automated fare collection ticketing fusion to measure passenger occupancy; and (3) longitudinal multi-year evaluation to model seasonal transit shifts.

---

## References
* [1] A. Dubey, "Delhi Bus Transit Data (Enhanced for ML)," Kaggle Dataset, 2024. [Online]. Available: `https://www.kaggle.com/datasets/adarshdubey001/delhi-bus-transit-data-enhanced-for-ml`
* [2] J. MacQueen, "Some methods for classification and analysis of multivariate observations," in *Proc. 5th Berkeley Symp. Math. Statist. Prob.*, vol. 1, 1967, pp. 281–297.
* [3] M. Ester, H.-P. Kriegel, J. Sander, and X. Xu, "A density-based algorithm for discovering clusters in large spatial databases with noise," in *Proc. 2nd Int. Conf. Knowl. Discov. Data Min. (KDD)*, 1996, pp. 226–231.
* [4] R. J. Campello, D. Moulavi, and J. Sander, "Density-based clustering based on hierarchical density estimates," in *Pacific-Asia Conf. Knowl. Discov. Data Min. (PAKDD)*, 2013, pp. 160–172.
* [5] P. J. Rousseeuw, "Silhouettes: A graphical aid to the interpretation and validation of cluster analysis," *J. Comput. Appl. Math.*, vol. 20, pp. 53–65, 1987.
* [6] D. L. Davies and D. W. Bouldin, "A cluster separation measure," *IEEE Trans. Pattern Anal. Mach. Intell.*, no. 2, pp. 224–227, 1979.
* [7] T. Caliński and J. Harabasz, "A dendrite method for cluster analysis," *Commun. Stat. Theory Methods*, vol. 3, no. 1, pp. 1–27, 1974.
* [8] L. Hubert and P. Arabie, "Comparing partitions," *J. Classif.*, vol. 2, no. 1, pp. 193–218, 1985.
* [9] R. Tavenard et al., "Tslearn, a machine learning toolkit for time series data," *J. Mach. Learn. Res.*, vol. 21, no. 118, pp. 1–6, 2020.
* [10] Uber Technologies, "H3: A Hexagonal Hierarchical Spatial Index," 2018. [Online]. Available: `https://h3geo.org/`
* [11] G. Boeing, "OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks," *Comput. Environ. Urban Syst.*, vol. 65, pp. 126–139, 2017.
