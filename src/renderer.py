from __future__ import annotations

from datetime import date

from src.models import EarningsItem, GitHubProject, LayoffItem, MarketItem, NewsItem, ReportData


def render_report(data: ReportData, edition: str, config: dict) -> str:
    today = date.today().isoformat()
    edition_label = "Morning" if edition == "morning" else "Market Close"

    if edition == "market-close":
        sections = [
            "# AI-Tech Daily Brief\n",
            f"Date: {today}",
            f"Edition: {edition_label}",
            f"Timezone: {config.get('timezone', 'America/New_York')}\n",
            "## 1. 收盘重点\n",
            render_numbered(data.top_items),
            "## 2. Stocks & ETFs\n",
            f"> {config['markets']['disclaimer']}\n",
            "### Market Snapshot\n",
            render_market_snapshot(data.markets),
            "### Technical Signals\n",
            render_technical_signals(data.markets),
            "## 3. 财报 / 评级 / 催化事件\n",
            render_earnings(data.earnings),
            "## 4. 收盘复盘清单\n",
            render_bullets(data.learning_watchlist),
            "## 5. 总结判断\n",
            render_summary_judgment(edition),
        ]
        return "\n".join(sections).strip() + "\n"

    sections = [
        "# AI-Tech Daily Brief\n",
        f"Date: {today}",
        f"Edition: {edition_label}",
        f"Timezone: {config.get('timezone', 'America/New_York')}\n",
        "## 1. 今日最重要的 5 件事\n",
        render_numbered(data.top_items),
        "## 2. AI / Agent 动态\n",
        render_news_items(data.ai_news),
        "## 3. GitHub Trending\n",
        "### Global Trending\n",
        render_github_table(data.github_global, include_learning=False),
        "### AI / Agent / Python / TypeScript Focus\n",
        render_github_table(data.github_focused, include_learning=True),
        "## 4. 科技行业趋势\n",
        render_news_items(data.tech_news),
        "## 5. Stocks & ETFs\n",
        f"> {config['markets']['disclaimer']}\n",
        "### Market Snapshot\n",
        render_market_snapshot(data.markets),
        "### Technical Signals\n",
        render_technical_signals(data.markets),
        "## 6. 财报 / 评级 / 催化事件\n",
        render_earnings(data.earnings),
        "## 7. 科技裁员与组织变化\n",
        render_layoffs(data.layoffs),
        "## 8. 今日学习 / 关注清单\n",
        render_bullets(data.learning_watchlist),
        "## 9. 总结判断\n",
        render_summary_judgment(edition),
    ]

    return "\n".join(sections).strip() + "\n"


def render_numbered(items: list[str]) -> str:
    return "\n".join(f"{index}. {item}" for index, item in enumerate(items, start=1)) + "\n"


def render_bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items) + "\n"


def render_news_items(items: list[NewsItem]) -> str:
    blocks = []
    for item in items:
        blocks.append(
            "\n".join(
                [
                    f"### {item.title}",
                    "",
                    f"- 来源: [{item.source}]({item.url})",
                    f"- 摘要: {item.summary}",
                    f"- 为什么重要: {item.why_it_matters}",
                    f"- 影响方向: {item.impact}",
                    f"- 可信度: {item.confidence}",
                ]
            )
        )
    return "\n\n".join(blocks) + "\n"


def render_github_table(items: list[GitHubProject], include_learning: bool) -> str:
    if include_learning:
        rows = ["| Project | Stars | Language | Summary | Learning Value |", "|---|---:|---|---|---|"]
        rows.extend(
            f"| [{item.name}]({item.url}) | {item.stars} | {item.language} | {item.summary} | {item.learning_value} |"
            for item in items
        )
    else:
        rows = ["| Project | Stars | Language | Summary | Why It Matters |", "|---|---:|---|---|---|"]
        rows.extend(
            f"| [{item.name}]({item.url}) | {item.stars} | {item.language} | {item.summary} | {item.why_it_matters} |"
            for item in items
        )
    return "\n".join(rows) + "\n"


def render_market_snapshot(items: list[MarketItem]) -> str:
    rows = ["| Symbol | Price | Change | Volume | Rel Vol | Key Driver |", "|---|---:|---:|---:|---:|---|"]
    rows.extend(
        f"| {item.symbol} | {item.price:.2f} | {item.change_percent:.2f}% | {item.volume} | {item.relative_volume:.2f}x | {item.key_driver} |"
        for item in items
    )
    return "\n".join(rows) + "\n"


def render_technical_signals(items: list[MarketItem]) -> str:
    rows = [
        "| Symbol | RSI | MA20 | MA50 | MA200 | 52W Low | 52W High | Signal |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    rows.extend(
        f"| {item.symbol} | {item.rsi:.1f} | {item.ma20:.2f} | {item.ma50:.2f} | {item.ma200:.2f} | {item.week_52_low:.2f} | {item.week_52_high:.2f} | {item.signal} |"
        for item in items
    )
    return "\n".join(rows) + "\n"


def render_earnings(items: list[EarningsItem]) -> str:
    rows = ["| Company | Symbol | Event | Date | Signal |", "|---|---|---|---|---|"]
    rows.extend(f"| {item.company} | {item.symbol} | {item.event} | {item.date} | {item.signal} |" for item in items)
    return "\n".join(rows) + "\n"


def render_layoffs(items: list[LayoffItem]) -> str:
    rows = ["| Company | Event | Scale | Reason | Signal |", "|---|---|---:|---|---|"]
    rows.extend(
        f"| {item.company} | {item.event} | {item.scale} | {item.reason} | {item.signal} |"
        for item in items
    )
    return "\n".join(rows) + "\n"


def render_summary_judgment(edition: str) -> str:
    if edition == "market-close":
        return "\n".join(
            [
                "- 市场趋势: 收盘版重点看价格变化、相对成交量、RSI 和均线位置是否互相确认。",
                "- 事件风险: 财报、评级、guidance 和盘后新闻可能解释单日异动，适合第二天早报继续跟踪。",
                "- 风险信号: Earnings 和部分行情解释仍可能使用 fallback/mock 数据，后续需要接入更多真实来源并标注时间。",
            ]
        ) + "\n"

    return "\n".join(
        [
            "- 技术趋势: Agent eval、harness、coding agent 和 workflow automation 值得持续关注。",
            "- 行业趋势: AI infra 仍然连接 cloud、semiconductor、developer tools 和企业自动化。",
            "- 市场趋势: 早报应重点筛选 overnight 新闻、GitHub 项目和盘前观察。",
            "- 风险信号: Earnings、layoffs 和部分行业新闻仍可能使用 fallback/mock 数据，后续需要接入真实来源并标注时间。",
        ]
    ) + "\n"
