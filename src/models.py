from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class NewsItem:
    title: str
    source: str
    url: str
    summary: str
    why_it_matters: str
    impact: str
    confidence: str = "reported"


@dataclass(frozen=True)
class GitHubProject:
    name: str
    url: str
    stars: int
    language: str
    summary: str
    why_it_matters: str
    learning_value: str
    suggested_action: str = "monitor"


@dataclass(frozen=True)
class MarketItem:
    symbol: str
    price: float
    change_percent: float
    volume: str
    relative_volume: float
    week_52_high: float
    week_52_low: float
    key_driver: str
    rsi: float
    ma20: float
    ma50: float
    ma200: float
    signal: str


@dataclass(frozen=True)
class EarningsItem:
    company: str
    symbol: str
    event: str
    date: str
    signal: str


@dataclass(frozen=True)
class LayoffItem:
    company: str
    event: str
    scale: str
    reason: str
    signal: str


@dataclass(frozen=True)
class ReportData:
    top_items: list[str] = field(default_factory=list)
    ai_news: list[NewsItem] = field(default_factory=list)
    tech_news: list[NewsItem] = field(default_factory=list)
    github_global: list[GitHubProject] = field(default_factory=list)
    github_focused: list[GitHubProject] = field(default_factory=list)
    markets: list[MarketItem] = field(default_factory=list)
    earnings: list[EarningsItem] = field(default_factory=list)
    layoffs: list[LayoffItem] = field(default_factory=list)
    learning_watchlist: list[str] = field(default_factory=list)
