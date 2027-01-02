# US Market Fragility Monitor (Rolling 6 Months)

> Last Updated: `2027-01-02 03:06 UTC` | Latest Trading Day: `2026-12-31` | S&P 500: `7265.61` (`1D -0.90%`, `1W -1.53%`) | Panic Score: `4.93 / 10` | Cross-Asset: `3/4 🟠 Broad Stress` | Short-Vol: `2/3 🟠 Elevated Crowding`

## 1. Latest Indicator Snapshot

| Layer | Indicator | Latest Reading | 1D Chg | 1W Chg | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Layer 1: Macro Regime | High Yield Credit Spread (HY OAS) | 3.56% | +5 bps | -2 bps | 🟢 Safe |
| Layer 1: Macro Regime | 10-Year Real Yield (10Y TIPS) | 2.90% | +1 bps | +4 bps | 🔴 High Yield Pressure |
| Layer 2: Weekly Odds | CFTC Asset Mgr 52W COT Index | 34.5 (Net 939191) | — | +22.4 pt | 🟢 Room to Add |
| Layer 2: Weekly Odds | CFTC Leveraged Fund 52W COT Index | 22.3 (Net -435924) | — | -16.7 pt | ⚪ Neutral |
| Layer 2: Weekly Odds | AAII Retail Bull-Bear Spread | -1.39% (Bull 38.0% / Bear 39.3%) | — | -3.6 pp | ⚪ Neutral |
| Layer 3: Daily Triggers | VIX / VIX3M Term Structure | 0.893 (VIX 17.69 / VIX3M 19.80) | +0.014 | +0.075 | 🟢 Normal |
| Layer 3: Daily Triggers | CBOE VVIX (Vol of Vol) | 88.19 | +3.01 | +6.66 | ⚪ Normal |
| Layer 3: Daily Triggers | CBOE SKEW Index | 148.20 | -0.94 | -6.60 | 🟠 Elevated Warning |
| Layer 3: Daily Triggers | Equity Put/Call 5D MA (CPC) | 0.732 (Daily 0.65) | -0.014 | +0.036 | ⚪ Normal |
| Layer 3: Daily Triggers | Vol-Weighted Total P/C (短期 / 易受0DTE与半日市失真) | 5D SMA 16.86 (Raw 18.57 / 252D 25.6%) | +0.42 | -1.58 | ⚪ Normal (短期) |
| Layer 3: Composite | Panic Score (0–10) | 4.93 (5/5 active) | +0.72 | +1.96 | 🟢 Normal |

*Note: `1D Chg` and `1W Chg` are computed from each indicator's native release series (5 trading days for daily metrics; latest vs. prior release for weekly CFTC/AAII).*  
*Panic Score (0–10): Rolling 252-trading-day percentile (`min_periods=60`) weighted average of VIX (25%), VVIX (20%), VIX/VIX3M (25%), SKEW (15%), and CPC 5D MA (15%). Missing series are reweighted cleanly when at least 50% of total weight is available.*  
*Vol-Weighted Total P/C (短期 / 易受0DTE与半日市失真): `CBOE Total P/C × VIX`, smoothed with 5D SMA and ranked via 252D rolling percentile (`min_periods=60`); source: `live` (local cache fallback at `data/cboe_totalpc_cache.csv`).*

## 2. Cross-Asset Volatility & Credit Resonance (BofA-Style)

**Current Regime:** `3/4 🟠 Broad Stress` | **FX Vol Proxy Source:** `EURUSD_RV20`

| Asset Leg | Indicator | Latest | 1D Chg | 1W Chg | 252D Pct | vs 200D SMA | Leg Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Equities | VIX | 17.69 | +0.87 | +2.01 | 52.0% | Below (18.57) | 🟢 Calm |
| Rates | MOVE | 100.29 | +11.65 | +15.24 | 88.9% | Above (83.15) | 🔴 Stressed |
| FX | FX Vol (EURUSD_RV20) | 6.76 | +0.02 | +0.04 | 78.8% | Above (5.25) | 🔴 Stressed |
| Credit | HY OAS | 3.56% | +5 bps | -2 bps | 92.7% | Above (3.01) | 🔴 Stressed |

*Resonance Rule: A leg is flagged **Stressed** when its rolling 252D percentile (`min_periods=60`) is `>= 75%` **OR** it trades above a rising 200D SMA (`value > SMA200` and `SMA200[t] > SMA200[t-20]`).*

## 3. Short-Vol Crowding (VRP / Correlation / VIX COT)

**Current Crowding:** `2/3 🟠 Elevated Crowding`

| Indicator | Latest Reading | 1D Chg | 1W Chg | 252D Pct / 52W Idx | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| VRP (VIX - SPX 20D RV) | -2.90 pts (RV 20.59) | +0.65 | +2.44 | 10.7% | 🔴 Negative / Realized > Implied |
| Implied Correlation (COR1M) | 10.18 | +0.51 | -0.81 | 46.6% | 🟠 Crowded Dispersion |
| Implied Correlation (COR3M) | 12.43 | +0.91 | +0.50 | 45.2% | 🟠 Crowded Dispersion |
| CFTC VIX Futures COT (1170E1) | Net -9665 | — | +6.7 pt | 76.1 | ⚪ Normal |

*Sign convention for CFTC VIX COT: `Net = Long - Short` for Leveraged Funds. Heavily **negative** net positioning means crowded **short VIX futures**, which maps to a **low** 52W COT index (`<= 10` → `🔴 Crowded Short VIX`). Low `COR1M/COR3M` (`<= 15th %ile` or raw level `<= 15`) flags crowded dispersion / short-index-vol trades; `VRP <= 0` flags realized volatility exceeding implied.*

## 4. Rolling 6-Month Charts

![6-Month Dashboard](charts/dashboard_6m.png)

![Cross-Asset Volatility & Credit Resonance](charts/cross_asset_resonance.png)

![Short-Vol Crowding Panel](charts/short_vol_crowding.png)

## 5. Last 5 Trading Days

| Date | S&P 500 | VIX | VVIX | MOVE | FX Vol | VRP | COR1M | VW Total P/C | Panic | Resonance | HY OAS | 10Y TIPS |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12-31 | 7265.61 | 17.69 | 88.19 | 100.29 | 6.76 | -2.90 | 10.18 | 16.86 | 4.93 | 3/4 | 3.56% | 2.90% |
| 2026-12-30 | 7331.44 | 16.82 | 85.18 | 88.64 | 6.74 | -3.55 | 9.67 | 16.44 | 4.21 | 3/4 | 3.56% | 2.90% |
| 2026-12-29 | 7393.40 | 15.55 | 81.00 | 89.14 | 6.76 | -4.81 | 8.64 | 16.55 | 3.09 | 3/4 | 3.51% | 2.89% |
| 2026-12-28 | 7418.97 | 15.43 | 78.61 | 88.69 | 6.80 | -4.98 | 8.19 | 16.86 | 3.29 | 3/4 | 3.52% | 2.87% |
| 2026-12-24 | 7430.93 | 14.82 | 79.12 | 82.73 | 6.70 | -6.25 | 9.70 | 17.27 | 2.32 | 2/4 | 3.53% | 2.87% |
