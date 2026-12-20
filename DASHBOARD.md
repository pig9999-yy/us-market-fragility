# US Market Fragility Monitor (Rolling 6 Months)

> Last Updated: `2026-12-20 12:04 UTC` | Latest Trading Day: `2026-12-18` | S&P 500: `N/A` (`1D —`, `1W —`) | Panic Score: `4.21 / 10` | Cross-Asset: `3/4 🟠 Broad Stress` | Short-Vol: `1/2 🟡 Watch`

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
| Layer 3: Composite | Panic Score (0–10) | 4.21 (5/5 active) | -1.37 | -2.61 | 🟢 Normal |

*Note: `1D Chg` and `1W Chg` are computed from each indicator's native release series (5 trading days for daily metrics; latest vs. prior release for weekly CFTC/AAII).*  
*Panic Score (0–10): Rolling 252-trading-day percentile (`min_periods=60`) weighted average of VIX (25%), VVIX (20%), VIX/VIX3M (25%), SKEW (15%), and CPC 5D MA (15%). Missing series are reweighted cleanly when at least 50% of total weight is available.*

## 2. Cross-Asset Volatility & Credit Resonance (BofA-Style)

**Current Regime:** `3/4 🟠 Broad Stress` | **FX Vol Proxy Source:** `EURUSD_RV20`

| Asset Leg | Indicator | Latest | 1D Chg | 1W Chg | 252D Pct | vs 200D SMA | Leg Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Equities | VIX | 17.39 | -2.99 | -5.86 | 47.4% | Below (18.74) | 🟢 Calm |
| Rates | MOVE | 87.04 | -0.80 | -0.55 | 72.2% | Above (82.78) | 🔴 Stressed |
| FX | FX Vol (EURUSD_RV20) | 7.05 | +0.17 | +1.24 | 80.2% | Above (5.20) | 🔴 Stressed |
| Credit | HY OAS | 3.71% | -18 bps | -5 bps | 96.2% | Above (2.99) | 🔴 Stressed |

*Resonance Rule: A leg is flagged **Stressed** when its rolling 252D percentile (`min_periods=60`) is `>= 75%` **OR** it trades above a rising 200D SMA (`value > SMA200` and `SMA200[t] > SMA200[t-20]`).*

## 3. Short-Vol Crowding (VRP / Correlation / VIX COT)

**Current Crowding:** `1/2 🟡 Watch`

| Indicator | Latest Reading | 1D Chg | 1W Chg | 252D Pct / 52W Idx | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| VRP (VIX - SPX 20D RV) | N/A (RV N/A) | — | — | N/A | ⚪ N/A |
| Implied Correlation (COR1M) | 12.70 | -4.11 | -9.41 | 68.3% | 🟠 Crowded Dispersion |
| Implied Correlation (COR3M) | 13.38 | -2.26 | -6.22 | 57.9% | 🟠 Crowded Dispersion |
| CFTC VIX Futures COT (1170E1) | Net -17902 | — | -0.3 pt | 66.2 | ⚪ Normal |

*Sign convention for CFTC VIX COT: `Net = Long - Short` for Leveraged Funds. Heavily **negative** net positioning means crowded **short VIX futures**, which maps to a **low** 52W COT index (`<= 10` → `🔴 Crowded Short VIX`). Low `COR1M/COR3M` (`<= 15th %ile`) flags crowded dispersion / short-index-vol trades; `VRP <= 0` flags realized volatility exceeding implied.*

## 4. Rolling 6-Month Charts

![6-Month Dashboard](charts/dashboard_6m.png)

![Cross-Asset Volatility & Credit Resonance](charts/cross_asset_resonance.png)

![Short-Vol Crowding Panel](charts/short_vol_crowding.png)

## 5. Last 5 Trading Days

| Date | S&P 500 | VIX | VVIX | MOVE | FX Vol | VRP | COR1M | Panic | Resonance | HY OAS | 10Y TIPS |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-18 | N/A | 17.39 | 87.58 | 87.04 | 7.05 | N/A | 12.70 | 4.21 | 3/4 | 3.71% | 2.86% |
| 2026-12-17 | N/A | 20.38 | 92.99 | 87.84 | 6.62 | N/A | 16.81 | 5.58 | 4/4 | 3.71% | 2.86% |
| 2026-12-16 | N/A | 23.77 | 99.89 | 86.56 | 6.12 | N/A | 22.23 | 6.48 | 4/4 | 3.89% | 2.81% |
| 2026-12-15 | N/A | 25.40 | 105.82 | 92.60 | 6.05 | N/A | 27.37 | 6.81 | 4/4 | 3.91% | 2.77% |
| 2026-12-14 | N/A | 24.61 | 105.09 | 92.36 | 5.98 | N/A | 24.43 | 7.34 | 3/4 | 3.85% | 2.78% |
