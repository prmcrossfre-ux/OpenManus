"""Базовый агент: управление состоянием, память, пошаговый цикл.

Порт из app/agent/base.py OpenManus.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from mega_agent.llm import LLM
from mega_agent.logger import logger
from mega_agent.schema import AgentState, Memory, Message


class BaseAgent(BaseModel, ABC):
    name: str = Field(...)
    description: Optional[str] = Field(default=None)
    system_prompt: Optional[str] = Field(default=None)
    next_step_prompt: Optional[str] = Field(default=None)

    llm: LLM = Field(default_factory=LLM)
    memory: Memory = Field(default_factory=Memory)
    state: AgentState = Field(default=AgentState.IDLE)

    max_steps: int = 20
    current_step: int = Field(default=0)
    duplicate_threshold: int = 2

    class Config:
        arbitrary_types_allowed = True
        extra = "allow"

    @model_validator(mode="after")
    def _init_agent(self) -> "BaseAgent":
        if not isinstance(self.llm, LLM):
            self.llm = LLM()
        if not isinstance(self.memory, Memory):
            self.memory = Memory()
        return self

    @asynccontextmanager
    async def state_context(self, new_state: AgentState):
        if not isinstance(new_state, AgentState):
            raise ValueError(f"Недопустимое состояние: {new_state}")
        previous = self.state
        self.state = new_state
        try:
            yield
        except Exception:
            self.state = AgentState.ERROR
            raise
        finally:
            self.state = previous

    def update_memory(
        self,
        role: str,
        content: str,
        base64_image: Optional[str] = None,
        **kwargs,
    ) -> None:
        factories = {
            "user": lambda c, **k: Message.user_message(c, k.get("base64_image")),
            "system": Message.system_message,
            "assistant": lambda c, **k: Message.assistant_message(
                c, k.get("base64_image")
            ),
            "tool": lambda c, **k: Message.tool_message(
                c, k.get("name"), k.get("tool_call_id")
            ),
        }
        factory = factories.get(role)
        if factory is None:
            raise ValueError(f"Неподдерживаемая роль: {role}")
        kwargs = {"base64_image": base64_image, **(kwargs if role == "tool" else {})}
        self.memory.add_message(factory(content, **kwargs))

    async def run(self, request: Optional[str] = None) -> str:
        if request:
            self.update_memory("user", request)
        results: list[str] = []
        async with self.state_context(AgentState.RUNNING):
            while (
                self.current_step < self.max_steps and self.state != AgentState.FINISHED
            ):
                logger.info(f"Шаг {self.current_step + 1}/{self.max_steps}")
                result = await self.step()
                if self.is_stuck():
                    self.handle_stuck_state()
                results.append(result)
                self.current_step += 1
        return results[-1] if results else "Нет результатов"

    @abstractmethod
    async def step(self) -> str:
        """Выполнить один шаг: обдумать и действовать."""

    @property
    def messages(self) -> list[Message]:
        return self.memory.messages

    def is_stuck(self) -> bool:
        if len(self.messages) < 2 * self.duplicate_threshold:
            return False
        recent = self.messages[-self.duplicate_threshold :]
        return all(
            getattr(m, "tool_calls", None) == recent[0].tool_calls
            and getattr(m, "content", None) == recent[0].content
            for m in recent
        )

    def handle_stuck_state(self) -> None:
        logger.warning("Агент застрял. Принудительное завершение.")
        self.state = AgentState.FINISHED

    async def cleanup(self) -> None:
        pass
