"""LLM-клиент: реальный асинхронный клиент OpenAI с поддержкой вызова инструментов.

Порт из app/llm.py OpenManus, упрощённый до основных функций: ask_tool / ask.
"""

from __future__ import annotations

from typing import List, Optional

from openai import (
    APIError,
    AsyncOpenAI,
    AuthenticationError,
    OpenAIError,
    RateLimitError,
)
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)

from mega_agent.config import LLMSettings, config
from mega_agent.logger import logger
from mega_agent.schema import Message, ToolChoice


class LLM:
    def __init__(self, settings: Optional[LLMSettings] = None) -> None:
        self.settings = settings or config.llm
        self.client = AsyncOpenAI(
            api_key=self.settings.api_key,
            base_url=self.settings.base_url,
        )

    @retry(
        retry=retry_if_exception_type((APIError, RateLimitError)),
        stop=stop_after_attempt(3),
        wait=wait_random_exponential(multiplier=1, max=20),
    )
    async def ask_tool(
        self,
        messages: List[Message],
        system_msgs: Optional[List[Message]] = None,
        tools: Optional[list] = None,
        tool_choice: ToolChoice = ToolChoice.AUTO,
    ) -> Optional[object]:
        try:
            full_messages = (system_msgs or []) + messages
            response = await self.client.chat.completions.create(
                model=self.settings.model,
                messages=[m.to_dict() for m in full_messages],
                max_tokens=self.settings.max_tokens,
                temperature=self.settings.temperature,
                tools=tools,
                tool_choice=tool_choice.value,
            )
            return response.choices[0].message
        except AuthenticationError as e:
            logger.error(f"Ошибка аутентификации LLM: {e}")
            raise
        except OpenAIError as e:
            logger.error(f"Ошибка LLM: {e}")
            raise
        except Exception as e:  # noqa: BLE001
            logger.error(f"Неожиданная ошибка LLM: {e}")
            raise

    async def ask(
        self,
        messages: List[Message],
        system_msgs: Optional[List[Message]] = None,
    ) -> str:
        msg = await self.ask_tool(
            messages=messages,
            system_msgs=system_msgs,
            tools=None,
            tool_choice=ToolChoice.NONE,
        )
        return (msg.content if msg and msg.content else "") or ""
