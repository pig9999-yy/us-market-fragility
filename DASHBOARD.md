# US Market Fragility Monitor (Rolling 6 Months)

> Last Updated: `2026-12-22 03:42 UTC` | Latest Trading Day: `2026-12-21` | S&P 500: `7349.16` (`1D +0.66%`, `1W +5.22%`) | Panic Score: `4.25 / 10` | Cross-Asset: `3/4 🟠 Broad Stress` | Short-Vol: `2/3 🟠 Elevated Crowding`

## 1. Latest Indicator Snapshot

| Layer | Indicator | Latest Reading | 1D Chg | 1W Chg | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Layer 1: Macro Regime | High Yield Credit Spread (HY OAS) | 3.65% | -6 bps | -15 bps | 🟢 Safe |
| Layer 1: Macro Regime | 10-Year Real Yield (10Y TIPS) | 2.84% | -2 bps | +5 bps | 🔴 High Yield Pressure |
| Layer 2: Weekly Odds | CFTC Asset Mgr 52W COT Index | 7.1 (Net 890877) | — | -5.1 pt | 🟢 Washed Out / Ample Dry Powder |
| Layer 2: Weekly Odds | CFTC Leveraged Fund 52W COT Index | 95.0 (Net -176284) | — | -5.0 pt | 🔴 Light Shorts / Fragile |
| Layer 2: Weekly Odds | AAII Retail Bull-Bear Spread | -1.39% (Bull 38.0% / Bear 39.3%) | — | -3.6 pp | ⚪ Neutral |
| Layer 3: Daily Triggers | VIX / VIX3M Term Structure | 0.855 (VIX 17.00 / VIX3M 19.89) | -0.002 | -0.127 | 🟢 Normal |
| Layer 3: Daily Triggers | CBOE VVIX (Vol of Vol) | 87.38 | -0.20 | -17.71 | ⚪ Normal |
| Layer 3: Daily Triggers | CBOE SKEW Index | 150.70 | +3.31 | +7.09 | 🔴 Heavy Tail Hedging |
| Layer 3: Daily Triggers | Equity Put/Call 5D MA (CPC) | 0.732 (Daily 0.65) | -0.014 | +0.036 | ⚪ Normal |
| Layer 3: Composite | Panic Score (0–10) | 4.25 (5/5 active) | -0.03 | -3.09 | 🟢 Normal |

*Note: `1D Chg` and `1W Chg` are computed from each indicator's native release series (5 trading days for daily metrics; latest vs. prior release for weekly CFTC/AAII).*  
*Panic Score (0–10): Rolling 252-trading-day percentile (`min_periods=60`) weighted average of VIX (25%), VVIX (20%), VIX/VIX3M (25%), SKEW (15%), and CPC 5D MA (15%). Missing series are reweighted cleanly when at least 50% of total weight is available.*

## 2. Cross-Asset Volatility & Credit Resonance (BofA-Style)

**Current Regime:** `3/4 🟠 Broad Stress` | **FX Vol Proxy Source:** `EURUSD_RV20`

| Asset Leg | Indicator | Latest | 1D Chg | 1W Chg | 252D Pct | vs 200D SMA | Leg Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Equities | VIX | 17.00 | -0.39 | -7.61 | 42.5% | Below (18.88) | 🟢 Calm |
| Rates | MOVE | 86.93 | -0.11 | -5.43 | 72.2% | Above (82.97) | 🔴 Stressed |
| FX | FX Vol (EURUSD_RV20) | 7.15 | -0.17 | +0.93 | 80.6% | Above (5.24) | 🔴 Stressed |
| Credit | HY OAS | 3.65% | -6 bps | -15 bps | 95.6% | Above (3.00) | 🔴 Stressed |

*Resonance Rule: A leg is flagged **Stressed** when its rolling 252D percentile (`min_periods=60`) is `>= 75%` **OR** it trades above a rising 200D SMA (`value > SMA200` and `SMA200[t] > SMA200[t-20]`).*

## 3. Short-Vol Crowding (VRP / Correlation / VIX COT)

**Current Crowding:** `2/3 🟠 Elevated Crowding`

| Indicator | Latest Reading | 1D Chg | 1W Chg | 252D Pct / 52W Idx | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| VRP (VIX - SPX 20D RV) | -9.38 pts (RV 26.38) | +3.26 | -6.02 | 2.8% | 🔴 Negative / Realized > Implied |
| Implied Correlation (COR1M) | 12.38 | -0.32 | -12.05 | 65.3% | 🟠 Crowded Dispersion |
| Implied Correlation (COR3M) | 13.03 | -0.35 | -7.64 | 55.0% | 🟠 Crowded Dispersion |
| CFTC VIX Futures COT (1170E1) | Net -17902 | — | -0.3 pt | 66.2 | ⚪ Normal |

*Sign convention for CFTC VIX COT: `Net = Long - Short` for Leveraged Funds. Heavily **negative** net positioning means crowded **short VIX futures**, which maps to a **low** 52W COT index (`<= 10` → `🔴 Crowded Short VIX`). Low `COR1M/COR3M` (`<= 15th %ile` or raw level `<= 15`) flags crowded dispersion / short-index-vol trades; `VRP <= 0` flags realized volatility exceeding implied.*

## 4. Rolling 6-Month Charts

![6-Month Dashboard](charts/dashboard_6m.png)

![Cross-Asset Volatility & Credit Resonance](charts/cross_asset_resonance.png)

![Short-Vol Crowding Panel](charts/short_vol_crowding.png)

## 5. Last 5 Trading Days

| Date | S&P 500 | VIX | VVIX | MOVE | FX Vol | VRP | COR1M | Panic | Resonance | HY OAS | 10Y TIPS |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-21 | 7349.16 | 17.00 | 87.38 | 86.93 | 7.15 | -9.38 | 12.38 | 4.25 | 3/4 | 3.65% | 2.84% |
| 2026-12-18 | 7301.33 | 17.39 | 87.58 | 87.04 | 7.05 | -12.64 | 12.70 | 4.28 | 3/4 | 3.65% | 2.84% |
| 2026-12-17 | 7196.60 | 20.38 | 92.99 | 87.84 | 6.62 | -10.10 | 16.81 | 5.62 | 4/4 | 3.71% | 2.86% |
| 2026-12-16 | 6974.08 | 23.77 | 99.89 | 86.56 | 6.12 | -4.22 | 22.23 | 6.49 | 4/4 | 3.89% | 2.81% |
| 2026-12-15 | 6893.46 | 25.40 | 105.82 | 92.60 | 6.05 | -2.20 | 27.37 | 6.83 | 4/4 | 3.91% | 2.77% |
