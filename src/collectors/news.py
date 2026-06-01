from __future__ import annotations

import html
import re
from typing import Iterable

import feedparser
import requests

from src.models import NewsItem
from src.summarizer import summarize_news_with_llm


USER_AGENT = "ai-tech-daily/0.1"


def collect_ai_news(config: dict) -> list[NewsItem]:
    items = collect_rss_news(config, "ai_agent")
    return items or mock_ai_news(config)


def collect_tech_news(config: dict) -> list[NewsItem]:
    items = collect_rss_news(config, "tech_industry")
    return items or mock_tech_news()


def collect_rss_news(config: dict, topic: str) -> list[NewsItem]:
    rss_config = config.get("sources", {}).get("rss", {})
    feeds = rss_config.get(topic, [])
    max_items = int(rss_config.get("max_items_per_topic", 8))
    topic_keywords = config.get("news_topics", {}).get(topic, {}).get("keywords", [])
    company_keywords = config.get("news_topics", {}).get(topic, {}).get("companies", [])
    keywords = [*topic_keywords, *company_keywords]

    collected: list[NewsItem] = []
    seen_urls: set[str] = set()

    for feed in feeds:
        source_name = feed.get("name", "RSS")
        url = feed.get("url")
        if not url:
            continue

        parsed_feed = fetch_feed(url, timeout=int(rss_config.get("request_timeout_seconds", 15)))
        if parsed_feed.get("bozo") and not parsed_feed.entries:
            continue

        for entry in parsed_feed.entries:
            item_url = entry.get("link", "")
            if not item_url or item_url in seen_urls:
                continue

            title = clean_text(entry.get("title", "Untitled"))
            raw_summary = clean_text(entry.get("summary", entry.get("description", "")))

            if not is_relevant(title, raw_summary, keywords):
                continue

            llm_summary = summarize_news_with_llm(
                config,
                title=title,
                source=source_name,
                text=raw_summary,
                topic=topic,
            )
            summary = llm_summary["summary"] if llm_summary else summarize_rss_entry(title, raw_summary)
            why_it_matters = (
                llm_summary["why_it_matters"]
                if llm_summary
                else infer_why_it_matters(topic, title, raw_summary)
            )
            impact = llm_summary["impact"] if llm_summary else infer_impact(topic, title, raw_summary)

            seen_urls.add(item_url)
            collected.append(
                NewsItem(
                    title=title,
                    source=source_name,
                    url=item_url,
                    summary=summary,
                    why_it_matters=why_it_matters,
                    impact=impact,
                    confidence="reported",
                )
            )

            if len(collected) >= max_items:
                return collected

    return collected


def fetch_feed(url: str, timeout: int = 15):
    try:
        response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
        response.raise_for_status()
        return feedparser.parse(response.content)
    except requests.RequestException:
        return feedparser.parse("")


def is_relevant(title: str, summary: str, keywords: Iterable[str]) -> bool:
    if not keywords:
        return True

    haystack = f"{title} {summary}".lower()
    return any(keyword.lower() in haystack for keyword in keywords)


def clean_text(value: str) -> str:
    without_tags = re.sub(r"<[^>]+>", " ", value)
    decoded = html.unescape(without_tags)
    return " ".join(decoded.replace("\n", " ").split())


def summarize_rss_entry(title: str, summary: str) -> str:
    if summary:
        return trim_sentence(summary, max_length=180)
    return f"RSS item: {title}"


def trim_sentence(value: str, max_length: int) -> str:
    if len(value) <= max_length:
        return value
    return value[: max_length - 1].rstrip() + "..."


def infer_why_it_matters(topic: str, title: str, summary: str) -> str:
    text = f"{title} {summary}".lower()

    if "agent" in text or "workflow" in text or "automation" in text:
        return "这可能影响 AI agent 的产品形态、开发工作流或自动化能力。"
    if "github" in text or "open source" in text:
        return "这可能代表开发者社区正在形成的新工具或学习方向。"
    if "chip" in text or "nvidia" in text or "semiconductor" in text:
        return "这连接 AI 基础设施、芯片供给和科技股市场叙事。"
    if topic == "tech_industry":
        return "这可能反映科技行业的产品、监管、商业模式或基础设施变化。"
    return "这可能影响 AI 技术学习、行业趋势或相关市场观察。"


def infer_impact(topic: str, title: str, summary: str) -> str:
    text = f"{title} {summary}".lower()

    if any(word in text for word in ["earnings", "revenue", "guidance", "stock", "shares"]):
        return "market"
    if any(word in text for word in ["launch", "product", "app", "platform"]):
        return "product"
    if any(word in text for word in ["model", "benchmark", "agent", "developer", "api", "open source"]):
        return "technical"
    if topic == "tech_industry":
        return "business"
    return "technical"


def mock_ai_news(config: dict) -> list[NewsItem]:
    keywords = config["news_topics"]["ai_agent"]["keywords"]
    return [
        NewsItem(
            title="AI Agent evaluation harness becomes a recurring developer theme",
            source="Mock Source",
            url="https://example.com/ai-agent-eval-harness",
            summary=f"围绕 {keywords[0]}、{keywords[-1]} 的测试与评估工具正在成为 agent 开发流程的一部分。",
            why_it_matters="Agent 从 demo 走向生产时，评估、回归测试和任务成功率会变成核心基础设施。",
            impact="technical",
            confidence="reported",
        ),
        NewsItem(
            title="Coding agents continue moving from autocomplete to task execution",
            source="Mock Source",
            url="https://example.com/coding-agents",
            summary="AI 编程工具正在从代码补全走向多步骤任务执行、代码审查和自动修复。",
            why_it_matters="这会改变开发者工作流，也会推动 repo-level context、sandbox 和评估工具需求。",
            impact="product",
            confidence="reported",
        ),
    ]


def mock_tech_news() -> list[NewsItem]:
    return [
        NewsItem(
            title="Cloud and semiconductor demand remains tied to AI infrastructure",
            source="Mock Source",
            url="https://example.com/ai-infra-demand",
            summary="云厂商和芯片公司继续围绕 AI 训练、推理和数据中心扩容展开竞争。",
            why_it_matters="AI infra 是技术趋势和市场趋势的交叉点，值得持续追踪。",
            impact="business",
            confidence="reported",
        )
    ]
