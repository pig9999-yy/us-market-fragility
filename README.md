# US Market Fragility Monitor

Tracks US market stress resilience and structural imbalances—measuring how fragile valuations are under high real yields, how fragile tail risk becomes when SKEW breaks above 150, and how fragile positioning gets when leveraged fund shorts are unusually light. It stays quiet in normal regimes and only flags asymmetric risk or reward at historical extremes.

This repository automatically fetches free, publicly available data every trading day to track **7 core macro, positioning, sentiment, and options volatility indicators** over a rolling **6-month** window, generating updated charts and a daily health check dashboard ([DASHBOARD.md](DASHBOARD.md)).

## Design Philosophy: Three-Layer Decision Funnel

Relying solely on lagging positioning or sentiment indicators often leads to catching falling knives during bear market rallies, while relying solely on options volatility can fail during slow, grinding sell-offs. This framework organizes all 7 indicators into three sequential layers to filter out market noise:

1. **Layer 1 (Macro Regime):** Determines whether a pullback is driven by high real yields compressing valuations or by credit stress and recession risk—guiding whether to treat dips as tactical bounces or longer-term buying opportunities.
2. **Layer 2 (Weekly Odds & Positioning):** Gauges institutional crowding, retail sentiment extremes, and dry powder. Only actionable at historical extremes (below the 10th or above the 90th percentile); ignored in neutral zones.
3. **Layer 3 (Daily Triggers):** Captures options tail-risk hedging and acute liquidity panic, used alongside price-action confirmation to time entries and risk management.

---

## Indicator Methodology & Monitoring Guide

### Layer 1: Macro & Credit Filters (Daily)

| Indicator | Source & Ticker | Calculation | Monitoring Focus & Thresholds |
| :--- | :--- | :--- | :--- |
| **1. US High Yield Credit Spread (HY OAS)** | FRED `BAMLH0A0HYM2` | Option-Adjusted Spread (%) between US high-yield corporate bonds and maturity-matched US Treasuries | **Tracks corporate default and recession risk (earnings/numerator side).**<br>• Above **4.5%–5.0%** and widening: Credit alert; beware of bear market dead-cat bounces.<br>• New equity lows without new spread highs: Bullish credit divergence signaling a durable bottom. |
| **2. 10-Year Real Yield (10Y TIPS)** | FRED `DFII10` | Market yield on 10-Year US Treasury Inflation-Protected Securities (%) | **Tracks risk-free real cost of capital and valuation pressure (discount rate/denominator side).**<br>• Rising channel above **2.5%**: Heavy valuation headwind for long-duration tech/growth equities.<br>• Topping out or breaking below its 20/50-day MA: Valuation pressure easing. |

### Layer 2: Institutional Positioning & Retail Sentiment (Weekly)

| Indicator | Source & Ticker | Calculation | Monitoring Focus & Thresholds |
| :--- | :--- | :--- | :--- |
| **3. CFTC S&P 500 Futures Positioning** | CFTC TFF Report `13874A` (Released Fridays) | Calculates net positions (`Long - Short`) for **Asset Managers** and **Leveraged Funds**, then computes the 52-week COT Index:<br>`(Current Net - 52W Low) / (52W High - 52W Low) × 100` | **Tracks institutional crowding and potential buying firepower.**<br>• **Above 90**: Extremely crowded longs or unusually light shorts; fragile to negative catalysts.<br>• **Below 10**: Washed-out positioning with ample dry powder; ripe for short squeezes or rebounds. |
| **4. AAII Investor Sentiment Survey** | AAII Weekly Survey (Released Thursdays) | `Bull-Bear Spread = Bullish (%) - Bearish (%)` | **Contrarian retail sentiment thermometer.**<br>• Bullish **> 50%** or Spread **> +25%**: Frothy/overheated sentiment.<br>• Bearish **> 50%** or Spread **< -20%**: Extreme pessimism; selling exhaustion nearing. |

### Layer 3: Options Volatility & Tail Risk (Daily)

| Indicator | Source & Ticker | Calculation | Monitoring Focus & Thresholds |
| :--- | :--- | :--- | :--- |
| **5. VIX / VIX3M Term Structure** | Yahoo Finance `^VIX` / `^VIX3M` | `30-Day Implied Volatility (VIX) ÷ 3-Month Implied Volatility (VIX3M)` | **Core daily panic and inflection-point gauge.**<br>• **Below 0.82**: Extreme complacency.<br>• **Above 1.00 (Inversion)**: Acute liquidity panic and forced de-risking.<br>• **Reverting back below 1.00 after inversion**: Key right-side confirmation window for short-term bottoms. |
| **6. CBOE SKEW Index** | Yahoo Finance `^SKEW` | Measures implied volatility premium of deep out-of-the-money (OTM) S&P 500 puts relative to OTM calls | **Detects "underwater currents" beneath calm surfaces.**<br>• Sustained **above 145–150** (especially while equities chop sideways and VIX stays muted): Institutions aggressively buying crash protection; near-term pullback warning.<br>• Dropping **below 115–120**: Tail-risk hedging demand washed out. |
| **7. CBOE Equity Put/Call Ratio (CPC)** | CBOE Official `equitypc.csv` | Single-stock put volume ÷ call volume, tracked via **5-day and 10-day moving averages** | **Cross-checks short-term options capitulation.**<br>• 5-day MA **below 0.55**: Excessive call chasing; fragile tape.<br>• 5-day MA **above 0.85–0.90**: Panic put buying at extremes; capitulation signal. |

---

## Quick Start & Deployment

1. Create a new GitHub repository (Public or Private) and upload or `git push` all project files to the `main` branch.
2. Navigate to **Settings → Actions → General → Workflow permissions**, select **Read and write permissions**, and click **Save** (required for GitHub Actions to commit daily updates).
3. Go to the **Actions** tab, select `Daily US Market Indicators Update`, and click **Run workflow** to trigger the initial 6-month backfill, chart generation, and `DASHBOARD.md` creation.
4. Going forward, the workflow runs automatically after US market close every weekday (`23:00 UTC`).

## Notes & Data Caveats

* **Scraping Resilience:** AAII and CBOE static data endpoints occasionally throttle cloud runner IPs. The script includes built-in fault tolerance—if a single source fails, the remaining indicators will still update normally and log a `[WARN]` message.
* **Frequency Alignment:** Weekly datasets (CFTC and AAII) are aligned to daily trading dates using backward fill (`merge_asof`) solely for unified charting and CSV output; filled values do not indicate new mid-week releases.\# US Market 7-Indicator Monitor（美股三层市场风险与拐点监控框架）



本项目通过免费公开数据源，每日自动更新过去 \*\*6 个月\*\*的美股 7 项核心宏观、机构仓位、散户情绪与期权波动率指标，并自动生成可视化走势图与每日体检看板（查看实时更新结果：\[DASHBOARD.md](DASHBOARD.md)）。



\## 设计理念：三层决策漏斗



单纯依赖滞后的仓位或情绪数据容易在熊市半山腰接飞刀，单纯依赖期权波动率则容易在慢熊阴跌中失效。本框架将 7 个指标划分为三层，按顺序过滤市场噪音：



1\. \*\*第一层（宏观定性）：\*\* 判断当下下跌是“高利率杀估值”还是“经济衰退/信用违约”，决定抄底时是做短线反抽还是拿中长线。

2\. \*\*第二层（周度赔率）：\*\* 衡量机构与散户的拥挤度及潜在买盘弹药，只在极端分位（低于 10% 或高于 90%）启用，中性区间忽略。

3\. \*\*第三层（日度扳机）：\*\* 捕捉期权市场的尾部防备与流动性恐慌高潮，配合价格右侧确认扣动扳机。



\---



\## 7 项指标计算方式与监控说明



\### 第一层：宏观与信用过滤器（日度）



| 指标 | 数据源与代码 | 计算方式 | 监控目标与预警阈值 |

| :--- | :--- | :--- | :--- |

| \*\*1. 高收益债信用利差 (HY OAS)\*\* | FRED `BAMLH0A0HYM2` | 美国高收益（垃圾）公司债收益率与同期限美债收益率的期权调整利差（%） | \*\*监控分子端（企业违约与衰退风险）。\*\*<br>• 超过 \*\*4.5%–5.0%\*\* 且持续走阔：信用警报，警惕熊市假反弹。<br>• 股市新低但利差不创新高：信用底背离，真底部放行信号。 |

| \*\*2. 10 年期实际利率 (10Y TIPS)\*\* | FRED `DFII10` | 10 年期美国通胀保值国债（TIPS）到期收益率（%） | \*\*监控分母端（无风险真实资金成本与估值压制）。\*\*<br>• 持续处于上升通道并高于 \*\*2.5%\*\*：对高估值科技股形成强烈压制。<br>• 见顶横盘或跌破 20/50 日均线：估值压制解除。 |



\### 第二层：机构仓位与散户情绪（周度）



| 指标 | 数据源与代码 | 计算方式 | 监控目标与预警阈值 |

| :--- | :--- | :--- | :--- |

| \*\*3. CFTC 标普 500 期货持仓\*\* | CFTC TFF 报告 `13874A`（每周五发布） | 分别计算\*\*资产管理机构（Asset Mgr）\*\*与\*\*杠杆基金（Lev Money）\*\*的净头寸（多头减空头），再计算 52 周 COT 指数：<br>`(当前净头寸 - 52周最低) / (52周最高 - 52周最低) × 100` | \*\*监控机构拥挤度与买盘弹药。\*\*<br>• \*\*高于 90\*\*：极度拥挤或空头极轻，市场脆弱，易遇利空回调。<br>• \*\*低于 10\*\*：仓位出清、潜在买盘弹药充裕，易触发逼空或反弹。 |

| \*\*4. AAII 投资者情绪调查\*\* | AAII 官方周报（每周四发布） | `多空差 (Spread) = 看多比例(%) - 看空比例(%)` | \*\*监控散户反向情绪温度计。\*\*<br>• 看多超 \*\*50%\*\* 或多空差高于 \*\*+25%\*\*：情绪过热。<br>• 看空超 \*\*50%\*\* 或多空差低于 \*\*-20%\*\*：极度恐慌，下跌动能接近枯竭。 |



\### 第三层：期权波动率与尾部风险（日度）



| 指标 | 数据源与代码 | 计算方式 | 监控目标与预警阈值 |

| :--- | :--- | :--- | :--- |

| \*\*5. VIX / VIX3M 期限结构\*\* | Yahoo Finance `^VIX` / `^VIX3M` | `30日隐含波动率 (VIX) ÷ 3个月隐含波动率 (VIX3M)` | \*\*最核心的日度恐慌拐点指标。\*\*<br>• 低于 \*\*0.82\*\*：市场极度自满。<br>• \*\*突破 1.00（倒挂）\*\*：进入流动性恐慌砸盘高潮。<br>• \*\*倒挂后回落至 1.00 以下\*\*：短线见底的核心右侧观察窗口。 |

| \*\*6. CBOE SKEW（偏度指数）\*\* | Yahoo Finance `^SKEW` | 衡量标普 500 深度虚值看跌期权相对虚值看涨期权的隐含波动率溢价 | \*\*监控“风平浪静下的水下暗流”。\*\*<br>• 持续高于 \*\*145–150\*\*（尤其当大盘横盘、VIX 温和时）：机构在抢购崩盘保护，短期回调前兆。<br>• 回落至 \*\*115–120 以下\*\*：尾部保护需求出清。 |

| \*\*7. CBOE 股票 Put/Call 比率 (CPC)\*\* | CBOE 官方 `equitypc.csv` | 个股看跌期权成交量 ÷ 看涨期权成交量，并计算 \*\*5 日与 10 日移动均线\*\* | \*\*交叉验证短期期权市场是否投降。\*\*<br>• 5 日均线低于 \*\*0.55\*\*：过度追涨 Call，筹码脆弱。<br>• 5 日均线高于 \*\*0.85–0.90\*\*：恐慌性抢购 Put 达到极值，筹码出清。 |



\---



\## 快速部署步骤



1\. 在 GitHub 新建一个仓库（Public 或 Private 均可），将本项目的全部文件上传或 `git push` 至 `main` 分支。

2\. 进入仓库 \*\*Settings → Actions → General → Workflow permissions\*\*，勾选 \*\*Read and write permissions\*\* 并保存（允许 Actions 自动提交每日更新的数据和图表）。

3\. 进入仓库顶部 \*\*Actions\*\* 标签页，选择 `Daily US Market Indicators Update`，点击 \*\*Run workflow\*\* 手动运行第一次，即可生成过去 6 个月的历史 CSV、走势图和 `DASHBOARD.md`。

4\. 之后每个美股交易日收盘后（UTC 23:00）会自动运行更新。



\## 注意事项与数据说明

\* \*\*反爬容错：\*\* AAII 官网与 CBOE 静态 CSV 偶尔会因站点策略限制云端 IP 访问；脚本已内置容错机制，单项拉取失败时不会中断其余指标更新，日志中会打印 `\[WARN]` 提示。

\* \*\*滞后对齐：\*\* 周度指标（CFTC、AAII）在合并进日度 CSV 时采用向前填充（`backward merge\_asof`），仅用于对齐交易日展示，不代表当日有新数据发布。
