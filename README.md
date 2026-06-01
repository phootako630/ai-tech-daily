# AI-Tech Daily

Local CLI MVP for generating Chinese Markdown and HTML briefings about AI agents, tech news, GitHub trending projects, tech stocks/ETFs, earnings, and layoffs.

## Quick Start

```bash
pip install -r requirements.txt
python -m src.main morning
python -m src.main market-close
```

Reports are written to:

```text
reports/YYYY-MM-DD-morning.md
reports/YYYY-MM-DD-morning.html
reports/YYYY-MM-DD-market-close.md
reports/YYYY-MM-DD-market-close.html
```

Markdown is kept as the source/archive format. HTML is the reader view with cleaner tables, layout, and market color highlighting.

Run through the PowerShell helper:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run_daily.ps1 -Edition morning
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run_daily.ps1 -Edition market-close
```

Logs are written to:

```text
logs/YYYY-MM-DD-HHMMSS-morning.log
logs/YYYY-MM-DD-HHMMSS-market-close.log
```

Old reports and logs are cleaned automatically according to `config/watchlist.yaml`:

```yaml
retention:
  enabled: true
  reports_days: 90
  logs_days: 30
```

Optional LLM summaries:

```powershell
$env:OPENAI_API_KEY="..."
# Then set llm.enabled: true in config/watchlist.yaml
python -m src.main morning
```

Optional Telegram delivery:

1. Create a bot with BotFather and copy the token.
2. Send one message to your bot from Telegram.
3. Get your chat id from:

```text
https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates
```

4. Set environment variables:

```powershell
$env:TELEGRAM_BOT_TOKEN="..."
$env:TELEGRAM_CHAT_ID="..."
```

5. Enable Telegram in `config/watchlist.yaml`:

```yaml
delivery:
  telegram:
    enabled: true
    prefer_format: html
```

When enabled, the generated report is sent as a Telegram document after the local files are written.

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
3. Render structured Chinese Markdown and HTML reports
4. Save it under `reports/`

## Next Data Sources

Recommended integration order:

1. Analyst rating changes
2. Better source-level deduplication
3. Email delivery

## Windows Task Scheduler

Create two scheduled tasks from PowerShell:

```powershell
$projectRoot = "C:\tmp\ai-tech-daily"
$script = Join-Path $projectRoot "scripts\run_daily.ps1"

$morningAction = New-ScheduledTaskAction `
  -Execute "powershell.exe" `
  -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$script`" -Edition morning" `
  -WorkingDirectory $projectRoot

$morningTrigger = New-ScheduledTaskTrigger -Daily -At 8:00am

Register-ScheduledTask `
  -TaskName "AI-Tech Daily Morning" `
  -Action $morningAction `
  -Trigger $morningTrigger `
  -Description "Generate the AI-Tech Daily morning Markdown brief." `
  -Force

$closeAction = New-ScheduledTaskAction `
  -Execute "powershell.exe" `
  -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$script`" -Edition market-close" `
  -WorkingDirectory $projectRoot

$closeTrigger = New-ScheduledTaskTrigger -Daily -At 5:00pm

Register-ScheduledTask `
  -TaskName "AI-Tech Daily Market Close" `
  -Action $closeAction `
  -Trigger $closeTrigger `
  -Description "Generate the AI-Tech Daily market-close Markdown brief." `
  -Force
```

Run a task manually:

```powershell
Start-ScheduledTask -TaskName "AI-Tech Daily Morning"
Start-ScheduledTask -TaskName "AI-Tech Daily Market Close"
```

Inspect task status:

```powershell
Get-ScheduledTask -TaskName "AI-Tech Daily Morning"
Get-ScheduledTask -TaskName "AI-Tech Daily Market Close"
```
