"""Тесты пакета mega_agent: регистрация инструментов, локальные инструменты,
защита учётных данных Google Drive."""

from __future__ import annotations

import asyncio
import os

import pytest


os.environ.setdefault("OPENAI_API_KEY", "sk-test-key-not-real")

from mega_agent.agent.mega_agent import MegaAgent
from mega_agent.tool.bash import Bash
from mega_agent.tool.file_operators import ReadFile, WriteFile
from mega_agent.tool.google_drive import DriveClient, DriveSearch
from mega_agent.tool.python_execute import PythonExecute


def test_agent_has_all_tools():
    agent = MegaAgent.create()
    names = {t.name for t in agent.available_tools.tools}
    expected = {
        "bash",
        "python_execute",
        "read_file",
        "write_file",
        "list_dir",
        "web_search",
        "ask_human",
        "drive_search",
        "drive_read",
        "drive_create",
        "drive_download",
        "drive_metadata",
        "drive_recent",
        "terminate",
    }
    assert expected.issubset(names), f"Не хватает: {expected - names}"
    assert len(agent.available_tools.to_params()) == 14


def test_drive_client_requires_credentials():
    DriveClient._service = None
    with pytest.raises(RuntimeError, match="учётные данные Google"):
        DriveClient.get()


def test_bash_tool():
    result = asyncio.run(Bash().execute(command="echo ok123"))
    assert "ok123" in str(result)


def test_python_execute():
    result = asyncio.run(PythonExecute().execute(code="result = 2 + 2"))
    assert "4" in str(result)


def test_file_roundtrip(tmp_path):
    p = tmp_path / "f.txt"
    asyncio.run(WriteFile().execute(path=str(p), content="привет"))
    r = asyncio.run(ReadFile().execute(path=str(p)))
    assert "привет" in str(r)


def test_drive_search_param_schema():
    t = DriveSearch()
    assert t.parameters["properties"]["query"]
    assert t.to_param()["function"]["name"] == "drive_search"


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
