from __future__ import annotations

import re
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

from src.models import GitHubProject


GITHUB_BASE_URL = "https://github.com"
USER_AGENT = "ai-tech-daily/0.1 (+https://github.com/trending)"


def collect_global_trending(config: dict) -> list[GitHubProject]:
    github_config = config.get("github", {})
    if not github_config.get("global_trending", {}).get("enabled", True):
        return []

    since = github_config.get("global_trending", {}).get("since", "daily")
    max_projects = int(github_config.get("max_projects_per_section", 10))
    minimum_stars = int(github_config.get("minimum_stars", 0))

    projects = safe_fetch_trending_projects(since=since)
    projects = [project for project in projects if project.stars >= minimum_stars]
    return projects[:max_projects] or mock_global_trending()


def collect_focused_trending(config: dict) -> list[GitHubProject]:
    github_config = config.get("github", {})
    focused_config = github_config.get("focused_trending", {})
    if not focused_config.get("enabled", True):
        return []

    since = focused_config.get("since", "daily")
    max_projects = int(github_config.get("max_projects_per_section", 10))
    minimum_stars = int(github_config.get("minimum_stars", 0))
    languages = focused_config.get("languages", [])
    keywords = focused_config.get("keywords", [])
    use_search_api = bool(focused_config.get("use_search_api", False))

    projects: list[GitHubProject] = []
    seen: set[str] = set()

    for language in languages:
        for project in safe_fetch_trending_projects(language=language, since=since):
            if project.name not in seen and is_focused_project(project, keywords):
                seen.add(project.name)
                projects.append(project)

    if use_search_api:
        for keyword in keywords:
            for project in safe_search_repositories(keyword, per_page=5):
                if project.name not in seen and is_focused_project(project, keywords):
                    seen.add(project.name)
                    projects.append(project)

    projects = [project for project in projects if project.stars >= minimum_stars]
    projects.sort(key=lambda project: project.stars, reverse=True)
    return projects[:max_projects] or mock_focused_trending()


def fetch_trending_projects(language: str | None = None, since: str = "daily") -> list[GitHubProject]:
    path = f"/trending/{quote_plus(language)}" if language else "/trending"
    url = f"{GITHUB_BASE_URL}{path}"
    response = requests.get(
        url,
        params={"since": since},
        headers={"User-Agent": USER_AGENT},
        timeout=20,
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    articles = soup.select("article.Box-row")
    projects: list[GitHubProject] = []

    for article in articles:
        title_link = article.select_one("h2 a")
        if not title_link:
            continue

        repo_name = normalize_repo_name(title_link.get_text(" ", strip=True))
        repo_url = f"{GITHUB_BASE_URL}{title_link.get('href', '').strip()}"
        description_node = article.select_one("p")
        language_node = article.select_one("[itemprop='programmingLanguage']")
        stars_link = article.select_one("a[href$='/stargazers']")

        description = description_node.get_text(" ", strip=True) if description_node else ""
        project_language = language_node.get_text(" ", strip=True) if language_node else language or "Unknown"
        stars = parse_number(stars_link.get_text(strip=True) if stars_link else "0")

        projects.append(
            GitHubProject(
                name=repo_name,
                url=repo_url,
                stars=stars,
                language=project_language,
                summary=description or "GitHub Trending project.",
                why_it_matters=infer_why_it_matters(repo_name, description),
                learning_value=infer_learning_value(repo_name, description, project_language),
                suggested_action=infer_suggested_action(repo_name, description),
            )
        )

    return projects


def safe_fetch_trending_projects(language: str | None = None, since: str = "daily") -> list[GitHubProject]:
    try:
        return fetch_trending_projects(language=language, since=since)
    except requests.RequestException:
        return []


def search_repositories(keyword: str, per_page: int = 5) -> list[GitHubProject]:
    response = requests.get(
        "https://api.github.com/search/repositories",
        params={
            "q": f"{keyword} in:name,description,topics",
            "sort": "stars",
            "order": "desc",
            "per_page": per_page,
        },
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
        },
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()

    projects: list[GitHubProject] = []
    for item in payload.get("items", []):
        name = item.get("full_name", "unknown/unknown")
        description = item.get("description") or ""
        language = item.get("language") or "Unknown"
        projects.append(
            GitHubProject(
                name=name,
                url=item.get("html_url", f"{GITHUB_BASE_URL}/{name}"),
                stars=int(item.get("stargazers_count", 0)),
                language=language,
                summary=description or "GitHub repository matched by focused search.",
                why_it_matters=infer_why_it_matters(name, description),
                learning_value=infer_learning_value(name, description, language),
                suggested_action=infer_suggested_action(name, description),
            )
        )

    return projects


def safe_search_repositories(keyword: str, per_page: int = 5) -> list[GitHubProject]:
    try:
        return search_repositories(keyword, per_page=per_page)
    except requests.RequestException:
        return []


def is_focused_project(project: GitHubProject, keywords: list[str]) -> bool:
    haystack = f"{project.name} {project.summary} {project.why_it_matters}".lower()
    return any(keyword_matches(haystack, keyword) for keyword in keywords)


def keyword_matches(haystack: str, keyword: str) -> bool:
    normalized = keyword.lower().strip()
    if not normalized:
        return False
    if " " in normalized:
        return normalized in haystack
    if normalized == "agent":
        return bool(re.search(r"\b(agent|agents|agentic)\b", haystack))
    if normalized == "ai":
        return bool(re.search(rf"\b{re.escape(normalized)}\b", haystack))
    return bool(re.search(rf"\b{re.escape(normalized)}\b", haystack))


def normalize_repo_name(raw: str) -> str:
    return raw.replace(" ", "").replace("\n", "").strip("/")


def parse_number(raw: str) -> int:
    normalized = raw.replace(",", "").strip()
    if not normalized:
        return 0
    try:
        return int(normalized)
    except ValueError:
        return 0


def infer_why_it_matters(name: str, description: str) -> str:
    text = f"{name} {description}".lower()
    if keyword_matches(text, "agent") or keyword_matches(text, "mcp"):
        return "这个项目可能帮助理解 AI agent、tool use 或 MCP 生态的开发模式。"
    if keyword_matches(text, "llm") or keyword_matches(text, "rag"):
        return "这个项目可能反映 LLM 应用、RAG 或 AI 基础设施的实践趋势。"
    if keyword_matches(text, "devtools") or keyword_matches(text, "developer") or keyword_matches(text, "cli"):
        return "这个项目可能代表开发者工具链的新需求或新抽象。"
    if keyword_matches(text, "automation") or keyword_matches(text, "workflow"):
        return "这个项目可能体现自动化工作流和 agent orchestration 的方向。"
    return "这个项目出现在 GitHub 热门榜，值得观察其增长原因和开发者需求。"


def infer_learning_value(name: str, description: str, language: str) -> str:
    text = f"{name} {description}".lower()
    if keyword_matches(text, "eval") or keyword_matches(text, "harness") or keyword_matches(text, "benchmark"):
        return "适合学习 agent/LLM 评估、benchmark、任务集设计和回归测试。"
    if keyword_matches(text, "agent"):
        return "适合学习 agent 架构、工具调用、状态管理和任务执行。"
    if keyword_matches(text, "mcp"):
        return "适合学习 MCP server/client 设计和工具生态集成。"
    return f"适合观察 {language} 项目的工程结构、API 设计和文档表达。"


def infer_suggested_action(name: str, description: str) -> str:
    text = f"{name} {description}".lower()
    if (
        keyword_matches(text, "agent")
        or keyword_matches(text, "eval")
        or keyword_matches(text, "harness")
        or keyword_matches(text, "mcp")
    ):
        return "read"
    return "monitor"


def mock_global_trending() -> list[GitHubProject]:
    return [
        GitHubProject(
            name="example/global-devtool",
            url="https://github.com/example/global-devtool",
            stars=18400,
            language="TypeScript",
            summary="一个面向开发者工作流的示例热门项目。",
            why_it_matters="Global trending 可以帮助发现开发者社区正在关注的横向趋势。",
            learning_value="适合观察项目结构、文档表达和增长叙事。",
        )
    ]


def mock_focused_trending() -> list[GitHubProject]:
    return [
        GitHubProject(
            name="example/agent-eval-harness",
            url="https://github.com/example/agent-eval-harness",
            stars=6200,
            language="Python",
            summary="一个用于 agent 任务评估、回归测试和 benchmark 的示例项目。",
            why_it_matters="Agent harness 能帮助开发者判断 agent 是否真的变得更可靠。",
            learning_value="适合学习 eval design、task suite、scoring 和可重复实验。",
            suggested_action="monitor",
        ),
        GitHubProject(
            name="example/typescript-agent-starter",
            url="https://github.com/example/typescript-agent-starter",
            stars=9800,
            language="TypeScript",
            summary="一个 TypeScript AI agent 应用脚手架示例。",
            why_it_matters="TypeScript 生态正在吸收更多 agent 应用开发模式。",
            learning_value="适合学习 tool calling、state management 和 app integration。",
            suggested_action="read",
        ),
    ]
