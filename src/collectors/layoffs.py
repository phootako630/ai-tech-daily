from __future__ import annotations

import re

from src.models import LayoffItem
from src.collectors.news import clean_text, fetch_feed, is_relevant, trim_sentence


KNOWN_TECH_COMPANIES = [
    "Meta",
    "Google",
    "Microsoft",
    "Amazon",
    "Apple",
    "NVIDIA",
    "Intel",
    "Salesforce",
    "Oracle",
    "Tesla",
    "IBM",
    "Cisco",
    "Dell",
    "HP",
    "SAP",
    "Spotify",
    "TikTok",
    "ByteDance",
    "OpenAI",
    "Anthropic",
    "ClickUp",
    "Wix",
]


def collect_layoffs(config: dict) -> list[LayoffItem]:
    layoffs_config = config.get("layoffs", {})
    if not layoffs_config.get("enabled", True):
        return []

    rss_config = config.get("sources", {}).get("rss", {})
    feeds = rss_config.get("layoffs", [])
    timeout = int(rss_config.get("request_timeout_seconds", 15))
    keywords = layoffs_config.get("keywords", [])
    max_items = int(layoffs_config.get("max_items", 8))
    items: list[LayoffItem] = []
    seen_urls: set[str] = set()

    for feed in feeds:
        source_name = feed.get("name", "RSS")
        url = feed.get("url")
        if not url:
            continue

        parsed_feed = fetch_feed(url, timeout=timeout)
        if parsed_feed.get("bozo") and not parsed_feed.entries:
            continue

        for entry in parsed_feed.entries:
            item_url = entry.get("link", "")
            if not item_url or item_url in seen_urls:
                continue

            title = clean_text(entry.get("title", "Untitled"))
            summary = clean_text(entry.get("summary", entry.get("description", "")))
            if not is_relevant(title, summary, keywords):
                continue

            seen_urls.add(item_url)
            items.append(
                LayoffItem(
                    company=infer_company(title),
                    event=title,
                    scale=infer_scale(title, summary),
                    reason=source_name,
                    signal=infer_layoff_signal(title, summary),
                )
            )

            if len(items) >= max_items:
                return items

    return items or mock_layoffs()


def infer_company(title: str) -> str:
    for company in KNOWN_TECH_COMPANIES:
        if company.lower() in title.lower():
            return company

    separators = [" lays off ", " cuts ", " to cut ", " slashes ", " freezes ", " restructures "]
    lower_title = title.lower()
    for separator in separators:
        index = lower_title.find(separator)
        if index > 0:
            return title[:index].strip(" -:|")

    words = title.split()
    return " ".join(words[:3]) if words else "Unknown"


def infer_scale(title: str, summary: str) -> str:
    text = f"{title} {summary}"

    percent_match = re.search(r"\b\d+(?:\.\d+)?%\b", text)
    if percent_match:
        return percent_match.group(0)

    count_match = re.search(
        r"\b\d{2,3}(?:,\d{3})*\+?\s+(?:employees|workers|people|staff|roles|jobs)\b",
        text,
        flags=re.IGNORECASE,
    )
    if count_match:
        return count_match.group(0)

    shorthand_match = re.search(
        r"\b\d+(?:\.\d+)?k\s+(?:employees|workers|people|staff|roles|jobs)\b",
        text,
        flags=re.IGNORECASE,
    )
    if shorthand_match:
        return shorthand_match.group(0)

    return "TBD"


def infer_layoff_signal(title: str, summary: str) -> str:
    text = f"{title} {summary}".lower()
    base_summary = trim_sentence(summary or title, max_length=160)
    if "ai" in text or "automation" in text:
        return f"{base_summary} 信号: 关注 AI 自动化、岗位结构变化和 hiring mix。"
    if "restructur" in text:
        return f"{base_summary} 信号: 关注组织重组、成本控制和业务优先级变化。"
    if "hiring freeze" in text:
        return f"{base_summary} 信号: 关注招聘放缓和预算收紧。"
    return f"{base_summary} 信号: 关注成本控制、岗位需求变化和行业周期。"


def mock_layoffs() -> list[LayoffItem]:
    return [
        LayoffItem(
            company="Example Tech Co.",
            event="Mock restructuring item",
            scale="TBD",
            reason="等待接入真实 layoffs source",
            signal="先保留组织变化板块，后续用真实来源替换 mock 数据。",
        )
    ]
