"""Инструмент выполнения bash-команд.

Порт из app/tool/bash.py OpenManus.
"""

from __future__ import annotations

import asyncio
from typing import Optional

from mega_agent.tool.base import BaseTool, ToolResult


class Bash(BaseTool):
    name: str = "bash"
    description: str = "Выполнить bash-команду и вернуть stdout, stderr и код возврата."
    parameters: dict = {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "Bash-команда для выполнения.",
            },
            "timeout": {
                "type": "integer",
                "description": "Таймаут в секундах (по умолчанию 120).",
            },
        },
        "required": ["command"],
    }

    async def execute(self, command: str, timeout: Optional[int] = None) -> ToolResult:
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=timeout or 120
            )
            out = stdout.decode(errors="replace")
            err = stderr.decode(errors="replace")
            if proc.returncode != 0:
                return ToolResult(
                    output=out,
                    error=f"Код возврата {proc.returncode}\n{err}",
                )
            return ToolResult(output=out or err)
        except asyncio.TimeoutError:
            return ToolResult(error=f"Таймаут выполнения команды: {timeout or 120}с")
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка выполнения: {e}")
