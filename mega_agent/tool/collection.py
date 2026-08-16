"""Коллекция инструментов агента.

Порт из app/tool/tool_collection.py OpenManus.
"""

from __future__ import annotations

from typing import Any, Dict, List

from mega_agent.tool.base import BaseTool, ToolFailure, ToolResult


class ToolCollection:
    def __init__(self, *tools: BaseTool):
        self.tools: tuple[BaseTool, ...] = tools
        self.tool_map: Dict[str, BaseTool] = {t.name: t for t in tools}

    def __iter__(self):
        return iter(self.tools)

    def to_params(self) -> List[Dict[str, Any]]:
        return [t.to_param() for t in self.tools]

    async def execute(
        self, *, name: str, tool_input: Dict[str, Any] | None = None
    ) -> ToolResult:
        tool = self.tool_map.get(name)
        if not tool:
            return ToolFailure(error=f"Инструмент {name} не найден")
        try:
            return await tool(**(tool_input or {}))
        except Exception as e:  # noqa: BLE001
            return ToolFailure(error=f"Ошибка выполнения {name}: {e}")

    def get_tool(self, name: str) -> BaseTool | None:
        return self.tool_map.get(name)

    def add_tool(self, tool: BaseTool) -> "ToolCollection":
        if tool.name in self.tool_map:
            return self
        self.tools += (tool,)
        self.tool_map[tool.name] = tool
        return self

    def add_tools(self, *tools: BaseTool) -> "ToolCollection":
        for t in tools:
            self.add_tool(t)
        return self
