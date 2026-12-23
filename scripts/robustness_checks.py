"""
Robustness checks reported in Supplemental Tables S10-S12.

 A  diagnostics on the CPI-deflated (real) escalation series, the modelled variable
 B  back-test coverage and P95 pinball loss (United States, Germany)
 C  persistence of the Stress regime after the Kendall small-sample correction (theta = 0.24)
 D  contract term: the collar covers only payments due up to the end of the term
 E  Year-30 residual credit: EN 15459-1 rule against alternative conventions; electricity tier
 F  break-even loading with surety, drift-distribution and embodied-carbon bounds

Reads : data/TR-ELEM-30_Master_v13.xlsx, data/Historical_Real_Escalation_Series.csv,
        data/Turkiye_Real_Escalation_2005_2025.csv, outputs/v13_master_results.json
Writes: outputs/robustness_checks.json
"""
import json, math, os, warnings
import numpy as np
import openpyxl
import pandas as pd
from scipy.stats import jarque_bera, levene
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import adfuller, kpss
import collar_feasibility as cf
from run_v13_all import run_rolling_ou_backtest
warnings.filterwarnings("ignore")
D = os.path.join(cf.ROOT, "data"); O = os.path.join(cf.ROOT, "outputs")
A30 = (1 - 1.03 ** -30) / 0.03
BASE, STRESS = (0.0213, 0.91, 0.0949), (0.0462, 0.64, 0.1010)
res = json.load(open(os.path.join(O, "v13_master_results.json")))
DET = res["deterministic"]
C0 = {a: DET[a]["c_init"] for a in cf.ALTS}
rows = [r for r in openpyxl.load_workbook(os.path.join(D, "TR-ELEM-30_Master_v13.xlsx"), data_only=True)["TR-ELEM-30_v13"].iter_rows(min_row=2, values_only=True) if r[2] != "absent"]
prof = {a: np.zeros(cf.H) for a in cf.ALTS}
for alt, _, st, a0, life, cost, _, _ in rows:
    for y in range(life if st == "new" else max(life - a0, 1), cf.H, life):
        prof[alt][y] += cost
pct = lambda x: float(np.percentile(x, 95))


def res_sd(v, phi):
    e = v[1:] - v[1:].mean() - phi * (v[:-1] - v[:-1].mean())
    return math.sqrt((e ** 2).sum() / (len(e) - 1))


def diag(v):
    phi = np.cov(v[:-1], v[1:])[0, 1] / np.var(v[:-1], ddof=1); th = -math.log(phi); short = len(v) < 30
    a, k, j = adfuller(v, maxlag=1 if short else None), kpss(v, nlags=1 if short else "auto"), jarque_bera(v)
    return {"n": len(v), "mu_geometric_pct": round(100 * (np.prod(1 + v) ** (1 / len(v)) - 1), 2), "theta": round(th, 2),
            "mu_pct": round(100 * v.mean(), 2), "sigma_pct": round(100 * res_sd(v, phi) * math.sqrt(2 * th / (1 - phi ** 2)), 2), "ADF_p": round(a[1], 4), "KPSS_stat": round(k[0], 3),
            "KPSS_p": round(k[1], 3), "JB_p": float(f"{j[1]:.3g}"), "LjungBox1_p": float(f"{acorr_ljungbox(v, lags=[1])['lb_pvalue'].iloc[0]:.3g}")}


def collar_case(p, alt="2B_Retained", term=29):
    v, c = cf.sim(*p), prof[alt]; M0, M1 = cf.mult(v), cf.mult(cf.collar(v))
    cin = c.copy(); cin[term + 1:] = 0
    b0 = M0 @ c; L = M0 @ cin - M1 @ cin; b1 = b0 - L
    e, cv = float(L.mean()), cf.cvar95(L)
    det = sum(c[t] * (1 + p[0]) ** max(t - cf.LOCK, 0) * 1.03 ** -t for t in range(cf.H))
    out = {"P95": round(C0[alt] + pct(b0)), "reserve_vs_det": round(pct(b0) - det)}
    if cv - e < 1:
        return {**out, "premium": 0, "net_P95_gain": 0, "lambda_star_pct": None}
    T = 30 if term == 29 else term
    g, pr, k = pct(b0) - pct(b1), e + cf.LAM * (cv - e), 0.5 * 0.01 * (1 - 1.03 ** -T) / 0.03   # bond runs for the contract term
    return {**out, "premium": round(pr), "net_P95_gain": round(g - pr), "lambda_star_pct": round(100 * (g - e) / (cv - e), 1),
            "lambda_star_incl_surety_pct": round(100 * ((g - k * cv) / (1 - k) - e) / (cv - e), 1)}


def drift(p, n, clip=None):
    mu, th, sg = p; g = np.random.default_rng(cf.SEED); phi = math.exp(-th)
    se = sg / math.sqrt(2 * th) * math.sqrt((1 + phi) / (n * (1 - phi)))
    m = mu + se * g.standard_t(n - 2, cf.N); m = np.clip(m, *clip) if clip else m
    e = sg * math.sqrt((1 - math.exp(-2 * th)) / (2 * th)); v = np.zeros((cf.N, cf.H + 1)); v[:, 0] = m
    for t in range(1, cf.H + 1):
        v[:, t] = m + phi * (v[:, t - 1] - m) + g.normal(0, e, cf.N)
    return round(C0["2B_Retained"] + pct(cf.mult(v) @ prof["2B_Retained"]))


def residual():
    """EN 15459-1: last outlay x unexpired share of service life, discounted from Year 30 (Base, standard form of Eq. 2)"""
    d30, mu = 1.03 ** -30, BASE[0]; el = {a: 0.0 for a in cf.ALTS}
    for a, _, st, a0, L, c, _, _ in rows:
        t = 0 if st == "new" else max(L - a0, 1)
        if t >= 30:
            continue
        while t + L < 30:
            t += L
        el[a] += c * (1 + mu) ** t * (t + L - 30) / L * d30
    core, new = res["capex_1A_shell_split"]["struct_core_usd"], {a: r["Structural_Demol_Shell_USD"] for a, r in zip(cf.ALTS, res["year0_capex_buildup"])}
    S = lambda life, strengthening=True: {a: ((core if a in ("1A", "1C") else new[a] * strengthening) * (life - 30) / life * d30) for a in cf.ALTS}
    gross = {a: DET[a]["tier2_base"] - DET[a]["residual_pv"] for a in cf.ALTS}; out = {}
    add = lambda x, y: {a: x[a] + y[a] for a in cf.ALTS}
    wb = pd.read_excel(os.path.join(D, "TR-ELEM-30_Inputs.xlsx"), sheet_name="Energy_Tariffs").set_index("Item")["TRY_per_kWh"]
    qe = {a: res["carbon_ledger"][a]["Q_elec_kwh_yr"] for a in cf.ALTS}
    low = {a: qe[a] * (wb["electricity_upper_tier"] - wb["electricity_lower_tier"]) / 16.7155 * A30 for a in cf.ALTS}
    cases = {"rule_60yr": add(el, S(60)), "rule_50yr": add(el, S(50)), "rule_80yr": add(el, S(80)), "no_credit_for_strengthening": add(el, S(60, False)),
             "non_structural_only": el, "no_credit": dict.fromkeys(cf.ALTS, 0.0), "rule_60yr_lower_electricity_tier": add(add(el, S(60)), low)}
    for nm, cr in cases.items():
        t = {a: gross[a] - cr[a] for a in cf.ALTS}
        out[nm] = {"credit": {a: round(x - (low[a] if "tier" in nm else 0)) for a, x in cr.items()}, "saving_2BRet_vs_1C": round(t["1C"] - t["2B_Retained"]),
                   "saving_2BRet_vs_1A": round(t["1A"] - t["2B_Retained"]), "saving_2BTarg_vs_2BRet": round(t["2B_Retained"] - t["2B_Targeted"])}
    return out


if __name__ == "__main__":
    h = pd.read_csv(os.path.join(D, "Historical_Real_Escalation_Series.csv")); tr = pd.read_csv(os.path.join(D, "Turkiye_Real_Escalation_2005_2025.csv"))
    us, de, t9 = h.US_real_v.dropna().values, h.DE_real_v.dropna().values, tr.v_Konut_AE.dropna().values[10:]
    keep_sd = STRESS[2] / math.sqrt(2 * STRESS[1]) * math.sqrt(2 * 0.24)   # same stationary spread, slower reversion
    k = res["carbon_ledger"]; b6 = k["1C"]["B6_static"] - k["2B_Retained"]["B6_static"]; emb = lambda a: k[a]["A1_A5"] + k[a]["B4"]
    out = {"A_real_rate_diagnostics": {"Turkiye_2006_2025": diag(tr.v_Konut_AE.dropna().values), "Turkiye_2016_2025": diag(t9), "United_States": diag(us), "Germany": diag(de)},
           "B_backtest": {"United_States": run_rolling_ou_backtest(us), "Germany": run_rolling_ou_backtest(de)},
           "C_theta_0.24": {"calibrated": collar_case(STRESS), "theta_0.24": {a: collar_case((STRESS[0], 0.24, keep_sd), a) for a in cf.ALTS}},
           "D_contract_term": {n: {T: collar_case(p, term=T) for T in (10, 15, 20, 29)} for n, p in (("Base", BASE), ("Stress", STRESS))},
           "C2_Base": {"calibrated": collar_case(BASE), "theta_0.67": collar_case((BASE[0], 0.67, BASE[2] * math.sqrt(0.67 / BASE[1])))},
           "A2_variance_break_2021": dict(zip(("Levene_F", "p"), (float(x) for x in levene(tr.v_Konut_AE.dropna().values[:15], tr.v_Konut_AE.dropna().values[15:])))),
           "E_residual_credit": residual(),
           "F_bounds": {"Stress_t_clip_25_35_P95": drift(STRESS, 10, (-0.25, 0.35)), "Stress_t_clip_15_P95": drift(STRESS, 10, (-0.15, 0.15)), "Base_t18_P95": drift(BASE, 20),
                        "carbon_structural_saving_adverse_25pct": round(0.75 * emb("1C") - 1.25 * emb("2B_Retained") + b6, 1)}}
    json.dump(out, open(os.path.join(O, "robustness_checks.json"), "w"), indent=2, default=float)
    print(json.dumps(out, default=float))
