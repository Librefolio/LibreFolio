"""Migration ``007_release_1_5_0_schema``, step ``seen_admin_notices``: ``users.seen_admin_notices`` (lot CF-7e).

Subject. Which notices an administrator already saw, so that they stay off. The step adds the column, nullable and
empty, with ``ALTER TABLE users ADD COLUMN seen_admin_notices`` when it is missing; the downgrade drops it when it is
there. Every account of a 1.4 database survives.

How. As ``test_migration_007_token_sent_at.py``: databases under ``tmp_path``, Alembic in this process on that file
alone, a 1.4 database reached **by name**, rows read with plain ``sqlite3``.
"""

from __future__ import annotations

from pathlib import Path

from backend.test_scripts.test_db.alembic_harness import _connect, _create_all, _full_shape, _migrate, _revision, _table_info
from backend.test_scripts.test_utils import print_success

REV_006 = "006_release_1_4_0_schema"
REV_007 = "007_release_1_5_0_schema"
TABLE = "users"
COLUMN = "seen_admin_notices"

USER_COLUMNS = "id, username, email, hashed_password, is_superuser, created_at, updated_at"
USER_ROWS = [
    (1, "admin", "admin@example.com", "hash-1", 1, "2026-01-02 10:00:00.000000", "2026-01-02 10:00:00.000000"),
    (2, "anna", "anna@example.com", "hash-2", 0, "2026-01-03 10:00:00.000000", "2026-01-03 10:00:00.000000"),
]


def _database_at_1_4(tmp_path: Path) -> Path:
    db = tmp_path / "app.db"
    _migrate(db, "upgrade", REV_006)
    assert _revision(db) == REV_006, f"setup: the new database is at {_revision(db)}, not at {REV_006}"
    assert COLUMN not in _table_info(db, TABLE), "setup: a 1.4 database has no seen_admin_notices"
    with _connect(db) as conn:
        conn.executemany(f"INSERT INTO {TABLE} ({USER_COLUMNS}) VALUES ({', '.join('?' * 7)})", USER_ROWS)
        conn.commit()
    return db


def _user_rows(db: Path) -> list[tuple]:
    with _connect(db) as conn:
        return conn.execute(f"SELECT {USER_COLUMNS} FROM {TABLE} ORDER BY id").fetchall()


def _stamp(db: Path, revision: str) -> None:
    with _connect(db) as conn:
        conn.execute("UPDATE alembic_version SET version_num = ?", (revision,))
        conn.commit()


def test_a_1_4_database_gains_the_column_empty_and_keeps_every_account(tmp_path):
    db = _database_at_1_4(tmp_path)

    _migrate(db, "upgrade", "head")

    declared = _table_info(db, TABLE)
    assert COLUMN in declared, "the upgrade adds users.seen_admin_notices"
    assert (declared[COLUMN].type, declared[COLUMN].not_null) == ("TEXT", False), f"a nullable text: {declared[COLUMN]}"
    assert _user_rows(db) == USER_ROWS, "every account is kept as it was"
    with _connect(db) as conn:
        assert conn.execute(f"SELECT {COLUMN} FROM {TABLE} ORDER BY id").fetchall() == [(None,)] * len(USER_ROWS), "nothing seen yet: every notice is on"
    print_success("1.4 → head: users.seen_admin_notices added, empty, accounts kept")


def test_the_upgrade_run_again_changes_nothing(tmp_path):
    db = _database_at_1_4(tmp_path)
    _migrate(db, "upgrade", "head")
    with _connect(db) as conn:
        conn.execute(f"UPDATE {TABLE} SET {COLUMN} = 'seen' WHERE id = 1")
        conn.commit()
    shape, rows = _full_shape(db, TABLE), _user_rows(db)

    # The step run again on its own work: the stamp back to 1.4, the column already there.
    _stamp(db, REV_006)
    _migrate(db, "upgrade", "head")

    assert (_full_shape(db, TABLE), _user_rows(db)) == (shape, rows)
    with _connect(db) as conn:
        assert conn.execute(f"SELECT {COLUMN} FROM {TABLE} WHERE id = 1").fetchone() == ("seen",), "what was written stays"
    print_success("the upgrade run again changes nothing")


def test_the_downgrade_drops_the_column_and_keeps_every_account(tmp_path):
    db = _database_at_1_4(tmp_path)
    before = _full_shape(db, TABLE)
    _migrate(db, "upgrade", "head")

    _migrate(db, "downgrade", REV_006)

    assert _full_shape(db, TABLE) == before, "the table is 1.4's again"
    assert _user_rows(db) == USER_ROWS

    # Run again from a database stamped at 007 without the column: nothing to drop, nothing fails.
    _stamp(db, REV_007)
    _migrate(db, "downgrade", REV_006)
    assert _full_shape(db, TABLE) == before and _user_rows(db) == USER_ROWS
    print_success("downgrade: the column gone, accounts kept; run again, nothing happens")


def test_the_models_and_the_migration_declare_the_same_column(tmp_path):
    migrated = tmp_path / "migrated.db"
    _migrate(migrated, "upgrade", "head")
    built = _create_all(tmp_path / "models.db")

    declared = _table_info(built, TABLE)
    assert COLUMN in declared, "the model declares the column"
    assert declared[COLUMN] == _table_info(migrated, TABLE)[COLUMN], "the whole table is compared by test_models_match_migrations.py"
    print_success("create_all and upgrade head declare users.seen_admin_notices alike")
