from __future__ import annotations

from src.collectors.github import collect_focused_trending, collect_global_trending
from src.collectors.layoffs import collect_layoffs
from src.collectors.market import collect_earnings, collect_markets
from src.collectors.news import collect_ai_news, collect_tech_news
from src.models import MarketItem, ReportData


def build_report_data(config: dict, edition: str) -> ReportData:
    ai_news = collect_ai_news(config)
    tech_news = collect_tech_news(config)
    github_global = collect_global_trending(config)
    github_focused = collect_focused_trending(config)
    markets = collect_markets(config)
    earnings = collect_earnings(config)
    layoffs = collect_layoffs(config)

    top_items = [
        ai_news[0].summary,
        github_focused[0].summary,
        summarize_market_snapshot(markets),
        tech_news[0].summary,
        layoffs[0].signal,
    ]

    if edition == "market-close":
        top_items.insert(0, "收盘版会优先呈现科技股/ETF 表现、财报、评级和技术指标。")
        top_items = top_items[:5]

    learning_watchlist = [
        "研究 agent evaluation harness 如何定义任务、评分和回归测试。",
        "观察 TypeScript agent starter 项目的工具调用和状态管理模式。",
        "跟踪 AI infra 对 cloud、semiconductor 和 ETF 的影响链条。",
    ]

    return ReportData(
        top_items=top_items,
        ai_news=ai_news,
        tech_news=tech_news,
        github_global=github_global,
        github_focused=github_focused,
        markets=markets,
        earnings=earnings,
        layoffs=layoffs,
        learning_watchlist=learning_watchlist,
    )


def summarize_market_snapshot(markets: list[MarketItem]) -> str:
    if not markets:
        return "市场数据暂不可用，报告已保留 Stocks & ETFs 区块等待下一次抓取。"

    strongest = max(markets, key=lambda item: item.change_percent)
    weakest = min(markets, key=lambda item: item.change_percent)
    hot = [item.symbol for item in markets if item.rsi >= 70]
    hot_note = f"；RSI 偏热: {', '.join(hot[:5])}" if hot else ""

    return (
        f"Stocks & ETFs 已接入真实行情: 最强 {strongest.symbol} "
        f"{strongest.change_percent:.2f}%，最弱 {weakest.symbol} {weakest.change_percent:.2f}%{hot_note}。"
    )
