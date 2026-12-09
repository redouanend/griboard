"""Alembic environment: the database URL comes from the app settings."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

import app.accounts.models  # noqa: F401  (B0a: the account tables)
import app.generation.journal  # noqa: F401  (registers the llm_calls table)
import app.voice.journal  # noqa: F401  (registers the tts_calls table)
import app.voice.lesson  # noqa: F401  (registers the tts_cache table)
from app.config import get_settings
from app.db import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

url = get_settings().database_url
if not url:
    raise RuntimeError("DATABASE_URL is not set (see .env.example)")
config.set_main_option("sqlalchemy.url", url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # psycopg 3 works both sync and async: a sync engine is enough for migrations.
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
