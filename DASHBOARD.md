# US Market Fragility Monitor (Rolling 6 Months)

> Last Updated: `2026-12-30 03:16 UTC` | Latest Trading Day: `2026-12-29` | S&P 500: `7393.40` (`1D -0.34%`, `1W +0.60%`) | Panic Score: `3.09 / 10` | Cross-Asset: `3/4 🟠 Broad Stress` | Short-Vol: `2/3 🟠 Elevated Crowding`

## 1. Latest Indicator Snapshot

| Layer | Indicator | Latest Reading | 1D Chg | 1W Chg | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Layer 1: Macro Regime | High Yield Credit Spread (HY OAS) | 3.52% | -1 bps | -13 bps | 🟢 Safe |
| Layer 1: Macro Regime | 10-Year Real Yield (10Y TIPS) | 2.87% | 0 bps | +3 bps | 🔴 High Yield Pressure |
| Layer 2: Weekly Odds | CFTC Asset Mgr 52W COT Index | 12.1 (Net 899685) | — | +5.0 pt | 🟢 Room to Add |
| Layer 2: Weekly Odds | CFTC Leveraged Fund 52W COT Index | 39.0 (Net -376183) | — | -56.0 pt | ⚪ Neutral |
| Layer 2: Weekly Odds | AAII Retail Bull-Bear Spread | -1.39% (Bull 38.0% / Bear 39.3%) | — | -3.6 pp | ⚪ Neutral |
| Layer 3: Daily Triggers | VIX / VIX3M Term Structure | 0.843 (VIX 15.55 / VIX3M 18.45) | -0.003 | -0.012 | 🟢 Normal |
| Layer 3: Daily Triggers | CBOE VVIX (Vol of Vol) | 81.00 | +2.39 | -6.38 | ⚪ Normal |
| Layer 3: Daily Triggers | CBOE SKEW Index | 149.95 | -3.78 | -0.75 | 🟠 Elevated Warning |
| Layer 3: Daily Triggers | Equity Put/Call 5D MA (CPC) | 0.732 (Daily 0.65) | -0.014 | +0.036 | ⚪ Normal |
| Layer 3: Daily Triggers | Vol-Weighted Total P/C (短期 / 易受0DTE与半日市失真) | 5D SMA 16.55 (Raw 16.33 / 252D 20.6%) | -0.31 | -5.28 | ⚪ Normal (短期) |
| Layer 3: Composite | Panic Score (0–10) | 3.09 (5/5 active) | -0.20 | -1.16 | 🟢 Normal |

*Note: `1D Chg` and `1W Chg` are computed from each indicator's native release series (5 trading days for daily metrics; latest vs. prior release for weekly CFTC/AAII).*  
*Panic Score (0–10): Rolling 252-trading-day percentile (`min_periods=60`) weighted average of VIX (25%), VVIX (20%), VIX/VIX3M (25%), SKEW (15%), and CPC 5D MA (15%). Missing series are reweighted cleanly when at least 50% of total weight is available.*  
*Vol-Weighted Total P/C (短期 / 易受0DTE与半日市失真): `CBOE Total P/C × VIX`, smoothed with 5D SMA and ranked via 252D rolling percentile (`min_periods=60`); source: `live` (local cache fallback at `data/cboe_totalpc_cache.csv`).*

## 2. Cross-Asset Volatility & Credit Resonance (BofA-Style)

**Current Regime:** `3/4 🟠 Broad Stress` | **FX Vol Proxy Source:** `EURUSD_RV20`

| Asset Leg | Indicator | Latest | 1D Chg | 1W Chg | 252D Pct | vs 200D SMA | Leg Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Equities | VIX | 15.55 | +0.12 | -1.45 | 19.0% | Below (18.63) | 🟢 Calm |
| Rates | MOVE | 89.14 | +0.45 | +2.21 | 73.8% | Above (83.03) | 🔴 Stressed |
| FX | FX Vol (EURUSD_RV20) | 6.76 | +0.02 | -0.28 | 79.0% | Above (5.25) | 🔴 Stressed |
| Credit | HY OAS | 3.52% | -1 bps | -13 bps | 91.3% | Above (3.01) | 🔴 Stressed |

*Resonance Rule: A leg is flagged **Stressed** when its rolling 252D percentile (`min_periods=60`) is `>= 75%` **OR** it trades above a rising 200D SMA (`value > SMA200` and `SMA200[t] > SMA200[t-20]`).*

## 3. Short-Vol Crowding (VRP / Correlation / VIX COT)

**Current Crowding:** `2/3 🟠 Elevated Crowding`

| Indicator | Latest Reading | 1D Chg | 1W Chg | 252D Pct / 52W Idx | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| VRP (VIX - SPX 20D RV) | -4.81 pts (RV 20.36) | +0.17 | +4.57 | 6.7% | 🔴 Negative / Realized > Implied |
| Implied Correlation (COR1M) | 8.64 | +0.45 | -3.74 | 29.4% | 🟠 Crowded Dispersion |
| Implied Correlation (COR3M) | 10.85 | +0.31 | -2.18 | 27.0% | 🟠 Crowded Dispersion |
| CFTC VIX Futures COT (1170E1) | Net -15240 | — | +3.2 pt | 69.4 | ⚪ Normal |

*Sign convention for CFTC VIX COT: `Net = Long - Short` for Leveraged Funds. Heavily **negative** net positioning means crowded **short VIX futures**, which maps to a **low** 52W COT index (`<= 10` → `🔴 Crowded Short VIX`). Low `COR1M/COR3M` (`<= 15th %ile` or raw level `<= 15`) flags crowded dispersion / short-index-vol trades; `VRP <= 0` flags realized volatility exceeding implied.*

## 4. Rolling 6-Month Charts

![6-Month Dashboard](charts/dashboard_6m.png)

![Cross-Asset Volatility & Credit Resonance](charts/cross_asset_resonance.png)

![Short-Vol Crowding Panel](charts/short_vol_crowding.png)

## 5. Last 5 Trading Days

| Date | S&P 500 | VIX | VVIX | MOVE | FX Vol | VRP | COR1M | VW Total P/C | Panic | Resonance | HY OAS | 10Y TIPS |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-29 | 7393.40 | 15.55 | 81.00 | 89.14 | 6.76 | -4.81 | 8.64 | 16.55 | 3.09 | 3/4 | 3.52% | 2.87% |
| 2026-12-28 | 7418.97 | 15.43 | 78.61 | 88.69 | 6.80 | -4.98 | 8.19 | 16.86 | 3.29 | 3/4 | 3.52% | 2.87% |
| 2026-12-24 | 7430.93 | 14.82 | 79.12 | 82.73 | 6.70 | -6.25 | 9.70 | 17.27 | 2.32 | 2/4 | 3.53% | 2.87% |
| 2026-12-23 | 7378.44 | 15.68 | 81.53 | 85.05 | 6.72 | -5.34 | 10.99 | 18.44 | 2.97 | 3/4 | 3.55% | 2.86% |
| 2026-12-22 | 7318.07 | 17.35 | 87.35 | 86.89 | 7.06 | -3.61 | 13.15 | 20.14 | 4.54 | 3/4 | 3.58% | 2.86% |
