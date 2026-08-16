"""Конфигурация агента и LLM.

Читает настройки из переменных окружения. Никаких заглушек — реальные значения
должны быть предоставлены пользователем.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class LLMSettings(BaseModel):
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: str = "gpt-4o-mini"
    max_tokens: int = 4096
    temperature: float = 0.0


class DriveSettings(BaseModel):
    """Реальные учётные данные сервисного аккаунта Google Drive.

    Укажите путь к JSON сервисного аккаунта через GOOGLE_APPLICATION_CREDENTIALS,
    либо вставьте содержимое в GOOGLE_SERVICE_ACCOUNT_JSON. Область: drive.file.
    """

    credentials_path: Optional[str] = None
    credentials_json: Optional[str] = None
    scopes: tuple[str, ...] = ("https://www.googleapis.com/auth/drive.file",)


class Config(BaseModel):
    llm: LLMSettings = Field(default_factory=LLMSettings)
    drive: DriveSettings = Field(default_factory=DriveSettings)
    workspace_root: Path = Field(default_factory=lambda: Path(os.getcwd()))
    max_steps: int = 20

    class Config:
        arbitrary_types_allowed = True


def load_config() -> Config:
    llm = LLMSettings(
        api_key=os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL") or os.getenv("LLM_BASE_URL"),
        model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4096")),
        temperature=float(os.getenv("LLM_TEMPERATURE", "0.0")),
    )
    drive = DriveSettings(
        credentials_path=os.getenv("GOOGLE_APPLICATION_CREDENTIALS"),
        credentials_json=os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON"),
    )
    return Config(llm=llm, drive=drive)


config = load_config()
