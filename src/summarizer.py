from __future__ import annotations

import json
import os
from typing import Any

import requests


OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"


def llm_enabled(config: dict) -> bool:
    llm_config = config.get("llm", {})
    return bool(llm_config.get("enabled", False) and os.getenv("OPENAI_API_KEY"))


def summarize_news_with_llm(
    config: dict,
    *,
    title: str,
    source: str,
    text: str,
    topic: str,
) -> dict[str, str] | None:
    if not llm_enabled(config):
        return None

    llm_config = config.get("llm", {})
    model = llm_config.get("model", "gpt-5-mini")
    timeout = int(llm_config.get("timeout_seconds", 30))
    max_chars = int(llm_config.get("max_input_chars", 3000))
    trimmed_text = text[:max_chars]

    prompt = {
        "task": "Summarize this technology news item for a Chinese AI/tech daily briefing.",
        "topic": topic,
        "title": title,
        "source": source,
        "text": trimmed_text,
        "output_schema": {
            "summary": "中文一句话摘要，保留必要英文术语",
            "why_it_matters": "中文说明为什么重要，偏技术学习/行业趋势/市场观察",
            "impact": "technical | product | business | market",
        },
    }

    try:
        response = requests.post(
            OPENAI_RESPONSES_URL,
            headers={
                "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "input": [
                    {
                        "role": "developer",
                        "content": "You produce concise Chinese JSON only. Do not include markdown.",
                    },
                    {
                        "role": "user",
                        "content": json.dumps(prompt, ensure_ascii=False),
                    },
                ],
                "text": {
                    "format": {
                        "type": "json_schema",
                        "name": "news_summary",
                        "schema": {
                            "type": "object",
                            "additionalProperties": False,
                            "properties": {
                                "summary": {"type": "string"},
                                "why_it_matters": {"type": "string"},
                                "impact": {
                                    "type": "string",
                                    "enum": ["technical", "product", "business", "market"],
                                },
                            },
                            "required": ["summary", "why_it_matters", "impact"],
                        },
                        "strict": True,
                    }
                },
            },
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
        output_text = extract_output_text(payload)
        parsed = json.loads(output_text)
    except (requests.RequestException, KeyError, ValueError, json.JSONDecodeError):
        return None

    if not isinstance(parsed, dict):
        return None

    return {
        "summary": str(parsed.get("summary", "")),
        "why_it_matters": str(parsed.get("why_it_matters", "")),
        "impact": str(parsed.get("impact", "")),
    }


def extract_output_text(payload: dict[str, Any]) -> str:
    if payload.get("output_text"):
        return str(payload["output_text"])

    chunks: list[str] = []
    for item in payload.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                chunks.append(str(content.get("text", "")))
    return "".join(chunks)

