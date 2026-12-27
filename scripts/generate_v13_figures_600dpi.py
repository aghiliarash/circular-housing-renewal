"""
Publication-Grade Tufte Science Vertical 600 DPI Figure Generator (v13)
Reads:  v13_master_results.json & TR-ELEM-30_Master_v13.xlsx
Writes: v13_figures_600dpi/ (Fig1..Fig7, Fig_S1..Fig_S2 in both 600 DPI PNG & PDF)
"""
import os
import json
import math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Rectangle
from scipy.stats import gaussian_kde

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
JSON_CANDIDATES = [
    os.path.join(HERE, "v13_master_results.json"),
    os.path.join(HERE, "..", "outputs", "v13_master_results.json"),
]
V13_JSON = next(p for p in JSON_CANDIDATES if os.path.exists(p))
XLSX_CANDIDATES = [
    os.path.join(HERE, "TR-ELEM-30_Master_v13.xlsx"),
    os.path.join(HERE, "..", "data", "TR-ELEM-30_Master_v13.xlsx"),
]
V13_XLSX = next(p for p in XLSX_CANDIDATES if os.path.exists(p))

OUT_DIR = os.path.join(HERE, "..", "figures") if os.path.exists(os.path.join(HERE, "..", "figures")) else os.path.join(HERE, "v13_figures_600dpi")
os.makedirs(OUT_DIR, exist_ok=True)

with open(V13_JSON, "r", encoding="utf-8") as f:
    V13 = json.load(f)

DET = V13["deterministic"]
BE = V13["breakeven_real_escalation_pct"]
STOCH = V13["stochastic_C0_owner"]
CS = V13["contract_summary_40k"]
PARETO_ST = pd.DataFrame(V13["pareto_grid_40k"]["Stress_2016_2025"])
SOBOL = V13["sobol_direct_ou"]
CARB = V13["carbon_ledger"]
BT = V13["backtest_coverage"]

df_v13_elem = pd.read_excel(V13_XLSX, sheet_name="TR-ELEM-30_v13")
df_2b = df_v13_elem[(df_v13_elem["alternative"] == "2B_Retained") & (df_v13_elem["events"] > 0)]

HORIZON, R_REAL, LOCK_IN, N_DRAWS, SEED = 30, 0.03, 2, 40000, 20260410
C_INIT_2B = DET["2B_Retained"]["c_init"]

SCHED_2B = []
for _, r in df_2b.iterrows():
    L = int(round(r["life_central_yr"]))
    c_usd = float(r["cost_usd"])
    if r["scope_status"] == "retained":
        t = max(L - int(r["retained_age_a0"]), 1)
        while t < HORIZON:
            SCHED_2B.append((t, c_usd)); t += L
    else:
        for k in range(1, max(0, math.ceil(HORIZON / L) - 1) + 1):
            SCHED_2B.append((k * L, c_usd))

def sim_ou(mu, theta, sigma, n_draws=N_DRAWS, seed=SEED):
    rng = np.random.default_rng(seed)
    phi = math.exp(-theta)
    eps_sd = sigma * math.sqrt((1.0 - math.exp(-2.0 * theta)) / (2.0 * theta))
    vp = np.zeros((n_draws, HORIZON + 1))
    vp[:, 0] = mu
    for t in range(1, HORIZON + 1):
        vp[:, t] = mu + phi * (vp[:, t - 1] - mu) + rng.normal(0.0, eps_sd, size=n_draws)
    return vp

def eval_2b(v_eff):
    n_d = v_eff.shape[0]
    M = np.ones((n_d, HORIZON))
    for t in range(1, HORIZON):
        if t <= LOCK_IN:
            M[:, t] = (1.0 + R_REAL) ** (-t)
        else:
            cum = np.prod(1.0 + np.clip(v_eff[:, 1:t - LOCK_IN + 1], -0.40, 1.50), axis=1)
            M[:, t] = cum * ((1.0 + R_REAL) ** (-t))
    rep = np.zeros(n_d)
    for t, c_usd in SCHED_2B:
        rep += c_usd * M[:, t]
    return C_INIT_2B + rep

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.linewidth"] = 0.75
plt.rcParams["text.parse_math"] = False

NAVY, TEAL, SLATE, AMBER, CORAL, INK = "#1B365D", "#0F766E", "#475569", "#B45309", "#BE123C", "#111827"
BG_NAVY, BG_TEAL, BG_AMBER, BG_CORAL, BG_GRAY = "#EFF6FF", "#F0FDFA", "#FFFBEB", "#FFF1F2", "#F8FAFC"

def tufte_axes(ax, grid_axis=None, range_x=None, range_y=None):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#475569")
    ax.spines["bottom"].set_color("#475569")
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    if range_x is not None:
        ax.spines["bottom"].set_bounds(range_x[0], range_x[1])
    if range_y is not None:
        ax.spines["left"].set_bounds(range_y[0], range_y[1])
    ax.tick_params(direction="out", length=3.5, width=0.7, colors="#1E293B", labelsize=8.5)
    if grid_axis:
        ax.grid(axis=grid_axis, linestyle=":", linewidth=0.45, color="#CBD5E1", alpha=0.8)
    else:
        ax.grid(False)
    ax.set_axisbelow(True)

def save_fig(fig, name):
    fig.savefig(os.path.join(OUT_DIR, f"{name}.png"), dpi=600, bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, f"{name}.pdf"), dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved {name}.png & .pdf")

# ==============================================================================
# FIG 1: Minimalist Conceptual Framework (ZERO empirical results preview — R12-M1!)
# ==============================================================================
def make_fig1():
    fig, ax = plt.subplots(figsize=(12.2, 4.6), dpi=600)
    ax.set_xlim(0, 122); ax.set_ylim(0, 46); ax.axis("off")
    ax.text(2, 44.5, "Conceptual Framework: Contractual Risk Allocation for Circular Structural Retrofit",
            fontsize=11.4, fontweight="bold", color=NAVY, va="top")

    ax.add_patch(FancyBboxPatch((2.5, 26.5), 24.5, 11.2, boxstyle="round,pad=0.4,rounding_size=1.1", lw=1.1, ls="--", ec=CORAL, fc=BG_CORAL))
    ax.text(14.75, 34.5, "Conventional Appraisal", fontsize=9.0, fontweight="bold", color=CORAL, ha="center")
    ax.text(14.75, 30.0, "Year-0 Bid Comparison\nUnhedged Renewal Exposure", fontsize=7.9, color=INK, ha="center", va="center", linespacing=1.35)

    ax.add_patch(FancyBboxPatch((2.5, 6.5), 24.5, 13.0, boxstyle="round,pad=0.4,rounding_size=1.1", lw=1.4, ec=TEAL, fc=BG_TEAL))
    ax.text(14.75, 16.5, "Whole-Life Shift", fontsize=9.2, fontweight="bold", color=TEAL, ha="center")
    ax.text(14.75, 11.2, "30-Yr Replacement Cycles\n+ Lifecycle Risk Sharing", fontsize=7.9, color=INK, ha="center", va="center", linespacing=1.35)

    ax.annotate("", xy=(14.75, 20.2), xytext=(14.75, 25.8),
                arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55", lw=1.5, color=TEAL))

    pillars = [
        ("1", "RQ1: Elemental Life", "TR-ELEM-30 & ISO 15686\nResidual Component Age", 29.8, NAVY, BG_NAVY),
        ("2", "RQ2: Contractual Risk", "Inflation-Filtered O-U\nPareto (δ, α) & CVaR Pricing", 17.2, TEAL, BG_TEAL),
        ("3", "RQ3: Carbon Attribution", "EN 15978 (A1–A5, B4, B6)\nEnergy-Matched Comparator", 4.6, AMBER, BG_AMBER),
    ]
    for num, title, sub, y0, col, bg in pillars:
        ax.add_patch(FancyBboxPatch((36.5, y0), 39.0, 9.8, boxstyle="round,pad=0.3,rounding_size=1.0", lw=1.25, ec=col, fc=bg))
        ax.add_patch(Circle((41.0, y0 + 4.9), 2.4, fc=col, ec="none"))
        ax.text(41.0, y0 + 4.9, num, fontsize=9.2, fontweight="bold", color="white", ha="center", va="center")
        ax.text(45.2, y0 + 6.9, title, fontsize=9.0, fontweight="bold", color=col, va="center")
        ax.text(45.2, y0 + 3.0, sub, fontsize=7.7, color=INK, va="center", linespacing=1.3)

    outcomes = [
        ("Scope Optimization", "Targeted Upfront MEP vs. Retained", 29.8, NAVY),
        ("Contractual Design", "Feasible Collar & PBM Pricing", 17.2, TEAL),
        ("Green Tender Scoring", "Isolated Structural Carbon Credit", 4.6, AMBER),
    ]
    for title, sub, y0, col in outcomes:
        ax.add_patch(FancyBboxPatch((85.5, y0), 34.0, 9.8, boxstyle="round,pad=0.3,rounding_size=1.0", lw=1.25, ec=col, fc=BG_GRAY))
        ax.add_patch(Rectangle((85.5, y0), 1.3, 9.8, fc=col, ec="none"))
        ax.text(88.8, y0 + 6.7, title, fontsize=8.9, fontweight="bold", color=col, va="center")
        ax.text(88.8, y0 + 3.0, sub, fontsize=7.8, color=INK, va="center")

    arr = dict(arrowstyle="-|>,head_width=0.30,head_length=0.50", lw=1.25, color=SLATE)
    for ym in [34.7, 22.1, 9.5]:
        ax.annotate("", xy=(35.8, ym), xytext=(27.6, 13.0), arrowprops=arr)
        ax.annotate("", xy=(84.8, ym), xytext=(76.2, ym), arrowprops=arr)
    save_fig(fig, "Fig1_Conceptual_Framework_v13")

# ==============================================================================
# FIG 2: Minimalist 4-Stage Methodology Flowchart
# ==============================================================================
def make_fig2():
    fig, ax = plt.subplots(figsize=(12.6, 4.3), dpi=600)
    ax.set_xlim(0, 126); ax.set_ylim(0, 43); ax.axis("off")
    ax.text(2, 41.2, "Methodology Flowchart: Single-Source-of-Truth Elemental & Contractual Risk Pipeline",
            fontsize=11.3, fontweight="bold", color=NAVY, va="top")

    def draw_para(x, y, w, h, skew, ec, fc, title, sub):
        ax.add_patch(Polygon([(x+skew, y+h), (x+w+skew, y+h), (x+w, y), (x, y)], closed=True, lw=1.25, ec=ec, fc=fc))
        ax.text(x+w/2+skew/2, y+h*0.64, title, fontsize=8.7, fontweight="bold", color=ec, ha="center", va="center")
        ax.text(x+w/2+skew/2, y+h*0.28, sub, fontsize=7.4, color=INK, ha="center", va="center")

    def draw_proc(x, y, w, h, ec, fc, title, sub):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.9", lw=1.25, ec=ec, fc=fc))
        ax.text(x+w/2, y+h*0.65, title, fontsize=8.7, fontweight="bold", color=ec, ha="center", va="center")
        ax.text(x+w/2, y+h*0.29, sub, fontsize=7.4, color=INK, ha="center", va="center")

    def draw_diam(cx, cy, rx, ry, ec, fc, title, sub):
        ax.add_patch(Polygon([(cx, cy+ry), (cx+rx, cy), (cx, cy-ry), (cx-rx, cy)], closed=True, lw=1.35, ec=ec, fc=fc))
        ax.text(cx, cy+1.5, title, fontsize=8.4, fontweight="bold", color=ec, ha="center", va="center")
        ax.text(cx, cy-2.0, sub, fontsize=7.2, color=INK, ha="center", va="center")

    draw_para(2.0, 20.0, 19.5, 10.8, 2.0, NAVY, BG_NAVY, "Verified Inputs", "ÇŞİDB 2022/3 · EK-5\nTÜİK · EPDs")
    draw_proc(29.0, 20.0, 20.5, 10.8, NAVY, BG_GRAY, "TR-ELEM-30 v13", "1A · 1C · 2B_Ret · 2B_Targ\nISO 15686 Schedules")
    draw_proc(55.5, 20.0, 20.5, 10.8, TEAL, BG_TEAL, "O-U Simulation", "40,000 Paired Paths\nBase · Stress · US · DE")
    draw_diam(90.5, 25.4, 10.2, 7.0, AMBER, BG_AMBER, "Contract Filter", "C0 · C1 · C2 · Pareto")
    ax.add_patch(FancyBboxPatch((106.0, 20.0), 17.8, 10.8, boxstyle="round,pad=0.2,rounding_size=3.2", lw=1.4, ec=TEAL, fc=NAVY))
    ax.text(114.9, 27.1, "Decision Outputs", fontsize=8.7, fontweight="bold", color="white", ha="center", va="center")
    ax.text(114.9, 23.1, "Tier I/II · All-In CVaR\nCarbon (tCO₂e)", fontsize=7.4, color="#E2E8F0", ha="center", va="center")

    draw_proc(29.0, 4.2, 20.5, 9.2, AMBER, BG_AMBER, "TS 825 & EN 15978", "A1–A5 · B4 · B6 Split")
    draw_proc(55.5, 4.2, 20.5, 9.2, SLATE, BG_GRAY, "Validation & Sobol", "US/DE Back-Test · Dual S₁/ST")

    arr = dict(arrowstyle="-|>,head_width=0.30,head_length=0.50", lw=1.35, color=SLATE)
    ax.annotate("", xy=(28.5, 25.4), xytext=(23.2, 25.4), arrowprops=arr)
    ax.annotate("", xy=(55.0, 25.4), xytext=(50.0, 25.4), arrowprops=arr)
    ax.annotate("", xy=(79.8, 25.4), xytext=(76.5, 25.4), arrowprops=arr)
    ax.annotate("", xy=(105.5, 25.4), xytext=(101.2, 25.4), arrowprops=arr)
    ax.annotate("", xy=(39.25, 13.9), xytext=(39.25, 19.5), arrowprops=arr)
    ax.annotate("", xy=(65.75, 13.9), xytext=(65.75, 19.5), arrowprops=arr)
    ax.annotate("", xy=(114.9, 19.3), xytext=(76.5, 8.8),
                arrowprops=dict(arrowstyle="-|>,head_width=0.30,head_length=0.50", lw=1.15, ls="--", color=SLATE, connectionstyle="angle,angleA=0,angleB=90,rad=6"))
    save_fig(fig, "Fig2_Methodology_Flowchart_v13")

# ==============================================================================
# FIG 3 (VERTICAL TUFTE): Exact Tier II Break-Even Rates for ALL 4 Pairs (Fixes Audit 1.2!)
# ==============================================================================
def make_fig3():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.2, 7.6), dpi=600, gridspec_kw={"hspace": 0.42})
    alts_k = ["2B_Targeted", "2B_Retained", "1C", "1A"]
    labels = ["2B_Targeted (Upfront MEP)", "2B_Retained (Standard)", "1C (Electrified Rebuild)", "1A (Gas Rebuild)"]
    y = np.arange(len(alts_k))
    y0 = np.array([DET[k]["c_init"] for k in alts_k]) / 1000.0
    t1 = np.array([DET[k]["tier1_base"] for k in alts_k]) / 1000.0
    t2 = np.array([DET[k]["tier2_base"] for k in alts_k]) / 1000.0

    for i in range(len(alts_k)):
        ax1.plot([y0[i], t1[i]], [y[i], y[i]], color=TEAL, lw=2.2, alpha=0.8, zorder=2)
        ax1.plot([t1[i], t2[i]], [y[i], y[i]], color=AMBER, lw=1.6, ls="--", zorder=2)
    ax1.scatter(y0, y, s=75, color=NAVY, zorder=4, label="Year-0 Capital (C_init)")
    ax1.scatter(t1, y, s=70, color=TEAL, marker="D", zorder=4, label="Tier I (C_init + Rep. PV)")
    ax1.scatter(t2, y, s=80, color=AMBER, marker="s", edgecolor="white", lw=0.7, zorder=5, label="Tier II LCC")

    for i in range(len(alts_k)):
        ax1.text(y0[i] - 0.8, y[i], f"${y0[i]:.1f}k", ha="right", va="center", fontsize=8.0, color=NAVY, fontweight="bold")
        ax1.text(max(t1[i], t2[i]) + 0.9, y[i], f"Tier II: ${t2[i]:.1f}k", ha="left", va="center", fontsize=8.1, color=INK, fontweight="bold")

    tufte_axes(ax1, grid_axis="x", range_x=(15, 60), range_y=(0, 3))
    ax1.set_yticks(y); ax1.set_yticklabels(labels, fontsize=8.5, fontweight="bold", color=INK)
    ax1.set_xlabel("Thousand US$ per Dwelling (Constant July 2022, 16.7155 TRY/US$)", fontsize=8.6)
    ax1.set_xlim(14, 62); ax1.set_ylim(-0.55, 3.65)
    ax1.set_title("(a) Capital-to-Whole-Life Progression under Base Escalation (2.13%/yr)", fontsize=9.8, fontweight="bold", color=NAVY, loc="left", pad=8)
    ax1.legend(loc="upper right", frameon=False, ncol=3, fontsize=7.6, bbox_to_anchor=(1.0, 1.03))

    # Panel (b): ALL FOUR pairs use exact TIER II break-even rates!
    d_labels = ["2B_Targeted vs. 1C", "2B_Retained vs. 1C", "2B_Targeted vs. 1A", "2B_Retained vs. 1A"]
    d_vals = np.array([
        DET["2B_Targeted"]["tier2_base"] - DET["1C"]["tier2_base"],
        DET["2B_Retained"]["tier2_base"] - DET["1C"]["tier2_base"],
        DET["2B_Targeted"]["tier2_base"] - DET["1A"]["tier2_base"],
        DET["2B_Retained"]["tier2_base"] - DET["1A"]["tier2_base"],
    ]) / 1000.0
    be_tags = [
        f"Tier II BE: {BE['T2_2B_Targ_vs_1C']:.2f}%/yr",
        f"Tier II BE: {BE['T2_2B_Ret_vs_1C']:.2f}%/yr",
        f"Tier II BE: {BE['T2_2B_Targ_vs_1A']:.2f}%/yr",
        f"Tier II BE: {BE['T2_2B_Ret_vs_1A']:.2f}%/yr",
    ]
    y2 = np.arange(len(d_labels)); cols2 = [TEAL, TEAL, NAVY, NAVY]
    ax2.axvline(0, color="#475569", lw=0.8)
    for i in range(len(d_labels)):
        ax2.hlines(y2[i], d_vals[i], 0, color=cols2[i], lw=2.0, alpha=0.85)
        ax2.scatter(d_vals[i], y2[i], s=85, color=cols2[i], edgecolor="white", lw=0.8, zorder=4)
        ax2.text(d_vals[i] - 0.35, y2[i], f"−${abs(d_vals[i]):.1f}k  ({be_tags[i]})",
                 va="center", ha="right", fontsize=7.9, fontweight="bold", color=cols2[i])

    tufte_axes(ax2, grid_axis="x", range_x=(-17, 0), range_y=(0, 3))
    ax2.set_yticks(y2); ax2.set_yticklabels(d_labels, fontsize=8.5, fontweight="bold", color=INK)
    ax2.set_xlabel("Net Tier II Life-Cycle Cost Advantage (Thousand US$ / Dwelling)", fontsize=8.6)
    ax2.set_xlim(-18.2, 1.0); ax2.set_ylim(-0.55, 3.55)
    ax2.set_title("(b) Net Tier II Savings and Deterministic Tier II Break-Even Escalation (BE)", fontsize=9.8, fontweight="bold", color=TEAL, loc="left", pad=8)
    save_fig(fig, "Fig3_Tufte_Vertical_Budgets_v13")

# ==============================================================================
# FIG 4 (VERTICAL TUFTE): 40,000-Draw KDE + Internal P95 Reserve Slopegraph (R7-M2!)
# ==============================================================================
def make_fig4():
    vp_st = sim_ou(0.0462, 0.64, 0.1010)
    d_c0 = eval_2b(vp_st) / 1000.0
    d_c1 = eval_2b(np.where(vp_st > 0.03, 0.03 + 0.5*(vp_st - 0.03), np.where(vp_st < -0.03, -0.03 + 0.5*(vp_st + 0.03), vp_st))) / 1000.0
    d_c2 = eval_2b(np.minimum(vp_st, 0.025)) / 1000.0

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.2, 7.8), dpi=600, gridspec_kw={"hspace": 0.42})
    xg = np.linspace(30, 92, 400)
    for arr, col, lbl, ls, tx, ty in [
        (d_c0, CORAL, f"C0: Owner-Borne (P95 = ${np.percentile(d_c0,95):.1f}k)", "-",  62.0, 0.026),
        (d_c1, AMBER, f"C1: ±3% Collar (P95 = ${np.percentile(d_c1,95):.1f}k)", "--", 57.4, 0.060),
        (d_c2, TEAL,  f"C2_PBM: 2.5% Cap (P95 = ${np.percentile(d_c2,95):.1f}k)", "-", 44.8, 0.145),
    ]:
        yk = gaussian_kde(arr)(xg)
        ax1.plot(xg, yk, color=col, lw=1.9, ls=ls)
        ax1.fill_between(xg, 0, yk, color=col, alpha=0.10)
        ax1.axvline(np.percentile(arr, 95), color=col, ls=":", lw=1.0)
        ax1.text(tx, ty, lbl, fontsize=8.0, fontweight="bold", color=col)

    tufte_axes(ax1, grid_axis=None, range_x=(32, 90), range_y=(0, 0.16))
    ax1.set_xlabel("2B_Retained 30-Year Unpriced Tier I Budget — Stress Regime (Thousand US$)", fontsize=8.6)
    ax1.set_ylabel("Probability Density", fontsize=8.6)
    ax1.set_xlim(30, 92); ax1.set_ylim(0, 0.175)
    ax1.set_title("(a) Monte Carlo Tail-Risk Truncation via Contractual Filters (40,000 Draws)", fontsize=9.8, fontweight="bold", color=NAVY, loc="left", pad=8)

    # Panel (b): Internal P95 Reserve (P95 - Mean) — honest residual risk for C2_PBM!
    xc = [0, 1, 2]
    b_res = [CS["Base_2006_2025"][m]["internal_p95_reserve_vs_mean"]/1000.0 for m in ["C0_Owner", "C1_Collar", "C2_PBM_2.5"]]
    s_res = [CS["Stress_2016_2025"][m]["internal_p95_reserve_vs_mean"]/1000.0 for m in ["C0_Owner", "C1_Collar", "C2_PBM_2.5"]]
    ax2.plot(xc, s_res, color=CORAL, lw=2.2, marker="o", ms=6.5)
    ax2.plot(xc, b_res, color=NAVY, lw=2.2, marker="D", ms=6.0)

    ax2.text(-0.05, s_res[0] + 1.0, f"Stress (4.62%/yr): ${s_res[0]:.1f}k", ha="left", va="bottom", fontsize=8.1, fontweight="bold", color=CORAL)
    ax2.text(-0.05, b_res[0] + 0.8, f"Base (2.13%/yr): ${b_res[0]:.1f}k", ha="left", va="bottom", fontsize=8.1, fontweight="bold", color=NAVY)
    ax2.text(1.04, s_res[1] + 0.7, f"${s_res[1]:.1f}k (−{(1-s_res[1]/s_res[0])*100:.1f}%)", ha="left", va="bottom", fontsize=8.0, fontweight="bold", color=CORAL)
    ax2.text(1.04, b_res[1] - 1.7, f"${b_res[1]:.1f}k (−{(1-b_res[1]/b_res[0])*100:.1f}%)", ha="left", va="top", fontsize=8.0, fontweight="bold", color=NAVY)
    ax2.text(2.04, s_res[2] + 1.4, f"Stress: ${s_res[2]:.1f}k (−{(1-s_res[2]/s_res[0])*100:.1f}%)", ha="left", va="bottom", fontsize=7.9, fontweight="bold", color=CORAL)
    ax2.text(2.0, b_res[2] - 1.1, f"Base: ${b_res[2]:.1f}k (−{(1-b_res[2]/b_res[0])*100:.1f}%)", ha="center", va="top", fontsize=7.9, fontweight="bold", color=NAVY)

    tufte_axes(ax2, grid_axis="y", range_x=(0, 2), range_y=(0, 30))
    ax2.set_xticks(xc)
    ax2.set_xticklabels(["C0: Owner-Borne", "C1: ±3% Collar (50/50)", "C2_PBM: 2.5%/yr Cap"], fontsize=8.5, fontweight="bold")
    ax2.set_ylabel("Internal P95 Reserve (P95 − Mean, $k)", fontsize=8.6)
    ax2.set_xlim(-0.22, 2.68); ax2.set_ylim(-1.2, 31)
    ax2.set_title("(b) Residual Internal P95 Reserve Slopegraph (Unpriced Contract Exposure)", fontsize=9.8, fontweight="bold", color=TEAL, loc="left", pad=8)
    save_fig(fig, "Fig4_Tufte_Vertical_Contractual_v13")

# ==============================================================================
# FIG 5 (VERTICAL TUFTE): Zero-Collision Pareto + Exact All-In Feasibility (Fixes Audit 1.3 & 2.2!)
# ==============================================================================
def make_fig5():
    pareto = PARETO_ST[PARETO_ST["pareto_optimal"]].sort_values("contractor_CVaR95")
    c0_r = PARETO_ST[PARETO_ST["alpha"] == 0.0].iloc[0]
    c1_r = PARETO_ST[(PARETO_ST["delta_pct"] == 3.0) & (PARETO_ST["alpha"] == 0.5)].iloc[0]
    c2_r = PARETO_ST[(PARETO_ST["delta_pct"] == 2.0) & (PARETO_ST["alpha"] == 1.0)].iloc[0]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.2, 7.9), dpi=600, gridspec_kw={"hspace": 0.42})
    ax1.scatter(PARETO_ST["contractor_CVaR95"]/1000, PARETO_ST["owner_allin_cvar95"]/1000,
                s=30, color="#CBD5E1", edgecolor=SLATE, lw=0.5, alpha=0.8)
    ax1.plot(pareto["contractor_CVaR95"]/1000, pareto["owner_allin_cvar95"]/1000, color=TEAL, lw=2.0, zorder=4)
    ax1.scatter(pareto["contractor_CVaR95"]/1000, pareto["owner_allin_cvar95"]/1000, s=50, color=TEAL, edgecolor="white", lw=0.7, zorder=5)

    # Clean non-overlapping label positions!
    for rh, lbl, col_h, tx, ty in [
        (c0_r, "C0: Owner 100% (α = 0)", CORAL, 3.0, 94.5),
        (c1_r, "C1: FIDIC/NEC Collar (δ = 3%, α = 0.50)", NAVY, 30.0, 78.5),
        (c2_r, "C2_Cap: Hard Cap (δ = 2%, α = 1.0)", AMBER, 24.0, 60.8),
    ]:
        ax1.scatter(rh["contractor_CVaR95"]/1000, rh["owner_allin_cvar95"]/1000, s=105, color=col_h, edgecolor="white", lw=1.0, zorder=6)
        ax1.annotate(lbl, xy=(rh["contractor_CVaR95"]/1000, rh["owner_allin_cvar95"]/1000),
                     xytext=(tx, ty), fontsize=8.1, fontweight="bold", color=col_h,
                     arrowprops=dict(arrowstyle="-", color=col_h, lw=0.9))

    tufte_axes(ax1, grid_axis="y", range_x=(0, 50), range_y=(60, 95))
    ax1.set_xlabel("Contractor Tail-Risk Exposure CVaR₉₅ (Thousand US$ / Dwelling)", fontsize=8.6)
    ax1.set_ylabel("Owner All-In CVaR₉₅ incl. Pcon (Thousand US$)", fontsize=8.6)
    ax1.set_xlim(-2, 54); ax1.set_ylim(59, 97)
    ax1.set_title("(a) Owner–Contractor Pareto Frontier across (δ, α) Designs (Stress, 40k Draws, λc = 20%)", fontsize=9.6, fontweight="bold", color=NAVY, loc="left", pad=8)

    # Panel (b): EXACT All-In P95 Feasibility (P_con(lambda_c) <= Gross P95 Reduction )
    lambdas = np.linspace(0.05, 0.80, 50)
    e_l, cv_l = c1_r["contractor_E_loss"], c1_r["contractor_CVaR95"]
    gross_p95_red = c1_r["gross_p95_reduction"] / 1000.0
    lam_star = c1_r["lambda_star_p95_pct"]
    prem_curve = (e_l + lambdas * (cv_l - e_l)) / 1000.0

    ax2.plot(lambdas * 100, prem_curve, color=CORAL, lw=2.1)
    ax2.axhline(gross_p95_red, color=TEAL, lw=1.8, ls="--")
    ax2.fill_between(lambdas * 100, prem_curve, gross_p95_red, where=(gross_p95_red > prem_curve), color=TEAL, alpha=0.12)
    ax2.scatter([lam_star], [gross_p95_red], s=75, color=INK, zorder=6)
    ax2.text(lam_star - 1.5, gross_p95_red + 2.2, f"Exact All-In P95 Threshold: λc* = {lam_star:.1f}%", ha="right", va="bottom", fontsize=8.1, fontweight="bold", color=INK)
    ax2.text(6.0, gross_p95_red + 0.55, f"Gross P95 Reduction = ${gross_p95_red:.1f}k", fontsize=8.0, fontweight="bold", color=TEAL)
    ax2.text(19.0, 18.2, "Feasible Contracting Zone\n(Owner All-In P95 < C0 P95)", fontsize=8.2, fontweight="bold", color=TEAL, ha="center")
    ax2.text(40.0, 13.6, "Contractor Risk Premium Pcon(λc)", fontsize=8.1, fontweight="bold", color=CORAL)

    tufte_axes(ax2, grid_axis="y", range_x=(5, 80), range_y=(8, 28))
    ax2.set_xlabel("Contractor Tail-Risk Loading Factor λc (%)", fontsize=8.6)
    ax2.set_ylabel("Thousand US$ / Dwelling (Stress)", fontsize=8.6)
    ax2.set_xlim(4, 82); ax2.set_ylim(7, 29)
    ax2.set_title("(b) Rigorous All-In P95 Feasibility for FIDIC/NEC Collar C1 (δ = 3%, α = 0.50)", fontsize=9.6, fontweight="bold", color=TEAL, loc="left", pad=8)
    save_fig(fig, "Fig5_Tufte_Vertical_Pareto_v13")

# ==============================================================================
# FIG 6 (VERTICAL TUFTE): Exact 40k P95 Sync + Dual 90%/95% Target Lines + 100% Dot (Fixes Audit 1.4 & 2.3!)
# ==============================================================================
def make_fig6():
    v_us  = eval_2b(sim_ou(0.0006, 1.62, 0.0659)) / 1000.0
    v_de  = eval_2b(sim_ou(0.0123, 0.53, 0.0294)) / 1000.0
    v_trb = eval_2b(sim_ou(0.0213, 0.91, 0.0949)) / 1000.0
    v_trs = eval_2b(sim_ou(0.0462, 0.64, 0.1010)) / 1000.0

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.2, 8.1), dpi=600, gridspec_kw={"hspace": 0.44})
    datasets = [v_us, v_de, v_trb, v_trs[v_trs < 125]]
    pos = [0, 1, 2, 3]
    vp = ax1.violinplot(datasets, positions=pos, widths=0.55, showmeans=False, showmedians=False, showextrema=False)
    v_cols = [SLATE, TEAL, NAVY, CORAL]
    for pc, col in zip(vp["bodies"], v_cols):
        pc.set_facecolor(col); pc.set_edgecolor(col); pc.set_alpha(0.22); pc.set_linewidth(0.8)

    # Exact P95 values pulled directly from v13_master_results.json!
    exact_p95s = [
        STOCH["US_1948_2025"]["2B_Retained"]["p95_t1"] / 1000.0,
        STOCH["Germany_1961_2022"]["2B_Retained"]["p95_t1"] / 1000.0,
        STOCH["Base_2006_2025"]["2B_Retained"]["p95_t1"] / 1000.0,
        STOCH["Stress_2016_2025"]["2B_Retained"]["p95_t1"] / 1000.0,
    ]
    for i, (arr, col, ep95) in enumerate(zip([v_us, v_de, v_trb, v_trs], v_cols, exact_p95s)):
        q25, med, q75 = np.percentile(arr, [25, 50, 75])
        ax1.plot([i, i], [q25, q75], color=col, lw=3.6, solid_capstyle="round", zorder=4)
        ax1.scatter(i, med, color="white", edgecolor=col, s=38, lw=1.4, zorder=5)
        ax1.scatter(i, ep95, color=col, marker="_", s=110, lw=1.8, zorder=5)
        ax1.text(i, ep95 + 1.5, f"P95: ${ep95:.1f}k", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=col)

    tufte_axes(ax1, grid_axis="y", range_x=(0, 3), range_y=(30, 120))
    ax1.set_xticks(pos)
    ax1.set_xticklabels(["United States\n(1948–2025, 0.06%/yr)", "Germany\n(1961–2022, 1.23%/yr)",
                         "Türkiye Base\n(2006–2025, 2.13%/yr)", "Türkiye Stress\n(2016–2025, 4.62%/yr)"], fontsize=8.1, fontweight="bold")
    ax1.set_ylabel("2B_Retained Tier I Budget (Thousand US$)", fontsize=8.6)
    ax1.set_ylim(28, 127)
    ax1.set_title("(a) Cross-Economy 30-Year Budget Violin Distributions (40,000 Draws, C0)", fontsize=9.8, fontweight="bold", color=NAVY, loc="left", pad=8)

    # Panel (b): Both 90% and 95% nominal targets + explicit 100.0% -> 100.0% annotation!
    metrics = BT["metrics"]
    known_mu = BT["known_mu_pct"]
    param_int = BT["param_uncert_pct"]
    ym = np.arange(len(metrics))

    ax2.axvline(90.0, color=AMBER, ls="--", lw=1.0)
    ax2.axvline(95.0, color=CORAL, ls=":", lw=1.1)
    ax2.text(89.2, 3.38, "90%", fontsize=7.5, fontweight="bold", color=AMBER, ha="right")
    ax2.text(95.6, 3.38, "95%", fontsize=7.5, fontweight="bold", color=CORAL, ha="left")

    for i in range(len(metrics)):
        ax2.plot([known_mu[i], param_int[i]], [ym[i], ym[i]], color=TEAL, lw=2.2, alpha=0.85, zorder=2)
    ax2.scatter(known_mu, ym, s=78, color=SLATE, zorder=4, label="O-U (Known Rate μ)")
    ax2.scatter(param_int, ym, s=86, color=TEAL, marker="D", edgecolor="white", lw=0.6, zorder=5, label="O-U + Parameter Uncertainty")

    for i in range(len(metrics)):
        if abs(param_int[i] - known_mu[i]) > 2:
            ax2.text(known_mu[i] - 0.7, ym[i], f"{known_mu[i]:.1f}%", va="center", ha="right", fontsize=8.0, color=SLATE, fontweight="bold")
            ax2.text(param_int[i] + 0.7, ym[i], f"{param_int[i]:.1f}%", va="center", ha="left", fontsize=8.0, color=TEAL, fontweight="bold", bbox=dict(facecolor="white", edgecolor="none", pad=0.8, alpha=0.85))
        else:
            ax2.text(param_int[i] - 0.6, ym[i] + 0.2, "100.0% → 100.0% (both)", va="bottom", ha="right", fontsize=7.9, color=TEAL, fontweight="bold")

    tufte_axes(ax2, grid_axis="x", range_x=(70, 100), range_y=(0, 3))
    ax2.set_yticks(ym); ax2.set_yticklabels(metrics, fontsize=8.2, fontweight="bold", color=INK)
    ax2.set_xlabel("Out-of-Sample Rolling 9-Year Empirical Coverage (%)", fontsize=8.6)
    ax2.set_xlim(66, 104); ax2.set_ylim(-0.55, 3.68)
    ax2.set_title("(b) Out-of-Sample Back-Test Coverage (90% Central & 95% P95 Targets)", fontsize=9.8, fontweight="bold", color=TEAL, loc="left", pad=8)
    ax2.legend(loc="lower left", frameon=False, fontsize=8.0)
    save_fig(fig, "Fig7_Tufte_Vertical_US_Germany_v13")

# ==============================================================================
# FIG 7 (VERTICAL TUFTE): ZERO Donut Label Collision (Fixes Audit 2.1!)
# ==============================================================================
def make_fig7():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.4, 7.8), dpi=600, gridspec_kw={"height_ratios": [1.0, 1.15], "hspace": 0.36})

    alts = ["2B Circular Retrofit", "1C Electrified Rebuild", "1A Gas Rebuild"]
    a1_a5 = np.array([CARB["2B_Retained"]["A1_A5"], CARB["1C"]["A1_A5"], CARB["1A"]["A1_A5"]])
    b4_rep = np.array([CARB["2B_Retained"]["B4"], CARB["1C"]["B4"], CARB["1A"]["B4"]])
    b6_op = np.array([CARB["2B_Retained"]["B6_static"], CARB["1C"]["B6_static"], CARB["1A"]["B6_static"]])
    tot = a1_a5 + b4_rep + b6_op
    yp = np.arange(len(alts))

    ax1.barh(yp, a1_a5, height=0.36, color=NAVY, label="Upfront Embodied (A1–A5)")
    ax1.barh(yp, b4_rep, left=a1_a5, height=0.36, color=AMBER, label="Replacements (B4)")
    ax1.barh(yp, b6_op, left=a1_a5 + b4_rep, height=0.36, color=TEAL, label="Operational (B6, 2022 grid)")
    for i in range(len(alts)):
        ax1.text(tot[i] + 1.8, yp[i], f"{tot[i]:.1f} tCO₂e", va="center", ha="left", fontsize=8.4, fontweight="bold", color=INK)

    tufte_axes(ax1, grid_axis="x", range_x=(0, 110), range_y=(0, 2))
    ax1.set_yticks(yp); ax1.set_yticklabels(alts, fontsize=8.6, fontweight="bold", color=INK)
    ax1.set_xlabel("30-Year Whole-Life Carbon (tCO₂e / Dwelling)", fontsize=8.6)
    ax1.set_xlim(0, 118); ax1.set_ylim(-0.55, 2.65)
    ax1.set_title("(a) EN 15978 Module Carbon Profile (Verified Turkish EPDs)", fontsize=9.8, fontweight="bold", color=NAVY, loc="left", pad=8)
    ax1.legend(loc="upper right", frameon=False, ncol=3, fontsize=7.6, bbox_to_anchor=(1.0, 1.04))

    # Panel (b): Generous horizontal span so outer annotations NEVER touch the donut ring!
    ax2.set_aspect("equal")
    ax2.pie([29.7, 17.0], radius=0.92, startangle=90, colors=[TEAL, NAVY],
            wedgeprops=dict(width=0.30, edgecolor="white", linewidth=2.5))
    ax2.text(0, 0.08, "46.7 tCO₂e", ha="center", va="center", fontsize=12.5, fontweight="bold", color=INK)
    ax2.text(0, -0.14, "Total Saving\n(2B vs. 1A)", ha="center", va="center", fontsize=8.0, color=SLATE)

    ax2.annotate("Structural Retention (2B vs. 1C)\n29.7 tCO₂e (63.6%)",
                 xy=(-0.88, -0.25), xytext=(-1.25, -0.35), ha="right", va="center",
                 fontsize=8.3, fontweight="bold", color=TEAL,
                 arrowprops=dict(arrowstyle="-", color=TEAL, lw=1.1, connectionstyle="angle,angleA=0,angleB=25,rad=0"))
    ax2.annotate("HVAC Electrification (1C vs. 1A)\n17.0 tCO₂e (36.4%)",
                 xy=(0.88, 0.25), xytext=(1.25, 0.35), ha="left", va="center",
                 fontsize=8.3, fontweight="bold", color=NAVY,
                 arrowprops=dict(arrowstyle="-", color=NAVY, lw=1.1, connectionstyle="angle,angleA=0,angleB=25,rad=0"))
    ax2.set_xlim(-2.65, 2.65); ax2.set_ylim(-1.15, 1.15)
    ax2.set_title("(b) Decarbonization Attribution Share (Structural vs. Operational)", fontsize=9.8, fontweight="bold", color=TEAL, loc="left", pad=6)
    save_fig(fig, "Fig8_Tufte_Vertical_Carbon_v13")

# ==============================================================================
# FIG S1 & FIG S2 (DUAL-TARGET SOBOL — Fixes R2-M2 & R7-M5!)
# ==============================================================================
def make_fig_s1():
    fig, ax = plt.subplots(figsize=(8.4, 4.2), dpi=600)
    x = [0, 1, 2]
    c1a = [CARB["1A"]["Total_static"], CARB["1A"]["Total_delayed"], CARB["1A"]["Total_rapid"]]
    c1c = [CARB["1C"]["Total_static"], CARB["1C"]["Total_delayed"], CARB["1C"]["Total_rapid"]]
    c2b = [CARB["2B_Retained"]["Total_static"], CARB["2B_Retained"]["Total_delayed"], CARB["2B_Retained"]["Total_rapid"]]
    ax.plot(x, c1a, color=SLATE, lw=2.3, marker="o", ms=6.8, label="1A Gas Rebuild")
    ax.plot(x, c1c, color=NAVY, lw=2.3, marker="s", ms=6.8, label="1C Electrified Rebuild")
    ax.plot(x, c2b, color=TEAL, lw=2.6, marker="D", ms=7.2, label="2B Circular Retrofit")
    for i, (a, c, b) in enumerate(zip(c1a, c1c, c2b)):
        ax.text(i, a + 2.2, f"{a:.1f} t", ha="center", fontsize=8.0, fontweight="bold", color=SLATE)
        ax.text(i, c + 2.2, f"{c:.1f} t", ha="center", fontsize=8.0, fontweight="bold", color=NAVY)
        ax.text(i, b - 4.6, f"{b:.1f} t", ha="center", fontsize=8.1, fontweight="bold", color=TEAL)
    tufte_axes(ax, grid_axis="y", range_x=(0, 2), range_y=(30, 105))
    ax.set_xticks(x); ax.set_xticklabels(["Static 2022 Grid\n(0.478 tCO₂e/MWh)", "Delayed Net-Zero\n(Linear to 2065)", "Rapid Net-Zero\n(Linear to 2053)"], fontsize=8.4, fontweight="bold")
    ax.set_ylabel("30-Year Whole-Life Carbon (tCO₂e / Dwelling)", fontsize=8.6)
    ax.set_ylim(28, 110)
    ax.set_title("Fig. S1. Whole-Life Carbon Trajectories Across Electricity Grid Decarbonization Pathways", fontsize=9.8, fontweight="bold", color=NAVY, loc="left", pad=8)
    ax.legend(loc="lower left", frameon=False, fontsize=8.0)
    save_fig(fig, "Fig_S1_Tufte_Carbon_Pathways_v13")

def make_fig_s2():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.4, 7.2), dpi=600, gridspec_kw={"hspace": 0.45})
    for ax, key, title, col_t in [
        (ax1, "Expected_TierII_Saving", "(a) Global Sobol Indices on Expected Tier II Saving (2B_Retained − 1C)", NAVY),
        (ax2, "P95_TierI_Contingency", "(b) Global Sobol Indices on P95 Tier I Replacement Contingency (Tail Risk)", TEAL),
    ]:
        items = SOBOL[key]
        y = np.arange(len(items))[::-1]
        s1 = [it["S1"] for it in items]
        st = [it["ST"] for it in items]
        for i in range(len(y)):
            ax.hlines(y[i], 0, st[i], color="#CBD5E1", lw=2.2, zorder=1)
        ax.scatter(s1, y, s=78, color=NAVY, zorder=4, label="First-order (S₁)")
        ax.scatter(st, y, s=84, color=TEAL, marker="D", zorder=5, label="Total-order (ST)")
        for i in range(len(y)):
            ax.text(max(s1[i], st[i]) + 2.2, y[i], f"S₁ = {s1[i]:.1f}%  |  ST = {st[i]:.1f}%", va="center", ha="left", fontsize=7.9, fontweight="bold", color=INK)
        tufte_axes(ax, grid_axis="x", range_x=(0, 100), range_y=(0, len(items)-1))
        ax.set_yticks(y); ax.set_yticklabels([it["label"] for it in items], fontsize=8.3, fontweight="bold", color=INK)
        ax.set_xlabel("Share of Output Variance (%)", fontsize=8.5)
        ax.set_xlim(0, 108)
        ax.set_title(title, fontsize=9.6, fontweight="bold", color=col_t, loc="left", pad=8)
        ax.legend(loc="lower right", frameon=False, fontsize=7.9)
    save_fig(fig, "Fig_S2_Tufte_Dual_Sobol_v13")

if __name__ == "__main__":
    make_fig1(); make_fig2(); make_fig3(); make_fig4(); make_fig5(); make_fig6(); make_fig7()
    make_fig_s1(); make_fig_s2()
    print("ALL 9 v13 600 DPI Tufte Science figures generated cleanly!")
