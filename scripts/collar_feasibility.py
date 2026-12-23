"""
Collar feasibility beyond the case building.

Year-0 capital cancels out of the comparison between a shared and an unshared budget, so the
effect of a price-adjustment collar depends only on (i) the renewal schedule and (ii) the
real-escalation regime. This script evaluates a unit replacement cost falling due in each
year, repeats the evaluation over a grid of O-U parameters, and tests a ready-reckoner that
adds the unit-cost gains over a renewal schedule.

Reads  : data/TR-ELEM-30_Master_v13.xlsx (sheets TR-ELEM-30_v13 and OU_Regimes_v13)
Writes : outputs/collar_feasibility.json
         figures/Fig6_Collar_Feasibility.(png|pdf)
"""
import json
import math
import os
import numpy as np
import openpyxl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
N, H, R, LOCK, SEED = 40000, 30, 0.03, 2, 20260410
DELTA, ALPHA, LAM = 0.03, 0.50, 0.20
ALTS = ["1A", "1C", "2B_Retained", "2B_Targeted"]


def sim(mu, th, sg, n=N):
    g, phi = np.random.default_rng(SEED), math.exp(-th)
    e = sg * math.sqrt((1 - math.exp(-2 * th)) / (2 * th))
    v = np.zeros((n, H + 1)); v[:, 0] = mu
    for t in range(1, H + 1):
        v[:, t] = mu + phi * (v[:, t - 1] - mu) + g.normal(0.0, e, n)
    return v


def mult(v):
    M = np.ones((len(v), H)); cum = np.ones(len(v))
    for t in range(1, H):
        if t > LOCK:
            cum = cum * (1 + np.clip(v[:, t - LOCK], -0.40, 1.50))
        M[:, t] = cum * (1 + R) ** (-t)
    return M


def collar(v, d=DELTA, a=ALPHA):
    return np.where(v > d, d + (1 - a) * (v - d), np.where(v < -d, -d + (1 - a) * (v + d), v))


def cvar95(x):
    return float(np.mean(x[x >= np.percentile(x, 95)]))


def evaluate(b0, b1):
    """net P95 gain at the 20% loading, and the break-even loading lambda*"""
    loss = b0 - b1
    e, c = float(loss.mean()), cvar95(loss)
    gross = float(np.percentile(b0, 95) - np.percentile(b1, 95))
    if c - e < 1e-9:
        return 0.0, None
    return gross - max(0.0, e + LAM * (c - e)), (gross - e) / (c - e)


def main():
    wb = openpyxl.load_workbook(os.path.join(ROOT, "data", "TR-ELEM-30_Master_v13.xlsx"), data_only=True)
    rows = list(wb["TR-ELEM-30_v13"].iter_rows(min_row=2, values_only=True))
    prof = {a: np.zeros(H) for a in ALTS}
    for alt, _, status, a0, life, cost, _, _ in rows:
        if status == "absent":
            continue
        first = life if status == "new" else max(life - a0, 1)
        for y in range(first, H, life):
            prof[alt][y] += cost
    reg = {r[0]: (r[1], r[2], r[3]) for r in wb["OU_Regimes_v13"].iter_rows(min_row=2, values_only=True) if not r[4]}
    out = {"design": {"delta": DELTA, "alpha": ALPHA, "loading": LAM, "lock_in": LOCK, "draws": N, "seed": SEED}, "regimes": {}, "grid": []}
    for name, p in reg.items():
        v = sim(*p); M0, M1 = mult(v), mult(collar(v))
        unit = {t: evaluate(M0[:, t], M1[:, t]) for t in range(LOCK + 1, H)}
        d = {"gain_pct_by_year": {t: round(100 * g, 2) for t, (g, _) in unit.items()},
             "lambda_star_pct_by_year": {t: round(100 * l, 1) for t, (_, l) in unit.items()}, "buildings": {}}
        for a in ALTS:
            c = prof[a]; g, l = evaluate(M0 @ c, M1 @ c)
            add = sum(c[t] * unit[t][0] for t in unit)
            d["buildings"][a] = {"gain_usd": round(g, 1), "lambda_star_pct": round(100 * l, 1), "gain_over_R0_pct": round(100 * g / c.sum(), 1),
                                 "reckoner_usd": round(add, 1), "reckoner_error_pct": round(100 * (add / g - 1), 1)}
        out["regimes"][name] = d
    for mu in (0.0, 0.0213, 0.0462):
        for th in (0.53, 0.91, 1.62):
            for sg in (0.03, 0.05, 0.07, 0.09, 0.11):
                v = sim(mu, th, sg, 20000); M0, M1 = mult(v), mult(collar(v))
                for t in (5, 10, 15, 20, 25):
                    g, l = evaluate(M0[:, t], M1[:, t])
                    out["grid"].append({"mu": mu, "theta": th, "sigma": sg, "year": t, "gain_pct": round(100 * g, 2), "lambda_star_pct": round(100 * l, 1)})
    os.makedirs(os.path.join(ROOT, "outputs"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "outputs", "collar_feasibility.json"), "w"), indent=2)

    S = [("Stress_2016_2025", "Türkiye, Stress", "#B31B45", "-"), ("Base_2006_2025", "Türkiye, Base", "#1B365D", "-"),
         ("Germany_1961_2022", "Germany", "#0F766E", "--"), ("US_1948_2025", "United States", "#B45309", "-.")]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5})
    fig, ax = plt.subplots(2, 1, figsize=(6.6, 6.9), sharex=True)
    yrs = list(range(LOCK + 1, H))
    for k, lab, col, ls in S:
        r = out["regimes"][k]
        ax[0].plot(yrs, [r["gain_pct_by_year"][t] for t in yrs], color=col, ls=ls, lw=1.8, label=lab)
        ax[1].plot(yrs, [r["lambda_star_pct_by_year"][t] for t in yrs], color=col, ls=ls, lw=1.8)
    ax[0].set_yscale("log"); ax[0].set_ylim(0.4, 150); ax[0].set_yticks([1, 3, 10, 30, 100]); ax[0].set_yticklabels(["1", "3", "10", "30", "100"]); ax[0].minorticks_off()
    ax[0].set_ylabel("Net P95 gain (% of replacement cost, log scale)")
    ax[0].set_title("(a) Size of the benefit at a 20% contractor loading", loc="left", fontsize=9.5, fontweight="bold", color="#1B365D")
    ax[0].legend(frameon=False, loc="upper left", ncol=2, fontsize=8)
    for k, lab, col, ls in S:
        y = out["regimes"][k]["gain_pct_by_year"][29]
        ax[0].annotate(f"{y:.0f}%", (29, y), xytext=(5, -3), textcoords="offset points", fontsize=8, color="#334155")
    ax[1].axhline(LAM * 100, color="#64748B", lw=1.0, ls=":"); ax[1].text(3.3, 11, "Loading assumed in this study: 20%", fontsize=8, color="#334155")
    ax[1].set_ylim(0, 100); ax[1].set_ylabel("Break-even loading λc* (%)"); ax[1].set_xlabel("Year in which the replacement falls due")
    ax[1].set_title("(b) Loading at which the benefit disappears", loc="left", fontsize=9.5, fontweight="bold", color="#1B365D")
    for a in ax:
        a.grid(axis="y", color="#E5E7EB", lw=0.6); a.set_axisbelow(True); a.set_xlim(3, 30)
        for s in ("top", "right"): a.spines[s].set_visible(False)
    fig.tight_layout(h_pad=1.6)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(ROOT, "figures", f"Fig6_Collar_Feasibility.{ext}"), dpi=600)
    g = out["grid"]; L = [x["lambda_star_pct"] for x in g]
    print("regime lambda*:", {k: (min(r["lambda_star_pct_by_year"].values()), max(r["lambda_star_pct_by_year"].values())) for k, r in out["regimes"].items()})
    print("buildings:", {k: r["buildings"] for k, r in out["regimes"].items()})
    print("grid lambda* min/max:", min(L), max(L), "| share below 50:", sum(x < 50 for x in L), "of", len(L), "| max gain where <50:", max([x["gain_pct"] for x in g if x["lambda_star_pct"] < 50]), "| min gain", min(x["gain_pct"] for x in g))


if __name__ == "__main__":
    main()
