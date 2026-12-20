# US Market Fragility Monitor (Rolling 6 Months)

> Last Updated: `2026-12-20 05:59 UTC` | Latest Trading Day: `2026-12-18` | S&P 500: `7301.33` (`1D +1.46%`, `1W +3.33%`) | Panic Score: `4.28 / 10` | Cross-Asset: `3/4 🟠 Broad Stress`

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

## 2. Cross-Asset Volatility & Credit Resonance (BofA-Style)

**Current Regime:** `3/4 🟠 Broad Stress` | **FX Vol Proxy Source:** `EURUSD_RV20`

| Asset Leg | Indicator | Latest | 1D Chg | 1W Chg | 252D Pct | vs 200D SMA | Leg Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Equities | VIX | 17.39 | -2.99 | -5.86 | 48.6% | Below (18.94) | 🟢 Calm |
| Rates | MOVE | 87.04 | -0.80 | -0.55 | 72.6% | Above (82.94) | 🔴 Stressed |
| FX | FX Vol (EURUSD_RV20) | 7.05 | +0.17 | +1.24 | 80.6% | Above (5.23) | 🔴 Stressed |
| Credit | HY OAS | 3.71% | -18 bps | -5 bps | 96.6% | Above (3.00) | 🔴 Stressed |

*Resonance Rule: A leg is flagged **Stressed** when its rolling 252D percentile (`min_periods=60`) is `>= 75%` **OR** it trades above a rising 200D SMA (`value > SMA200` and `SMA200[t] > SMA200[t-20]`). Regimes: `4/4 🔴 Full Resonance`, `3/4 🟠 Broad Stress`, `2/4 🟡 Mixed`, `0–1/4 🟢 Calm` (scales to `x/N` when a leg is missing).*

## 3. Rolling 6-Month Charts

![6-Month Dashboard](charts/dashboard_6m.png)

![Cross-Asset Volatility & Credit Resonance](charts/cross_asset_resonance.png)

## 4. Last 5 Trading Days

| Date | S&P 500 | VIX | VVIX | MOVE | FX Vol | VIX/VIX3M | SKEW | CPC | Panic | Resonance | HY OAS | 10Y TIPS |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-18 | 7301.33 | 17.39 | 87.58 | 87.04 | 7.05 | 0.857 | 147.39 | 0.65 | 4.28 | 3/4 | 3.71% | 2.86% |
| 2026-12-17 | 7196.60 | 20.38 | 92.99 | 87.84 | 6.62 | 0.926 | 141.01 | 0.65 | 5.62 | 4/4 | 3.71% | 2.86% |
| 2026-12-16 | 6974.08 | 23.77 | 99.89 | 86.56 | 6.12 | 0.970 | 139.52 | 0.65 | 6.49 | 4/4 | 3.89% | 2.81% |
| 2026-12-15 | 6893.46 | 25.40 | 105.82 | 92.60 | 6.05 | 0.983 | 135.63 | 0.65 | 6.83 | 4/4 | 3.91% | 2.77% |
| 2026-12-14 | 6984.58 | 24.61 | 105.09 | 92.36 | 5.98 | 0.982 | 143.61 | 0.65 | 7.34 | 4/4 | 3.85% | 2.78% |
