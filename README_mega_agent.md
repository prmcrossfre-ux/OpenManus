# MegaAgent — автономный агент с инструментами репозиториев и Google Drive

MegaAgent объединяет возможности всех репозиториев `prmcrossfre-ux` в одном
автономном Python-агенте с архитектурой, портированной из OpenManus
(`BaseAgent → ReActAgent → ToolCallAgent`), и реальной интеграцией Google Drive.

## Возможности

**Инструменты репозиториев:**
- `bash` — выполнение bash-команд (из OpenManus / deepseek-engineer)
- `python_execute` — выполнение произвольного Python-кода (из OpenManus)
- `read_file` / `write_file` / `list_dir` — файловые операции (из OpenManus)
- `web_search` — веб-поиск через DuckDuckGo без ключа API (из OpenManus)
- `ask_human` — запрос уточнения у человека (из coding-agent-template / agent-skills)
- `terminate` — завершение задачи

**Google Drive (реальная интеграция через сервисный аккаунт):**
- `drive_search` — поиск файлов по структурированному запросу
- `drive_read` — чтение содержимого (Google Docs/Sheets/Slides, PDF, текст)
- `drive_create` — создание файлов и папок (с текстом или пустых)
- `drive_download` — скачивание контента (base64)
- `drive_metadata` — метаданные файла
- `drive_recent` — список недавних файлов

## Установка

```bash
pip install openai google-api-python-client tenacity duckduckgo_search
```

## Настройка

Создайте сервисный аккаунт Google с доступом к Drive API и скачайте JSON-ключ.

```bash
# LLM (любой OpenAI-совместимый эндпоинт)
export OPENAI_API_KEY="sk-..."
# опционально:
export OPENAI_BASE_URL="https://api.openai.com/v1"
export LLM_MODEL="gpt-4o-mini"

# Google Drive — один из способов:
export GOOGLE_APPLICATION_CREDENTIALS="/путь/к/service-account.json"
# или содержимое JSON:
export GOOGLE_SERVICE_ACCOUNT_JSON='{ ... }'
```

## Запуск

```bash
python -m mega_agent --prompt "найди на Google Drive отчёт за май и сохрани summary"
python -m mega_agent            # интерактивный ввод
```

## Архитектура

```
mega_agent/
├── agent/
│   ├── base.py        # BaseAgent: состояние, память, цикл
│   ├── react.py       # ReActAgent: think + act
│   ├── toolcall.py    # ToolCallAgent: вызовы инструментов LLM
│   └── mega_agent.py  # MegaAgent: финальная конфигурация инструментов
├── tool/
│   ├── base.py            # BaseTool, ToolResult
│   ├── collection.py      # ToolCollection
│   ├── bash.py
│   ├── python_execute.py
│   ├── file_operators.py
│   ├── web_search.py
│   ├── control.py         # Terminate, AskHuman
│   └── google_drive.py    # 6 инструментов Drive
├── schema.py          # Message, Memory, ToolCall, AgentState
├── llm.py             # асинхронный клиент OpenAI с tool calling
├── config.py          # конфигурация из переменных окружения
├── prompts.py         # русские системные промпты
├── logger.py
└── cli.py             # точка входа CLI
```

## Тесты

```bash
python -m pytest tests/test_mega_agent.py -v
```
