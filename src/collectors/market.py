from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from statistics import mean
from typing import Any

import requests

from src.models import EarningsItem, MarketItem


YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
USER_AGENT = "ai-tech-daily/0.1"


def collect_markets(config: dict) -> list[MarketItem]:
    symbols = config["markets"]["stocks"] + config["markets"]["etfs"]
    items: list[MarketItem] = []
    max_workers = int(config.get("markets", {}).get("max_workers", 8))

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_by_symbol = {executor.submit(fetch_market_item, symbol): symbol for symbol in symbols}
        item_by_symbol: dict[str, MarketItem] = {}

        for future in as_completed(future_by_symbol):
            symbol = future_by_symbol[future]
            item = future.result()
            if item:
                item_by_symbol[symbol] = item

    items = [item_by_symbol[symbol] for symbol in symbols if symbol in item_by_symbol]

    return items or mock_markets(config)


def fetch_market_item(symbol: str) -> MarketItem | None:
    try:
        response = requests.get(
            YAHOO_CHART_URL.format(symbol=symbol),
            params={"range": "1y", "interval": "1d"},
            headers={"User-Agent": USER_AGENT},
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        result = payload["chart"]["result"][0]
        return parse_market_item(symbol, result)
    except (KeyError, IndexError, TypeError, ValueError, requests.RequestException):
        return None


def parse_market_item(symbol: str, result: dict[str, Any]) -> MarketItem | None:
    meta = result.get("meta", {})
    quote = result.get("indicators", {}).get("quote", [{}])[0]
    closes = compact_numbers(quote.get("close", []))
    volumes = compact_numbers(quote.get("volume", []))

    if len(closes) < 2:
        return None

    price = float(meta.get("regularMarketPrice") or closes[-1])
    previous_close = float(meta.get("regularMarketPreviousClose") or closes[-2])
    change_percent = ((price - previous_close) / previous_close) * 100 if previous_close else 0.0

    latest_volume = int(volumes[-1]) if volumes else int(meta.get("regularMarketVolume") or 0)
    avg_volume = mean(volumes[-20:]) if len(volumes) >= 20 else mean(volumes) if volumes else 0
    relative_volume = latest_volume / avg_volume if avg_volume else 0.0

    rsi = calculate_rsi(closes)
    ma20 = moving_average(closes, 20)
    ma50 = moving_average(closes, 50)
    ma200 = moving_average(closes, 200)
    week_52_high = max(closes)
    week_52_low = min(closes)

    return MarketItem(
        symbol=symbol,
        price=price,
        change_percent=change_percent,
        volume=format_large_number(latest_volume),
        relative_volume=relative_volume,
        week_52_high=week_52_high,
        week_52_low=week_52_low,
        key_driver=infer_market_driver(symbol, change_percent, relative_volume, rsi, ma20, ma50, ma200),
        rsi=rsi,
        ma20=ma20,
        ma50=ma50,
        ma200=ma200,
        signal=infer_technical_signal(price, rsi, ma20, ma50, ma200, week_52_high, week_52_low),
    )


def compact_numbers(values: list[Any]) -> list[float]:
    numbers: list[float] = []
    for value in values:
        if value is None:
            continue
        try:
            numbers.append(float(value))
        except (TypeError, ValueError):
            continue
    return numbers


def moving_average(values: list[float], window: int) -> float:
    if not values:
        return 0.0
    sample = values[-window:] if len(values) >= window else values
    return float(mean(sample))


def calculate_rsi(values: list[float], period: int = 14) -> float:
    if len(values) <= period:
        return 50.0

    changes = [values[index] - values[index - 1] for index in range(1, len(values))]
    recent = changes[-period:]
    gains = [change for change in recent if change > 0]
    losses = [-change for change in recent if change < 0]
    avg_gain = mean(gains) if gains else 0.0
    avg_loss = mean(losses) if losses else 0.0

    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def infer_market_driver(
    symbol: str,
    change_percent: float,
    relative_volume: float,
    rsi: float,
    ma20: float,
    ma50: float,
    ma200: float,
) -> str:
    direction = "上涨" if change_percent > 0 else "下跌" if change_percent < 0 else "基本持平"
    notes = [f"{symbol} 今日{direction} {change_percent:.2f}%"]

    if relative_volume >= 1.5:
        notes.append(f"成交量高于近 20 日均值 {relative_volume:.1f}x")
    if rsi >= 70:
        notes.append("RSI 偏热")
    elif rsi <= 30:
        notes.append("RSI 偏冷")
    if ma20 > ma50 > ma200:
        notes.append("均线结构偏强")
    elif ma20 < ma50 < ma200:
        notes.append("均线结构偏弱")

    return "；".join(notes)


def infer_technical_signal(
    price: float,
    rsi: float,
    ma20: float,
    ma50: float,
    ma200: float,
    week_52_high: float,
    week_52_low: float,
) -> str:
    if rsi >= 75 and price >= week_52_high * 0.97:
        return "extended near 52w high"
    if rsi <= 30 and price <= week_52_low * 1.10:
        return "oversold near 52w low"
    if price > ma20 > ma50 > ma200:
        return "bullish trend"
    if price < ma20 < ma50 < ma200:
        return "bearish trend"
    if price > ma200 and rsi < 70:
        return "constructive"
    if price < ma200:
        return "below long-term trend"
    return "neutral"


def format_large_number(value: int) -> str:
    if value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}B"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"{value / 1_000:.2f}K"
    return str(value)


def mock_markets(config: dict) -> list[MarketItem]:
    symbols = config["markets"]["stocks"][:5] + config["markets"]["etfs"][:2]
    return [
        MarketItem(
            symbol=symbol,
            price=100.0 + index * 12.5,
            change_percent=round((index - 2) * 0.7, 2),
            volume="mock",
            relative_volume=1.0,
            week_52_high=150.0 + index * 12.5,
            week_52_low=75.0 + index * 10.0,
            key_driver="等待接入真实 market data provider",
            rsi=50.0 + index,
            ma20=98.0 + index * 12.0,
            ma50=95.0 + index * 11.5,
            ma200=88.0 + index * 10.0,
            signal="neutral",
        )
        for index, symbol in enumerate(symbols)
    ]


def collect_earnings(config: dict) -> list[EarningsItem]:
    earnings_config = config.get("earnings", {})
    if not earnings_config.get("enabled", True):
        return []

    symbols = set(config.get("markets", {}).get("stocks", []))
    lookahead_days = int(earnings_config.get("lookahead_days", 14))
    lookback_days = int(earnings_config.get("lookback_days", 7))
    max_items = int(earnings_config.get("max_items", 12))
    today = date.today()
    dates = [
        today + timedelta(days=offset)
        for offset in range(-lookback_days, lookahead_days + 1)
    ]

    items: list[EarningsItem] = []
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = [executor.submit(fetch_nasdaq_earnings_for_date, target_date, symbols) for target_date in dates]
        for future in as_completed(futures):
            items.extend(future.result())

    items.sort(key=lambda item: item.date)
    return items[:max_items] or mock_earnings()


def fetch_nasdaq_earnings_for_date(target_date: date, symbols: set[str]) -> list[EarningsItem]:
    try:
        response = requests.get(
            "https://api.nasdaq.com/api/calendar/earnings",
            params={"date": target_date.isoformat()},
            headers={
                "Accept": "application/json",
                "User-Agent": "Mozilla/5.0 ai-tech-daily/0.1",
            },
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError):
        return []

    rows = payload.get("data", {}).get("rows") or []
    earnings: list[EarningsItem] = []

    for row in rows:
        symbol = str(row.get("symbol", "")).upper()
        if symbol not in symbols:
            continue

        company = row.get("name") or symbol
        report_time = format_report_time(row.get("time", ""))
        eps_forecast = row.get("epsForecast") or "N/A"
        last_year_eps = row.get("lastYearEPS") or "N/A"
        fiscal_quarter = row.get("fiscalQuarterEnding") or "N/A"

        earnings.append(
            EarningsItem(
                company=company,
                symbol=symbol,
                event=f"{report_time} earnings; EPS forecast {eps_forecast}",
                date=target_date.isoformat(),
                signal=(
                    f"Fiscal quarter {fiscal_quarter}; last-year EPS {last_year_eps}. "
                    "关注 revenue growth、margin、guidance、AI/capex/data center commentary。"
                ),
            )
        )

    return earnings


def format_report_time(raw: str) -> str:
    mapping = {
        "time-after-hours": "after-hours",
        "time-pre-market": "pre-market",
        "time-not-supplied": "time TBD",
    }
    return mapping.get(raw, raw or "time TBD")


def mock_earnings() -> list[EarningsItem]:
    return [
        EarningsItem(
            company="NVIDIA",
            symbol="NVDA",
            event="Upcoming earnings watch",
            date="TBD",
            signal="关注数据中心收入、AI GPU 供给、毛利率和 capex commentary。",
        )
    ]
