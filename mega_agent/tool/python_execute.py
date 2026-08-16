"""Инструмент выполнения Python-кода.

Порт из app/tool/python_execute.py OpenManus.
"""

from __future__ import annotations

import io
from contextlib import redirect_stdout
from typing import Any

from mega_agent.tool.base import BaseTool, ToolResult


class PythonExecute(BaseTool):
    name: str = "python_execute"
    description: str = (
        "Выполнить произвольный Python-код и вернуть вывод stdout и результат."
    )
    parameters: dict = {
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "Python-код для выполнения."},
        },
        "required": ["code"],
    }

    async def execute(self, code: str) -> ToolResult:
        buffer = io.StringIO()
        globals_dict: dict[str, Any] = {"__name__": "__main__"}
        locals_dict: dict[str, Any] = {}
        try:
            with redirect_stdout(buffer):
                exec(code, globals_dict, locals_dict)  # noqa: S102
            output = buffer.getvalue().strip()
            result = locals_dict.get("result", None)
            if result is not None:
                output = f"{output}\nresult = {result}".strip()
            return ToolResult(output=output or "OK")
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка Python: {type(e).__name__}: {e}")
