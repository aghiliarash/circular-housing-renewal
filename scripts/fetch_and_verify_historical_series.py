"""
Online Verification Utility: Fetch Open FRED/OECD Historical Construction & CPI Series
Downloads public CSVs from Federal Reserve Bank of St. Louis (FRED):
  - US Construction Materials PPI: WPUSI012011
  - US CPI All Urban Consumers:    CPIAUCSL
  - Germany Residential Cost:      OPCNRE01DEA661N
  - Germany CPI All Items:         DEUCPIALLAINMEI
Computes CPI-deflated annual real construction escalation series, saves
data/Historical_Real_Escalation_Series.csv, runs live O-U calibration, ADF/KPSS tests,
and rolling 9-yr back-test (90% central coverage, P95 adequacy, and P95 pinball loss).
"""
import os
import pandas as pd
import numpy as np
from statsmodels.tsa.stattools import adfuller, kpss
from run_v13_all import run_rolling_ou_backtest

FRED_BASE = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="

def fetch_annual_real(nom_id, cpi_id):
    df_n = pd.read_csv(f"{FRED_BASE}{nom_id}", parse_dates=["observation_date"])
    df_c = pd.read_csv(f"{FRED_BASE}{cpi_id}", parse_dates=["observation_date"])
    df_n[nom_id] = pd.to_numeric(df_n[nom_id], errors="coerce")
    df_c[cpi_id] = pd.to_numeric(df_c[cpi_id], errors="coerce")
    ann_n = df_n.set_index("observation_date")[nom_id].resample("YE").mean().pct_change()
    ann_c = df_c.set_index("observation_date")[cpi_id].resample("YE").mean().pct_change()
    merged = pd.concat([ann_n, ann_c], axis=1).dropna()
    v_real = (1.0 + merged[nom_id]) / (1.0 + merged[cpi_id]) - 1.0
    v_real.index = v_real.index.year
    return v_real

if __name__ == "__main__":
    us_v = fetch_annual_real("WPUSI012011", "CPIAUCSL")
    de_v = fetch_annual_real("OPCNRE01DEA661N", "DEUCPIALLAINMEI")
    out_df = pd.DataFrame({"US_real_v": us_v, "DE_real_v": de_v})
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
    os.makedirs(out_dir, exist_ok=True)
    out_csv = os.path.join(out_dir, "Historical_Real_Escalation_Series.csv")
    out_df.to_csv(out_csv, index_label="Year")
    print("Saved:", out_csv)
    for lbl, ser in [("US", us_v.values), ("DE", de_v.values)]:
        print(f"{lbl} Real ADF p={adfuller(ser)[1]:.4f}, KPSS p={kpss(ser, regression='c')[1]:.4f}")
        print(f"{lbl} Back-test (incl. P95 pinball loss):", run_rolling_ou_backtest(ser))
