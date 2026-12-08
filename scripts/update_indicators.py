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


def fetch_fred_series(series_id: str, col_name: str, start_date: str) -> pd.DataFrame:
    """从 FRED 免费 CSV 接口拉取指定起始日期后的日度宏观数据（带重试与容错）"""
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start_date}"
    for attempt in range(1, 4):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=60)
            resp.raise_for_status()
            df = pd.read_csv(io.StringIO(resp.text))
            date_col = df.columns[0]
            df[date_col] = pd.to_datetime(df[date_col])
            df[col_name] = pd.to_numeric(df[series_id], errors="coerce")
            return df[[date_col, col_name]].rename(columns={date_col: "date"}).dropna()
        except Exception as exc:
            print(f"[WARN] FRED {series_id} 第 {attempt}/3 次拉取失败: {exc}")
            if attempt < 3:
                time.sleep(5 * attempt)
    print(f"[WARN] FRED {series_id} 连续失败，本次跳过该指标")
    return pd.DataFrame(columns=["date", col_name])


def fetch_yahoo_market(start_date: str) -> pd.DataFrame:
    """拉取标普500、VIX、VIX3M、SKEW 日度收盘价并计算期限结构比值"""
    tickers = ["^GSPC", "^VIX", "^VIX3M", "^SKEW"]
    raw = yf.download(tickers, start=start_date, progress=False, auto_adjust=False)

    if isinstance(raw.columns, pd.MultiIndex):
        close = raw["Close"].copy()
    else:
        close = raw.copy()

    close = close.rename(
        columns={
            "^GSPC": "sp500",
            "^VIX": "vix",
            "^VIX3M": "vix3m",
            "^SKEW": "skew",
        }
    )
    close.index = pd.to_datetime(close.index).tz_localize(None)
    close["vix_vix3m"] = close["vix"] / close["vix3m"]
    return close.reset_index().rename(columns={"Date": "date"})


def fetch_cftc_sp500() -> pd.DataFrame:
    """从 CFTC 官方 Socrata 开放接口拉取 E-mini 标普500 期货持仓（代码 13874A）"""
    url = "https://publicreporting.cftc.gov/resource/gpe5-46if.json"
    params = {
        "cftc_contract_market_code": "13874A",
        "$order": "report_date_as_yyyy_mm_dd DESC",
        "$limit": 120,  # 约2年周度数据，确保52周分位准确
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

    df = df.sort_values("date").reset_index(drop=True)
    df["cftc_asset_mgr_net"] = (
        df["asset_mgr_positions_long"] - df["asset_mgr_positions_short"]
    )
    df["cftc_lev_fund_net"] = (
        df["lev_money_positions_long"] - df["lev_money_positions_short"]
    )

    # 计算 52 周 COT 指数: (当前值 - 52周最低) / (52周最高 - 52周最低) * 100
    for src, dst in [
        ("cftc_asset_mgr_net", "cftc_asset_mgr_cot52"),
        ("cftc_lev_fund_net", "cftc_lev_fund_cot52"),
    ]:
        roll_min = df[src].rolling(52, min_periods=20).min()
        roll_max = df[src].rolling(52, min_periods=20).max()
        df[dst] = ((df[src] - roll_min) / (roll_max - roll_min) * 100).round(1)

    return df[
        [
            "date",
            "cftc_asset_mgr_net",
            "cftc_asset_mgr_cot52",
            "cftc_lev_fund_net",
            "cftc_lev_fund_cot52",
        ]
    ]


def fetch_cboe_cpc() -> pd.DataFrame:
    """拉取 CBOE 股票 Put/Call 比率（CPC）并计算 5 日/10 日均线"""
    url = "https://cdn.cboe.com/resources/options/volume_and_call_put_ratios/equitypc.csv"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        lines = resp.text.splitlines()
        header_idx = next(
            (i for i, line in enumerate(lines) if line.startswith("DATE")), 0
        )
        df = pd.read_csv(io.StringIO("\n".join(lines[header_idx:])))
        df["date"] = pd.to_datetime(df["DATE"], errors="coerce")
        df["cpc"] = pd.to_numeric(df["P/C Ratio"], errors="coerce")
        df = df[["date", "cpc"]].dropna().sort_values("date")
        df["cpc_ma5"] = df["cpc"].rolling(5).mean().round(3)
        df["cpc_ma10"] = df["cpc"].rolling(10).mean().round(3)
        return df
    except Exception as exc:
        print(f"[WARN] CBOE CPC 拉取失败（可能受站点限制）: {exc}")
        return pd.DataFrame(columns=["date", "cpc", "cpc_ma5", "cpc_ma10"])


def fetch_aaii_sentiment() -> pd.DataFrame:
    """拉取 AAII 散户情绪调查周度表格"""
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
            # 若源数据为小数（如 0.427），转为百分比
            if df[c].dropna().max() <= 1.5:
                df[c] = df[c] * 100
        df = df.dropna(subset=["date", "aaii_bull", "aaii_bear"]).sort_values("date")
        df["aaii_spread"] = (df["aaii_bull"] - df["aaii_bear"]).round(2)
        return df[["date", "aaii_bull", "aaii_bear", "aaii_spread"]]
    except Exception as exc:
        print(f"[WARN] AAII 情绪拉取失败（可能受反爬限制）: {exc}")
        return pd.DataFrame(columns=["date", "aaii_bull", "aaii_bear", "aaii_spread"])


def get_status(metric: str, val: float) -> str:
    """根据三层框架阈值生成状态灯"""
    if pd.isna(val):
        return "⚪ 暂无数据"
    if metric == "hy_oas":
        if val >= 5.0:
            return "🔴 信用警报"
        if val >= 4.5:
            return "🟠 偏高警戒"
        return "🟢 安全"
    if metric == "tips_10y":
        if val >= 2.5:
            return "🔴 高利率高压"
        if val >= 2.0:
            return "🟡 偏高承压"
        return "🟢 温和"
    if metric == "cot_am":
        if val >= 90:
            return "🔴 极度拥挤"
        if val <= 10:
            return "🟢 极低/弹药足"
        return "🟢 合理空间" if val < 40 else "⚪ 中性"
    if metric == "cot_lev":
        if val >= 90:
            return "🔴 空头极轻/脆弱"
        if val <= 10:
            return "🟢 空头拥挤/易逼空"
        return "⚪ 中性"
    if metric == "aaii_spread":
        if val >= 25:
            return "🔴 散户过热"
        if val <= -20:
            return "🟢 极度恐慌"
        return "⚪ 中性"
    if metric == "vix_vix3m":
        if val >= 1.0:
            return "🔴 恐慌倒挂"
        if val >= 0.95:
            return "🟠 逼近倒挂"
        if val <= 0.82:
            return "🟡 极度自满"
        return "🟢 正常"
    if metric == "skew":
        if val >= 150:
            return "🔴 尾部防备极高"
        if val >= 145:
            return "🟠 偏高警戒"
        if val <= 120:
            return "🟢 尾部风险出清"
        return "⚪ 正常"
    if metric == "cpc_ma5":
        if val >= 0.85:
            return "🟢 恐慌出清"
        if val <= 0.55:
            return "🟡 追涨过热"
        return "⚪ 正常"
    return "⚪"


def plot_dashboard(df_6m: pd.DataFrame) -> None:
    """绘制近 6 个月三层框架核心走势图"""
    fig, axes = plt.subplots(4, 1, figsize=(12, 13), sharex=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    # Panel 1: S&P 500 + VIX/VIX3M
    ax1 = axes[0]
    ax1.plot(df_6m["date"], df_6m["sp500"], color="#1f77b4", lw=1.8, label="S&P 500")
    ax1.set_ylabel("S&P 500", color="#1f77b4")
    ax1_r = ax1.twinx()
    ax1_r.plot(df_6m["date"], df_6m["vix_vix3m"], color="#d62728", lw=1.3, alpha=0.85, label="VIX/VIX3M")
    ax1_r.axhline(1.0, color="#d62728", ls="--", lw=1, alpha=0.6)
    ax1_r.set_ylabel("VIX / VIX3M", color="#d62728")
    ax1.set_title("US Market 7-Indicator Monitor (Last 6 Months)", fontsize=13, fontweight="bold")

    # Panel 2: Macro Filters (HY OAS & 10Y Real Yield)
    ax2 = axes[1]
    ax2.plot(df_6m["date"], df_6m["hy_oas"], color="#2ca02c", lw=1.6, label="HY OAS (%)")
    ax2.axhline(4.5, color="#2ca02c", ls="--", lw=1, alpha=0.5)
    ax2.set_ylabel("HY OAS (%)", color="#2ca02c")
    ax2_r = ax2.twinx()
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
    ax4.plot(df_6m["date"], df_6m["skew"], color="#e377c2", lw=1.5, label="CBOE SKEW")
    ax4.axhline(150, color="#e377c2", ls="--", lw=1, alpha=0.6)
    ax4.set_ylabel("SKEW", color="#e377c2")
    if df_6m["cpc_ma5"].notna().any():
        ax4_r = ax4.twinx()
        ax4_r.plot(df_6m["date"], df_6m["cpc_ma5"], color="#333333", lw=1.4, label="CPC 5D MA")
        ax4_r.axhline(0.85, color="green", ls=":", lw=1)
        ax4_r.axhline(0.55, color="orange", ls=":", lw=1)
        ax4_r.set_ylabel("CPC 5D MA", color="#333333")

    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.tight_layout()
    fig.savefig("charts/dashboard_6m.png", dpi=150)
    plt.close(fig)


def generate_dashboard_md(df_6m: pd.DataFrame) -> None:
    """生成每日 Markdown 看板"""
    latest = df_6m.iloc[-1]
    updated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    def fmt(val, suffix="", decimals=2):
        return "N/A" if pd.isna(val) else f"{val:.{decimals}f}{suffix}"

    lines = [
        "# 美股 7 指标三层监控看板（近 6 个月）",
        "",
        f"> 最后更新：`{updated_utc}` | 最新交易日：`{latest['date'].strftime('%Y-%m-%d')}` | 标普 500：`{fmt(latest['sp500'])}`",
        "",
        "## 一、最新指标状态快照",
        "",
        "| 层级 | 指标名称 | 最新读数 | 状态灯 |",
        "| :--- | :--- | :--- | :--- |",
        f"| 一层：宏观定性 | 高收益债利差 (HY OAS) | {fmt(latest['hy_oas'], '%')} | {get_status('hy_oas', latest['hy_oas'])} |",
        f"| 一层：宏观定性 | 10 年期实际利率 (10Y TIPS) | {fmt(latest['tips_10y'], '%')} | {get_status('tips_10y', latest['tips_10y'])} |",
        f"| 二层：周度赔率 | CFTC 资管机构 52 周分位 | {fmt(latest['cftc_asset_mgr_cot52'], '', 1)} (净头寸 {fmt(latest['cftc_asset_mgr_net'], '', 0)}) | {get_status('cot_am', latest['cftc_asset_mgr_cot52'])} |",
        f"| 二层：周度赔率 | CFTC 杠杆基金 52 周分位 | {fmt(latest['cftc_lev_fund_cot52'], '', 1)} (净头寸 {fmt(latest['cftc_lev_fund_net'], '', 0)}) | {get_status('cot_lev', latest['cftc_lev_fund_cot52'])} |",
        f"| 二层：周度赔率 | AAII 散户多空差 (Bull-Bear) | {fmt(latest['aaii_spread'], '%')} (多 {fmt(latest['aaii_bull'], '%', 1)} / 空 {fmt(latest['aaii_bear'], '%', 1)}) | {get_status('aaii_spread', latest['aaii_spread'])} |",
        f"| 三层：日度扳机 | VIX / VIX3M 期限结构 | {fmt(latest['vix_vix3m'], '', 3)} (VIX {fmt(latest['vix'])} / VIX3M {fmt(latest['vix3m'])}) | {get_status('vix_vix3m', latest['vix_vix3m'])} |",
        f"| 三层：日度扳机 | CBOE SKEW (偏度指数) | {fmt(latest['skew'])} | {get_status('skew', latest['skew'])} |",
        f"| 三层：日度扳机 | 股票 Put/Call 5 日均线 (CPC) | {fmt(latest['cpc_ma5'], '', 3)} (当日 {fmt(latest['cpc'], '', 2)}) | {get_status('cpc_ma5', latest['cpc_ma5'])} |",
        "",
        "## 二、近 6 个月核心走势图",
        "",
        "![6-Month Dashboard](charts/dashboard_6m.png)",
        "",
        "## 三、最近 5 个交易日明细",
        "",
        "| 日期 | 标普500 | VIX | VIX/VIX3M | SKEW | CPC | HY OAS | 10Y TIPS |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for _, row in df_6m.tail(5).iloc[::-1].iterrows():
        lines.append(
            f"| {row['date'].strftime('%Y-%m-%d')} | {fmt(row['sp500'])} | {fmt(row['vix'])} | "
            f"{fmt(row['vix_vix3m'], '', 3)} | {fmt(row['skew'])} | {fmt(row['cpc'], '', 2)} | "
            f"{fmt(row['hy_oas'], '%')} | {fmt(row['tips_10y'], '%')} |"
        )

    with open("DASHBOARD.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    today = datetime.now(timezone.utc).date()
    fetch_start = (today - timedelta(days=550)).strftime("%Y-%m-%d")
    six_months_ago = pd.Timestamp(today - timedelta(days=183))

    print("1/5 拉取 Yahoo Finance 行情 (SP500, VIX, VIX3M, SKEW)...")
    df_mkt = fetch_yahoo_market(fetch_start)

    print("2/5 拉取 FRED 宏观数据 (HY OAS, 10Y TIPS)...")
    df_hy = fetch_fred_series("BAMLH0A0HYM2", "hy_oas", fetch_start)
    df_tips = fetch_fred_series("DFII10", "tips_10y", fetch_start)

    print("3/5 拉取 CFTC 标普500期货持仓...")
    df_cftc = fetch_cftc_sp500()

    print("4/5 拉取 CBOE 股票 Put/Call 比率...")
    df_cpc = fetch_cboe_cpc()

    print("5/5 拉取 AAII 散户情绪调查...")
    df_aaii = fetch_aaii_sentiment()

    # 以美股交易日为主轴合并，统一日期精度避免 Pandas merge_asof 报错
    merged = df_mkt.sort_values("date").copy()
    merged["date"] = pd.to_datetime(merged["date"]).dt.tz_localize(None).astype("datetime64[ns]")

    for sub in [df_hy, df_tips, df_cftc, df_cpc, df_aaii]:
        if not sub.empty:
            sub = sub.sort_values("date").copy()
            sub["date"] = pd.to_datetime(sub["date"]).dt.tz_localize(None).astype("datetime64[ns]")
            merged = pd.merge_asof(
                merged, sub, on="date", direction="backward"
            )
        else:
            for col in sub.columns:
                if col != "date":
                    merged[col] = np.nan

    # 截取近 6 个月数据保存
    df_6m = merged[merged["date"] >= six_months_ago].copy().reset_index(drop=True)
    df_6m.to_csv("data/market_indicators_6m.csv", index=False)

    print("生成走势图与 Markdown 看板...")
    plot_dashboard(df_6m)
    generate_dashboard_md(df_6m)
    print(f"完成！共输出 {len(df_6m)} 个交易日数据。")


if __name__ == "__main__":
    main()
