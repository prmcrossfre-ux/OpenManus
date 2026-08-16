"""Инструменты остановки и запроса к пользователю.

Порт из app/tool/terminate.py и app/tool/ask_human.py OpenManus.
"""

from __future__ import annotations

from mega_agent.tool.base import BaseTool, ToolResult


class Terminate(BaseTool):
    name: str = "terminate"
    description: str = "Завершить выполнение задачи, когда результат достигнут или дальше двигаться некуда."
    parameters: dict = {
        "type": "object",
        "properties": {
            "status": {
                "type": "string",
                "description": "Финальный статус: success или failure.",
            },
        },
        "required": ["status"],
    }

    async def execute(self, status: str = "success") -> ToolResult:
        if status == "success":
            return ToolResult(output="Задача завершена успешно.")
        return ToolResult(error="Задача завершена с ошибкой.")


class AskHuman(BaseTool):
    name: str = "ask_human"
    description: str = "Запросить у человека дополнительную информацию или уточнение."
    parameters: dict = {
        "type": "object",
        "properties": {
            "question": {"type": "string", "description": "Вопрос человеку."},
        },
        "required": ["question"],
    }

    async def execute(self, question: str) -> ToolResult:
        print(f"\n[Агент спрашивает]: {question}")
        try:
            answer = input("> ")
        except EOFError:
            answer = ""
        return ToolResult(output=answer or "(нет ответа)")
