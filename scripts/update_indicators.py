
update_indicators.py

100%
import io
import os
import time
from datetime import datetime, timedelta, timezone
import requests
import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib
matplotlib.use("Agg")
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

# Cross-Asset Volatility & Credit Resonance configuration (BofA-inspired)
CROSS_ASSET_LEGS = {
    "vix": "Equities (VIX)",
    "move": "Rates (MOVE)",
    "fx_vol": "FX Volatility",
    "hy_oas": "Credit (HY OAS)",
}
CROSS_ASSET_WINDOW = 252
CROSS_ASSET_SMA_WINDOW = 200
CROSS_ASSET_SMA_SLOPE_LAG = 20
CROSS_ASSET_MIN_PERIODS = 60
CROSS_ASSET_PCT_THRESHOLD = 75.0
CROSS_ASSET_MAX_STALE_DAYS = 14

# Short-Vol Crowding Panel configuration
SHORT_VOL_WINDOW = 252
SHORT_VOL_MIN_PERIODS = 60

# Volatility-Weighted CBOE Total P/C (short-term options flow)
TOTAL_PC_URL = "https://cdn.cboe.com/resources/options/volume_and_call_put_ratios/totalpc.csv"
TOTAL_PC_CACHE_PATH = os.path.join("data", "cboe_totalpc_cache.csv")
VOL_WEIGHTED_PC_WINDOW = 252
VOL_WEIGHTED_PC_MIN_PERIODS = 60

os.makedirs("data", exist_ok=True)
os.makedirs("charts", exist_ok=True)


def normalize_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize date column to tz-naive datetime64[ns] for safe pandas merging."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.tz_localize(None).astype("datetime64[ns]")
    return df.dropna(subset=["date"]).sort_values("date").drop_duplicates(subset=["date"], keep="last")


def _extract_yf_close(raw: pd.DataFrame, ticker: str, col_name: str) -> pd.DataFrame:
    """Safely extract a single ticker's Close series from a yfinance DataFrame."""
    if raw is None or raw.empty:
        return pd.DataFrame(columns=["date", col_name])
    if isinstance(raw.columns, pd.MultiIndex):
        if "Close" not in raw.columns.get_level_values(0):
            return pd.DataFrame(columns=["date", col_name])
        close_df = raw["Close"]
        if ticker in close_df.columns:
            s = close_df[ticker]
        else:
            return pd.DataFrame(columns=["date", col_name])
    else:
        if "Close" in raw.columns:
            s = raw["Close"]
        elif ticker in raw.columns:
            s = raw[ticker]
        else:
            return pd.DataFrame(columns=["date", col_name])
    out = pd.DataFrame({"date": raw.index, col_name: pd.to_numeric(s, errors="coerce")})
    return normalize_dates(out.dropna(subset=[col_name]))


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
    """Fetch official CBOE daily index history CSV (VIX, VIX3M, VVIX, SKEW, COR1M, COR3M)."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        df = pd.read_csv(io.StringIO(resp.text))
        df.columns = [c.strip().upper() for c in df.columns]
        date_col = "DATE" if "DATE" in df.columns else df.columns[0]
        preferred = ["CLOSE", "SKEW", "VVIX", "COR1M", "COR3M", col_name.upper()]
        val_col = next((c for c in preferred if c in df.columns), df.columns[-1])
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
            # Reindex onto ^GSPC trading dates so CBOE's longer/offset history never injects NaN sp500 rows
            cboe_aligned = cboe_s.reindex(df.index)
            if col not in df.columns:
                df[col] = cboe_aligned
            else:
                df[col] = df[col].combine_first(cboe_aligned)
        elif col not in df.columns:
            print(f"[WARN] {col.upper()} unavailable from both Yahoo Finance and CBOE; filling NaN.")
            df[col] = np.nan

    df = df.dropna(subset=["sp500"]).reset_index()
    df["vix_vix3m"] = df["vix"] / df["vix3m"]
    return normalize_dates(df)


def fetch_move_index(start_date: str) -> pd.DataFrame:
    """Fetch ICE BofA MOVE Index (^MOVE) via Yahoo Finance."""
    try:
        raw = yf.download("^MOVE", start=start_date, progress=False, auto_adjust=False)
        df = _extract_yf_close(raw, "^MOVE", "move")
        if df.empty:
            print("[WARN] ^MOVE returned empty data; filling NaN.")
        return df
    except Exception as exc:
        print(f"[WARN] ^MOVE fetch failed: {exc}")
        return pd.DataFrame(columns=["date", "move"])


def fetch_fx_vol(
    start_date: str,
    ref_date: pd.Timestamp | None = None,
    min_history: int = CROSS_ASSET_MIN_PERIODS,
    max_stale_days: int = CROSS_ASSET_MAX_STALE_DAYS,
) -> tuple[pd.DataFrame, str]:
    """Fetch FX volatility proxy: ^EVZ first, fallback to annualized 20D RV of EURUSD=X."""
    if ref_date is None:
        ref_date = pd.Timestamp(datetime.now(timezone.utc).date())

    try:
        raw_evz = yf.download("^EVZ", start=start_date, progress=False, auto_adjust=False)
        df_evz = _extract_yf_close(raw_evz, "^EVZ", "fx_vol")
        if not df_evz.empty:
            latest_dt = df_evz["date"].max()
            is_fresh = (ref_date - latest_dt).days <= max_stale_days
            if len(df_evz) >= min_history and is_fresh:
                df_evz["fx_vol_source"] = "EVZ"
                return df_evz[["date", "fx_vol", "fx_vol_source"]], "EVZ"
            print(
                f"[WARN] ^EVZ insufficient/stale ({len(df_evz)} rows, latest {latest_dt.strftime('%Y-%m-%d')}); "
                "falling back to EURUSD=X 20D realized volatility."
            )
        else:
            print("[WARN] ^EVZ returned empty data; falling back to EURUSD=X 20D realized volatility.")
    except Exception as exc:
        print(f"[WARN] ^EVZ fetch failed ({exc}); falling back to EURUSD=X 20D realized volatility.")

    try:
        raw_fx = yf.download("EURUSD=X", start=start_date, progress=False, auto_adjust=False)
        df_fx = _extract_yf_close(raw_fx, "EURUSD=X", "eurusd")
        if not df_fx.empty:
            log_ret = np.log(df_fx["eurusd"] / df_fx["eurusd"].shift(1))
            df_fx["fx_vol"] = (log_ret.rolling(20).std() * np.sqrt(252) * 100.0).round(2)
            df_fx = df_fx.dropna(subset=["fx_vol"])
            if not df_fx.empty:
                df_fx["fx_vol_source"] = "EURUSD_RV20"
                return normalize_dates(df_fx[["date", "fx_vol", "fx_vol_source"]]), "EURUSD_RV20"
        print("[WARN] EURUSD=X returned insufficient data for realized volatility.")
    except Exception as exc:
        print(f"[WARN] EURUSD=X fallback fetch failed: {exc}")

    return pd.DataFrame(columns=["date", "fx_vol", "fx_vol_source"]), "N/A"


def fetch_cross_asset_vol(start_date: str, ref_date: pd.Timestamp | None = None) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Fetch cross-asset volatility series (^MOVE and FX vol proxy)."""
    df_move = fetch_move_index(start_date)
    df_fx, fx_source = fetch_fx_vol(start_date, ref_date=ref_date)
    return df_move, df_fx, fx_source


def fetch_implied_correlation(start_date: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fetch CBOE Implied Correlation indices (COR1M, COR3M): CBOE CSV first, Yahoo fallback."""
    specs = [
        (
            "cor1m",
            "https://cdn.cboe.com/api/global/us_indices/daily_prices/COR1M_History.csv",
            "^COR1M",
        ),
        (
            "cor3m",
            "https://cdn.cboe.com/api/global/us_indices/daily_prices/COR3M_History.csv",
            "^COR3M",
        ),
    ]
    results = []
    for col, cboe_url, yf_ticker in specs:
        df = fetch_cboe_index_csv(cboe_url, col)
        if df.empty:
            try:
                raw = yf.download(yf_ticker, start=start_date, progress=False, auto_adjust=False)
                df = _extract_yf_close(raw, yf_ticker, col)
                if not df.empty:
                    print(f"[INFO] {col.upper()} fetched via Yahoo Finance fallback ({yf_ticker}).")
            except Exception as exc:
                print(f"[WARN] Yahoo Finance fallback failed for {yf_ticker}: {exc}")
                df = pd.DataFrame(columns=["date", col])
        if df.empty:
            print(f"[WARN] {col.upper()} unavailable from both CBOE CSV and Yahoo Finance; filling NaN.")
        results.append(df)
    return results[0], results[1]


def fetch_cftc_vix_cot() -> pd.DataFrame:
    """Fetch CFTC TFF VIX Futures (Code 1170E1) Leveraged Funds net positioning.

    Sign semantics:
      - vix_cot_net = lev_money_positions_long - lev_money_positions_short
      - Heavily NEGATIVE net position => crowded SHORT VIX futures
      - Low 52W COT index (<= 10) => 🔴 Crowded Short VIX
    """
    url = "https://publicreporting.cftc.gov/resource/gpe5-46if.json"
    params = {
        "cftc_contract_market_code": "1170E1",
        "$order": "report_date_as_yyyy_mm_dd DESC",
        "$limit": 120,
    }
    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        payload = resp.json()
        if not payload:
            print("[WARN] CFTC VIX COT (1170E1) returned empty payload; filling NaN.")
            return pd.DataFrame(columns=["date", "vix_cot_net", "vix_cot_idx_52w"])
        df = pd.DataFrame(payload)
        df["date"] = pd.to_datetime(df["report_date_as_yyyy_mm_dd"], errors="coerce")
        for c in ["lev_money_positions_long", "lev_money_positions_short"]:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        df = normalize_dates(df)
        df["vix_cot_net"] = df["lev_money_positions_long"] - df["lev_money_positions_short"]
        roll_min = df["vix_cot_net"].rolling(52, min_periods=20).min()
        roll_max = df["vix_cot_net"].rolling(52, min_periods=20).max()
        span = (roll_max - roll_min).replace(0.0, np.nan)
        df["vix_cot_idx_52w"] = ((df["vix_cot_net"] - roll_min) / span * 100.0).round(1)
        return df[["date", "vix_cot_net", "vix_cot_idx_52w"]]
    except Exception as exc:
        print(f"[WARN] CFTC VIX COT (1170E1) fetch failed: {exc}")
        return pd.DataFrame(columns=["date", "vix_cot_net", "vix_cot_idx_52w"])


def fetch_cboe_total_pc(
    url: str = TOTAL_PC_URL,
    cache_path: str = TOTAL_PC_CACHE_PATH,
    retries: int = 2,
    timeout: int = 25,
) -> tuple[pd.DataFrame, str]:
    """Fetch CBOE Total Put/Call Ratio (totalpc.csv) with retries and local CSV cache fallback.

    Never raises: returns (DataFrame[['date', 'total_pc']], source_label) where
    source_label is one of {'live', 'cache', 'unavailable'}.
    """
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=timeout)
            resp.raise_for_status()
            lines = resp.text.splitlines()
            header_idx = next(
                (i for i, line in enumerate(lines) if line.strip().upper().startswith("DATE")),
                0,
            )
            raw = pd.read_csv(io.StringIO("\n".join(lines[header_idx:])))
            raw.columns = [str(c).strip() for c in raw.columns]
            col_map = {c.upper(): c for c in raw.columns}
            date_col = col_map.get("DATE", raw.columns[0])
            ratio_col = (
                col_map.get("P/C RATIO")
                or next((orig for k, orig in col_map.items() if "P/C" in k or "RATIO" in k), None)
                or raw.columns[-1]
            )
            df = pd.DataFrame({
                "date": pd.to_datetime(raw[date_col], errors="coerce"),
                "total_pc": pd.to_numeric(raw[ratio_col], errors="coerce"),
            })
            df = normalize_dates(df.dropna(subset=["date", "total_pc"]))
            if df.empty:
                raise ValueError("Parsed CBOE totalpc.csv has 0 valid rows")

            cache_dir = os.path.dirname(cache_path)
            if cache_dir:
                os.makedirs(cache_dir, exist_ok=True)
            df.to_csv(cache_path, index=False)
            return df, "live"
        except Exception as exc:
            print(f"[WARN] CBOE Total P/C attempt {attempt}/{retries} failed: {exc}")
            if attempt < retries:
                time.sleep(2 * attempt)

    if os.path.exists(cache_path):
        try:
            cached = pd.read_csv(cache_path)
            cached["date"] = pd.to_datetime(cached["date"], errors="coerce")
            cached["total_pc"] = pd.to_numeric(cached["total_pc"], errors="coerce")
            cached = normalize_dates(cached.dropna(subset=["date", "total_pc"]))
            if not cached.empty:
                print(f"[WARN] Using cached CBOE Total P/C ({len(cached)} rows) from {cache_path}.")
                return cached, "cache"
        except Exception as exc:
            print(f"[WARN] Failed to load CBOE Total P/C cache {cache_path}: {exc}")

    print("[WARN] CBOE Total P/C unavailable and no cache found; continuing with N/A.")
    return pd.DataFrame(columns=["date", "total_pc"]), "unavailable"


def compute_vol_weighted_total_pc(
    df: pd.DataFrame,
    window: int = VOL_WEIGHTED_PC_WINDOW,
    min_periods: int = VOL_WEIGHTED_PC_MIN_PERIODS,
) -> pd.DataFrame:
    """Compute short-term Volatility-Weighted CBOE Total P/C (Total P/C * VIX).

    Adds:
      - vw_pc_raw: Total P/C * VIX
      - vw_pc_ma5: 5D SMA of vw_pc_raw (reduces single-day 0DTE / half-day distortion)
      - vw_pc_pct252: 252D rolling percentile (0–100) of vw_pc_ma5
    """
    out = df.copy()
    if "total_pc" in out.columns and "vix" in out.columns:
        tpc = pd.to_numeric(out["total_pc"], errors="coerce")
        vix = pd.to_numeric(out["vix"], errors="coerce")
        out["vw_pc_raw"] = (tpc * vix).round(2)
        out["vw_pc_ma5"] = out["vw_pc_raw"].rolling(5, min_periods=3).mean().round(2)
        out["vw_pc_pct252"] = (
            out["vw_pc_ma5"].rolling(window, min_periods=min_periods).rank(pct=True) * 100.0
        ).round(1)
    else:
        out["vw_pc_raw"] = np.nan
        out["vw_pc_ma5"] = np.nan
        out["vw_pc_pct252"] = np.nan
    return out


def get_vol_weighted_pc_status(val: float, pct: float) -> str:
    """Status badge for short-term Volatility-Weighted CBOE Total P/C (5D SMA)."""
    if pd.isna(val):
        return "⚪ N/A"
    if pd.notna(pct) and pct >= 85.0:
        return "🔴 Extreme Fear / Heavy Hedging (短期)"
    if pd.notna(pct) and pct >= 70.0:
        return "🟠 Elevated Fear (短期)"
    if pd.notna(pct) and pct <= 15.0:
        return "🟡 Complacent / Low Protection (短期)"
    return "⚪ Normal (短期)"


def compute_panic_score(
    df: pd.DataFrame,
    weights: dict = PANIC_WEIGHTS,
    window: int = PANIC_WINDOW,
    min_periods: int = PANIC_MIN_PERIODS,
    min_weight: float = PANIC_MIN_WEIGHT,
) -> pd.DataFrame:
    """Compute a 0–10 composite Panic Score using rolling percentiles."""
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


def format_cross_asset_status(stressed: float | int, available: float | int) -> str:
    """Format cross-asset resonance status label from (stressed_legs, available_legs)."""
    if pd.isna(available) or int(available) == 0 or pd.isna(stressed):
        return "⚪ N/A"
    s = int(stressed)
    n = int(available)
    if s >= 4 or (n >= 2 and s == n):
        return f"{s}/{n} 🔴 Full Resonance"
    if s == 3 or (n == 3 and s == 2):
        return f"{s}/{n} 🟠 Broad Stress"
    if s == 2:
        return f"{s}/{n} 🟡 Mixed"
    return f"{s}/{n} 🟢 Calm"


def compute_cross_asset_stress(
    df: pd.DataFrame,
    window: int = CROSS_ASSET_WINDOW,
    sma_window: int = CROSS_ASSET_SMA_WINDOW,
    slope_lag: int = CROSS_ASSET_SMA_SLOPE_LAG,
    min_periods: int = CROSS_ASSET_MIN_PERIODS,
    pct_threshold: float = CROSS_ASSET_PCT_THRESHOLD,
) -> pd.DataFrame:
    """Compute BofA-style Cross-Asset Volatility & Credit Resonance across 4 legs."""
    out = df.copy()
    stress_sum = pd.Series(0.0, index=out.index)
    avail_count = pd.Series(0, index=out.index, dtype="int64")

    for col in CROSS_ASSET_LEGS:
        pct_col = f"ca_{col}_pct252"
        sma_col = f"ca_{col}_sma200"
        flag_col = f"ca_{col}_stressed"
        if col not in out.columns:
            out[pct_col] = np.nan
            out[sma_col] = np.nan
            out[flag_col] = pd.Series(pd.NA, index=out.index, dtype="Int64")
            continue

        s = pd.to_numeric(out[col], errors="coerce")
        pct = (s.rolling(window, min_periods=min_periods).rank(pct=True) * 100.0).round(1)
        sma = s.rolling(sma_window, min_periods=min_periods).mean().round(2)
        sma_rising = sma > sma.shift(slope_lag)

        leg_eval_available = pct.notna() | sma.notna()
        stressed = (pct >= pct_threshold) | ((s > sma) & sma_rising)

        out[pct_col] = pct
        out[sma_col] = sma
        out[flag_col] = pd.Series(
            np.where(leg_eval_available, stressed.astype(int), pd.NA),
            index=out.index,
            dtype="Int64",
        )

        stress_sum = stress_sum + np.where(leg_eval_available, stressed.astype(float), 0.0)
        avail_count = avail_count + leg_eval_available.astype(int)

    out["cross_asset_available_legs"] = avail_count
    out["cross_asset_stress_count"] = pd.Series(
        np.where(avail_count > 0, stress_sum.astype(int), pd.NA),
        index=out.index,
        dtype="Int64",
    )
    out["cross_asset_status"] = [
        format_cross_asset_status(s, n)
        for s, n in zip(out["cross_asset_stress_count"], out["cross_asset_available_legs"])
    ]
    return out


def get_vrp_status(val: float, pct: float) -> str:
    """Status badge for Volatility Risk Premium (VIX - SPX 20D RV)."""
    if pd.isna(val):
        return "⚪ N/A"
    if val <= 0.0:
        return "🔴 Negative / Realized > Implied"
    if (pd.notna(pct) and pct <= 15.0) or val <= 2.0:
        return "🟠 Thin Premium / Fragile"
    if pd.notna(pct) and pct >= 85.0:
        return "🟢 Rich Premium / Overpriced Fear"
    return "⚪ Normal"


def get_cor_status(val: float, pct: float) -> str:
    """Status badge for CBOE Implied Correlation (COR1M / COR3M)."""
    if pd.isna(val):
        return "⚪ N/A"
    if (pd.notna(pct) and pct <= 15.0) or val <= 15.0:
        return "🟠 Crowded Dispersion"
    if pd.notna(pct) and pct >= 85.0:
        return "🔴 High Stress / Macro Lockstep"
    return "⚪ Normal"


def get_vix_cot_status(idx_52w: float) -> str:
    """Status badge for CFTC VIX Futures Leveraged Funds 52W COT Index.

    Low index (<= 10) corresponds to heavily NEGATIVE net position (crowded short VIX).
    """
    if pd.isna(idx_52w):
        return "⚪ N/A"
    if idx_52w <= 10.0:
        return "🔴 Crowded Short VIX"
    if idx_52w <= 25.0:
        return "🟠 Heavy Short VIX"
    if idx_52w >= 90.0:
        return "🟢 Light Shorts / Washed Out"
    return "⚪ Normal"


def format_short_vol_status(crowded: float | int, available: float | int) -> str:
    """Format short-vol crowding summary badge from (crowded_pillars, available_pillars)."""
    if pd.isna(available) or int(available) == 0 or pd.isna(crowded):
        return "⚪ N/A"
    c = int(crowded)
    n = int(available)
    if c >= 3 or (n >= 2 and c == n):
        return f"{c}/{n} 🔴 Extreme Crowding"
    if c == 2:
        return f"{c}/{n} 🟠 Elevated Crowding"
    if c == 1:
        return f"{c}/{n} 🟡 Watch"
    return f"{c}/{n} 🟢 Calm"


def compute_short_vol_crowding(
    df: pd.DataFrame,
    window: int = SHORT_VOL_WINDOW,
    min_periods: int = SHORT_VOL_MIN_PERIODS,
) -> pd.DataFrame:
    """Compute Short-Vol Crowding metrics: VRP (20D), COR1M/COR3M %iles, and VIX COT flag."""
    out = df.copy()

    # 1. VRP = VIX - SPX 20D Annualized Realized Vol
    if "sp500" in out.columns and "vix" in out.columns:
        spx = pd.to_numeric(out["sp500"], errors="coerce")
        vix = pd.to_numeric(out["vix"], errors="coerce")
        # Compute RV strictly on valid S&P 500 closes so a single missing row never wipes rolling(20)
        spx_valid = spx.dropna()
        log_ret = np.log(spx_valid / spx_valid.shift(1))
        rv20_valid = (log_ret.rolling(20, min_periods=20).std() * np.sqrt(252) * 100.0).round(2)
        out["spx_rv20"] = rv20_valid.reindex(out.index).ffill()
        out["vrp_20d"] = (vix - out["spx_rv20"]).round(2)
        out["vrp_pct252"] = (
            out["vrp_20d"].rolling(window, min_periods=min_periods).rank(pct=True) * 100.0
        ).round(1)
    else:
        out["spx_rv20"] = np.nan
        out["vrp_20d"] = np.nan
        out["vrp_pct252"] = np.nan

    # 2. Implied Correlation (COR1M / COR3M) rolling 252D percentiles
    for col in ["cor1m", "cor3m"]:
        if col in out.columns:
            s = pd.to_numeric(out[col], errors="coerce")
            out[f"{col}_pct252"] = (
                s.rolling(window, min_periods=min_periods).rank(pct=True) * 100.0
            ).round(1)
        else:
            out[col] = np.nan
            out[f"{col}_pct252"] = np.nan

    # 3. Ensure VIX COT columns exist
    for col in ["vix_cot_net", "vix_cot_idx_52w"]:
        if col not in out.columns:
            out[col] = np.nan

    # Composite crowding count across the 3 pillars
    vrp_avail = out["vrp_20d"].notna()
    vrp_flag = (
        (out["vrp_20d"] <= 0.0)
        | (out["vrp_pct252"].notna() & (out["vrp_pct252"] <= 15.0))
        | (out["vrp_20d"] <= 2.0)
    )

    cor_avail = out["cor1m"].notna() | out["cor3m"].notna()
    cor1m_flag = (out["cor1m_pct252"].notna() & (out["cor1m_pct252"] <= 15.0)) | (out["cor1m"] <= 15.0)
    cor3m_flag = (out["cor3m_pct252"].notna() & (out["cor3m_pct252"] <= 15.0)) | (out["cor3m"] <= 15.0)
    cor_flag = np.where(out["cor1m"].notna(), cor1m_flag, cor3m_flag)

    cot_avail = out["vix_cot_idx_52w"].notna()
    cot_flag = out["vix_cot_idx_52w"] <= 10.0

    avail_count = vrp_avail.astype(int) + cor_avail.astype(int) + cot_avail.astype(int)
    crowded_count = (
        np.where(vrp_avail, vrp_flag.astype(int), 0)
        + np.where(cor_avail, pd.Series(cor_flag, index=out.index).astype(int), 0)
        + np.where(cot_avail, cot_flag.astype(int), 0)
    )

    out["short_vol_available_pillars"] = avail_count
    out["short_vol_crowding_count"] = pd.Series(
        np.where(avail_count > 0, crowded_count, pd.NA),
        index=out.index,
        dtype="Int64",
    )
    out["short_vol_status"] = [
        format_short_vol_status(c, n)
        for c, n in zip(out["short_vol_crowding_count"], out["short_vol_available_pillars"])
    ]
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

    ax1 = axes[0]
    ax1.plot(df_6m["date"], df_6m["sp500"], color="#1f77b4", lw=1.8, label="S&P 500")
    ax1.set_ylabel("S&P 500", color="#1f77b4")
    ax1_r = ax1.twinx()
    ax1_r.plot(df_6m["date"], df_6m["vix_vix3m"], color="#d62728", lw=1.3, alpha=0.85, label="VIX/VIX3M")
    ax1_r.axhline(1.0, color="#d62728", ls="--", lw=1, alpha=0.6)
    ax1_r.set_ylabel("VIX / VIX3M", color="#d62728")
    ax1.set_title("US Market Fragility Monitor (Rolling 6 Months)", fontsize=13, fontweight="bold")

    ax2 = axes[1]
    if df_6m["hy_oas"].notna().any():
        ax2.plot(df_6m["date"], df_6m["hy_oas"], color="#2ca02c", lw=1.6, label="HY OAS (%)")
        ax2.axhline(4.5, color="#2ca02c", ls="--", lw=1, alpha=0.5)
    ax2.set_ylabel("HY OAS (%)", color="#2ca02c")
    ax2_r = ax2.twinx()
    if df_6m["tips_10y"].notna().any():
        ax2_r.plot(df_6m["date"], df_6m["tips_10y"], color="#ff7f0e", lw=1.6, label="10Y Real Yield (%)")
    ax2_r.set_ylabel("10Y TIPS (%)", color="#ff7f0e")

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


def plot_cross_asset_chart(df_6m: pd.DataFrame, fx_source: str = "N/A") -> None:
    """Generate dedicated 3-panel BofA-style Cross-Asset Volatility & Credit Resonance chart."""
    fig, axes = plt.subplots(3, 1, figsize=(12, 9.5), sharex=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    ax1 = axes[0]
    if "vix" in df_6m.columns and df_6m["vix"].notna().any():
        ax1.plot(df_6m["date"], df_6m["vix"], color="#1f77b4", lw=1.6, label="VIX (Equities)")
    ax1.set_ylabel("VIX", color="#1f77b4")
    ax1_r = ax1.twinx()
    if "move" in df_6m.columns and df_6m["move"].notna().any():
        ax1_r.plot(df_6m["date"], df_6m["move"], color="#d62728", lw=1.5, alpha=0.9, label="MOVE (Rates)")
    ax1_r.set_ylabel("MOVE", color="#d62728")
    ax1.set_title("Cross-Asset Volatility & Credit Resonance (Rolling 6 Months)", fontsize=13, fontweight="bold")

    ax2 = axes[1]
    fx_label = f"FX Vol ({fx_source})" if fx_source and fx_source != "N/A" else "FX Vol"
    if "fx_vol" in df_6m.columns and df_6m["fx_vol"].notna().any():
        ax2.plot(df_6m["date"], df_6m["fx_vol"], color="#9467bd", lw=1.6, label=fx_label)
    ax2.set_ylabel(fx_label, color="#9467bd")
    ax2_r = ax2.twinx()
    if "hy_oas" in df_6m.columns and df_6m["hy_oas"].notna().any():
        ax2_r.plot(df_6m["date"], df_6m["hy_oas"], color="#2ca02c", lw=1.6, label="HY OAS (%)")
    ax2_r.set_ylabel("HY OAS (%)", color="#2ca02c")

    ax3 = axes[2]
    if "cross_asset_stress_count" in df_6m.columns and df_6m["cross_asset_stress_count"].notna().any():
        sc = pd.to_numeric(df_6m["cross_asset_stress_count"], errors="coerce")
        ax3.fill_between(df_6m["date"], 0, sc, step="post", color="#d62728", alpha=0.22, label="Stressed Legs")
        ax3.step(df_6m["date"], sc, where="post", color="#d62728", lw=1.8)
        ax3.axhline(3, color="#ff7f0e", ls="--", lw=1, alpha=0.8)
        ax3.axhline(4, color="#d62728", ls=":", lw=1, alpha=0.8)
    ax3.set_ylim(0, 4.25)
    ax3.set_yticks([0, 1, 2, 3, 4])
    ax3.set_ylabel("Stressed Legs (0–4)")

    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.tight_layout()
    fig.savefig("charts/cross_asset_resonance.png", dpi=150)
    plt.close(fig)


def plot_short_vol_chart(df_6m: pd.DataFrame) -> None:
    """Generate dedicated 3-panel Short-Vol Crowding chart (VRP, COR1M/3M, VIX COT)."""
    fig, axes = plt.subplots(3, 1, figsize=(12, 9.5), sharex=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    # Panel 1: VIX vs SPX 20D RV + VRP
    ax1 = axes[0]
    if "vix" in df_6m.columns and df_6m["vix"].notna().any():
        ax1.plot(df_6m["date"], df_6m["vix"], color="#1f77b4", lw=1.6, label="VIX (Implied)")
    if "spx_rv20" in df_6m.columns and df_6m["spx_rv20"].notna().any():
        ax1.plot(df_6m["date"], df_6m["spx_rv20"], color="#ff7f0e", lw=1.4, ls="--", label="SPX 20D RV")
    ax1.set_ylabel("Volatility (%)")
    if ax1.get_legend_handles_labels()[0]:
        ax1.legend(loc="upper left", fontsize=8)
    ax1_r = ax1.twinx()
    if "vrp_20d" in df_6m.columns and df_6m["vrp_20d"].notna().any():
        ax1_r.fill_between(
            df_6m["date"],
            0,
            df_6m["vrp_20d"],
            where=df_6m["vrp_20d"] >= 0,
            color="#2ca02c",
            alpha=0.14,
            interpolate=True,
        )
        ax1_r.fill_between(
            df_6m["date"],
            0,
            df_6m["vrp_20d"],
            where=df_6m["vrp_20d"] < 0,
            color="#d62728",
            alpha=0.22,
            interpolate=True,
        )
        ax1_r.plot(df_6m["date"], df_6m["vrp_20d"], color="#2ca02c", lw=1.2, alpha=0.85, label="VRP (VIX-RV)")
        ax1_r.axhline(0, color="#d62728", ls=":", lw=1)
    ax1_r.set_ylabel("VRP (vol pts)", color="#2ca02c")
    ax1.set_title("Short-Vol Crowding Panel (VRP / Implied Correlation / VIX Futures COT)", fontsize=13, fontweight="bold")

    # Panel 2: Implied Correlation (COR1M / COR3M)
    ax2 = axes[1]
    if "cor1m" in df_6m.columns and df_6m["cor1m"].notna().any():
        ax2.plot(df_6m["date"], df_6m["cor1m"], color="#9467bd", lw=1.6, label="COR1M (1M)")
    if "cor3m" in df_6m.columns and df_6m["cor3m"].notna().any():
        ax2.plot(df_6m["date"], df_6m["cor3m"], color="#17becf", lw=1.5, ls="--", label="COR3M (3M)")
    ax2.axhline(15, color="#ff7f0e", ls=":", lw=1, alpha=0.8)
    ax2.set_ylabel("Implied Correlation")
    if ax2.get_legend_handles_labels()[0]:
        ax2.legend(loc="upper left", fontsize=8)

    # Panel 3: CFTC VIX Futures Leveraged Funds Net Position & 52W COT Index
    ax3 = axes[2]
    if "vix_cot_net" in df_6m.columns and df_6m["vix_cot_net"].notna().any():
        colors = np.where(df_6m["vix_cot_net"] < 0, "#d62728", "#2ca02c")
        ax3.bar(df_6m["date"], df_6m["vix_cot_net"], color=colors, alpha=0.35, width=1.0, label="Net Position")
        ax3.axhline(0, color="black", lw=0.8, ls="--")
    ax3.set_ylabel("VIX Net Contracts")
    ax3_r = ax3.twinx()
    if "vix_cot_idx_52w" in df_6m.columns and df_6m["vix_cot_idx_52w"].notna().any():
        ax3_r.plot(df_6m["date"], df_6m["vix_cot_idx_52w"], color="#333333", lw=1.6, label="52W COT Index")
        ax3_r.axhline(10, color="#d62728", ls=":", lw=1, alpha=0.8)
        ax3_r.set_ylim(0, 100)
    ax3_r.set_ylabel("52W COT Index (0–100)", color="#333333")

    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.tight_layout()
    fig.savefig("charts/short_vol_crowding.png", dpi=150)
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


def generate_dashboard_md(
    df_6m: pd.DataFrame,
    changes: dict,
    fx_source: str = "N/A",
    total_pc_source: str = "N/A",
) -> None:
    """Generate English daily Markdown dashboard with Panic Score, Cross-Asset, and Short-Vol Crowding."""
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

    def fmt_leg_status(flag) -> str:
        if pd.isna(flag):
            return "⚪ N/A"
        return "🔴 Stressed" if int(flag) == 1 else "🟢 Calm"

    def fmt_vs_sma(val, sma, decimals=2):
        if pd.isna(val) or pd.isna(sma):
            return "N/A"
        rel = "Above" if val > sma else "Below"
        return f"{rel} ({sma:.{decimals}f})"

    spx_1d, spx_1w = changes["sp500"]
    hy_1d, hy_1w = changes["hy_oas"]
    tips_1d, tips_1w = changes["tips_10y"]
    am_1d, am_1w = changes["cftc_am"]
    lev_1d, lev_1w = changes["cftc_lev"]
    aaii_1d, aaii_1w = changes["aaii"]
    vix_1d, vix_1w = changes["vix"]
    vixr_1d, vixr_1w = changes["vix_vix3m"]
    vvix_1d, vvix_1w = changes["vvix"]
    skew_1d, skew_1w = changes["skew"]
    cpc_1d, cpc_1w = changes["cpc_ma5"]
    vwpc_1d, vwpc_1w = changes["vw_pc_ma5"]
    panic_1d, panic_1w = changes["panic_score"]
    move_1d, move_1w = changes["move"]
    fx_1d, fx_1w = changes["fx_vol"]
    vrp_1d, vrp_1w = changes["vrp_20d"]
    cor1m_1d, cor1m_1w = changes["cor1m"]
    cor3m_1d, cor3m_1w = changes["cor3m"]
    vcot_1d, vcot_1w = changes["vix_cot_idx"]

    panic_n = int(latest["panic_components"]) if "panic_components" in latest and pd.notna(latest["panic_components"]) else 0
    ca_status = latest["cross_asset_status"] if "cross_asset_status" in latest and pd.notna(latest["cross_asset_status"]) else "⚪ N/A"
    sv_status = latest["short_vol_status"] if "short_vol_status" in latest and pd.notna(latest["short_vol_status"]) else "⚪ N/A"
    fx_label = f"FX Vol ({fx_source})" if fx_source and fx_source != "N/A" else "FX Vol (N/A)"

    lines = [
        "# US Market Fragility Monitor (Rolling 6 Months)",
        "",
        (
            f"> Last Updated: `{updated_utc}` | Latest Trading Day: `{latest['date'].strftime('%Y-%m-%d')}` | "
            f"S&P 500: `{fmt(latest['sp500'])}` (`1D {fmt_chg(spx_1d, '%', 2)}`, `1W {fmt_chg(spx_1w, '%', 2)}`) | "
            f"Panic Score: `{fmt(latest['panic_score'], ' / 10', 2)}` | Cross-Asset: `{ca_status}` | Short-Vol: `{sv_status}`"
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
        f"| Layer 3: Daily Triggers | Vol-Weighted Total P/C (短期 / 易受0DTE与半日市失真) | 5D SMA {fmt(latest['vw_pc_ma5'], '', 2)} (Raw {fmt(latest['vw_pc_raw'], '', 2)} / 252D {fmt(latest['vw_pc_pct252'], '%', 1)}) | {fmt_chg(vwpc_1d, '', 2)} | {fmt_chg(vwpc_1w, '', 2)} | {get_vol_weighted_pc_status(latest['vw_pc_ma5'], latest['vw_pc_pct252'])} |",
        f"| Layer 3: Composite | Panic Score (0–10) | {fmt(latest['panic_score'], '', 2)} ({panic_n}/5 active) | {fmt_chg(panic_1d, '', 2)} | {fmt_chg(panic_1w, '', 2)} | {get_status('panic_score', latest['panic_score'])} |",
        "",
        "*Note: `1D Chg` and `1W Chg` are computed from each indicator's native release series (5 trading days for daily metrics; latest vs. prior release for weekly CFTC/AAII).*  ",
        "*Panic Score (0–10): Rolling 252-trading-day percentile (`min_periods=60`) weighted average of VIX (25%), VVIX (20%), VIX/VIX3M (25%), SKEW (15%), and CPC 5D MA (15%). Missing series are reweighted cleanly when at least 50% of total weight is available.*  ",
        f"*Vol-Weighted Total P/C (短期 / 易受0DTE与半日市失真): `CBOE Total P/C × VIX`, smoothed with 5D SMA and ranked via 252D rolling percentile (`min_periods=60`); source: `{total_pc_source}` (local cache fallback at `data/cboe_totalpc_cache.csv`).*",
        "",
        "## 2. Cross-Asset Volatility & Credit Resonance (BofA-Style)",
        "",
        f"**Current Regime:** `{ca_status}` | **FX Vol Proxy Source:** `{fx_source}`",
        "",
        "| Asset Leg | Indicator | Latest | 1D Chg | 1W Chg | 252D Pct | vs 200D SMA | Leg Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        f"| Equities | VIX | {fmt(latest['vix'])} | {fmt_chg(vix_1d, '', 2)} | {fmt_chg(vix_1w, '', 2)} | {fmt(latest['ca_vix_pct252'], '%', 1)} | {fmt_vs_sma(latest['vix'], latest['ca_vix_sma200'])} | {fmt_leg_status(latest['ca_vix_stressed'])} |",
        f"| Rates | MOVE | {fmt(latest['move'])} | {fmt_chg(move_1d, '', 2)} | {fmt_chg(move_1w, '', 2)} | {fmt(latest['ca_move_pct252'], '%', 1)} | {fmt_vs_sma(latest['move'], latest['ca_move_sma200'])} | {fmt_leg_status(latest['ca_move_stressed'])} |",
        f"| FX | {fx_label} | {fmt(latest['fx_vol'])} | {fmt_chg(fx_1d, '', 2)} | {fmt_chg(fx_1w, '', 2)} | {fmt(latest['ca_fx_vol_pct252'], '%', 1)} | {fmt_vs_sma(latest['fx_vol'], latest['ca_fx_vol_sma200'])} | {fmt_leg_status(latest['ca_fx_vol_stressed'])} |",
        f"| Credit | HY OAS | {fmt(latest['hy_oas'], '%')} | {fmt_chg(hy_1d, ' bps', 0, 100)} | {fmt_chg(hy_1w, ' bps', 0, 100)} | {fmt(latest['ca_hy_oas_pct252'], '%', 1)} | {fmt_vs_sma(latest['hy_oas'], latest['ca_hy_oas_sma200'])} | {fmt_leg_status(latest['ca_hy_oas_stressed'])} |",
        "",
        "*Resonance Rule: A leg is flagged **Stressed** when its rolling 252D percentile (`min_periods=60`) is `>= 75%` **OR** it trades above a rising 200D SMA (`value > SMA200` and `SMA200[t] > SMA200[t-20]`).*",
        "",
        "## 3. Short-Vol Crowding (VRP / Correlation / VIX COT)",
        "",
        f"**Current Crowding:** `{sv_status}`",
        "",
        "| Indicator | Latest Reading | 1D Chg | 1W Chg | 252D Pct / 52W Idx | Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
        f"| VRP (VIX - SPX 20D RV) | {fmt(latest['vrp_20d'], ' pts')} (RV {fmt(latest['spx_rv20'])}) | {fmt_chg(vrp_1d, '', 2)} | {fmt_chg(vrp_1w, '', 2)} | {fmt(latest['vrp_pct252'], '%', 1)} | {get_vrp_status(latest['vrp_20d'], latest['vrp_pct252'])} |",
        f"| Implied Correlation (COR1M) | {fmt(latest['cor1m'])} | {fmt_chg(cor1m_1d, '', 2)} | {fmt_chg(cor1m_1w, '', 2)} | {fmt(latest['cor1m_pct252'], '%', 1)} | {get_cor_status(latest['cor1m'], latest['cor1m_pct252'])} |",
        f"| Implied Correlation (COR3M) | {fmt(latest['cor3m'])} | {fmt_chg(cor3m_1d, '', 2)} | {fmt_chg(cor3m_1w, '', 2)} | {fmt(latest['cor3m_pct252'], '%', 1)} | {get_cor_status(latest['cor3m'], latest['cor3m_pct252'])} |",
        f"| CFTC VIX Futures COT (1170E1) | Net {fmt(latest['vix_cot_net'], '', 0)} | {fmt_chg(vcot_1d, ' pt', 1)} | {fmt_chg(vcot_1w, ' pt', 1)} | {fmt(latest['vix_cot_idx_52w'], '', 1)} | {get_vix_cot_status(latest['vix_cot_idx_52w'])} |",
        "",
        "*Sign convention for CFTC VIX COT: `Net = Long - Short` for Leveraged Funds. Heavily **negative** net positioning means crowded **short VIX futures**, which maps to a **low** 52W COT index (`<= 10` → `🔴 Crowded Short VIX`). Low `COR1M/COR3M` (`<= 15th %ile` or raw level `<= 15`) flags crowded dispersion / short-index-vol trades; `VRP <= 0` flags realized volatility exceeding implied.*",
        "",
        "## 4. Rolling 6-Month Charts",
        "",
        "![6-Month Dashboard](charts/dashboard_6m.png)",
        "",
        "![Cross-Asset Volatility & Credit Resonance](charts/cross_asset_resonance.png)",
        "",
        "![Short-Vol Crowding Panel](charts/short_vol_crowding.png)",
        "",
        "## 5. Last 5 Trading Days",
        "",
        "| Date | S&P 500 | VIX | VVIX | MOVE | FX Vol | VRP | COR1M | VW Total P/C | Panic | Resonance | HY OAS | 10Y TIPS |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for _, row in df_6m.tail(5).iloc[::-1].iterrows():
        res_txt = (
            f"{int(row['cross_asset_stress_count'])}/{int(row['cross_asset_available_legs'])}"
            if pd.notna(row["cross_asset_stress_count"]) and pd.notna(row["cross_asset_available_legs"])
            else "N/A"
        )
        lines.append(
            f"| {row['date'].strftime('%Y-%m-%d')} | {fmt(row['sp500'])} | {fmt(row['vix'])} | "
            f"{fmt(row['vvix'])} | {fmt(row['move'])} | {fmt(row['fx_vol'])} | "
            f"{fmt(row['vrp_20d'])} | {fmt(row['cor1m'])} | {fmt(row['vw_pc_ma5'])} | "
            f"{fmt(row['panic_score'])} | {res_txt} | {fmt(row['hy_oas'], '%')} | {fmt(row['tips_10y'], '%')} |"
        )

    with open("DASHBOARD.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    today = datetime.now(timezone.utc).date()
    fetch_start = (today - timedelta(days=550)).strftime("%Y-%m-%d")
    six_months_ago = pd.Timestamp(today - timedelta(days=183))
    ref_date = pd.Timestamp(today)

    print("1/9 Fetching S&P 500 & Volatility Indices (Yahoo + CBOE)...")
    df_mkt = fetch_market_and_vol(fetch_start)

    print("2/9 Fetching Cross-Asset Volatility (^MOVE, ^EVZ -> EURUSD=X fallback)...")
    df_move, df_fx, fx_source = fetch_cross_asset_vol(fetch_start, ref_date=ref_date)

    print("3/9 Fetching Implied Correlation (COR1M / COR3M)...")
    df_cor1m, df_cor3m = fetch_implied_correlation(fetch_start)

    print("4/9 Fetching Macro Data (HY OAS, 10Y TIPS)...")
    df_hy = fetch_fred_series("BAMLH0A0HYM2", "hy_oas", fetch_start)
    df_tips = fetch_fred_series("DFII10", "tips_10y", fetch_start)
    if df_tips.empty:
        print("    Falling back to US Treasury official CSV for 10Y TIPS...")
        df_tips = fetch_treasury_tips10()

    print("5/9 Fetching CFTC S&P 500 Futures Positioning...")
    df_cftc = fetch_cftc_sp500()

    print("6/9 Fetching CFTC VIX Futures COT (1170E1)...")
    df_vix_cot = fetch_cftc_vix_cot()

    print("7/9 Fetching CBOE Equity Put/Call Ratio (CPC)...")
    df_cpc = fetch_cboe_cpc()

    print("8/9 Fetching CBOE Total Put/Call Ratio (totalpc.csv)...")
    df_total_pc, total_pc_source = fetch_cboe_total_pc()

    print("9/9 Fetching AAII Retail Sentiment...")
    df_aaii = fetch_aaii_sentiment()

    # Merge onto S&P 500 trading calendar
    merged = normalize_dates(df_mkt)
    for sub in [df_move, df_fx, df_cor1m, df_cor3m, df_hy, df_tips, df_cftc, df_vix_cot, df_cpc, df_total_pc, df_aaii]:
        if not sub.empty:
            merged = pd.merge_asof(merged, normalize_dates(sub), on="date", direction="backward")
        else:
            for col in sub.columns:
                if col != "date":
                    merged[col] = np.nan

    if "fx_vol_source" not in merged.columns:
        merged["fx_vol_source"] = fx_source
    else:
        merged["fx_vol_source"] = merged["fx_vol_source"].fillna(fx_source)

    merged["total_pc_source"] = total_pc_source

    # Compute derived metrics on full ~550D history before 6M slice
    merged = compute_panic_score(merged)
    merged = compute_cross_asset_stress(merged)
    merged = compute_short_vol_crowding(merged)
    merged = compute_vol_weighted_total_pc(merged)

    # Compute 1D / 1W changes from each indicator's native series
    changes = {
        "sp500": calc_pct_changes(df_mkt, "sp500"),
        "hy_oas": calc_changes(df_hy, "hy_oas"),
        "tips_10y": calc_changes(df_tips, "tips_10y"),
        "cftc_am": calc_changes(df_cftc, "cftc_asset_mgr_cot52", is_weekly=True),
        "cftc_lev": calc_changes(df_cftc, "cftc_lev_fund_cot52", is_weekly=True),
        "aaii": calc_changes(df_aaii, "aaii_spread", is_weekly=True),
        "vix": calc_changes(df_mkt, "vix"),
        "vix_vix3m": calc_changes(df_mkt, "vix_vix3m"),
        "vvix": calc_changes(df_mkt, "vvix"),
        "skew": calc_changes(df_mkt, "skew"),
        "cpc_ma5": calc_changes(df_cpc, "cpc_ma5"),
        "vw_pc_ma5": calc_changes(merged, "vw_pc_ma5"),
        "panic_score": calc_changes(merged, "panic_score"),
        "move": calc_changes(df_move, "move"),
        "fx_vol": calc_changes(df_fx, "fx_vol"),
        "vrp_20d": calc_changes(merged, "vrp_20d"),
        "cor1m": calc_changes(df_cor1m, "cor1m"),
        "cor3m": calc_changes(df_cor3m, "cor3m"),
        "vix_cot_idx": calc_changes(df_vix_cot, "vix_cot_idx_52w", is_weekly=True),
    }

    df_6m = merged[merged["date"] >= six_months_ago].copy().reset_index(drop=True)
    df_6m.to_csv("data/market_indicators_6m.csv", index=False)

    print("Generating 6-month charts and English DASHBOARD.md...")
    plot_dashboard(df_6m)
    plot_cross_asset_chart(df_6m, fx_source=fx_source)
    plot_short_vol_chart(df_6m)
    generate_dashboard_md(df_6m, changes, fx_source=fx_source, total_pc_source=total_pc_source)
    print(f"Done! Exported {len(df_6m)} trading days.")


if __name__ == "__main__":
    main()
