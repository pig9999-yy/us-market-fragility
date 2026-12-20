# US Market Fragility Monitor (Rolling 6 Months)

> Last Updated: `2026-12-20 04:30 UTC` | Latest Trading Day: `2026-12-18` | S&P 500: `7301.33` (`1D +1.46%`, `1W +3.33%`) | Panic Score: `4.28 / 10`

## 1. Latest Indicator Snapshot

| Layer | Indicator | Latest Reading | 1D Chg | 1W Chg | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Layer 1: Macro Regime | High Yield Credit Spread (HY OAS) | 3.71% | -18 bps | -5 bps | 🟢 Safe |
| Layer 1: Macro Regime | 10-Year Real Yield (10Y TIPS) | 2.86% | +5 bps | +6 bps | 🔴 High Yield Pressure |
| Layer 2: Weekly Odds | CFTC Asset Mgr 52W COT Index | 7.1 (Net 890877) | — | -5.1 pt | 🟢 Washed Out / Ample Dry Powder |
| Layer 2: Weekly Odds | CFTC Leveraged Fund 52W COT Index | 95.0 (Net -176284) | — | -5.0 pt | 🔴 Light Shorts / Fragile |
| Layer 2: Weekly Odds | AAII Retail Bull-Bear Spread | -1.39% (Bull 38.0% / Bear 39.3%) | — | -3.6 pp | ⚪ Neutral |
| Layer 3: Daily Triggers | VIX / VIX3M Term Structure | 0.857 (VIX 17.39 / VIX3M 20.29) | -0.069 | -0.103 | 🟢 Normal |
| Layer 3: Daily Triggers | CBOE VVIX (Vol of Vol) | 87.58 | -5.41 | -18.67 | ⚪ Normal |
| Layer 3: Daily Triggers | CBOE SKEW Index | 147.39 | +6.38 | +6.47 | 🟠 Elevated Warning |
| Layer 3: Daily Triggers | Equity Put/Call 5D MA (CPC) | 0.732 (Daily 0.65) | -0.014 | +0.036 | ⚪ Normal |
| Layer 3: Composite | Panic Score (0–10) | 4.28 (5/5 active) | -1.34 | -2.55 | 🟢 Normal |

*Note: `1D Chg` and `1W Chg` are computed from each indicator's native release series (5 trading days for daily metrics; latest vs. prior release for weekly CFTC/AAII).*  
*Panic Score (0–10): Rolling 252-trading-day percentile (`min_periods=60`) weighted average of VIX (25%), VVIX (20%), VIX/VIX3M (25%), SKEW (15%), and CPC 5D MA (15%). Missing series are reweighted cleanly when at least 50% of total weight is available.*

## 2. Rolling 6-Month Chart

![6-Month Dashboard](charts/dashboard_6m.png)

## 3. Last 5 Trading Days

| Date | S&P 500 | VIX | VVIX | VIX/VIX3M | SKEW | CPC | Panic (0-10) | HY OAS | 10Y TIPS |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-18 | 7301.33 | 17.39 | 87.58 | 0.857 | 147.39 | 0.65 | 4.28 | 3.71% | 2.86% |
| 2026-12-17 | 7196.60 | 20.38 | 92.99 | 0.926 | 141.01 | 0.65 | 5.62 | 3.71% | 2.86% |
| 2026-12-16 | 6974.08 | 23.77 | 99.89 | 0.970 | 139.52 | 0.65 | 6.49 | 3.89% | 2.81% |
| 2026-12-15 | 6893.46 | 25.40 | 105.82 | 0.983 | 135.63 | 0.65 | 6.83 | 3.91% | 2.77% |
| 2026-12-14 | 6984.58 | 24.61 | 105.09 | 0.982 | 143.61 | 0.65 | 7.34 | 3.85% | 2.78% |
