from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path


def cleanup_old_files(config: dict, project_root: Path) -> list[Path]:
    retention = config.get("retention", {})
    if not retention.get("enabled", True):
        return []

    removed: list[Path] = []
    report_days = int(retention.get("reports_days", 90))
    log_days = int(retention.get("logs_days", 30))

    output_dir = project_root / config.get("output", {}).get("directory", "reports")
    logs_dir = project_root / "logs"

    removed.extend(remove_older_than(output_dir, report_days, patterns=("*.md", "*.html")))
    removed.extend(remove_older_than(logs_dir, log_days, patterns=("*.log",)))

    return removed


def remove_older_than(directory: Path, days: int, patterns: tuple[str, ...]) -> list[Path]:
    if days <= 0 or not directory.exists():
        return []

    cutoff = datetime.now() - timedelta(days=days)
    removed: list[Path] = []

    for pattern in patterns:
        for path in directory.glob(pattern):
            if not path.is_file():
                continue

            modified_at = datetime.fromtimestamp(path.stat().st_mtime)
            if modified_at >= cutoff:
                continue

            path.unlink()
            removed.append(path)

    return removed

