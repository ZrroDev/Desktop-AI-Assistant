"""Tests for the tool registry: running known tools and reporting bad calls as ToolError.""""""Tests for the tool registry: running known tools and reporting bad calls as ToolError."""

from datetime import datetime

import pytest

from backend.tools import ToolError, get_current_time, run_tool


def test_get_current_time_returns_iso_datetime():
    result = get_current_time()
    assert datetime.fromisoformat(result).tzinfo is not None  # Includes the time zone


def test_run_tool_runs_a_known_tool():
    assert datetime.fromisoformat(run_tool("get_current_time", {}))


def test_run_tool_rejects_unknown_tool():
    with pytest.raises(ToolError, match="Unknown tool"):
        run_tool("nope", {})


def test_run_tool_rejects_bad_arguments():
    with pytest.raises(ToolError):
        run_tool("get_current_time", {"x": 1})
