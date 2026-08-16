"""ToolCallAgent: обработка вызовов инструментов LLM.

Порт из app/agent/toolcall.py OpenManus.
"""

from __future__ import annotations

import json
import uuid
from typing import List, Optional, Union

from pydantic import Field

from mega_agent.agent.react import ReActAgent
from mega_agent.exceptions import TokenLimitExceeded
from mega_agent.logger import logger
from mega_agent.schema import AgentState, Message, ToolCall, ToolChoice
from mega_agent.tool import ToolCollection


TOOL_CALL_REQUIRED = "Требуется вызов инструмента, но ни один не предоставлен"


class ToolCallAgent(ReActAgent):
    name: str = "mega_agent"
    description: str = "Агент, выполняющий вызовы инструментов."
    system_prompt: str = ""
    next_step_prompt: str = ""
    available_tools: ToolCollection = Field(default_factory=ToolCollection)
    tool_choices: ToolChoice = ToolChoice.AUTO
    special_tool_names: List[str] = Field(default_factory=list)
    tool_calls: List[ToolCall] = Field(default_factory=list)
    max_steps: int = 20
    max_observe: Optional[Union[int, bool]] = None

    async def think(self) -> bool:
        if self.next_step_prompt:
            self.memory.add_message(Message.user_message(self.next_step_prompt))
        try:
            response = await self.llm.ask_tool(
                messages=self.messages,
                system_msgs=(
                    [Message.system_message(self.system_prompt)]
                    if self.system_prompt
                    else None
                ),
                tools=self.available_tools.to_params(),
                tool_choice=self.tool_choices,
            )
        except Exception as e:
            if hasattr(e, "__cause__") and isinstance(e.__cause__, TokenLimitExceeded):
                logger.error(f"Превышен лимит токенов: {e.__cause__}")
                self.memory.add_message(
                    Message.assistant_message(
                        f"Достигнут лимит токенов, выполнение остановлено: {e.__cause__}"
                    )
                )
                self.state = AgentState.FINISHED
                return False
            raise

        self.tool_calls = tool_calls = (
            [ToolCall(**tc.model_dump()) for tc in response.tool_calls]
            if response and response.tool_calls
            else []
        )
        content = response.content if response and response.content else ""

        logger.info(f"✨ Мысли {self.name}: {content}")
        logger.info(f"🛠️ {self.name} выбрал {len(tool_calls) or 0} инструментов")

        if response is None:
            raise RuntimeError("Нет ответа от LLM")

        if self.tool_choices == ToolChoice.NONE:
            if tool_calls:
                logger.warning(
                    f"{self.name} пытался вызвать инструменты, когда они недоступны"
                )
            if content:
                self.memory.add_message(Message.assistant_message(content))
                return True
            return False

        assistant_msg = (
            Message.from_tool_calls(content=content, tool_calls=self.tool_calls)
            if self.tool_calls
            else Message.assistant_message(content)
        )
        self.memory.add_message(assistant_msg)

        if self.tool_choices == ToolChoice.REQUIRED and not self.tool_calls:
            return True
        if self.tool_choices == ToolChoice.AUTO and not self.tool_calls:
            return bool(content)
        return bool(self.tool_calls)

    async def act(self) -> str:
        if not self.tool_calls:
            if self.tool_choices == ToolChoice.REQUIRED:
                raise ValueError(TOOL_CALL_REQUIRED)
            return (
                self.messages[-1].content or "Нет содержимого или команд для выполнения"
            )

        results: list[str] = []
        for tc in self.tool_calls:
            tool_name = tc.function.name
            try:
                args = (
                    json.loads(tc.function.arguments) if tc.function.arguments else {}
                )
            except json.JSONDecodeError:
                args = {}

            result = await self.available_tools.execute(name=tool_name, tool_input=args)

            if self.max_observe and isinstance(self.max_observe, int):
                observed = str(result)[: self.max_observe]
            else:
                observed = str(result)

            logger.info(f"🔧 Инструмент {tool_name} выполнен")
            logger.info(f"📤 Результат: {observed}")

            self.memory.add_message(
                Message.tool_message(
                    content=str(result),
                    name=tool_name,
                    tool_call_id=tc.id or str(uuid.uuid4()),
                )
            )
            results.append(observed)

            if tool_name in self.special_tool_names:
                self.state = AgentState.FINISHED

        return "\n".join(results)
