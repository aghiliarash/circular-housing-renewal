"""
DEPRECATION NOTICE: This archived legacy script reproduces ONLY the v4 Table 1A/1B
benchmark ($16,443 for 2B_retained). For all published v13 results ($25,709 / $22,448,
40,000-draw O-U simulation, Pareto frontier, Sobol, and carbon), run scripts/run_v13_all.py.
"""
"""Bottom-up elemental replacement scope R0 (v4 — Complete Turkish-Source Edition, Appendix S2.3).

Integrates:
  1. Verified 2022/3 ÇŞİDB & KTB unit prices + starred 15.106 removal analyses (TR-ELEM-30_price_layer_2022-3.xlsx)
  2. Direct PDF service lives from Milli Emlak Genel Tebliği EK-5 (pp. 2-4) & GİB VUK depreciation schedules
  3. TS ISO 15686-1:2015-08 & TS ISO 15686-8:2015-08 Factor Method & Residual Service Life rules
  4. Author scope decisions (14 Dec 2026): E02 (wallpaper) and E18 (flat roof) set to 'absent';
     pitched clay roof (E19) active; FX = 16.7155 TRY/USD (CBRT Bulletin No. 2022/126, 01.07.2022).

Run: python elemental_scope_v4.py
Outputs:
  - outputs/elemental_scope_v4.json
  - outputs/tables/Table_S2b_elemental_v4.csv
"""
import csv
import json
import math
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER_XLSX = os.path.join(HERE, "..", "data", "TR-ELEM-30_Master_v4.xlsx") if os.path.exists(os.path.join(HERE, "..", "data", "TR-ELEM-30_Master_v4.xlsx")) else os.path.join(HERE, "TR-ELEM-30_Master_v4.xlsx")
OUT_DIR = os.path.join(HERE, "..", "outputs") if os.path.exists(os.path.join(HERE, "..", "outputs")) else os.path.join(HERE, "outputs")
TABLES_DIR = os.path.join(OUT_DIR, "tables")

TRY_PER_USD = 16.7155          # CBRT Bulletin No. 2022/126 (01.07.2022)
HORIZON_YEARS = 30             # TS EN 15459-1 / TS ISO 15686-1
R_REAL = 0.03                  # Real discount rate
MU_BASE = 0.0126               # Base real escalation (2000-2025 TÜİK/Eurostat residential CPI-deflated)
MU_STRESS = 0.0431             # Stress real escalation (2016-2025 shock regime)


def n_replacements(scope: str, life_yr, retained_age: int = 0, horizon: int = HORIZON_YEARS):
    """Number of replacements strictly before horizon per TS ISO 15686-1."""
    if scope == "absent" or life_yr in (None, "GAP", "N/A") or pd.isna(life_yr):
        return None
    L = float(life_yr)
    if L <= 0:
        return None
    if scope == "new":
        return max(0, math.ceil(horizon / L) - 1)
    t1 = max(L - retained_age, 1.0)
    if t1 >= horizon:
        return 0
    return 1 + int((horizon - 1 - t1) // L)


def replacement_years(scope: str, life_yr, retained_age: int = 0, horizon: int = HORIZON_YEARS):
    """Exact replacement years strictly before horizon."""
    n = n_replacements(scope, life_yr, retained_age, horizon)
    if n is None or n == 0:
        return []
    L = float(life_yr)
    if scope == "new":
        return [int(k * L) for k in range(1, n + 1)]
    t1 = max(L - retained_age, 1.0)
    return [int(t1 + k * L) for k in range(n)]


def main():
    df_core = pd.read_excel(MASTER_XLSX, sheet_name="TR-ELEM-30")
    df_comp = pd.read_excel(MASTER_XLSX, sheet_name="Component_Price_Layer_2022_3")
    os.makedirs(TABLES_DIR, exist_ok=True)

    records = []
    for _, row in df_core.iterrows():
        ek = str(row["element_code"])
        alt = str(row["alternative"])
        scope = str(row["scope_status"])
        qty = float(row["quantity"]) if pd.notna(row["quantity"]) else 0.0

        if scope == "absent":
            cost_low_try = cost_cen_try = cost_high_try = 0.0
        else:
            alt_f = "1A" if alt == "1A" else "electrified"
            sub = df_comp[(df_comp["element_code"] == ek) & (df_comp["alt_filter"].isin(["all", alt_f]))]
            cost_low_try = float((sub["qty_per_dwelling"] * sub["unit_price_low_TRY"]).sum())
            cost_cen_try = float((sub["qty_per_dwelling"] * sub["unit_price_central_TRY"]).sum())
            cost_high_try = float((sub["qty_per_dwelling"] * sub["unit_price_high_TRY"]).sum())

        a0 = int(row["retained_age_a0"])
        l_low = row["service_life_low_yr"]
        l_cen = row["service_life_central_yr"]
        l_high = row["service_life_high_yr"]

        n_min = n_replacements(scope, l_high, a0)
        n_cen = n_replacements(scope, l_cen, a0)
        n_max = n_replacements(scope, l_low, a0)

        r0_low_usd = (cost_low_try * n_min / TRY_PER_USD) if n_min is not None else "GAP"
        r0_cen_usd = (cost_cen_try * n_cen / TRY_PER_USD) if n_cen is not None else "GAP"
        r0_high_usd = (cost_high_try * n_max / TRY_PER_USD) if n_max is not None else "GAP"

        # Sensitivity bounds (including BBSR/MV for the 4 GAP-life elements)
        s_low = row["sens_life_low"]
        s_high = row["sens_life_high"]
        s_cen = (s_low + s_high) / 2.0 if ek in ("E08", "E15", "E17", "E20") else l_cen
        sn_min = n_replacements(scope, s_high, a0)
        sn_cen = n_replacements(scope, s_cen, a0)
        sn_max = n_replacements(scope, s_low, a0)

        records.append({
            "element_code": ek,
            "alternative": alt,
            "element_name_en": row["element_name_en"],
            "turkish_term_verbatim": row["turkish_term_verbatim"],
            "group": row["group"],
            "scope_status": scope,
            "unit": row["unit"],
            "quantity": qty,
            "poz_no": row["poz_no"],
            "element_cost_central_TRY": round(cost_cen_try, 2),
            "element_cost_central_USD": round(cost_cen_try / TRY_PER_USD, 2),
            "retained_age_a0": a0,
            "service_life_low_yr": l_low,
            "service_life_central_yr": l_cen,
            "service_life_high_yr": l_high,
            "replacements_min": n_min if n_min is not None else "GAP",
            "replacements_central": n_cen if n_cen is not None else "GAP",
            "replacements_max": n_max if n_max is not None else "GAP",
            "replacement_years_central": "; ".join(map(str, replacement_years(scope, l_cen, a0))),
            "R0_low_USD": round(r0_low_usd, 2) if isinstance(r0_low_usd, float) else r0_low_usd,
            "R0_central_USD": round(r0_cen_usd, 2) if isinstance(r0_cen_usd, float) else r0_cen_usd,
            "R0_high_USD": round(r0_high_usd, 2) if isinstance(r0_high_usd, float) else r0_high_usd,
            "sens_R0_low_USD": round(cost_low_try * (sn_min or 0) / TRY_PER_USD, 2),
            "sens_R0_central_USD": round(cost_cen_try * (sn_cen or 0) / TRY_PER_USD, 2),
            "sens_R0_high_USD": round(cost_high_try * (sn_max or 0) / TRY_PER_USD, 2),
            "life_status": row["life_status"],
            "price_source_id": row["price_source_id"],
            "life_source_id": row["life_source_id"],
        })

    out_csv = os.path.join(TABLES_DIR, "Table_S2b_elemental_v4.csv")
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(records[0].keys()))
        writer.writeheader()
        writer.writerows(records)

    summary = {}
    for alt in ["1A", "1C", "2B_full", "2B_retained"]:
        sub_all = [r for r in records if r["alternative"] == alt]
        sub_ver = [r for r in sub_all if isinstance(r["R0_central_USD"], (int, float))]
        summary[alt] = {
            "year0_all_19_active_USD": round(sum(r["element_cost_central_USD"] for r in sub_all), 2),
            "verified_15_elements_R0_low_USD": round(sum(r["R0_low_USD"] for r in sub_ver), 2),
            "verified_15_elements_R0_central_USD": round(sum(r["R0_central_USD"] for r in sub_ver), 2),
            "verified_15_elements_R0_high_USD": round(sum(r["R0_high_USD"] for r in sub_ver), 2),
            "full_19_elements_sens_R0_low_USD": round(sum(r["sens_R0_low_USD"] for r in sub_all), 2),
            "full_19_elements_sens_R0_central_USD": round(sum(r["sens_R0_central_USD"] for r in sub_all), 2),
            "full_19_elements_sens_R0_high_USD": round(sum(r["sens_R0_high_USD"] for r in sub_all), 2),
        }

    out_json = os.path.join(OUT_DIR, "elemental_scope_v4.json")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump({
            "version": "v4-Complete-2022-3-Price-Layer",
            "fx_try_per_usd": TRY_PER_USD,
            "horizon_years": HORIZON_YEARS,
            "r_real": R_REAL,
            "mu_base": MU_BASE,
            "mu_stress": MU_STRESS,
            "summary_by_alternative": summary,
            "rows": records
        }, fh, indent=2, ensure_ascii=False)

    print("Successfully generated:", out_csv, "and", out_json)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
