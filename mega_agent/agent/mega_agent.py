"""MegaAgent — главный агент с инструментами репозиториев и Google Drive.

Объединяет возможности всех репозиториев prmcrossfre-ux: bash, python, файлы,
веб-поиск (из OpenManus/deepseek-engineer), управление пользователем (из
coding-agent-template/agent-skills), и полноценный Google Drive (реальная
интеграция через сервисный аккаунт).
"""

from __future__ import annotations

from pydantic import Field

from mega_agent.agent.toolcall import ToolCallAgent
from mega_agent.prompts import NEXT_STEP_PROMPT, SYSTEM_PROMPT
from mega_agent.tool import (
    AskHuman,
    Bash,
    DriveCreate,
    DriveDownload,
    DriveMetadata,
    DriveRead,
    DriveRecent,
    DriveSearch,
    ListDir,
    PythonExecute,
    ReadFile,
    Terminate,
    ToolCollection,
    WebSearch,
    WriteFile,
)


class MegaAgent(ToolCallAgent):
    """Универсальный агент с инструментами репозиториев и Google Drive."""

    name: str = "MegaAgent"
    description: str = (
        "Автономный агент: bash, python, файлы, веб-поиск и полный Google Drive."
    )
    system_prompt: str = SYSTEM_PROMPT
    next_step_prompt: str = NEXT_STEP_PROMPT
    max_observe: int = 10000
    max_steps: int = 20

    available_tools: ToolCollection = Field(
        default_factory=lambda: ToolCollection(
            Bash(),
            PythonExecute(),
            ReadFile(),
            WriteFile(),
            ListDir(),
            WebSearch(),
            AskHuman(),
            DriveSearch(),
            DriveRead(),
            DriveCreate(),
            DriveDownload(),
            DriveMetadata(),
            DriveRecent(),
            Terminate(),
        )
    )

    special_tool_names: list[str] = Field(default_factory=lambda: [Terminate().name])

    @classmethod
    def create(cls) -> "MegaAgent":
        return cls()

    async def cleanup(self) -> None:
        from mega_agent.tool.google_drive import DriveClient

        DriveClient._service = None
        await super().cleanup()
