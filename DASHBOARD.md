# US Market Fragility Monitor (Rolling 6 Months)

> Last Updated: `2026-12-24 03:00 UTC` | Latest Trading Day: `2026-12-23` | S&P 500: `7378.44` (`1D +0.82%`, `1W +5.80%`) | Panic Score: `2.97 / 10` | Cross-Asset: `3/4 🟠 Broad Stress` | Short-Vol: `2/3 🟠 Elevated Crowding`

## 1. Latest Indicator Snapshot

| Layer | Indicator | Latest Reading | 1D Chg | 1W Chg | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Layer 1: Macro Regime | High Yield Credit Spread (HY OAS) | 3.58% | +1 bps | -33 bps | 🟢 Safe |
| Layer 1: Macro Regime | 10-Year Real Yield (10Y TIPS) | 2.86% | -1 bps | +9 bps | 🔴 High Yield Pressure |
| Layer 2: Weekly Odds | CFTC Asset Mgr 52W COT Index | 12.1 (Net 899685) | — | +5.0 pt | 🟢 Room to Add |
| Layer 2: Weekly Odds | CFTC Leveraged Fund 52W COT Index | 39.0 (Net -376183) | — | -56.0 pt | ⚪ Neutral |
| Layer 2: Weekly Odds | AAII Retail Bull-Bear Spread | -1.39% (Bull 38.0% / Bear 39.3%) | — | -3.6 pp | ⚪ Neutral |
| Layer 3: Daily Triggers | VIX / VIX3M Term Structure | 0.818 (VIX 15.68 / VIX3M 19.16) | -0.044 | -0.151 | 🟡 Extreme Complacency |
| Layer 3: Daily Triggers | CBOE VVIX (Vol of Vol) | 81.53 | -5.82 | -18.36 | ⚪ Normal |
| Layer 3: Daily Triggers | CBOE SKEW Index | 154.80 | +2.46 | +15.28 | 🔴 Heavy Tail Hedging |
| Layer 3: Daily Triggers | Equity Put/Call 5D MA (CPC) | 0.732 (Daily 0.65) | -0.014 | +0.036 | ⚪ Normal |
| Layer 3: Composite | Panic Score (0–10) | 2.97 (5/5 active) | -1.57 | -3.52 | 🟢 Normal |

*Note: `1D Chg` and `1W Chg` are computed from each indicator's native release series (5 trading days for daily metrics; latest vs. prior release for weekly CFTC/AAII).*  
*Panic Score (0–10): Rolling 252-trading-day percentile (`min_periods=60`) weighted average of VIX (25%), VVIX (20%), VIX/VIX3M (25%), SKEW (15%), and CPC 5D MA (15%). Missing series are reweighted cleanly when at least 50% of total weight is available.*

## 2. Cross-Asset Volatility & Credit Resonance (BofA-Style)

**Current Regime:** `3/4 🟠 Broad Stress` | **FX Vol Proxy Source:** `EURUSD_RV20`

| Asset Leg | Indicator | Latest | 1D Chg | 1W Chg | 252D Pct | vs 200D SMA | Leg Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Equities | VIX | 15.68 | -1.67 | -8.09 | 21.0% | Below (18.79) | 🟢 Calm |
| Rates | MOVE | 85.05 | -1.84 | -1.51 | 69.0% | Above (83.05) | 🔴 Stressed |
| FX | FX Vol (EURUSD_RV20) | 6.72 | -0.04 | +0.06 | 78.6% | Above (5.24) | 🔴 Stressed |
| Credit | HY OAS | 3.58% | +1 bps | -33 bps | 93.5% | Above (3.00) | 🔴 Stressed |

*Resonance Rule: A leg is flagged **Stressed** when its rolling 252D percentile (`min_periods=60`) is `>= 75%` **OR** it trades above a rising 200D SMA (`value > SMA200` and `SMA200[t] > SMA200[t-20]`).*

## 3. Short-Vol Crowding (VRP / Correlation / VIX COT)

**Current Crowding:** `2/3 🟠 Elevated Crowding`

| Indicator | Latest Reading | 1D Chg | 1W Chg | 252D Pct / 52W Idx | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| VRP (VIX - SPX 20D RV) | -5.34 pts (RV 21.02) | -1.73 | -1.12 | 5.0% | 🔴 Negative / Realized > Implied |
| Implied Correlation (COR1M) | 10.99 | -2.16 | -11.24 | 54.4% | 🟠 Crowded Dispersion |
| Implied Correlation (COR3M) | 11.93 | -0.97 | -7.69 | 38.1% | 🟠 Crowded Dispersion |
| CFTC VIX Futures COT (1170E1) | Net -15240 | — | +3.2 pt | 69.4 | ⚪ Normal |

*Sign convention for CFTC VIX COT: `Net = Long - Short` for Leveraged Funds. Heavily **negative** net positioning means crowded **short VIX futures**, which maps to a **low** 52W COT index (`<= 10` → `🔴 Crowded Short VIX`). Low `COR1M/COR3M` (`<= 15th %ile` or raw level `<= 15`) flags crowded dispersion / short-index-vol trades; `VRP <= 0` flags realized volatility exceeding implied.*

## 4. Rolling 6-Month Charts

![6-Month Dashboard](charts/dashboard_6m.png)

![Cross-Asset Volatility & Credit Resonance](charts/cross_asset_resonance.png)

![Short-Vol Crowding Panel](charts/short_vol_crowding.png)

## 5. Last 5 Trading Days

| Date | S&P 500 | VIX | VVIX | MOVE | FX Vol | VRP | COR1M | Panic | Resonance | HY OAS | 10Y TIPS |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-23 | 7378.44 | 15.68 | 81.53 | 85.05 | 6.72 | -5.34 | 10.99 | 2.97 | 3/4 | 3.58% | 2.86% |
| 2026-12-22 | 7318.07 | 17.35 | 87.35 | 86.89 | 7.06 | -3.61 | 13.15 | 4.54 | 3/4 | 3.58% | 2.86% |
| 2026-12-21 | 7349.16 | 17.00 | 87.38 | 86.93 | 7.15 | -9.38 | 12.38 | 4.25 | 3/4 | 3.57% | 2.87% |
| 2026-12-18 | 7301.33 | 17.39 | 87.58 | 87.04 | 7.05 | -12.64 | 12.70 | 4.28 | 3/4 | 3.65% | 2.84% |
| 2026-12-17 | 7196.60 | 20.38 | 92.99 | 87.84 | 6.62 | -10.10 | 16.81 | 5.62 | 4/4 | 3.71% | 2.86% |
