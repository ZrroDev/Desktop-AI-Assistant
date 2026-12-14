"""Tools the assistant can use. Provider-neutral: llm_service translates them to the AI's format."""

import re
import unicodedata

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable


DOCS_DIR = Path(__file__).resolve().parent.parent / "generated" / "docs"
MAX_SLUG_LENGTH = 60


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


def save_document(title: str, content: str) -> str:
    """Save a Markdown document in DOCS_DIR and return its file name."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H_%M_%S")
    path = DOCS_DIR / f"{timestamp}_{_slugify(title)}.md"
    path.write_text(f"# {title}\n\n{content}\n", encoding="utf-8")
    return f"Saved as {path.name}"


def _slugify(text: str) -> str:
    """Turn a title into a safe file name: 'FastAPI Guide!' -> 'fastapi-guide'."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:MAX_SLUG_LENGTH].rstrip("-") or "document"


TOOLS = {tool.name: tool for tool in [
    Tool(
        name="get_current_time",
        description="Get the user's current local date and time. Use it when the user asks about the date, time or day of the week.",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        function=get_current_time,
    ),
    Tool(
        name="save_document",
        description=(
            "Save a Markdown document to the user's documents folder. Use it when the user asks you to "
            "write, create or save documentation, notes, a summary or a report. Put the full document in "
            "content. After saving, tell the user briefly that it was saved and its name; don't repeat it."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Short title, also used for the file name"},
                "content": {"type": "string", "description": "Document body in Markdown, without the title heading"},
            },
            "required": ["title", "content"],
            "additionalProperties": False,
        },
        function=save_document,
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
