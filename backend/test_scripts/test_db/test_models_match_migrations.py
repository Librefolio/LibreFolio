"""The models build every table as the migrations do: ``create_all`` and ``alembic upgrade head`` agree.

Subject. A real install is created by the migrations; about 150 test files build their database with
``SQLModel.metadata.create_all``. When the two disagree, those tests run against a schema no install has: a parent
deleted with ``NO ACTION`` where production cascades, a raw ``INSERT`` refused for a column production fills by
default. The migrations are the truth: a model follows them.

What is compared, table by table, for every table either side builds (``alembic_version`` aside, the migrations' own):

1. ``_full_shape`` of the harness: columns and nullability, declared types, primary key, foreign keys with their
   ``ON DELETE``, indexes, the column sets held unique, CHECK names and texts. Not the names of the UNIQUE constraints:
   SQLite's reflection does not read a column's inline ``UNIQUE`` (``username VARCHAR(50) NOT NULL UNIQUE`` in
   ``001_initial``) the way it reads a table constraint, and a constraint's name has no effect. What is unique is
   compared, as ``unique column sets``.
2. The server default of each column (``PRAGMA table_info``), ``DEFAULT NULL`` the same as none: both give NULL.

How. Two private files under ``tmp_path`` (``alembic_harness``: Alembic in this process, on that file alone).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

import pytest
from sqlmodel import SQLModel

import backend.app.db.models  # noqa: F401 — registers every model on SQLModel.metadata
from backend.test_scripts.test_db.alembic_harness import _create_all, _full_shape, _migrate, _tables
from backend.test_scripts.test_utils import print_success

#: The migrations' own bookkeeping, which no model declares.
ALEMBIC_ONLY = {"alembic_version"}
#: SQLite's own tables.
SQLITE_INTERNAL = {"sqlite_sequence"}
#: Reflected names of UNIQUE constraints: see the module docstring, point 1.
NOT_COMPARED = {"unique constraints"}


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    """A database at head by the migrations, and one by the models. Read-only."""
    root = tmp_path_factory.mktemp("models_match_migrations")
    migrated = root / "migrated.db"
    _migrate(migrated, "upgrade", "head")
    return migrated, _create_all(root / "models.db")


def _defaults(db: Path, table: str) -> dict[str, Optional[str]]:
    """Each column's server default as SQLite reports it, ``NULL`` read as none."""
    with sqlite3.connect(db) as conn:
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {row[1]: (None if row[4] is None or row[4].upper() == "NULL" else row[4]) for row in rows}


def _compared_tables() -> list[str]:
    return sorted(SQLModel.metadata.tables)


def test_the_models_and_the_migrations_build_the_same_tables(built: tuple[Path, Path]) -> None:
    migrated, modelled = built
    assert _tables(migrated) - ALEMBIC_ONLY - SQLITE_INTERNAL == _tables(modelled) - SQLITE_INTERNAL, f"only by the migrations: {sorted(_tables(migrated) - _tables(modelled) - ALEMBIC_ONLY)}; only by the models: {sorted(_tables(modelled) - _tables(migrated))}"
    print_success("create_all and upgrade head build the same tables")


@pytest.mark.parametrize("table", _compared_tables())
def test_the_models_build_the_table_as_the_migrations_do(built: tuple[Path, Path], table: str) -> None:
    migrated, modelled = built
    by_migrations, by_models = _full_shape(migrated, table), _full_shape(modelled, table)
    assert by_migrations is not None and by_models is not None, f"{table}: built by the migrations {by_migrations is not None}, by the models {by_models is not None}"

    differences = {key: {"migrations": by_migrations[key], "models": by_models.get(key)} for key in by_migrations if key not in NOT_COMPARED and by_migrations[key] != by_models.get(key)}
    assert not differences, f"{table}: the model differs from the migrations on {differences}; the migrations are the truth, align the model"

    defaults_migrations, defaults_models = _defaults(migrated, table), _defaults(modelled, table)
    default_differences = {column: {"migrations": default, "models": defaults_models.get(column)} for column, default in defaults_migrations.items() if default != defaults_models.get(column)}
    assert not default_differences, f"{table}: server defaults differ {default_differences}; declare them on the model (sa_column_kwargs server_default)"
    print_success(f"{table}: the same table both ways")
