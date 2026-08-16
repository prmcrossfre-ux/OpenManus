"""Инструменты файловых операций: чтение, запись, список.

Порт из app/tool/file_operators.py OpenManus.
"""

from __future__ import annotations

import os
from pathlib import Path

from mega_agent.tool.base import BaseTool, ToolResult


class ReadFile(BaseTool):
    name: str = "read_file"
    description: str = "Прочитать содержимое текстового файла."
    parameters: dict = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Путь к файлу."},
        },
        "required": ["path"],
    }

    async def execute(self, path: str) -> ToolResult:
        try:
            data = Path(path).read_text(encoding="utf-8")
            return ToolResult(output=data)
        except FileNotFoundError:
            return ToolResult(error=f"Файл не найден: {path}")
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка чтения: {e}")


class WriteFile(BaseTool):
    name: str = "write_file"
    description: str = "Записать текст в файл (перезапись)."
    parameters: dict = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Путь к файлу."},
            "content": {"type": "string", "description": "Содержимое для записи."},
        },
        "required": ["path", "content"],
    }

    async def execute(self, path: str, content: str) -> ToolResult:
        try:
            p = Path(path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
            return ToolResult(output=f"Записано {len(content)} байт в {path}")
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка записи: {e}")


class ListDir(BaseTool):
    name: str = "list_dir"
    description: str = "Получить список файлов и каталогов в директории."
    parameters: dict = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Путь к каталогу."},
        },
        "required": ["path"],
    }

    async def execute(self, path: str) -> ToolResult:
        try:
            entries = sorted(os.listdir(path))
            files = [e for e in entries if os.path.isfile(os.path.join(path, e))]
            dirs = [e + "/" for e in entries if os.path.isdir(os.path.join(path, e))]
            listing = "\n".join(dirs + files) or "(пусто)"
            return ToolResult(output=listing)
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка списка: {e}")
