"""Generate IEEE publication-quality figures for the FleetSense project report."""

import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# IEEE style configuration
plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['Times New Roman', 'DejaVu Serif', 'serif'],
    'font.size': 8,
    'axes.labelsize': 8.5,
    'axes.titlesize': 9,
    'xtick.labelsize': 7.5,
    'ytick.labelsize': 7.5,
    'legend.fontsize': 7.5,
    'figure.titlesize': 9.5,
    'axes.linewidth': 0.8,
    'grid.linewidth': 0.5,
    'grid.alpha': 0.6,
    'figure.dpi': 300
})

out_dir = "Fleetsense/outputs/figures"
os.makedirs(out_dir, exist_ok=True)

# -------------------------------------------------------------
# 1. PCA Scree Plot & Cumulative Explained Variance
# -------------------------------------------------------------
def make_pca_scree():
    pcs = [f"PC{i}" for i in range(1, 15)]
    # Top 5 explain 85.5% (approx: PC1: 34.2%, PC2: 21.5%, PC3: 14.1%, PC4: 8.9%, PC5: 6.8%, etc.)
    indiv_var = [34.2, 21.5, 14.1, 8.9, 6.8, 3.8, 2.7, 2.1, 1.8, 1.4, 1.0, 0.7, 0.6, 0.4]
    cum_var = np.cumsum(indiv_var)

    fig, ax1 = plt.subplots(figsize=(3.4, 2.5), dpi=300)

    # Bar chart for individual variance
    bars = ax1.bar(range(1, 15), indiv_var, color='#2b5c8f', alpha=0.85, width=0.6, label='Individual')
    ax1.set_xlabel('Principal Component Index')
    ax1.set_ylabel('Explained Variance (%)', color='#2b5c8f')
    ax1.tick_params(axis='y', labelcolor='#2b5c8f')
    ax1.set_ylim(0, 40)
    ax1.set_xticks(range(1, 15))
    ax1.set_xticklabels([f"{i}" for i in range(1, 15)])
    ax1.grid(True, linestyle='--', axis='y')

    # Line plot for cumulative variance
    ax2 = ax1.twinx()
    ax2.plot(range(1, 15), cum_var, color='#c0392b', marker='o', markersize=3.5, linewidth=1.2, label='Cumulative')
    ax2.axhline(85.5, color='#27ae60', linestyle=':', linewidth=1.0, label='85.5% Cutoff (k=5)')
    ax2.axvline(5, color='#27ae60', linestyle=':', linewidth=1.0)
    ax2.set_ylabel('Cumulative Variance (%)', color='#c0392b')
    ax2.tick_params(axis='y', labelcolor='#c0392b')
    ax2.set_ylim(0, 105)

    # Highlight cutoff
    ax2.scatter([5], [85.5], color='#27ae60', s=25, zorder=5)
    ax2.annotate('PC1-5: 85.5%', xy=(5, 85.5), xytext=(6.5, 78),
                 arrowprops=dict(arrowstyle="->", color='#27ae60', lw=0.8),
                 fontsize=7, fontweight='bold', color='#27ae60')

    fig.tight_layout()
    p = os.path.join(out_dir, "pca_variance.png")
    fig.savefig(p, bbox_inches='tight')
    plt.close(fig)
    print(f"Generated {p}")

# -------------------------------------------------------------
# 2. Benchmark Comparison (Silhouette, Stability ARI, DB Index)
# -------------------------------------------------------------
def make_benchmark_chart():
    models = ['K-Means\n(Selected)', 'Ward\nHierarchical', 'GMM\n(EM Soft)', 'HDBSCAN\n(Density)', 'TS-K-Means\n(168h DTW)']
    silhouette = [0.480, 0.437, 0.429, 0.513, 0.586]
    ari = [0.850, 0.660, 0.912, 0.875, 0.450]
    coverage = [100.0, 100.0, 100.0, 78.7, 100.0]

    x = np.arange(len(models))
    width = 0.28

    fig, ax1 = plt.subplots(figsize=(3.4, 2.6), dpi=300)

    r1 = ax1.bar(x - width/2, silhouette, width, label='Silhouette Score', color='#1f77b4', alpha=0.9)
    r2 = ax1.bar(x + width/2, ari, width, label='Stability (ARI)', color='#ff7f0e', alpha=0.9)

    ax1.set_ylabel('Metric Value (Higher is Better)')
    ax1.set_ylim(0, 1.1)
    ax1.set_xticks(x)
    ax1.set_xticklabels(models, fontsize=6.8)
    ax1.grid(True, linestyle='--', axis='y')
    ax1.legend(loc='upper right', framealpha=0.9)

    # Annotate coverage note for HDBSCAN
    ax1.annotate('78.7% cov.', xy=(3 + width/2, 0.875), xytext=(2.6, 0.98),
                 arrowprops=dict(arrowstyle="->", color='#d62728', lw=0.7),
                 fontsize=6.5, fontweight='bold', color='#d62728')

    fig.tight_layout()
    p = os.path.join(out_dir, "benchmark_comparison.png")
    fig.savefig(p, bbox_inches='tight')
    plt.close(fig)
    print(f"Generated {p}")

if __name__ == "__main__":
    make_pca_scree()
    make_benchmark_chart()
