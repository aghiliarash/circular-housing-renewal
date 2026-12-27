# Contractual Allocation of Lifecycle Escalation Risk in Circular Structural Retrofit of Housing

Single-source-of-truth replication package for the article of the same title.

## Authors
- **Seyedarash Aghili** (Yıldız Technical University, Istanbul, Türkiye)
- **Yurdakul Aygörmez** (Yıldız Technical University, Istanbul, Türkiye)

## Full Computational Reproducibility
```bash
pip install -r requirements.txt
# Optional online verification: fetch live FRED/OECD series, real ADF/KPSS & P95 pinball loss
python scripts/fetch_and_verify_historical_series.py
# Run full 40,000-draw simulation, Pareto frontier, direct O-U Sobol & carbon ledger
python scripts/run_v13_all.py
python scripts/generate_v13_figures_600dpi.py
# Collar feasibility beyond the case building (article Fig. 4, Supplemental Table S9)
python scripts/collar_feasibility.py
# Real-rate diagnostics, back-test, persistence, contract term, residual credit (Supplemental Tables S10-S12)
python scripts/robustness_checks.py
# Contractor loading and embodied-carbon tests (Supplemental Tables S14-S16, Fig. S3)
python scripts/premium_and_carbon_tests.py
```

## Audit Notes
- `data/TR-ELEM-30_Master_v13.xlsx` preserves all 6 original `v4` worksheets and Excel formulas intact via `openpyxl`, registers `K-0035`, `K-0036`, and `K-0037` in `Source_Register_SHA256`, and appends `TR-ELEM-30_v13`, `Model_Parameters_v13`, `OU_Regimes_v13`, `Backtest_Coverage_v13`, `Year0_Capex_Buildup`, and `Carbon_Energy_Inputs`, all read directly by `scripts/run_v13_all.py`.
- **Legacy Script Note:** `scripts/legacy/elemental_scope_v4.py` reproduces *only* the archived `v4` Table 1A/1B benchmark (`$16,443`) and is superseded by `scripts/run_v13_all.py` (`$25,709` / `$22,448`).
- **Take-off CSV Reconciliation (`E02`/`E18`):** `data/metraj_tamamlanmis_TR_ELEM_30.csv` lists `E02` (wallpaper, `24.0 m²`) and `E18` (flat roof, `23.322 m²`) as `onayli`; both are intentionally overridden to `absent` (`0.000 m²`) in `TR-ELEM-30_Master_v13.xlsx` for the pitched-roof RC typology.
- All stochastic, contractual (`C0`, `C1`, `C1_Asym_Up`, `C1_5yr_DLP`, Year-0 construction collar, `C2_PBM`, `C2_Cap`), surety PV, and Pareto risk-pricing analyses execute on the identical 40,000 paired Monte Carlo draws (`seed = 20260410`), with direct discrete-time O-U Sobol indices (`Fig. S2`) showing exact `0.0%` for non-entering parameters.

## Changes in v13.1
- Model inputs (costs, energy, carbon, escalation regimes) now sit in `data/TR-ELEM-30_Inputs.xlsx`, which the scripts read and never write.
- `data/Historical_Real_Escalation_Series.csv` (US, Germany) and `data/Turkiye_Real_Escalation_2005_2025.csv` are archived. They reproduce the published calibrations. Values were retrieved from FRED in stored copies dated September to December 2026; the fetch script repeats the US and German download.
- The back-test is computed from the archived series. Earlier archived coverage values (e.g., 40.4% and 78.7% for the United States) could not be reproduced by this code and were replaced.
- All other results are unchanged.

## Changes in v13.2
- The Year-30 residual credit is computed in `run_v13_all.py` with the straight-line rule of EN 15459-1 (`Residual_Rule` in the inputs workbook). It replaces four constants (-5,327, -6,041, -7,113, -7,420 US$) that had no calculation record and could not be reproduced.
- Annual energy cost is demand x tariff (`Energy_Tariffs`). It replaces three constants (222.85, 241.22, 235.25 US$) without a recorded source.
- `data/TUIK_Building_Cost_Index_2005_100_quarterly.csv` holds the 2005 = 100 index for 2005-2015, transcribed from the copy published by the Buldan Chamber of Commerce (buldanticaretodasi.org.tr). `data/Turkiye_Real_Escalation_2005_2025.csv` holds the linked series and real rates.
- Tier II results, Tier II break-even rates, P(2B > 1A), and the Sobol indices of the expected saving changed. Tier I, reserve, collar, and carbon results did not.

## Changes in v13.3
- The Base regime now uses 2006-2025 (n = 20) and Stress 2016-2025 (n = 10), both computed from archived official series: TUIK construction cost index (2005 = 100 and 2015 = 100, linked over 2015 Q1-Q3) and TUIK CPI (2003 = 100). This replaces the 2000-2025 Base, whose 2001-2005 rates could not be archived.
- One estimator serves all four series: arithmetic mean, theta = -ln(phi), and sigma from the AR(1) residuals.
- Tariffs come from the official schedules: EPDK (Resmi Gazete 31853, 1 June 2022) and IGDAS (July 2022).
- `data/Source_Register.csv` is the reconciled source register.
- Tier I, Tier II, reserve, collar, and Sobol results changed. Carbon results did not.

## Changes in v13.4
- `scripts/premium_and_carbon_tests.py` is new. It checks the replacement count of each element against the model, propagates assumed lognormal errors through the embodied-carbon totals, sweeps the contractor loading from 0% to 100%, and converts the loading to an annual charge on tail capital by contract term.
- `data/Element_Carbon_Sources.csv` lists the source and evidence type of each element.
- Relative price re-weighting and the nominal index diagnostics now run to October 2026 (previously March 2026).
- The surety bond in the contract-term cases runs for the contract term. Earlier versions used 30 years for every term.
- Headline cost, reserve, collar, and carbon results did not change.
- References corrected for manuscript v25: the TurkStat entry is split into the 2015 = 100 construction cost index, the 2005 = 100 building construction cost index, and the 2003 = 100 CPI; the service-life source is Milli Emlak Genel Tebliği No. 339 (Ministry of Finance, 2012); Diker and Yazıcıoğlu (2025) is removed from the archetype source (K-0036); thesis titles for Alksasbeh (2024) and Talas Soylu (2019) are corrected. `references/References_v25_EndNote.ris` replaces the v24 file.

## Open Documentation Items
- The 20% contractor loading and the 1% surety rate are assumptions. No market quotation is archived.
- Shutters (E08) and the roof covering (E19) have no archived EPD.
- A1-A5 and B4 are archived as totals per alternative. The element-level calculation is missing.

## Figure Numbers in the Article
| Article | File |
|---|---|
| Figs. 1-3 | `Fig1_*`, `Fig2_*`, `Fig3_*` |
| Fig. 4 | `Fig6_Collar_Feasibility` |
| Fig. 5 | `Fig8_Tufte_Vertical_Carbon_v13` |
| Figs. S1-S3 | `Fig_S1_*`, `Fig_S2_*`, `Fig_S3_*` |
| Fig. S4 | `Fig4_Tufte_Vertical_Contractual_v13` |
| Fig. S5 | `Fig5_Tufte_Vertical_Pareto_v13` |
| Fig. S6 | `Fig7_Tufte_Vertical_US_Germany_v13` |

## Citation

Aghili, S., & Aygörmez, Y. (2026). *Contractual Allocation of Lifecycle Escalation Risk in Circular Structural Retrofit of Housing*. Zenodo. https://doi.org/10.5281/zenodo.25577377

## License
MIT License.
