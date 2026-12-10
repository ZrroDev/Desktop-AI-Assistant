"""Tools the assistant can use. Provider-neutral: llm_service translates them to the AI's format."""

from dataclasses import dataclass
from datetime import datetime
from typing import Callable


class ToolError(Exception):
    """Raised when a tool can't run. The message is sent back to the AI so it can react."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str  # The AI reads this to decide when to use the tool
    input_schema: dict  # JSON Schema of the arguments
    function: Callable[..., str]


def get_current_time() -> str:
    """Return the local date and time, e.g. '2026-12-09T21:10+01:00'."""
    return datetime.now().astimezone().isoformat(timespec="minutes")


TOOLS = {tool.name: tool for tool in [
    Tool(
        name="get_current_time",
        description="Get the user's current local date and time. Use it when the user asks about the date, time or day of the week.",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        function=get_current_time,
    )
]}


def run_tool(name: str, arguments: dict) -> str:
    """Run a tool by name with the arguments the AI chose and return its result as text."""
    tool = TOOLS.get(name)
    if tool is None:
        raise ToolError(f"Unknown tool: {name}")
    try:
        return tool.function(**arguments)
    except Exception as e:
        raise ToolError(f"{name} failed: {e}") from e
