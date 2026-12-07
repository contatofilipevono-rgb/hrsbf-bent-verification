"""
Generate publication-grade vector PDF figures (plus PNG previews for visual QA)
for Paper 4 (`manuscript_triorthogonal_codes.tex`) directly from verified JSON data:
  1. `fig_gamma_frontier.pdf`: Distillation exponent gamma vs blocklength n
  2. `fig_distillation_7165.pdf`: Single-round (Cultivation regime) & 2-level hybrid distillation overhead
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PAPER_DIR = Path(__file__).resolve().parent
REPO_ROOT = PAPER_DIR.parent
DIST_JSON = (
    REPO_ROOT
    / "research_updates"
    / "2026_12_06_triorthogonal_ccz_codes"
    / "gamma_below_1"
    / "independent_cert_7165"
    / "distillation_benchmarks.json"
)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman", "Computer Modern Roman"],
    "mathtext.fontset": "cm",
    "font.size": 9.5,
    "axes.labelsize": 10,
    "axes.titlesize": 10.5,
    "legend.fontsize": 8.2,
    "xtick.labelsize": 8.8,
    "ytick.labelsize": 8.8,
    "axes.linewidth": 0.9,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})


def make_fig1_gamma_frontier():
    fig, ax = plt.subplots(figsize=(7.2, 4.3))

    # Baselines: (n, gamma, label, dx_pt, dy_pt, ha)
    baselines = [
        (15, math.log(15) / math.log(3), r"BK $[\![15,1,3]\!]$", 7, 4, "left"),
        (49, math.log(49) / math.log(5), r"BH $[\![49,1,5]\!]$", 8, 2, "left"),
        (95, math.log(95) / math.log(7), r"RM $[\![95,1,7]\!]$", 8, -7, "left"),
        (887, math.log(887 / 137) / math.log(5), r"HH $[\![887,137,5]\!]$", -8, 12, "right"),
        (912, math.log(912 / 112) / math.log(6), r"HH $[\![912,112,6]\!]$", 8, 2, "left"),
        (937, math.log(937 / 87) / math.log(7), r"HH $[\![937,87,7]\!]$", 8, 13, "left"),
    ]

    # Our certified finite codes (Families 2 & 4)
    ours_gt1 = [
        (63, math.log(63 / 9) / math.log(3), r"$[\![63,9,3]\!]$ (Fam. 2)", 7, 3, "left"),
        (93, math.log(93 / 3) / math.log(5), r"$[\![93,3,5]\!]$ (Fam. 2)", 7, -2, "left"),
        (1023, math.log(1023 / 33) / math.log(7), r"$[\![1023,33,7]\!]$ (Fam. 2)", 7, -3, "left"),
        (880, math.log(880 / 144) / math.log(5), r"$[\![880,144,5]\!]$ ($H_{11}$)", -8, -11, "right"),
        (914, math.log(914 / 110) / math.log(6), r"$[\![914,110,6]\!]$ ($H_{11}$)", 8, -11, "left"),
    ]

    # Asymptotic Hastings-Haah threshold point (n ~ 2^58, gamma < 1; limit 0.678)
    hh_asymp_n = 2**58  # ~2.88e17

    # Shaded sub-unity region gamma < 1
    ax.axhspan(0.55, 1.0, color="#e8f5e9", alpha=0.55, zorder=0)
    ax.axhline(1.0, color="#c62828", linestyle="--", linewidth=1.3, zorder=1, label=r"Sublogarithmic barrier $\gamma = 1$")
    ax.axhline(math.log(3) / math.log(2), color="#757575", linestyle=":", linewidth=1.0, zorder=1, label=r"BH $[\![3k+8,k,2]\!]$ limit ($\log_2 3 \approx 1.585$)")

    # Plot baselines
    ax.scatter(
        [b[0] for b in baselines], [b[1] for b in baselines],
        marker="s", s=46, facecolor="#ffffff", edgecolor="#37474f", linewidth=1.3, zorder=3,
        label="Literature baselines (BK, BH, HH)",
    )
    for n, g, lbl, dx, dy, ha in baselines:
        ax.annotate(lbl, (n, g), xytext=(dx, dy), textcoords="offset points", fontsize=7.6, color="#37474f", ha=ha)

    # Plot our Family 2 & RM(3,10) codes
    ax.scatter(
        [o[0] for o in ours_gt1], [o[1] for o in ours_gt1],
        marker="o", s=50, color="#1565c0", edgecolor="white", linewidth=0.7, zorder=4,
        label=r"This work (certified, $\gamma > 1$)",
    )
    for n, g, lbl, dx, dy, ha in ours_gt1:
        ax.annotate(lbl, (n, g), xytext=(dx, dy), textcoords="offset points", fontsize=7.6, color="#0d47a1", ha=ha)

    # Plot our star flagship [[7165, 1027, 7]]
    n_star = 7165
    g_star = math.log(7165 / 1027) / math.log(7)
    ax.scatter(
        [n_star], [g_star],
        marker="*", s=240, color="#d32f2f", edgecolor="#212121", linewidth=0.8, zorder=6,
        label=r"This work: $[\![7165,1027,7]\!]$ ($\gamma = 0.9983 < 1$)",
    )
    ax.annotate(
        r"$\mathbf{[\![7165,1027,7]\!]}$" + "\n" + r"$\gamma = 0.9983 < 1$ ($s=66$)",
        (n_star, g_star), xytext=(0, -34), textcoords="offset points",
        fontsize=8.3, color="#b71c1c", ha="center", fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.25", fc="#fff8f8", ec="#d32f2f", lw=0.8),
        arrowprops=dict(arrowstyle="->", color="#b71c1c", lw=0.9),
    )

    # Plot Hastings-Haah asymptotic threshold (n ~ 2^58)
    ax.scatter(
        [hh_asymp_n], [0.995],
        marker="D", s=55, facecolor="#ffb300", edgecolor="#5d4037", linewidth=1.1, zorder=5,
        label=r"HH (2018) first $\gamma < 1$ RM ($n \approx 2^{58}$)",
    )
    ax.annotate(
        r"HH (2018) RM" + "\n" + r"$n \approx 2^{58}$",
        (hh_asymp_n, 0.995), xytext=(0, -34), textcoords="offset points",
        fontsize=7.8, color="#5d4037", ha="center",
        arrowprops=dict(arrowstyle="->", color="#5d4037", lw=0.8),
    )

    # 14-order-of-magnitude span arrow between 7165 and 2^58
    ax.annotate(
        "", xy=(n_star * 2.5, 0.905), xytext=(hh_asymp_n / 3.5, 0.905),
        arrowprops=dict(arrowstyle="<->", color="#2e7d32", lw=1.35),
    )
    ax.text(
        math.sqrt(n_star * hh_asymp_n), 0.925,
        r"$4.0 \times 10^{13}\times$ smaller finite blocklength ($\sim 14$ orders of magnitude)",
        ha="center", va="bottom", fontsize=8.0, color="#1b5e20", fontweight="bold",
    )

    ax.set_xscale("log")
    ax.set_xlim(0.7, 5e19)
    ax.set_ylim(0.62, 2.70)
    ax.set_xlabel(r"Physical blocklength $n$ (log scale)")
    ax.set_ylabel(r"Distillation exponent $\gamma = \log(n/k)/\log(d_Z)$")
    ax.set_title(r"Explicit Binary Triorthogonal $T$-Distillation Codes: Breaking $\gamma < 1$ at $n = 7{,}165$")
    ax.grid(True, which="major", linestyle=":", alpha=0.45)
    ax.legend(loc="upper right", framealpha=0.94, edgecolor="#bdbdbd")
    fig.tight_layout()

    out_pdf = PAPER_DIR / "fig-gamma-frontier.pdf"
    out_png = PAPER_DIR / "preview-fig-gamma-frontier.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {out_pdf} and {out_png}")


def make_fig2_distillation():
    data = json.loads(DIST_JSON.read_text(encoding="utf-8"))
    sr = data["single_round_benchmarks"]
    h2 = data["hybrid_2level_benchmarks"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.1))

    # --- Panel (a): Single-round overhead in Cultivation / low-p regime ---
    # Generate dense smooth curves matching the exact formulas in compute_distillation_benchmarks.py
    p_sr = np.logspace(-5, -3.15, 220)
    # 7165: p_acc = (1 - p)^7165 + 2^-66 (negligible here)
    ov_7165 = (7165.0 / 1027.0) / np.power(1.0 - p_sr, 7165)
    ov_937 = (937.0 / 87.0) / np.power(1.0 - p_sr, 937)
    ov_15 = 15.0 / (np.power(1.0 - p_sr, 15) + 15.0 * np.power(p_sr, 1) * 0 + 35.0 * np.power(p_sr, 3) * np.power(1.0 - p_sr, 12))
    # Exact [15,11,3] Hamming weight enumerator for 15-to-1 acceptance
    # Use JSON exact points as markers!
    p_pts_sr = [row["p_in"] for row in sr if row["p_in"] <= 5e-4]
    y_7165_pts = [row["code_7165_1027_7"]["overhead_per_T"] for row in sr if row["p_in"] <= 5e-4]
    y_937_pts = [row["hh_937_87_7"]["overhead_per_T"] for row in sr if row["p_in"] <= 5e-4]
    y_15_pts = [row["bh_15_1_3_L1"]["overhead_per_T"] for row in sr if row["p_in"] <= 5e-4]
    y_49_pts = [row["bh_49_1_5"]["overhead_per_T"] for row in sr if row["p_in"] <= 5e-4]

    ax1.axvspan(1e-5, 1.2e-4, color="#e3f2fd", alpha=0.55, zorder=0, label=r"Cultivation regime ($p_{\mathrm{in}} \lesssim 10^{-4}$)")
    ax1.plot(p_sr, ov_7165, color="#c62828", lw=2.0, label=r"$[\![7165,1027,7]\!]$ ($P_{\mathrm{blk}} \approx 2.6\times 10^{-25}$ at $10^{-4}$)")
    ax1.scatter(p_pts_sr, y_7165_pts, color="#c62828", s=26, zorder=5)

    ax1.plot(p_sr, ov_937, color="#ef6c00", lw=1.6, ls="--", label=r"HH $[\![937,87,7]\!]$")
    ax1.scatter(p_pts_sr, y_937_pts, color="#ef6c00", marker="s", s=22, zorder=4)

    ax1.plot(p_pts_sr, y_15_pts, color="#37474f", lw=1.4, ls=":", marker="^", ms=4.5, label=r"BK $[\![15,1,3]\!]$ ($p_{\mathrm{out}}=3.5\times 10^{-11}$ at $10^{-4}$)")
    ax1.plot(p_pts_sr, y_49_pts, color="#6a1b9a", lw=1.3, ls="-.", marker="v", ms=4.2, label=r"BH $[\![49,1,5]\!]$")

    # Mark crossover p = 6.97e-5 and Cultivation point p = 1e-4
    ax1.scatter([6.97e-5], [11.50], color="#2e7d32", s=38, zorder=6)
    ax1.annotate(
        r"Crossover $p=6.97\times 10^{-5}$",
        (6.97e-5, 11.50), xytext=(-14, -24), textcoords="offset points",
        fontsize=7.6, color="#1b5e20", ha="right",
        arrowprops=dict(arrowstyle="->", color="#1b5e20", lw=0.8),
    )
    ax1.annotate(
        r"$14.28\,T$/out ($<15.02$)",
        (1e-4, 14.28), xytext=(-18, 26), textcoords="offset points",
        fontsize=7.6, color="#b71c1c", fontweight="bold", ha="right",
        arrowprops=dict(arrowstyle="->", color="#b71c1c", lw=0.8),
    )

    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xlim(1e-5, 6e-4)
    ax1.set_ylim(5.5, 400)
    ax1.set_xlabel(r"Input $|T\rangle$ error rate $p_{\mathrm{in}}$")
    ax1.set_ylabel(r"Input $|T\rangle$ states per output $|T\rangle$")
    ax1.set_title(r"(a) Single-Round Distillation & Cultivation Pipeline")
    ax1.grid(True, which="both", linestyle=":", alpha=0.4)
    ax1.legend(loc="upper left", fontsize=7.3, framealpha=0.94)

    # --- Panel (b): Two-Level Concatenated Factory Overhead across [1e-4, 1e-2] ---
    p_h2 = [row["p_in"] for row in h2 if row["p_in"] >= 1e-4]
    ov_15_7165 = [row["L1_15to1_plus_L2_7165"]["total_overhead_per_T"] for row in h2 if row["p_in"] >= 1e-4]
    ov_15_937 = [row["L1_15to1_plus_L2_937"]["total_overhead_per_T"] for row in h2 if row["p_in"] >= 1e-4]
    ov_15_15 = [row["L2_15to1_concat"]["total_overhead_per_T"] for row in h2 if row["p_in"] >= 1e-4]

    ax2.plot(p_h2, ov_15_7165, color="#c62828", lw=2.2, marker="o", ms=5.0, label=r"$[\![15,1,3]\!] + [\![7165,1027,7]\!]$ ($d_{\mathrm{eff}}=21$)")
    ax2.plot(p_h2, ov_15_937, color="#ef6c00", lw=1.7, ls="--", marker="s", ms=4.5, label=r"$[\![15,1,3]\!] + [\![937,87,7]\!]$ ($d_{\mathrm{eff}}=21$)")
    ax2.plot(p_h2, ov_15_15, color="#37474f", lw=1.6, ls=":", marker="^", ms=4.8, label=r"2-level $[\![15,1,3]\!]$ ($d_{\mathrm{eff}}=9$)")

    # Shade savings gap at p = 1e-3
    ax2.fill_between(p_h2, ov_15_7165, ov_15_937, color="#ffcdd2", alpha=0.35)
    ax2.annotate(
        r"$-35.2\%$ vs $15{+}937$" + "\n" + r"$-53.5\%$ vs $15{+}15$" + "\n" + r"($P_{\mathrm{blk}}\approx 1.7\times 10^{-49}$)",
        (1e-3, 106.26), xytext=(-12, 18), textcoords="offset points",
        ha="center", fontsize=7.5, color="#b71c1c", fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.22", fc="#fff8f8", ec="#c62828", lw=0.8),
        arrowprops=dict(arrowstyle="->", color="#b71c1c", lw=0.9),
    )

    ax2.set_xscale("log")
    ax2.set_xlim(9e-5, 1.15e-2)
    ax2.set_ylim(85, 290)
    ax2.set_xlabel(r"Raw physical input $|T\rangle$ error rate $p_{\mathrm{in}}$")
    ax2.set_ylabel(r"Total physical $|T\rangle$ states per output $|T\rangle$")
    ax2.set_title(r"(b) Two-Level Hybrid Factory ($\mathrm{L1} = [\![15,1,3]\!]$)")
    ax2.grid(True, which="both", linestyle=":", alpha=0.4)
    ax2.legend(loc="upper left", fontsize=7.6, framealpha=0.94)

    fig.tight_layout()
    out_pdf = PAPER_DIR / "fig-distillation-7165.pdf"
    out_png = PAPER_DIR / "preview-fig-distillation-7165.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {out_pdf} and {out_png}")


if __name__ == "__main__":
    make_fig1_gamma_frontier()
    make_fig2_distillation()
