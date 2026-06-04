from __future__ import annotations

from src.collectors.github import collect_focused_trending, collect_global_trending
from src.collectors.layoffs import collect_layoffs
from src.collectors.market import collect_earnings, collect_markets
from src.collectors.news import collect_ai_news, collect_tech_news
from src.models import EarningsItem, MarketItem, ReportData


def build_report_data(config: dict, edition: str) -> ReportData:
    if edition == "market-close":
        markets = collect_markets(config)
        earnings = collect_earnings(config)
        return ReportData(
            top_items=[
                "收盘版聚焦科技股与 ETF 表现、财报日程、技术指标和异常成交信号。",
                summarize_market_snapshot(markets),
                summarize_earnings_snapshot(earnings),
            ],
            markets=markets,
            earnings=earnings,
            learning_watchlist=[
                "复盘涨跌幅、相对成交量和 RSI 是否由真实 catalyst 驱动。",
                "检查即将披露财报的 watchlist 公司，避免事件风险被忽略。",
            ],
        )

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
    hot_note = f"; RSI 偏热: {', '.join(hot[:5])}" if hot else ""

    return (
        f"Stocks & ETFs 已接入真实行情: 最强 {strongest.symbol} "
        f"{strongest.change_percent:.2f}%，最弱 {weakest.symbol} {weakest.change_percent:.2f}%{hot_note}。"
    )


def summarize_earnings_snapshot(earnings: list[EarningsItem]) -> str:
    if not earnings:
        return "近期 watchlist 财报/催化事件暂未抓到可用数据。"

    symbols = [item.symbol for item in earnings[:5]]
    return f"近期财报/催化事件关注: {', '.join(symbols)}。"
