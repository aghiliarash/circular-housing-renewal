"""
Tests of the two inputs that have no market or element-level record (Supplemental Tables S14-S16, Fig. S3).

 1  element list: quantity, life, replacement count and source tier of each element (data/Element_Carbon_Sources.csv)
 2  embodied carbon: lognormal error propagation and tipping points (totals per alternative; no element GWP is invented)
 3  contractor loading: sweep from 0% to 100%, all contracts, Base and Stress
 4  contractor loading read as an annual charge on tail capital, by contract term
 5  share of the Year-30 residual credit that comes from replaced items

Reads : outputs/v13_master_results.json, data/*    Writes: outputs/premium_and_carbon_tests.json, outputs/Loading_Sweep.csv, figures/FigS3
"""
import csv, json, math, os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import collar_feasibility as cf
import robustness_checks as rc

O = os.path.join(cf.ROOT, "outputs"); A = lambda H: (1 - 1.03 ** -H) / 0.03
res = rc.res; out = {}

# 1 replacement counts from the model schedules
cnt = {a: {} for a in ("1C", "2B_Retained", "2B_Targeted")}
for alt, el, st, a0, life, cost, _, _ in rc.rows:
    if alt in cnt:
        cnt[alt][el] = len(range(life if st == "new" else max(life - a0, 1), cf.H, life))
out["replacement_events"] = {a: sum(c.values()) for a, c in cnt.items()}
src = pd.read_csv(os.path.join(cf.ROOT, "data", "Element_Carbon_Sources.csv"))
for a, col in (("1C", "n_B4_1C"), ("2B_Retained", "n_B4_2B_Ret"), ("2B_Targeted", "n_B4_2B_Targ")):
    for _, r in src.iterrows():
        assert cnt[a].get(r.Code, 0) == r[col], (a, r.Code)

# 2 embodied carbon
k = res["carbon_ledger"]; A5, B4 = ({a: k[a][m] for a in cnt} for m in ("A1_A5", "B4"))
def prop(ca, cb, rho, alt="2B_Retained", n=40000):
    g = np.random.default_rng(cf.SEED); sa, sb = (math.sqrt(math.log(1 + c * c)) for c in (ca, cb))
    z = g.standard_normal((n, 4)); f = lambda s, x: np.exp(s * x - s * s / 2)          # mean-one factors
    d = A5["1C"] * f(sa, z[:, 0]) + B4["1C"] * f(sb, z[:, 2]) - A5[alt] * f(sa, z[:, 1]) - B4[alt] * f(sb, rho * z[:, 2] + math.sqrt(1 - rho ** 2) * z[:, 3])
    return {"cv_A1A5": ca, "cv_B4": cb, "rho_B4": rho, "median": round(float(np.median(d)), 1), "P5": round(float(np.percentile(d, 5)), 1),
            "P95": round(float(np.percentile(d, 95)), 1), "share_retrofit_lower_pct": round(100 * float((d > 0).mean()), 1)}
out["carbon_propagation"] = [prop(*x) for x in ((.15, .30, .85), (.15, .30, 0.), (.25, .50, .85), (.25, .50, 0.), (.35, .75, 0.))]
e1, e2 = A5["1C"] + B4["1C"], A5["2B_Retained"] + B4["2B_Retained"]
out["carbon_tipping"] = {"embodied_saving": round(e1 - e2, 1), "shared_B4_factor": round((A5["1C"] - A5["2B_Retained"]) / (B4["2B_Retained"] - B4["1C"]), 2),
                         "retrofit_B4_only_factor": round((e1 - A5["2B_Retained"]) / B4["2B_Retained"], 2),
                         "compound_adverse": round(0.75 * e1 - 1.25 * A5["2B_Retained"] - 1.5 * B4["2B_Retained"], 1)}

# 3 loading sweep
sweep = []
for reg in ("Base_2006_2025", "Stress_2016_2025"):
    for con in ("C1_Collar", "C1_Asym_Up", "C2_Cap_2.0", "C2_PBM_2.5"):
        x = res["contract_summary_40k"][reg][con]; e, c = x["contractor_E_loss"], x["contractor_CVaR95"]; gross = x["true_net_p95_saving_vs_C0"] + x["contractor_premium_20pct"]
        for l in range(0, 101, 5):
            p = e + l / 100 * (c - e); s = 0.5 * (c - p) * 0.01 * A(30)
            sweep.append({"regime": reg, "contract": con, "loading_pct": l, "premium": round(p), "net_P95_gain": round(gross - p), "net_P95_gain_after_surety": round(gross - p - s)})
with open(os.path.join(O, "Loading_Sweep.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, sweep[0]); w.writeheader(); w.writerows(sweep)
out["sweep_every_10pct"] = [r for r in sweep if r["loading_pct"] % 10 == 0 and r["loading_pct"] <= 70]

# 4 annual charge kappa on tail capital: loading = kappa x F; F = 0.5 A(T) (even run-off) or the run-off implied by the renewal schedule
def capital(p, T):
    v, c = cf.sim(*p), rc.prof["2B_Retained"]; M0, M1 = cf.mult(v), cf.mult(cf.collar(v)); term = 29 if T == 30 else T
    cin = c.copy(); cin[term + 1:] = 0; yearly = ((M0 - M1) * cin).mean(0); L = (M0 - M1) @ cin; b0 = M0 @ c
    e, cv = float(L.mean()), cf.cvar95(L); g = rc.pct(b0) - rc.pct(b0 - L); lam = (g - e) / (cv - e)
    left = [yearly[t:].sum() / yearly.sum() for t in range(1, term + 1)]           # share of expected loss still open in year t
    F = {"even": 0.5 * A(T), "schedule": sum(s * 1.03 ** -(t + 1) for t, s in enumerate(left))}
    r = {"term": T, "lambda_star_pct": round(100 * lam, 1)}
    for n, f in F.items():
        r[n] = {"factor": round(f, 2), "break_even_charge_pct": round(100 * lam / f, 1), "charge_at_20pct_loading": round(20 / f, 1),
                **{f"k{q}": {"loading_pct": round(q * f, 1), "gain": round(g - e - q / 100 * f * (cv - e))} for q in (2, 4.75, 6, 8)}}
    r["curve"] = {n: [round(g - e - q / 100 * f * (cv - e)) for q in np.arange(0, 12.01, 0.5)] for n, f in F.items()}
    return r
out["capital_charge"] = {n: [capital(p, T) for T in (10, 15, 20, 30)] for n, p in (("Base", rc.BASE), ("Stress", rc.STRESS))}

# 5 residual credit of replaced retained-line items, 2B_Retained, Base
w = 0.0
for alt, el, st, a0, L, c, _, _ in rc.rows:
    if alt == "2B_Retained" and st != "new" and max(L - a0, 1) < 30:
        t = max(L - a0, 1)
        while t + L < 30: t += L
        w += c * (1 + rc.BASE[0]) ** t * (t + L - 30) / L * 1.03 ** -30
out["residual_2B_Retained"] = {"total": round(-res["deterministic"]["2B_Retained"]["residual_pv"]), "from_replaced_items": round(w)}
json.dump(out, open(os.path.join(O, "premium_and_carbon_tests.json"), "w"), indent=2)

NAVY, RED, TEAL, GREY = "#1B365D", "#B31B45", "#0F766E", "#64748B"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5})
fig, ax = plt.subplots(2, 1, figsize=(6.6, 6.9))
lab = ["CV 15% / 30%\nshared error", "CV 15% / 30%\nindependent", "CV 25% / 50%\nshared error", "CV 25% / 50%\nindependent", "CV 35% / 75%\nindependent"]
for i, r in enumerate(out["carbon_propagation"]):
    y = 4 - i; ax[0].plot([r["P5"], r["P95"]], [y, y], color=NAVY, lw=2.2, solid_capstyle="butt"); ax[0].plot(r["median"], y, "o", color=NAVY, ms=6)
    ax[0].text(68, y, ">99.9%" if r["share_retrofit_lower_pct"] >= 99.95 else f"{r['share_retrofit_lower_pct']:.1f}%", va="center", fontsize=8.5, color="#334155")
ax[0].text(68, 4.62, "Draws in which\nretrofit is lower", fontsize=8, color="#334155", va="bottom")
ax[0].axvline(0, color=GREY, lw=1.0); ax[0].set_yticks(range(5)); ax[0].set_yticklabels(lab[::-1]); ax[0].set_xlim(-10, 84); ax[0].set_ylim(-.6, 4.6)
ax[0].set_xticks(range(0, 61, 10)); ax[0].set_xlabel("Embodied-carbon saving of 2B_Retained against 1C (tCO₂e/dwelling)")
ax[0].set_title("(a) Median and P5–P95 range under assumed errors", loc="left", fontsize=9.5, fontweight="bold", color=NAVY, pad=24)
xs = np.arange(0, 12.01, 0.5)
for r, col in ((out["capital_charge"]["Stress"][3], RED), (out["capital_charge"]["Stress"][1], NAVY)):
    for n, ls, t in (("even", "-", "exposure declines evenly"), ("schedule", "--", "released with renewals")):
        ax[1].plot(xs, [g / 1000 for g in r["curve"][n]], color=col, ls=ls, lw=1.9, label=f"{r['term']}-year term, {t}")
ax[1].axhline(0, color=GREY, lw=1.0); ax[1].set_xlim(0, 12); ax[1].set_ylim(-6, 17)
for q, t in ((4.75, "4.75%"), (6, "6%")):
    ax[1].axvline(q, color=GREY, lw=.9, ls=":"); ax[1].text(q - .08, -5.6, t, ha="right", fontsize=8, color="#334155")
ax[1].set_xlabel("Annual charge on the contractor’s tail capital (%)"); ax[1].set_ylabel("Net P95 gain (thousand US$/dwelling)")
ax[1].set_title("(b) Collar gain by contract term, Stress", loc="left", fontsize=9.5, fontweight="bold", color=NAVY); ax[1].legend(frameon=False, loc="upper right")
for a in ax:
    a.grid(axis="x" if a is ax[0] else "y", color="#E5E7EB", lw=.6); a.set_axisbelow(True)
    for s in ("top", "right"): a.spines[s].set_visible(False)
fig.tight_layout(h_pad=2)
for ext in ("png", "pdf"): fig.savefig(os.path.join(cf.ROOT, "figures", f"Fig_S3_Assumed_Input_Tests.{ext}"), dpi=600)
