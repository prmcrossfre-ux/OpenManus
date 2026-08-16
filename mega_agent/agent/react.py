"""ReAct-агент: разделяет обдумывание и действие.

Порт из app/agent/react.py OpenManus.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from pydantic import Field

from mega_agent.agent.base import BaseAgent
from mega_agent.llm import LLM
from mega_agent.schema import AgentState, Memory


class ReActAgent(BaseAgent, ABC):
    name: str
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    next_step_prompt: Optional[str] = None
    llm: Optional[LLM] = Field(default_factory=LLM)
    memory: Memory = Field(default_factory=Memory)
    state: AgentState = AgentState.IDLE
    max_steps: int = 20
    current_step: int = 0

    @abstractmethod
    async def think(self) -> bool:
        """Обработать текущее состояние и выбрать следующее действие."""

    @abstractmethod
    async def act(self) -> str:
        """Выполнить выбранное действие."""

    async def step(self) -> str:
        should_act = await self.think()
        if not should_act:
            return "Обдумывание завершено — действие не требуется"
        return await self.act()
