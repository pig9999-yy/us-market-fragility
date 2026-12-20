import io
import os
import time
from datetime import datetime, timedelta, timezone
import requests
import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}

# Composite Panic Score configuration (0–10, rolling 1Y percentile, GS-inspired)
PANIC_WEIGHTS = {
    "vix": 0.25,        # 1M implied volatility level
    "vvix": 0.20,       # Volatility of volatility
    "vix_vix3m": 0.25,  # 1M/3M term structure inversion
    "skew": 0.15,       # OTM put-call tail skew
    "cpc_ma5": 0.15,    # 5D MA equity put/call capitulation proxy
}
PANIC_WINDOW = 252
PANIC_MIN_PERIODS = 60
PANIC_MIN_WEIGHT = 0.50

os.makedirs("data", exist_ok=True)
os.makedirs("charts", exist_ok=True)


def normalize_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize date column to tz-naive datetime64[ns] for safe pandas merging."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.tz_localize(None).astype("datetime64[ns]")
    return df.dropna(subset=["date"]).sort_values("date").drop_duplicates(subset=["date"], keep="last")


def fetch_fred_series(series_id: str, col_name: str, start_date: str) -> pd.DataFrame:
    """Fetch daily macro series from FRED (uses FRED_API_KEY if set, else free CSV)."""
    api_key = os.environ.get("FRED_API_KEY", "").strip()
    if api_key:
        url = (
            f"https://api.stlouisfed.org/fred/series/observations"
            f"?series_id={series_id}&api_key={api_key}&file_type=json&observation_start={start_date}"
        )
        try:
            resp = requests.get(url, headers=HEADERS, timeout=30)
            resp.raise_for_status()
            obs = resp.json().get("observations", [])
            df = pd.DataFrame(obs)
            if not df.empty:
                df[col_name] = pd.to_numeric(df["value"], errors="coerce")
                return normalize_dates(df[["date", col_name]].dropna())
        except Exception as exc:
            print(f"[WARN] FRED API failed for {series_id}: {exc}")

    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start_date}"
    for attempt in range(1, 3):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=35)
            resp.raise_for_status()
            df = pd.read_csv(io.StringIO(resp.text))
            date_col = df.columns[0]
            df[col_name] = pd.to_numeric(df[series_id], errors="coerce")
            return normalize_dates(df[[date_col, col_name]].rename(columns={date_col: "date"}).dropna())
        except Exception as exc:
            print(f"[WARN] FRED CSV {series_id} attempt {attempt}/2 failed: {exc}")
            if attempt < 2:
                time.sleep(5)

    print(f"[WARN] FRED {series_id} unavailable; skipping.")
    return pd.DataFrame(columns=["date", col_name])


def fetch_treasury_tips10() -> pd.DataFrame:
    """Fallback for 10Y Real Yield directly from US Treasury official daily CSV."""
    current_year = datetime.now(timezone.utc).year
    frames = []
    for yr in (current_year - 1, current_year):
        url = (
            f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
            f"daily-treasury-rates.csv/{yr}/all?type=daily_treasury_real_yield_curve"
            f"&field_tdr_date_value={yr}&page&_format=csv"
        )
        try:
            resp = requests.get(url, headers=HEADERS, timeout=30)
            resp.raise_for_status()
            df = pd.read_csv(io.StringIO(resp.text))
            if "Date" in df.columns and "10 YR" in df.columns:
                sub = df[["Date", "10 YR"]].rename(columns={"Date": "date", "10 YR": "tips_10y"})
                sub["tips_10y"] = pd.to_numeric(sub["tips_10y"], errors="coerce")
                frames.append(sub.dropna())
        except Exception as exc:
            print(f"[WARN] US Treasury 10Y TIPS ({yr}) fetch failed: {exc}")
    if frames:
        return normalize_dates(pd.concat(frames, ignore_index=True))
    return pd.DataFrame(columns=["date", "tips_10y"])


def fetch_cboe_index_csv(url: str, col_name: str) -> pd.DataFrame:
    """Fetch official CBOE daily index history CSV (VIX, VIX3M, VVIX, SKEW)."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        df = pd.read_csv(io.StringIO(resp.text))
        df.columns = [c.strip().upper() for c in df.columns]
        date_col = "DATE" if "DATE" in df.columns else df.columns[0]
        val_col = (
            "CLOSE"
            if "CLOSE" in df.columns
            else (
                "SKEW"
                if "SKEW" in df.columns
                else ("VVIX" if "VVIX" in df.columns else df.columns[-1])
            )
        )
        sub = df[[date_col, val_col]].rename(columns={date_col: "date", val_col: col_name})
        sub[col_name] = pd.to_numeric(sub[col_name], errors="coerce")
        return normalize_dates(sub.dropna())
    except Exception as exc:
        print(f"[WARN] CBOE CSV fetch failed ({col_name}): {exc}")
        return pd.DataFrame(columns=["date", col_name])


def fetch_market_and_vol(start_date: str) -> pd.DataFrame:
    """Fetch S&P 500 + Volatility indices (Yahoo Finance backed by official CBOE CSVs)."""
    tickers = ["^GSPC", "^VIX", "^VIX3M", "^VVIX", "^SKEW"]
    raw = yf.download(tickers, start=start_date, progress=False, auto_adjust=False)
    close = raw["Close"].copy() if isinstance(raw.columns, pd.MultiIndex) else raw.copy()
    close = close.rename(
        columns={
            "^GSPC": "sp500",
            "^VIX": "vix",
            "^VIX3M": "vix3m",
            "^VVIX": "vvix",
            "^SKEW": "skew",
        }
    )
    close = close.reset_index().rename(columns={"Date": "date"})
    # Drop incomplete pre-market rows where S&P 500 has not closed yet
    close = close.dropna(subset=["sp500"])
    df = normalize_dates(close).set_index("date")

    # Backfill / cross-fill VIX, VIX3M, VVIX, SKEW from official CBOE CDN CSVs
    cboe_sources = {
        "vix": "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
        "vix3m": "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX3M_History.csv",
        "vvix": "https://cdn.cboe.com/api/global/us_indices/daily_prices/VVIX_History.csv",
        "skew": "https://cdn.cboe.com/api/global/us_indices/daily_prices/SKEW_History.csv",
    }
    for col, url in cboe_sources.items():
        cboe_df = fetch_cboe_index_csv(url, col)
        if not cboe_df.empty:
            cboe_s = cboe_df.set_index("date")[col]
            if col not in df.columns:
                df[col] = cboe_s
            else:
                df[col] = df[col].combine_first(cboe_s)
        elif col not in df.columns:
            print(f"[WARN] {col.upper()} unavailable from both Yahoo Finance and CBOE; filling NaN.")
            df[col] = np.nan

    df = df.reset_index()
    df["vix_vix3m"] = df["vix"] / df["vix3m"]
    return normalize_dates(df)


def compute_panic_score(
    df: pd.DataFrame,
    weights: dict = PANIC_WEIGHTS,
    window: int = PANIC_WINDOW,
    min_periods: int = PANIC_MIN_PERIODS,
    min_weight: float = PANIC_MIN_WEIGHT,
) -> pd.DataFrame:
    """Compute a 0–10 composite Panic Score using rolling percentiles.

    All components are oriented so higher values indicate higher panic/fear:
      - vix: 1M implied volatility level
      - vvix: volatility of volatility
      - vix_vix3m: 1M/3M term structure inversion
      - skew: OTM put-call tail skew
      - cpc_ma5: 5D MA equity put/call capitulation proxy

    When one or more series are temporarily missing, active weights are
    renormalized cleanly so the score stays on a 0–10 scale. If total active
    weight falls below `min_weight`, the score is set to NaN.
    """
    out = df.copy()
    weighted_sum = pd.Series(0.0, index=out.index)
    active_weight = pd.Series(0.0, index=out.index)
    active_count = pd.Series(0, index=out.index, dtype="int64")

    for col, w in weights.items():
        if col not in out.columns:
            continue
        s = pd.to_numeric(out[col], errors="coerce")
        pct = s.rolling(window, min_periods=min_periods).rank(pct=True)
        valid = pct.notna()
        weighted_sum = weighted_sum + pct.fillna(0.0) * w
        active_weight = active_weight + valid.astype(float) * w
        active_count = active_count + valid.astype(int)

    score = np.where(
        active_weight >= min_weight,
        (weighted_sum / active_weight.replace(0.0, np.nan)) * 10.0,
        np.nan,
    )
    out["panic_score"] = np.round(score, 2)
    out["panic_components"] = active_count
    return out


def fetch_cftc_sp500() -> pd.DataFrame:
    """Fetch CFTC TFF E-mini S&P 500 futures positioning (Code 13874A)."""
    url = "https://publicreporting.cftc.gov/resource/gpe5-46if.json"
    params = {
        "cftc_contract_market_code": "13874A",
        "$order": "report_date_as_yyyy_mm_dd DESC",
        "$limit": 120,
    }
    resp = requests.get(url, params=params, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    df = pd.DataFrame(resp.json())
    df["date"] = pd.to_datetime(df["report_date_as_yyyy_mm_dd"])

    num_cols = [
        "asset_mgr_positions_long",
        "asset_mgr_positions_short",
        "lev_money_positions_long",
        "lev_money_positions_short",
    ]
    for c in num_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    df = normalize_dates(df)
    df["cftc_asset_mgr_net"] = df["asset_mgr_positions_long"] - df["asset_mgr_positions_short"]
    df["cftc_lev_fund_net"] = df["lev_money_positions_long"] - df["lev_money_positions_short"]

    for src, dst in [
        ("cftc_asset_mgr_net", "cftc_asset_mgr_cot52"),
        ("cftc_lev_fund_net", "cftc_lev_fund_cot52"),
    ]:
        roll_min = df[src].rolling(52, min_periods=20).min()
        roll_max = df[src].rolling(52, min_periods=20).max()
        df[dst] = ((df[src] - roll_min) / (roll_max - roll_min) * 100).round(1)

    return df[["date", "cftc_asset_mgr_net", "cftc_asset_mgr_cot52", "cftc_lev_fund_net", "cftc_lev_fund_cot52"]]


def fetch_cboe_cpc() -> pd.DataFrame:
    """Fetch CBOE Equity Put/Call Ratio (CPC) and compute 5D/10D moving averages."""
    url = "https://cdn.cboe.com/resources/options/volume_and_call_put_ratios/equitypc.csv"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        lines = resp.text.splitlines()
        header_idx = next((i for i, line in enumerate(lines) if line.startswith("DATE")), 0)
        df = pd.read_csv(io.StringIO("\n".join(lines[header_idx:])))
        df["date"] = pd.to_datetime(df["DATE"], errors="coerce")
        df["cpc"] = pd.to_numeric(df["P/C Ratio"], errors="coerce")
        df = normalize_dates(df[["date", "cpc"]].dropna())
        df["cpc_ma5"] = df["cpc"].rolling(5).mean().round(3)
        df["cpc_ma10"] = df["cpc"].rolling(10).mean().round(3)
        return df
    except Exception as exc:
        print(f"[WARN] CBOE CPC fetch failed: {exc}")
        return pd.DataFrame(columns=["date", "cpc", "cpc_ma5", "cpc_ma10"])


def fetch_aaii_sentiment() -> pd.DataFrame:
    """Fetch AAII Weekly Retail Sentiment Survey."""
    url = "https://www.aaii.com/files/surveys/sentiment.xls"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        df = pd.read_excel(io.BytesIO(resp.content), skiprows=3)
        df = df.iloc[:, :4].copy()
        df.columns = ["date", "aaii_bull", "aaii_neutral", "aaii_bear"]
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        for c in ["aaii_bull", "aaii_neutral", "aaii_bear"]:
            df[c] = pd.to_numeric(df[c], errors="coerce")
            # Use median instead of max to reliably detect decimal vs percentage format
            if df[c].dropna().median() <= 1.0:
                df[c] = df[c] * 100.0
        df = df.dropna(subset=["date", "aaii_bull", "aaii_bear"])
        df = df[df["aaii_bull"].between(0, 100) & df["aaii_bear"].between(0, 100)]
        df = normalize_dates(df)
        df["aaii_spread"] = (df["aaii_bull"] - df["aaii_bear"]).round(2)
        return df[["date", "aaii_bull", "aaii_bear", "aaii_spread"]]
    except Exception as exc:
        print(f"[WARN] AAII Sentiment fetch failed: {exc}")
        return pd.DataFrame(columns=["date", "aaii_bull", "aaii_bear", "aaii_spread"])


def get_status(metric: str, val: float) -> str:
    """Return traffic-light status badge based on framework thresholds."""
    if pd.isna(val):
        return "⚪ N/A"
    if metric == "hy_oas":
        if val >= 5.0:
            return "🔴 Credit Stress"
        if val >= 4.5:
            return "🟠 Elevated Watch"
        return "🟢 Safe"
    if metric == "tips_10y":
        if val >= 2.5:
            return "🔴 High Yield Pressure"
        if val >= 2.0:
            return "🟡 Moderate Headwind"
        return "🟢 Benign"
    if metric == "cot_am":
        if val >= 90:
            return "🔴 Extremely Crowded"
        if val <= 10:
            return "🟢 Washed Out / Ample Dry Powder"
        return "🟢 Room to Add" if val < 40 else "⚪ Neutral"
    if metric == "cot_lev":
        if val >= 90:
            return "🔴 Light Shorts / Fragile"
        if val <= 10:
            return "🟢 Crowded Shorts / Squeeze Risk"
        return "⚪ Neutral"
    if metric == "aaii_spread":
        if val >= 25:
            return "🔴 Frothy / Overheated"
        if val <= -20:
            return "🟢 Extreme Pessimism"
        return "⚪ Neutral"
    if metric == "vix_vix3m":
        if val >= 1.0:
            return "🔴 Inverted (Panic)"
        if val >= 0.95:
            return "🟠 Near Inversion"
        if val <= 0.82:
            return "🟡 Extreme Complacency"
        return "🟢 Normal"
    if metric == "vvix":
        if val >= 115:
            return "🔴 Extreme Vol-of-Vol"
        if val >= 100:
            return "🟠 Elevated Watch"
        if val <= 80:
            return "🟢 Calm"
        return "⚪ Normal"
    if metric == "skew":
        if val >= 150:
            return "🔴 Heavy Tail Hedging"
        if val >= 145:
            return "🟠 Elevated Warning"
        if val <= 120:
            return "🟢 Tail Risk Cleared"
        return "⚪ Normal"
    if metric == "cpc_ma5":
        if val >= 0.85:
            return "🟢 Capitulation Zone"
        if val <= 0.55:
            return "🟡 Call Chasing / Fragile"
        return "⚪ Normal"
    if metric == "panic_score":
        if val >= 8.0:
            return "🔴 Extreme Panic"
        if val >= 6.5:
            return "🟠 Elevated Fear"
        if val <= 2.0:
            return "🟡 Extreme Complacency"
        return "🟢 Normal"
    return "⚪ Neutral"


def plot_dashboard(df_6m: pd.DataFrame) -> None:
    """Generate 5-panel rolling 6-month chart."""
    fig, axes = plt.subplots(5, 1, figsize=(12, 16), sharex=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    # Panel 1: S&P 500 + VIX/VIX3M
    ax1 = axes[0]
    ax1.plot(df_6m["date"], df_6m["sp500"], color="#1f77b4", lw=1.8, label="S&P 500")
    ax1.set_ylabel("S&P 500", color="#1f77b4")
    ax1_r = ax1.twinx()
    ax1_r.plot(df_6m["date"], df_6m["vix_vix3m"], color="#d62728", lw=1.3, alpha=0.85, label="VIX/VIX3M")
    ax1_r.axhline(1.0, color="#d62728", ls="--", lw=1, alpha=0.6)
    ax1_r.set_ylabel("VIX / VIX3M", color="#d62728")
    ax1.set_title("US Market Fragility Monitor (Rolling 6 Months)", fontsize=13, fontweight="bold")

    # Panel 2: Macro Filters (HY OAS & 10Y Real Yield)
    ax2 = axes[1]
    if df_6m["hy_oas"].notna().any():
        ax2.plot(df_6m["date"], df_6m["hy_oas"], color="#2ca02c", lw=1.6, label="HY OAS (%)")
        ax2.axhline(4.5, color="#2ca02c", ls="--", lw=1, alpha=0.5)
    ax2.set_ylabel("HY OAS (%)", color="#2ca02c")
    ax2_r = ax2.twinx()
    if df_6m["tips_10y"].notna().any():
        ax2_r.plot(df_6m["date"], df_6m["tips_10y"], color="#ff7f0e", lw=1.6, label="10Y Real Yield (%)")
    ax2_r.set_ylabel("10Y TIPS (%)", color="#ff7f0e")

    # Panel 3: Weekly Positioning & Sentiment (CFTC COT 52W & AAII Spread)
    ax3 = axes[2]
    ax3.plot(df_6m["date"], df_6m["cftc_asset_mgr_cot52"], color="#17becf", lw=1.5, label="CFTC Asset Mgr 52W %")
    ax3.plot(df_6m["date"], df_6m["cftc_lev_fund_cot52"], color="#9467bd", lw=1.5, label="CFTC Lev Fund 52W %")
    ax3.axhline(90, color="red", ls=":", lw=1)
    ax3.axhline(10, color="green", ls=":", lw=1)
    ax3.set_ylabel("COT 52W Index")
    ax3.legend(loc="upper left", fontsize=8)
    if df_6m["aaii_spread"].notna().any():
        ax3_r = ax3.twinx()
        ax3_r.plot(df_6m["date"], df_6m["aaii_spread"], color="#8c564b", lw=1.2, alpha=0.8, label="AAII Spread (%)")
        ax3_r.set_ylabel("AAII Bull-Bear (%)", color="#8c564b")

    # Panel 4: Options Tail Risk & Crowding (SKEW & CPC 5D MA)
    ax4 = axes[3]
    if df_6m["skew"].notna().any():
        ax4.plot(df_6m["date"], df_6m["skew"], color="#e377c2", lw=1.5, label="CBOE SKEW")
        ax4.axhline(150, color="#e377c2", ls="--", lw=1, alpha=0.6)
    ax4.set_ylabel("SKEW", color="#e377c2")
    if df_6m["cpc_ma5"].notna().any():
        ax4_r = ax4.twinx()
        ax4_r.plot(df_6m["date"], df_6m["cpc_ma5"], color="#333333", lw=1.4, label="CPC 5D MA")
        ax4_r.axhline(0.85, color="green", ls=":", lw=1)
        ax4_r.axhline(0.55, color="orange", ls=":", lw=1)
        ax4_r.set_ylabel("CPC 5D MA", color="#333333")

    # Panel 5: Composite Panic Score (0–10) & VVIX
    ax5 = axes[4]
    if "panic_score" in df_6m.columns and df_6m["panic_score"].notna().any():
        ax5.plot(df_6m["date"], df_6m["panic_score"], color="#d62728", lw=1.8, label="Panic Score (0-10)")
        ax5.axhspan(8.0, 10.0, color="#d62728", alpha=0.08)
        ax5.axhspan(0.0, 2.0, color="#ffbf00", alpha=0.08)
        ax5.axhline(8.0, color="#d62728", ls="--", lw=1, alpha=0.7)
        ax5.axhline(6.5, color="#ff7f0e", ls=":", lw=1, alpha=0.7)
        ax5.axhline(2.0, color="#bcbd22", ls="--", lw=1, alpha=0.7)
        ax5.set_ylim(0, 10)
    ax5.set_ylabel("Panic Score (0-10)", color="#d62728")
    if "vvix" in df_6m.columns and df_6m["vvix"].notna().any():
        ax5_r = ax5.twinx()
        ax5_r.plot(df_6m["date"], df_6m["vvix"], color="#7f7f7f", lw=1.2, alpha=0.85, label="VVIX")
        ax5_r.axhline(100, color="#7f7f7f", ls=":", lw=1, alpha=0.6)
        ax5_r.set_ylabel("VVIX", color="#7f7f7f")

    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.tight_layout()
    fig.savefig("charts/dashboard_6m.png", dpi=150)
    plt.close(fig)


def calc_changes(df: pd.DataFrame, col: str, is_weekly: bool = False) -> tuple:
    """Compute (1D change, 1W change) from each indicator's native series."""
    if df.empty or col not in df.columns:
        return (np.nan, np.nan)
    s = df[col].dropna().reset_index(drop=True)
    if len(s) < 2:
        return (np.nan, np.nan)
    if is_weekly:
        return (np.nan, s.iloc[-1] - s.iloc[-2])
    chg_1d = s.iloc[-1] - s.iloc[-2]
    chg_1w = s.iloc[-1] - s.iloc[-6] if len(s) >= 6 else np.nan
    return (chg_1d, chg_1w)


def calc_pct_changes(df: pd.DataFrame, col: str) -> tuple:
    """Compute (1D %, 1W %) percentage return for S&P 500."""
    if df.empty or col not in df.columns:
        return (np.nan, np.nan)
    s = df[col].dropna().reset_index(drop=True)
    if len(s) < 2:
        return (np.nan, np.nan)
    pct_1d = (s.iloc[-1] / s.iloc[-2] - 1.0) * 100.0
    pct_1w = (s.iloc[-1] / s.iloc[-6] - 1.0) * 100.0 if len(s) >= 6 else np.nan
    return (pct_1d, pct_1w)


def generate_dashboard_md(df_6m: pd.DataFrame, changes: dict) -> None:
    """Generate English daily Markdown dashboard with 1D and 1W changes."""
    latest = df_6m.iloc[-1]
    updated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    def fmt(val, suffix="", decimals=2):
        return "N/A" if pd.isna(val) else f"{val:.{decimals}f}{suffix}"

    def fmt_chg(val, suffix="", decimals=2, scale=1.0):
        if pd.isna(val):
            return "—"
        v = val * scale
        sign = "+" if v > 0 else ""
        return f"{sign}{v:.{decimals}f}{suffix}"

    spx_1d, spx_1w = changes["sp500"]
    hy_1d, hy_1w = changes["hy_oas"]
    tips_1d, tips_1w = changes["tips_10y"]
    am_1d, am_1w = changes["cftc_am"]
    lev_1d, lev_1w = changes["cftc_lev"]
    aaii_1d, aaii_1w = changes["aaii"]
    vixr_1d, vixr_1w = changes["vix_vix3m"]
    vvix_1d, vvix_1w = changes["vvix"]
    skew_1d, skew_1w = changes["skew"]
    cpc_1d, cpc_1w = changes["cpc_ma5"]
    panic_1d, panic_1w = changes["panic_score"]
    panic_n = int(latest["panic_components"]) if "panic_components" in latest and pd.notna(latest["panic_components"]) else 0

    lines = [
        "# US Market Fragility Monitor (Rolling 6 Months)",
        "",
        (
            f"> Last Updated: `{updated_utc}` | Latest Trading Day: `{latest['date'].strftime('%Y-%m-%d')}` | "
            f"S&P 500: `{fmt(latest['sp500'])}` (`1D {fmt_chg(spx_1d, '%', 2)}`, `1W {fmt_chg(spx_1w, '%', 2)}`) | "
            f"Panic Score: `{fmt(latest['panic_score'], ' / 10', 2)}`"
        ),
        "",
        "## 1. Latest Indicator Snapshot",
        "",
        "| Layer | Indicator | Latest Reading | 1D Chg | 1W Chg | Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
        f"| Layer 1: Macro Regime | High Yield Credit Spread (HY OAS) | {fmt(latest['hy_oas'], '%')} | {fmt_chg(hy_1d, ' bps', 0, 100)} | {fmt_chg(hy_1w, ' bps', 0, 100)} | {get_status('hy_oas', latest['hy_oas'])} |",
        f"| Layer 1: Macro Regime | 10-Year Real Yield (10Y TIPS) | {fmt(latest['tips_10y'], '%')} | {fmt_chg(tips_1d, ' bps', 0, 100)} | {fmt_chg(tips_1w, ' bps', 0, 100)} | {get_status('tips_10y', latest['tips_10y'])} |",
        f"| Layer 2: Weekly Odds | CFTC Asset Mgr 52W COT Index | {fmt(latest['cftc_asset_mgr_cot52'], '', 1)} (Net {fmt(latest['cftc_asset_mgr_net'], '', 0)}) | {fmt_chg(am_1d, ' pt', 1)} | {fmt_chg(am_1w, ' pt', 1)} | {get_status('cot_am', latest['cftc_asset_mgr_cot52'])} |",
        f"| Layer 2: Weekly Odds | CFTC Leveraged Fund 52W COT Index | {fmt(latest['cftc_lev_fund_cot52'], '', 1)} (Net {fmt(latest['cftc_lev_fund_net'], '', 0)}) | {fmt_chg(lev_1d, ' pt', 1)} | {fmt_chg(lev_1w, ' pt', 1)} | {get_status('cot_lev', latest['cftc_lev_fund_cot52'])} |",
        f"| Layer 2: Weekly Odds | AAII Retail Bull-Bear Spread | {fmt(latest['aaii_spread'], '%')} (Bull {fmt(latest['aaii_bull'], '%', 1)} / Bear {fmt(latest['aaii_bear'], '%', 1)}) | {fmt_chg(aaii_1d, ' pp', 1)} | {fmt_chg(aaii_1w, ' pp', 1)} | {get_status('aaii_spread', latest['aaii_spread'])} |",
        f"| Layer 3: Daily Triggers | VIX / VIX3M Term Structure | {fmt(latest['vix_vix3m'], '', 3)} (VIX {fmt(latest['vix'])} / VIX3M {fmt(latest['vix3m'])}) | {fmt_chg(vixr_1d, '', 3)} | {fmt_chg(vixr_1w, '', 3)} | {get_status('vix_vix3m', latest['vix_vix3m'])} |",
        f"| Layer 3: Daily Triggers | CBOE VVIX (Vol of Vol) | {fmt(latest['vvix'])} | {fmt_chg(vvix_1d, '', 2)} | {fmt_chg(vvix_1w, '', 2)} | {get_status('vvix', latest['vvix'])} |",
        f"| Layer 3: Daily Triggers | CBOE SKEW Index | {fmt(latest['skew'])} | {fmt_chg(skew_1d, '', 2)} | {fmt_chg(skew_1w, '', 2)} | {get_status('skew', latest['skew'])} |",
        f"| Layer 3: Daily Triggers | Equity Put/Call 5D MA (CPC) | {fmt(latest['cpc_ma5'], '', 3)} (Daily {fmt(latest['cpc'], '', 2)}) | {fmt_chg(cpc_1d, '', 3)} | {fmt_chg(cpc_1w, '', 3)} | {get_status('cpc_ma5', latest['cpc_ma5'])} |",
        f"| Layer 3: Composite | Panic Score (0–10) | {fmt(latest['panic_score'], '', 2)} ({panic_n}/5 active) | {fmt_chg(panic_1d, '', 2)} | {fmt_chg(panic_1w, '', 2)} | {get_status('panic_score', latest['panic_score'])} |",
        "",
        "*Note: `1D Chg` and `1W Chg` are computed from each indicator's native release series (5 trading days for daily metrics; latest vs. prior release for weekly CFTC/AAII).*  ",
        "*Panic Score (0–10): Rolling 252-trading-day percentile (`min_periods=60`) weighted average of VIX (25%), VVIX (20%), VIX/VIX3M (25%), SKEW (15%), and CPC 5D MA (15%). Missing series are reweighted cleanly when at least 50% of total weight is available.*",
        "",
        "## 2. Rolling 6-Month Chart",
        "",
        "![6-Month Dashboard](charts/dashboard_6m.png)",
        "",
        "## 3. Last 5 Trading Days",
        "",
        "| Date | S&P 500 | VIX | VVIX | VIX/VIX3M | SKEW | CPC | Panic (0-10) | HY OAS | 10Y TIPS |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for _, row in df_6m.tail(5).iloc[::-1].iterrows():
        lines.append(
            f"| {row['date'].strftime('%Y-%m-%d')} | {fmt(row['sp500'])} | {fmt(row['vix'])} | "
            f"{fmt(row['vvix'])} | {fmt(row['vix_vix3m'], '', 3)} | {fmt(row['skew'])} | "
            f"{fmt(row['cpc'], '', 2)} | {fmt(row['panic_score'], '', 2)} | "
            f"{fmt(row['hy_oas'], '%')} | {fmt(row['tips_10y'], '%')} |"
        )

    with open("DASHBOARD.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    today = datetime.now(timezone.utc).date()
    fetch_start = (today - timedelta(days=550)).strftime("%Y-%m-%d")
    six_months_ago = pd.Timestamp(today - timedelta(days=183))

    print("1/5 Fetching S&P 500 & Volatility Indices (Yahoo + CBOE)...")
    df_mkt = fetch_market_and_vol(fetch_start)

    print("2/5 Fetching Macro Data (HY OAS, 10Y TIPS)...")
    df_hy = fetch_fred_series("BAMLH0A0HYM2", "hy_oas", fetch_start)
    df_tips = fetch_fred_series("DFII10", "tips_10y", fetch_start)
    if df_tips.empty:
        print("    Falling back to US Treasury official CSV for 10Y TIPS...")
        df_tips = fetch_treasury_tips10()

    print("3/5 Fetching CFTC S&P 500 Futures Positioning...")
    df_cftc = fetch_cftc_sp500()

    print("4/5 Fetching CBOE Equity Put/Call Ratio (CPC)...")
    df_cpc = fetch_cboe_cpc()

    print("5/5 Fetching AAII Retail Sentiment...")
    df_aaii = fetch_aaii_sentiment()

    # Merge onto S&P 500 trading calendar
    merged = normalize_dates(df_mkt)
    for sub in [df_hy, df_tips, df_cftc, df_cpc, df_aaii]:
        if not sub.empty:
            merged = pd.merge_asof(merged, normalize_dates(sub), on="date", direction="backward")
        else:
            for col in sub.columns:
                if col != "date":
                    merged[col] = np.nan

    # Compute rolling 252D Panic Score on full ~550D history before 6M slice
    merged = compute_panic_score(merged)

    # Compute 1D / 1W changes from each indicator's native series
    changes = {
        "sp500": calc_pct_changes(df_mkt, "sp500"),
        "hy_oas": calc_changes(df_hy, "hy_oas"),
        "tips_10y": calc_changes(df_tips, "tips_10y"),
        "cftc_am": calc_changes(df_cftc, "cftc_asset_mgr_cot52", is_weekly=True),
        "cftc_lev": calc_changes(df_cftc, "cftc_lev_fund_cot52", is_weekly=True),
        "aaii": calc_changes(df_aaii, "aaii_spread", is_weekly=True),
        "vix_vix3m": calc_changes(df_mkt, "vix_vix3m"),
        "vvix": calc_changes(df_mkt, "vvix"),
        "skew": calc_changes(df_mkt, "skew"),
        "cpc_ma5": calc_changes(df_cpc, "cpc_ma5"),
        "panic_score": calc_changes(merged, "panic_score"),
    }

    df_6m = merged[merged["date"] >= six_months_ago].copy().reset_index(drop=True)
    df_6m.to_csv("data/market_indicators_6m.csv", index=False)

    print("Generating 6-month chart and English DASHBOARD.md...")
    plot_dashboard(df_6m)
    generate_dashboard_md(df_6m, changes)
    print(f"Done! Exported {len(df_6m)} trading days.")


if __name__ == "__main__":
    main()
