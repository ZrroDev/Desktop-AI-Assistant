"""Alembic entry point: connects migrations to the backend's models and database."""

from logging.config import fileConfig

from sqlalchemy import create_engine
from sqlalchemy import pool
from alembic import context
from sqlmodel import SQLModel

from backend import models  # noqa: F401  (registers the tables in SQLModel.metadata)
from backend.db import DATABASE_URL, DB_FILE

# SQLite creates the file, but not its folder
DB_FILE.parent.mkdir(parents=True, exist_ok=True)

# Settings read from alembic.ini
config = context.config

# Logging setup from alembic.ini.
# disable_existing_loggers=False: keep uvicorn's logs when migrations run on startup
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# Models' blueprint: autogenerate compares it with the real database
target_metadata = SQLModel.metadata


def run_migrations_offline() -> None:
    """Write the migrations as SQL instead of running them (alembic upgrade --sql)."""
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run the migrations against the database.

    Uses its own engine, without the app's foreign-key listener: batch mode recreates
    tables, and with foreign keys on, dropping the old conversation table would
    cascade-delete every message. NullPool: one connection, closed when done.
    """
    connectable = create_engine(DATABASE_URL, poolclass=pool.NullPool)

    with connectable.connect() as connection:
        # render_as_batch: SQLite can't ALTER most columns, so copy to a new table instead
        context.configure(
            connection=connection, target_metadata=target_metadata, render_as_batch=True
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
