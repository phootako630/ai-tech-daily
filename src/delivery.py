from __future__ import annotations

import os
from pathlib import Path

import requests


def deliver_reports(config: dict, edition: str, generated_files: list[Path]) -> list[str]:
    delivery_config = config.get("delivery", {})
    messages: list[str] = []

    telegram_config = delivery_config.get("telegram", {})
    if telegram_config.get("enabled", False):
        messages.extend(send_telegram_reports(telegram_config, edition, generated_files))

    return messages


def send_telegram_reports(config: dict, edition: str, generated_files: list[Path]) -> list[str]:
    token = os.getenv(config.get("bot_token_env", "TELEGRAM_BOT_TOKEN"))
    chat_id = os.getenv(config.get("chat_id_env", "TELEGRAM_CHAT_ID"))
    prefer_format = config.get("prefer_format", "html")
    timeout = int(config.get("timeout_seconds", 30))

    if not token or not chat_id:
        return ["Telegram delivery skipped: missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID."]

    selected_file = select_report_file(generated_files, prefer_format)
    if not selected_file:
        return [f"Telegram delivery skipped: no {prefer_format} report file generated."]

    caption = build_caption(edition, selected_file)
    url = f"https://api.telegram.org/bot{token}/sendDocument"

    try:
        with selected_file.open("rb") as file:
            response = requests.post(
                url,
                data={"chat_id": chat_id, "caption": caption},
                files={"document": (selected_file.name, file)},
                timeout=timeout,
            )
        response.raise_for_status()
    except requests.RequestException as exc:
        return [f"Telegram delivery failed: {exc}"]

    return [f"Telegram delivery sent: {selected_file.name}"]


def select_report_file(files: list[Path], prefer_format: str) -> Path | None:
    suffix = f".{prefer_format.lstrip('.')}"
    for file in files:
        if file.suffix == suffix:
            return file
    return files[0] if files else None


def build_caption(edition: str, file: Path) -> str:
    edition_label = "Morning" if edition == "morning" else "Market Close"
    return f"AI-Tech Daily {edition_label}: {file.name}"

