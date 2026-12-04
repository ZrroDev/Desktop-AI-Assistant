"""Database tables and the request bodies the API accepts."""

from datetime import datetime, timezone
from typing import Literal

from sqlmodel import Field, SQLModel


def utc_now():
    """Current time in UTC, used as the default for created_at."""
    return datetime.now(timezone.utc)


# --- Tables (table=True) ---

class Conversation(SQLModel, table=True):
    """A chat session; its messages are deleted with it (ON DELETE CASCADE)."""

    id: int | None = Field(default=None, primary_key=True)  # None until the database assigns it
    title: str = "New conversation"
    created_at: datetime = Field(default_factory=utc_now)  # default_factory: evaluated on every new row


class Message(SQLModel, table=True):
    """One turn side (question or answer) inside a conversation."""

    id: int | None = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="conversation.id", ondelete="CASCADE", index=True)
    role: str  # "user" or "assistant", set by the chat endpoints
    content: str
    created_at: datetime = Field(default_factory=utc_now)


class Settings(SQLModel, table=True):
    """App settings: a single row (id=1) until there are users."""

    id: int | None = Field(default=1, primary_key=True)
    language: str = "es"
    voice_enabled: bool = False
    model: str | None = None  # None = the provider's default model
    persona: str | None = None


# --- Request bodies (no table=True: validated only, never stored as they are) ---

class ConversationCreate(SQLModel):
    title: str | None = None  # Optional: the default title is used if missing


class ConversationUpdate(SQLModel):
    title: str | None = Field(default=None, min_length=1)  # Only the fields sent are changed


class SettingsUpdate(SQLModel):
    language: Literal["es", "en"] | None = None  # Validated here, stored as plain str; only the fields sent are changed
    voice_enabled: bool | None = None
    model: str | None = None
    persona: str | None = None
