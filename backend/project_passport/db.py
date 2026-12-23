"""Engine setup, integrity check, backup and migrations."""

import shutil
import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config as AlembicConfig
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.exc import DatabaseError

from .config import Config


class DatabaseDamaged(RuntimeError):
    pass


def make_engine(config: Config) -> Engine:
    if not config.url.startswith("sqlite"):
        return create_engine(config.url, pool_pre_ping=True)
    config.data_dir.mkdir(parents=True, exist_ok=True)
    engine = create_engine(config.url, connect_args={"check_same_thread": False, "timeout": 10})

    @event.listens_for(engine, "connect")
    def _pragmas(connection: sqlite3.Connection, _record: object) -> None:
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


def alembic_config() -> AlembicConfig:
    config = AlembicConfig()
    config.set_main_option("script_location", str(Path(__file__).parent / "migrations").replace("%", "%%"))
    return config


def prepare_database(engine: Engine) -> None:
    """Check the file, copy it if a migration is due, then migrate."""
    sqlite = engine.dialect.name == "sqlite"
    alembic = alembic_config()
    head = ScriptDirectory.from_config(alembic).get_current_head()
    try:
        with engine.connect() as connection:
            if sqlite and connection.execute(text("PRAGMA quick_check")).scalar() != "ok":
                raise DatabaseDamaged(str(engine.url.database))
            current = MigrationContext.configure(connection).get_current_revision()
    except DatabaseError as exc:
        if (
            sqlite
            and isinstance(exc.orig, sqlite3.DatabaseError)
            and not isinstance(exc.orig, sqlite3.OperationalError)
        ):
            raise DatabaseDamaged(str(engine.url.database)) from exc
        raise
    if current == head:
        return
    if sqlite and current and engine.url.database:
        shutil.copy2(engine.url.database, f"{engine.url.database}.before-{head}.bak")
    with engine.begin() as connection:
        alembic.attributes["connection"] = connection
        command.upgrade(alembic, "head")
