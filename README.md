# AI-Tech Daily

Local CLI MVP for generating Chinese Markdown briefings about AI agents, tech news, GitHub trending projects, tech stocks/ETFs, earnings, and layoffs.

## Quick Start

```bash
pip install -r requirements.txt
python -m src.main morning
python -m src.main market-close
```

Reports are written to:

```text
reports/YYYY-MM-DD-morning.md
reports/YYYY-MM-DD-market-close.md
```

Optional LLM summaries:

```powershell
$env:OPENAI_API_KEY="..."
# Then set llm.enabled: true in config/watchlist.yaml
python -m src.main morning
```

## Current MVP

This first version uses mock collectors so the full pipeline can run before real APIs are connected.

The news collector supports RSS sources configured in `config/watchlist.yaml`. If RSS fetching fails or no relevant items are found, it falls back to mock items so report generation still works.

The GitHub collector supports real GitHub Trending scraping for global and focused sections. Focused trending checks configured languages and filters projects by AI/agent/LLM/MCP/harness-related keywords. GitHub Search API is available behind `github.focused_trending.use_search_api`, but it is disabled by default because unauthenticated requests are rate-limited quickly.

The market collector supports real Yahoo Finance chart data for configured stocks and ETFs. It calculates latest price, daily change percent, volume, relative volume, RSI, MA20, MA50, MA200, and 52-week high/low. If market fetching fails entirely, it falls back to mock rows so the report still renders.

The earnings collector supports Nasdaq earnings calendar scanning across the configured lookback/lookahead window. The layoffs collector supports RSS keyword filtering for layoffs, job cuts, restructuring, hiring freezes, and workforce reductions.

LLM summarization is optional. Set `llm.enabled: true` and provide `OPENAI_API_KEY` to rewrite RSS items into concise Chinese structured summaries. When it is disabled or an API call fails, the report uses deterministic fallback summaries.

Pipeline:

1. Read `config/watchlist.yaml`
2. Collect RSS news, GitHub Trending projects, market data, earnings calendar events, and layoff signals
3. Render a structured Chinese Markdown report
4. Save it under `reports/`

## Next Data Sources

Recommended integration order:

1. Analyst rating changes
2. Better source-level deduplication
3. Telegram and email delivery
