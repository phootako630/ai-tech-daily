from __future__ import annotations

import argparse
import warnings
from datetime import date
from pathlib import Path

from src.config import PROJECT_ROOT, load_config


VALID_EDITIONS = ("morning", "market-close")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate AI-Tech Daily Markdown reports.")
    parser.add_argument("edition", choices=VALID_EDITIONS, help="Report edition to generate.")
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Optional path to watchlist YAML config.",
    )
    return parser.parse_args()


def main() -> None:
    warnings.filterwarnings(
        "ignore",
        message="urllib3 .* doesn't match a supported version!",
    )

    from src.pipeline import build_report_data
    from src.renderer import render_report

    args = parse_args()
    config = load_config(args.config) if args.config else load_config()
    data = build_report_data(config, args.edition)
    markdown = render_report(data, args.edition, config)

    output_config = config["output"]
    output_dir = PROJECT_ROOT / output_config["directory"]
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = output_config["filename_pattern"].format(
        date=date.today().isoformat(),
        edition=args.edition,
    )
    output_path = output_dir / filename
    output_path.write_text(markdown, encoding="utf-8")

    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()
