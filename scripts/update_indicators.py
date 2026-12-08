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
    """Fetch official CBOE daily index history CSV (VIX, VIX3M, SKEW)."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        df = pd.read_csv(io.StringIO(resp.text))
        df.columns = [c.strip().upper() for c in df.columns]
        date_col = "DATE" if "DATE" in df.columns else df.columns[0]
        val_col = "CLOSE" if "CLOSE" in df.columns else ("SKEW" if "SKEW" in df.columns else df.columns[-1])
        sub = df[[date_col, val_col]].rename(columns={date_col: "date", val_col: col_name})
        sub[col_name] = pd.to_numeric(sub[col_name], errors="coerce")
        return normalize_dates(sub.dropna())
    except Exception as exc:
        print(f"[WARN] CBOE CSV fetch failed ({col_name}): {exc}")
        return pd.DataFrame(columns=["date", col_name])


def fetch_market_and_vol(start_date: str) -> pd.DataFrame:
    """Fetch S&P 500 + Volatility indices (Yahoo Finance backed by official CBOE CSVs)."""
    tickers = ["^GSPC", "^VIX", "^VIX3M", "^SKEW"]
    raw = yf.download(tickers, start=start_date, progress=False, auto_adjust=False)
    close = raw["Close"].copy() if isinstance(raw.columns, pd.MultiIndex) else raw.copy()
    close = close.rename(columns={"^GSPC": "sp500", "^VIX": "vix", "^VIX3M": "vix3m", "^SKEW": "skew"})
    close = close.reset_index().rename(columns={"Date": "date"})
    # Drop incomplete pre-market rows where S&P 500 has not closed yet
    close = close.dropna(subset=["sp500"])
    df = normalize_dates(close).set_index("date")

    # Backfill / cross-fill VIX, VIX3M, SKEW from official CBOE CDN CSVs
    cboe_sources = {
        "vix": "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
        "vix3m": "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX3M_History.csv",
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

    df = df.reset_index()
    df["vix_vix3m"] = df["vix"] / df["vix3m"]
    return normalize_dates(df)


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
        df["aaii_spread"] = (df
