"""Точка входа CLI: запуск MegaAgent с пользовательским запросом.

Использование:
    python -m mega_agent --prompt "найди на Google Drive отчёт за май и сохрани summary"
    python -m mega_agent            # интерактивный ввод промпта
"""

from __future__ import annotations

import argparse
import asyncio

from mega_agent.agent.mega_agent import MegaAgent
from mega_agent.logger import logger


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="MegaAgent — автономный агент с Google Drive"
    )
    parser.add_argument("--prompt", type=str, required=False, help="Запрос для агента")
    args = parser.parse_args()

    prompt = args.prompt if args.prompt else input("Введите запрос: ")
    if not prompt.strip():
        logger.warning("Пустой запрос.")
        return

    agent = MegaAgent.create()
    try:
        logger.warning("Обработка запроса...")
        result = await agent.run(prompt)
        logger.info("Запрос обработан.")
        print("\n=== Результат ===")
        print(result)
    except KeyboardInterrupt:
        logger.warning("Прервано пользователем.")
    finally:
        await agent.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
