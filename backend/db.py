"""Database connection: the engine, schema migrations on startup and one session per request."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import event
from sqlmodel import Session, create_engine

# Project root = folder above backend/, no matter where the server is run from
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_FILE = PROJECT_ROOT / "generated" / "assistant.db"
# TODO: when packaging the app, save it in the user data folder instead
# (platformdirs.user_data_dir), the install folder may be read-only

# One engine for the whole app; it opens connections only when they are needed.
# To switch to Postgres, change the URL (and drop connect_args, it is SQLite only).
# check_same_thread=False: FastAPI runs requests on several threads, SQLite blocks that by default
# Shared with migrations/env.py so the app and Alembic use the same database
DATABASE_URL = f"sqlite:///{DB_FILE}"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


def create_db():
    """Bring the database schema up to date by applying any pending Alembic migrations."""
    command.upgrade(Config(PROJECT_ROOT / "alembic.ini"), "head")


def get_session():
    """Give each request its own database session and close it afterwards."""
    with Session(engine) as session:
        yield session  # FastAPI resumes here once the response is sent, closing the session


@event.listens_for(engine, "connect")
def _enable_foreign_keys(dbapi_connection, connection_record):
    """SQLite ignores foreign keys unless each connection turns them on."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
