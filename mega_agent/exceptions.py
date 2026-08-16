"""Исключения агента."""

from __future__ import annotations


class ToolError(Exception):
    """Ошибка выполнения инструмента."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
        self.message = message


class TokenLimitExceeded(Exception):
    """Превышен лимит токенов контекста."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
        self.message = message
