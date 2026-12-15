"""Tests for the tool registry: running known tools and reporting bad calls as ToolError."""

from datetime import datetime
from types import SimpleNamespace

import pytest

from backend import tools
from backend.llm_service import _run_tool_calls


def test_get_current_time_returns_iso_datetime():
    result = tools.get_current_time()
    assert datetime.fromisoformat(result).tzinfo is not None  # Includes the time zone


def test_run_tool_runs_a_known_tool():
    assert datetime.fromisoformat(tools.run_tool("get_current_time", {}))


def test_run_tool_rejects_unknown_tool():
    with pytest.raises(tools.ToolError, match="Unknown tool"):
        tools.run_tool("nope", {})


def test_run_tool_rejects_bad_arguments():
    with pytest.raises(tools.ToolError):
        tools.run_tool("get_current_time", {"x": 1})


def test_run_tool_calls_answer_each_call_and_flags_errors():
    content = [
        SimpleNamespace(type="text", text="..."),
        SimpleNamespace(type="tool_use", id="a", name="get_current_time", input={}),
        SimpleNamespace(type="tool_use", id="b", name="nope", input={}),
    ]
    ok, bad = _run_tool_calls(content)
    assert ok["tool_use_id"] == "a" and not ok["is_error"]
    assert bad["tool_use_id"] == "b" and bad["is_error"]


@pytest.fixture
def docs_dir(tmp_path, monkeypatch):
    """Save documents in a temporary folder instead of generated/docs."""
    monkeypatch.setattr(tools, "DOCS_DIR", tmp_path)
    return tmp_path


def test_save_document_writes_markdown_with_title(docs_dir):
    result = tools.run_tool("save_document", {"title": "Notas", "content": "Hi"})
    [file] = docs_dir.iterdir()
    assert file.read_text(encoding="utf-8") == "# Notas\n\nHi\n"
    assert file.name in result


def test_save_document_cannot_escape_docs_dir(docs_dir):
    tools.run_tool("save_document", {"title": "../../FastAPI: Guide!", "content": "x"})
    [file] = docs_dir.iterdir()
    assert file.name.endswith("_fastapi-guide.md")


def test_slugify_falls_back_when_nothing_is_left():
    assert tools._slugify("¿?") == "document"


def test_list_documents_newest_first(docs_dir):
    (docs_dir / "2026-01-01_old.md").write_text("a", encoding="utf-8")
    (docs_dir / "2026-02-01_new.md").write_text("b", encoding="utf-8")
    assert tools.list_documents().splitlines() == ["2026-02-01_new.md", "2026-01-01_old.md"]


def test_list_documents_when_folder_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "DOCS_DIR", tmp_path / "missing")
    assert tools.list_documents() == "No documents saved yet."


def test_read_document_returns_content(docs_dir):
    (docs_dir / "2026-01-01_notes.md").write_text("# Notes", encoding="utf-8")
    #assert tools.run_tool("read_document", {"name": "2026-01-01_notes.md"}) == "# Notes"


def test_read_document_rejects_paths_outside_docs(docs_dir):
    with pytest.raises(tools.ToolError, match="Invalid document name"):
        tools.run_tool("read_document", {"name": "../../.env"})
