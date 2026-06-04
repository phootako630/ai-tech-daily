from __future__ import annotations

import html
from datetime import date

from src.models import EarningsItem, GitHubProject, LayoffItem, MarketItem, NewsItem, ReportData
from src.renderer import render_summary_judgment


def render_html_report(data: ReportData, edition: str, config: dict) -> str:
    today = date.today().isoformat()
    edition_label = "Morning" if edition == "morning" else "Market Close"
    title = f"AI-Tech Daily Brief - {edition_label} - {today}"
    body = render_market_close_body(data, config) if edition == "market-close" else render_morning_body(data, config)

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f7f8fa;
      --panel: #ffffff;
      --text: #1f2933;
      --muted: #667085;
      --line: #d9dee7;
      --accent: #0f766e;
      --up: #057a55;
      --down: #c2410c;
      --flat: #475467;
      --chip: #eef6f5;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: Arial, "Microsoft YaHei", "PingFang SC", sans-serif;
      line-height: 1.55;
    }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .page {{ max-width: 1180px; margin: 0 auto; padding: 28px 18px 48px; }}
    header {{ border-bottom: 1px solid var(--line); padding-bottom: 18px; margin-bottom: 22px; }}
    h1 {{ font-size: 30px; margin: 0 0 8px; letter-spacing: 0; }}
    h2 {{ font-size: 22px; margin: 30px 0 12px; border-bottom: 1px solid var(--line); padding-bottom: 8px; }}
    h3 {{ font-size: 17px; margin: 18px 0 8px; }}
    .meta {{ color: var(--muted); display: flex; flex-wrap: wrap; gap: 10px; }}
    .pill {{ background: var(--chip); border: 1px solid #c8e6df; border-radius: 999px; padding: 2px 10px; }}
    .grid {{ display: grid; gap: 14px; }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
    }}
    .top-list {{ counter-reset: item; list-style: none; padding: 0; margin: 0; display: grid; gap: 10px; }}
    .top-list li {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px 14px;
    }}
    .item-meta {{ color: var(--muted); font-size: 13px; margin-top: 8px; }}
    .table-wrap {{ overflow-x: auto; background: var(--panel); border: 1px solid var(--line); border-radius: 8px; }}
    table {{ width: 100%; border-collapse: collapse; min-width: 760px; }}
    th, td {{ padding: 9px 10px; border-bottom: 1px solid var(--line); vertical-align: top; text-align: left; }}
    th {{ color: var(--muted); font-size: 13px; background: #fbfcfd; }}
    td.num, th.num {{ text-align: right; white-space: nowrap; }}
    .up {{ color: var(--up); font-weight: 700; }}
    .down {{ color: var(--down); font-weight: 700; }}
    .flat {{ color: var(--flat); font-weight: 700; }}
    .disclaimer {{ color: var(--muted); font-size: 13px; margin: 0 0 10px; }}
    ul.clean {{ margin: 0; padding-left: 20px; }}
    @media (max-width: 720px) {{
      .page {{ padding: 18px 12px 36px; }}
      h1 {{ font-size: 24px; }}
      h2 {{ font-size: 19px; }}
      .card {{ padding: 12px; }}
    }}
  </style>
</head>
<body>
  <main class="page">
    <header>
      <h1>AI-Tech Daily Brief</h1>
      <div class="meta">
        <span class="pill">{escape(today)}</span>
        <span class="pill">{escape(edition_label)}</span>
        <span class="pill">{escape(config.get("timezone", "America/New_York"))}</span>
      </div>
    </header>
    {body}
  </main>
</body>
</html>
"""


def render_market_close_body(data: ReportData, config: dict) -> str:
    return f"""
    <section id="top">
      <h2>1. 收盘重点</h2>
      {render_top_items(data.top_items)}
    </section>

    <section id="markets">
      <h2>2. Stocks &amp; ETFs</h2>
      <p class="disclaimer">{escape(config["markets"]["disclaimer"])}</p>
      <h3>Market Snapshot</h3>
      {render_market_snapshot(data.markets)}
      <h3>Technical Signals</h3>
      {render_technical_signals(data.markets)}
    </section>

    <section id="earnings">
      <h2>3. 财报 / 评级 / 催化事件</h2>
      {render_earnings(data.earnings)}
    </section>

    <section id="watchlist">
      <h2>4. 收盘复盘清单</h2>
      {render_bullets(data.learning_watchlist)}
    </section>

    <section id="summary">
      <h2>5. 总结判断</h2>
      {render_bullets(line.removeprefix("- ") for line in render_summary_judgment("market-close").strip().splitlines())}
    </section>
"""


def render_morning_body(data: ReportData, config: dict) -> str:
    return f"""
    <section id="top">
      <h2>1. 今日最重要的 5 件事</h2>
      {render_top_items(data.top_items)}
    </section>

    <section id="ai-agent">
      <h2>2. AI / Agent 动态</h2>
      {render_news_cards(data.ai_news)}
    </section>

    <section id="github">
      <h2>3. GitHub Trending</h2>
      <h3>Global Trending</h3>
      {render_github_table(data.github_global, include_learning=False)}
      <h3>AI / Agent / Python / TypeScript Focus</h3>
      {render_github_table(data.github_focused, include_learning=True)}
    </section>

    <section id="industry">
      <h2>4. 科技行业趋势</h2>
      {render_news_cards(data.tech_news)}
    </section>

    <section id="markets">
      <h2>5. Stocks &amp; ETFs</h2>
      <p class="disclaimer">{escape(config["markets"]["disclaimer"])}</p>
      <h3>Market Snapshot</h3>
      {render_market_snapshot(data.markets)}
      <h3>Technical Signals</h3>
      {render_technical_signals(data.markets)}
    </section>

    <section id="earnings">
      <h2>6. 财报 / 评级 / 催化事件</h2>
      {render_earnings(data.earnings)}
    </section>

    <section id="layoffs">
      <h2>7. 科技裁员与组织变化</h2>
      {render_layoffs(data.layoffs)}
    </section>

    <section id="watchlist">
      <h2>8. 今日学习 / 关注清单</h2>
      {render_bullets(data.learning_watchlist)}
    </section>

    <section id="summary">
      <h2>9. 总结判断</h2>
      {render_bullets(line.removeprefix("- ") for line in render_summary_judgment("morning").strip().splitlines())}
    </section>
"""


def escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def render_top_items(items: list[str]) -> str:
    rows = "\n".join(f"<li>{escape(item)}</li>" for item in items)
    return f'<ol class="top-list">{rows}</ol>'


def render_bullets(items) -> str:
    rows = "\n".join(f"<li>{escape(item)}</li>" for item in items)
    return f'<ul class="clean">{rows}</ul>'


def render_news_cards(items: list[NewsItem]) -> str:
    cards = []
    for item in items:
        cards.append(
            f"""<article class="card">
  <h3><a href="{escape(item.url)}">{escape(item.title)}</a></h3>
  <p>{escape(item.summary)}</p>
  <p><strong>为什么重要:</strong> {escape(item.why_it_matters)}</p>
  <div class="item-meta">来源: {escape(item.source)} · 影响方向: {escape(item.impact)} · 可信度: {escape(item.confidence)}</div>
</article>"""
        )
    return f'<div class="grid">{"".join(cards)}</div>'


def render_github_table(items: list[GitHubProject], include_learning: bool) -> str:
    final_header = "Learning Value" if include_learning else "Why It Matters"
    rows = []
    for item in items:
        final_value = item.learning_value if include_learning else item.why_it_matters
        rows.append(
            f"""<tr>
  <td><a href="{escape(item.url)}">{escape(item.name)}</a></td>
  <td class="num">{item.stars:,}</td>
  <td>{escape(item.language)}</td>
  <td>{escape(item.summary)}</td>
  <td>{escape(final_value)}</td>
</tr>"""
        )
    return f"""<div class="table-wrap"><table>
<thead><tr><th>Project</th><th class="num">Stars</th><th>Language</th><th>Summary</th><th>{final_header}</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
</table></div>"""


def render_market_snapshot(items: list[MarketItem]) -> str:
    rows = []
    for item in items:
        rows.append(
            f"""<tr>
  <td>{escape(item.symbol)}</td>
  <td class="num">{item.price:.2f}</td>
  <td class="num {change_class(item.change_percent)}">{item.change_percent:.2f}%</td>
  <td class="num">{escape(item.volume)}</td>
  <td class="num">{item.relative_volume:.2f}x</td>
  <td>{escape(item.key_driver)}</td>
</tr>"""
        )
    return f"""<div class="table-wrap"><table>
<thead><tr><th>Symbol</th><th class="num">Price</th><th class="num">Change</th><th class="num">Volume</th><th class="num">Rel Vol</th><th>Key Driver</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
</table></div>"""


def render_technical_signals(items: list[MarketItem]) -> str:
    rows = []
    for item in items:
        rows.append(
            f"""<tr>
  <td>{escape(item.symbol)}</td>
  <td class="num">{item.rsi:.1f}</td>
  <td class="num">{item.ma20:.2f}</td>
  <td class="num">{item.ma50:.2f}</td>
  <td class="num">{item.ma200:.2f}</td>
  <td class="num">{item.week_52_low:.2f}</td>
  <td class="num">{item.week_52_high:.2f}</td>
  <td>{escape(item.signal)}</td>
</tr>"""
        )
    return f"""<div class="table-wrap"><table>
<thead><tr><th>Symbol</th><th class="num">RSI</th><th class="num">MA20</th><th class="num">MA50</th><th class="num">MA200</th><th class="num">52W Low</th><th class="num">52W High</th><th>Signal</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
</table></div>"""


def render_earnings(items: list[EarningsItem]) -> str:
    rows = "".join(
        f"<tr><td>{escape(item.company)}</td><td>{escape(item.symbol)}</td><td>{escape(item.event)}</td><td>{escape(item.date)}</td><td>{escape(item.signal)}</td></tr>"
        for item in items
    )
    return f'<div class="table-wrap"><table><thead><tr><th>Company</th><th>Symbol</th><th>Event</th><th>Date</th><th>Signal</th></tr></thead><tbody>{rows}</tbody></table></div>'


def render_layoffs(items: list[LayoffItem]) -> str:
    rows = "".join(
        f"<tr><td>{escape(item.company)}</td><td>{escape(item.event)}</td><td>{escape(item.scale)}</td><td>{escape(item.reason)}</td><td>{escape(item.signal)}</td></tr>"
        for item in items
    )
    return f'<div class="table-wrap"><table><thead><tr><th>Company</th><th>Event</th><th>Scale</th><th>Reason</th><th>Signal</th></tr></thead><tbody>{rows}</tbody></table></div>'


def change_class(value: float) -> str:
    if value > 0:
        return "up"
    if value < 0:
        return "down"
    return "flat"
