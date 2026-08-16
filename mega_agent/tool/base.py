"""Базовый класс инструментов и результатов выполнения.

Порт из app/tool/base.py OpenManus.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Union

from pydantic import BaseModel, Field


class ToolResult(BaseModel):
    output: Any = Field(default=None)
    error: Optional[str] = Field(default=None)
    base64_image: Optional[str] = Field(default=None)
    system: Optional[str] = Field(default=None)

    class Config:
        arbitrary_types_allowed = True

    def __bool__(self) -> bool:
        return any(getattr(self, f) for f in self.__fields__)

    def __add__(self, other: "ToolResult") -> "ToolResult":
        def combine(
            a: Optional[str], b: Optional[str], concat: bool = True
        ) -> Optional[str]:
            if a and b:
                if concat:
                    return a + b
                raise ValueError("Невозможно объединить результаты инструмента")
            return a or b

        return ToolResult(
            output=combine(self.output, other.output),
            error=combine(self.error, other.error),
            base64_image=combine(self.base64_image, other.base64_image, False),
            system=combine(self.system, other.system),
        )

    def __str__(self) -> str:
        return f"Ошибка: {self.error}" if self.error else self.output

    def replace(self, **kwargs) -> "ToolResult":
        return type(self)(**{**self.dict(), **kwargs})


class BaseTool(ABC, BaseModel):
    name: str
    description: str
    parameters: Optional[dict] = None

    class Config:
        arbitrary_types_allowed = True

    async def __call__(self, **kwargs: Any) -> Any:
        return await self.execute(**kwargs)

    @abstractmethod
    async def execute(self, **kwargs: Any) -> Any:
        """Выполнить инструмент с заданными параметрами."""

    def to_param(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def success_response(self, data: Union[Dict[str, Any], str]) -> ToolResult:
        text = (
            data
            if isinstance(data, str)
            else json.dumps(data, indent=2, ensure_ascii=False)
        )
        return ToolResult(output=text)

    def fail_response(self, msg: str) -> ToolResult:
        return ToolResult(error=msg)


class ToolFailure(ToolResult):
    pass
