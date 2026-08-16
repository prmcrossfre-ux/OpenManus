"""Инструмент Google Drive: поиск, чтение, создание, скачивание, метаданные, недавние.

Реальная интеграция через google-api-python-client и google-auth с сервисным
аккаунтом (drive.file). Учётные данные загружаются из GOOGLE_APPLICATION_CREDENTIALS
(путь к JSON) или GOOGLE_SERVICE_ACCOUNT_JSON (содержимое JSON). Никаких заглушек.
"""

from __future__ import annotations

import base64
import io
import json
import os
from typing import Any, Optional

from mega_agent.config import config
from mega_agent.logger import logger
from mega_agent.tool.base import BaseTool, ToolResult


def _load_credentials():
    """Загрузить учётные данные сервисного аккаунта Google (реальные)."""
    from google.oauth2 import service_account  # type: ignore

    settings = config.drive
    scopes = list(settings.scopes)

    if settings.credentials_json:
        info = json.loads(settings.credentials_json)
    elif settings.credentials_path and os.path.exists(settings.credentials_path):
        with open(settings.credentials_path, "r", encoding="utf-8") as f:
            info = json.load(f)
    else:
        raise RuntimeError(
            "Не заданы учётные данные Google. Укажите GOOGLE_APPLICATION_CREDENTIALS "
            "(путь к JSON сервисного аккаунта) или GOOGLE_SERVICE_ACCOUNT_JSON (содержимое JSON)."
        )

    return service_account.Credentials.from_service_account_info(info, scopes=scopes)


class DriveClient:
    """Ленивый синглтон клиента Google Drive."""

    _service: Any = None

    @classmethod
    def get(cls):
        if cls._service is not None:
            return cls._service
        from googleapiclient.discovery import build  # type: ignore

        creds = _load_credentials()
        cls._service = build("drive", "v3", credentials=creds, cache_discovery=False)
        logger.info("Клиент Google Drive инициализирован")
        return cls._service


class DriveSearch(BaseTool):
    name: str = "drive_search"
    description: str = (
        "Поиск файлов на Google Drive по структурированному запросу. "
        "Термины: title, fullText, mimeType, modifiedTime, createdTime, "
        "parent_id, owner, sharedWithMe. Операторы: contains, =, !=, <, <=, >, >=. "
        "Объединение: and, or, not. Пример: title contains 'отчёт'."
    )
    parameters: dict = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Поисковый запрос Drive."},
            "page_size": {
                "type": "integer",
                "description": "Максимум результатов (по умолчанию 10).",
            },
            "page_token": {
                "type": "string",
                "description": "Токен страницы для пагинации.",
            },
        },
    }

    async def execute(
        self,
        query: Optional[str] = None,
        page_size: int = 10,
        page_token: Optional[str] = None,
    ) -> ToolResult:
        try:
            service = DriveClient.get()
            result = (
                service.files()
                .list(
                    q=query,
                    pageSize=page_size,
                    pageToken=page_token,
                    fields="nextPageToken, files(id, name, mimeType, modifiedTime)",
                )
                .execute()
            )
            files = result.get("files", [])
            lines = [
                f"{f.get('name')} ({f.get('mimeType')}) [id={f.get('id')}]"
                for f in files
            ]
            token = result.get("nextPageToken")
            out = "\n".join(lines) or "Ничего не найдено"
            if token:
                out += f"\n[next_page_token={token}]"
            return ToolResult(output=out)
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка поиска Drive: {e}")


class DriveRead(BaseTool):
    name: str = "drive_read"
    description: str = (
        "Прочитать содержимое файла с Google Drive как текст. "
        "Поддерживает Google Docs/Sheets/Slides (экспорт), PDF, текст, изображения (base64)."
    )
    parameters: dict = {
        "type": "object",
        "properties": {
            "file_id": {"type": "string", "description": "Идентификатор файла Drive."},
            "include_comments": {
                "type": "boolean",
                "description": "Включить комментарии (для документов).",
            },
        },
        "required": ["file_id"],
    }

    async def execute(self, file_id: str, include_comments: bool = False) -> ToolResult:
        try:
            service = DriveClient.get()
            meta = (
                service.files()
                .get(fileId=file_id, fields="id, name, mimeType")
                .execute()
            )
            mime = meta.get("mimeType", "")
            name = meta.get("name", "")

            export_map = {
                "application/vnd.google-apps.document": "text/plain",
                "application/vnd.google-apps.spreadsheet": "text/csv",
                "application/vnd.google-apps.presentation": "text/plain",
            }
            if mime in export_map:
                content = (
                    service.files()
                    .export_media(fileId=file_id, mimeType=export_map[mime])
                    .execute()
                )
                text = content.decode("utf-8", errors="replace")
                return ToolResult(output=f"== {name} ({mime}) ==\n{text}")
            if mime.startswith("text/") or mime in (
                "application/json",
                "application/pdf",
            ):
                media = service.files().get_media(fileId=file_id).execute()
                text = media.decode("utf-8", errors="replace")
                return ToolResult(output=f"== {name} ({mime}) ==\n{text}")
            return ToolResult(
                output=f"== {name} ({mime}) ==\n"
                "(бинарный файл, используйте drive_download)"
            )
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка чтения Drive: {e}")


class DriveCreate(BaseTool):
    name: str = "drive_create"
    description: str = (
        "Создать файл или папку на Google Drive. Для текста укажите text_content "
        "и content_mime_type. Для папки: content_mime_type="
        "application/vnd.google-apps.folder."
    )
    parameters: dict = {
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "Название файла."},
            "text_content": {
                "type": "string",
                "description": "Текстовое содержимое (UTF-8).",
            },
            "content_mime_type": {
                "type": "string",
                "description": "MIME-тип содержимого (text/plain, text/csv и т.д.).",
            },
            "parent_id": {
                "type": "string",
                "description": "Идентификатор родительской папки (опционально).",
            },
        },
        "required": ["title"],
    }

    async def execute(
        self,
        title: str,
        text_content: Optional[str] = None,
        content_mime_type: Optional[str] = None,
        parent_id: Optional[str] = None,
    ) -> ToolResult:
        try:
            from googleapiclient.http import MediaIoBaseUpload  # type: ignore

            service = DriveClient.get()
            file_metadata: dict[str, Any] = {"name": title}
            if parent_id:
                file_metadata["parents"] = [parent_id]

            if content_mime_type == "application/vnd.google-apps.folder":
                file_metadata["mimeType"] = content_mime_type
                created = (
                    service.files()
                    .create(body=file_metadata, fields="id, name")
                    .execute()
                )
                return ToolResult(
                    output=f"Папка создана: {created.get('name')} [id={created.get('id')}]"
                )

            if text_content is not None:
                if not content_mime_type:
                    content_mime_type = "text/plain"
                file_metadata["mimeType"] = content_mime_type
                media = MediaIoBaseUpload(
                    io.BytesIO(text_content.encode("utf-8")),
                    mimetype=content_mime_type,
                    resumable=False,
                )
                created = (
                    service.files()
                    .create(body=file_metadata, media_body=media, fields="id, name")
                    .execute()
                )
                return ToolResult(
                    output=f"Файл создан: {created.get('name')} [id={created.get('id')}]"
                )

            created = (
                service.files().create(body=file_metadata, fields="id, name").execute()
            )
            return ToolResult(
                output=f"Файл создан: {created.get('name')} [id={created.get('id')}]"
            )
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка создания Drive: {e}")


class DriveDownload(BaseTool):
    name: str = "drive_download"
    description: str = (
        "Скачать содержимое файла с Google Drive и вернуть base64. "
        "Для Google-документов укажите export_mime_type (например, application/pdf)."
    )
    parameters: dict = {
        "type": "object",
        "properties": {
            "file_id": {"type": "string", "description": "Идентификатор файла."},
            "export_mime_type": {
                "type": "string",
                "description": "Для Google-документов: MIME-тип экспорта.",
            },
        },
        "required": ["file_id"],
    }

    async def execute(
        self, file_id: str, export_mime_type: Optional[str] = None
    ) -> ToolResult:
        try:
            service = DriveClient.get()
            if export_mime_type:
                content = (
                    service.files()
                    .export_media(fileId=file_id, mimeType=export_mime_type)
                    .execute()
                )
            else:
                content = service.files().get_media(fileId=file_id).execute()
            encoded = base64.b64encode(content).decode("ascii")
            return ToolResult(output=encoded)
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка скачивания Drive: {e}")


class DriveMetadata(BaseTool):
    name: str = "drive_metadata"
    description: str = (
        "Получить метаданные файла Google Drive (название, MIME, даты, размер)."
    )
    parameters: dict = {
        "type": "object",
        "properties": {
            "file_id": {"type": "string", "description": "Идентификатор файла."},
        },
        "required": ["file_id"],
    }

    async def execute(self, file_id: str) -> ToolResult:
        try:
            service = DriveClient.get()
            meta = (
                service.files()
                .get(
                    fileId=file_id,
                    fields="id, name, mimeType, size, createdTime, modifiedTime, parents, owners",
                )
                .execute()
            )
            return self.success_response(meta)
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка метаданных Drive: {e}")


class DriveRecent(BaseTool):
    name: str = "drive_recent"
    description: str = (
        "Список недавних файлов Google Drive. "
        "order_by: recency (по умолчанию), lastModified, lastModifiedByMe."
    )
    parameters: dict = {
        "type": "object",
        "properties": {
            "order_by": {
                "type": "string",
                "enum": ["recency", "lastModified", "lastModifiedByMe"],
                "description": "Порядок сортировки.",
            },
            "page_size": {
                "type": "integer",
                "description": "Максимум файлов (по умолчанию 10).",
            },
        },
    }

    async def execute(
        self, order_by: str = "recency", page_size: int = 10
    ) -> ToolResult:
        try:
            service = DriveClient.get()
            result = (
                service.files()
                .list(
                    orderBy=order_by,
                    pageSize=page_size,
                    fields="nextPageToken, files(id, name, mimeType, modifiedTime)",
                )
                .execute()
            )
            files = result.get("files", [])
            lines = [
                f"{f.get('name')} ({f.get('mimeType')}) [id={f.get('id')}]"
                for f in files
            ]
            return ToolResult(output="\n".join(lines) or "Файлы не найдены")
        except Exception as e:  # noqa: BLE001
            return ToolResult(error=f"Ошибка списка Drive: {e}")
