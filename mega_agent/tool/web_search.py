"""Инструмент веб-поиска через DuckDuckGo (без ключа API).

Порт из app/tool/web_search.py OpenManus, упрощённый.
"""

from __future__ import annotations

from mega_agent.tool.base import BaseTool, ToolResult


class WebSearch(BaseTool):
    name: str = "web_search"
    description: str = (
        "Выполнить веб-поиск и вернуть результаты (заголовок, ссылка, фрагмент)."
    )
    parameters: dict = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Поисковый запрос."},
            "max_results": {
                "type": "integer",
                "description": "Максимум результатов (по умолчанию 5).",
            },
        },
        "required": ["query"],
    }

    async def execute(self, query: str, max_results: int = 5) -> ToolResult:
        try:
            from duckduckgo_search import DDGS  # type: ignore
        except Exception:  # noqa: BLE001
            return ToolResult(
                error="Библиотека duckduckgo_search не установлена. "
                "Установите: pip install duckduckgo_search"
            )
        try:
            results: list[str] = []
            with DDGS() as ddgs:
                for i, r in enumerate(ddgs.text(query, max_results=max_results)):
                    title = r.get("title", "")
                    href = r.get("href") or r.get("link", "")
                    body = r.get("body", "")
                    results.append(f"{i + 1}. {title}\n   {href}\n   {body}")
            return ToolResult(output="\n\n".join(results) or "Ничего не найдено")
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка поиска: {e}")
