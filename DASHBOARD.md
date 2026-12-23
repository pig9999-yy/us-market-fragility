# US Market Fragility Monitor (Rolling 6 Months)

> Last Updated: `2026-12-23 03:07 UTC` | Latest Trading Day: `2026-12-22` | S&P 500: `7318.07` (`1D -0.42%`, `1W +6.16%`) | Panic Score: `4.54 / 10` | Cross-Asset: `3/4 🟠 Broad Stress` | Short-Vol: `2/3 🟠 Elevated Crowding`

## 1. Latest Indicator Snapshot

| Layer | Indicator | Latest Reading | 1D Chg | 1W Chg | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Layer 1: Macro Regime | High Yield Credit Spread (HY OAS) | 3.57% | -8 bps | -28 bps | 🟢 Safe |
| Layer 1: Macro Regime | 10-Year Real Yield (10Y TIPS) | 2.87% | +3 bps | +9 bps | 🔴 High Yield Pressure |
| Layer 2: Weekly Odds | CFTC Asset Mgr 52W COT Index | 7.1 (Net 890877) | — | -5.1 pt | 🟢 Washed Out / Ample Dry Powder |
| Layer 2: Weekly Odds | CFTC Leveraged Fund 52W COT Index | 95.0 (Net -176284) | — | -5.0 pt | 🔴 Light Shorts / Fragile |
| Layer 2: Weekly Odds | AAII Retail Bull-Bear Spread | -1.39% (Bull 38.0% / Bear 39.3%) | — | -3.6 pp | ⚪ Neutral |
| Layer 3: Daily Triggers | VIX / VIX3M Term Structure | 0.862 (VIX 17.35 / VIX3M 20.13) | +0.007 | -0.121 | 🟢 Normal |
| Layer 3: Daily Triggers | CBOE VVIX (Vol of Vol) | 87.35 | -0.03 | -18.47 | ⚪ Normal |
| Layer 3: Daily Triggers | CBOE SKEW Index | 152.34 | +1.64 | +16.71 | 🔴 Heavy Tail Hedging |
| Layer 3: Daily Triggers | Equity Put/Call 5D MA (CPC) | 0.732 (Daily 0.65) | -0.014 | +0.036 | ⚪ Normal |
| Layer 3: Composite | Panic Score (0–10) | 4.54 (5/5 active) | +0.29 | -2.29 | 🟢 Normal |

*Note: `1D Chg` and `1W Chg` are computed from each indicator's native release series (5 trading days for daily metrics; latest vs. prior release for weekly CFTC/AAII).*  
*Panic Score (0–10): Rolling 252-trading-day percentile (`min_periods=60`) weighted average of VIX (25%), VVIX (20%), VIX/VIX3M (25%), SKEW (15%), and CPC 5D MA (15%). Missing series are reweighted cleanly when at least 50% of total weight is available.*

## 2. Cross-Asset Volatility & Credit Resonance (BofA-Style)

**Current Regime:** `3/4 🟠 Broad Stress` | **FX Vol Proxy Source:** `EURUSD_RV20`

| Asset Leg | Indicator | Latest | 1D Chg | 1W Chg | 252D Pct | vs 200D SMA | Leg Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Equities | VIX | 17.35 | +0.35 | -8.05 | 47.2% | Below (18.84) | 🟢 Calm |
| Rates | MOVE | 86.89 | -0.04 | -5.71 | 71.8% | Above (83.00) | 🔴 Stressed |
| FX | FX Vol (EURUSD_RV20) | 7.06 | -0.35 | +0.59 | 80.2% | Above (5.24) | 🔴 Stressed |
| Credit | HY OAS | 3.57% | -8 bps | -28 bps | 93.5% | Above (3.00) | 🔴 Stressed |

*Resonance Rule: A leg is flagged **Stressed** when its rolling 252D percentile (`min_periods=60`) is `>= 75%` **OR** it trades above a rising 200D SMA (`value > SMA200` and `SMA200[t] > SMA200[t-20]`).*

## 3. Short-Vol Crowding (VRP / Correlation / VIX COT)

**Current Crowding:** `2/3 🟠 Elevated Crowding`

| Indicator | Latest Reading | 1D Chg | 1W Chg | 252D Pct / 52W Idx | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| VRP (VIX - SPX 20D RV) | -3.61 pts (RV 20.96) | +5.77 | -1.41 | 7.5% | 🔴 Negative / Realized > Implied |
| Implied Correlation (COR1M) | 13.15 | +0.77 | -14.22 | 69.8% | 🟠 Crowded Dispersion |
| Implied Correlation (COR3M) | 12.90 | -0.13 | -9.94 | 52.0% | 🟠 Crowded Dispersion |
| CFTC VIX Futures COT (1170E1) | Net -17902 | — | -0.3 pt | 66.2 | ⚪ Normal |

*Sign convention for CFTC VIX COT: `Net = Long - Short` for Leveraged Funds. Heavily **negative** net positioning means crowded **short VIX futures**, which maps to a **low** 52W COT index (`<= 10` → `🔴 Crowded Short VIX`). Low `COR1M/COR3M` (`<= 15th %ile` or raw level `<= 15`) flags crowded dispersion / short-index-vol trades; `VRP <= 0` flags realized volatility exceeding implied.*

## 4. Rolling 6-Month Charts

![6-Month Dashboard](charts/dashboard_6m.png)

![Cross-Asset Volatility & Credit Resonance](charts/cross_asset_resonance.png)

![Short-Vol Crowding Panel](charts/short_vol_crowding.png)

## 5. Last 5 Trading Days

| Date | S&P 500 | VIX | VVIX | MOVE | FX Vol | VRP | COR1M | Panic | Resonance | HY OAS | 10Y TIPS |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-22 | 7318.07 | 17.35 | 87.35 | 86.89 | 7.06 | -3.61 | 13.15 | 4.54 | 3/4 | 3.57% | 2.87% |
| 2026-12-21 | 7349.16 | 17.00 | 87.38 | 86.93 | 7.15 | -9.38 | 12.38 | 4.25 | 3/4 | 3.57% | 2.87% |
| 2026-12-18 | 7301.33 | 17.39 | 87.58 | 87.04 | 7.05 | -12.64 | 12.70 | 4.28 | 3/4 | 3.65% | 2.84% |
| 2026-12-17 | 7196.60 | 20.38 | 92.99 | 87.84 | 6.62 | -10.10 | 16.81 | 5.62 | 4/4 | 3.71% | 2.86% |
| 2026-12-16 | 6974.08 | 23.77 | 99.89 | 86.56 | 6.12 | -4.22 | 22.23 | 6.49 | 4/4 | 3.89% | 2.81% |
