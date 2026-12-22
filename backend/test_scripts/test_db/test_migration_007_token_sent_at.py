"""Migration ``007_release_1_5_0_schema``, step ``account_token_sent_at``: ``account_tokens.sent_at`` (lot OD-C6).

Subject. Whoever emails the owner's link writes there when it went, so that the hosting panel tells a link that was sent
from one that was not. The step adds the column, nullable and empty, with ``ALTER TABLE account_tokens ADD COLUMN
sent_at`` when it is missing; the downgrade drops it when it is there. Every token of a 1.4 database survives.

How. As ``test_migration_007_adjusted_close.py``: databases under ``tmp_path``, Alembic in this process on that file
alone, a 1.4 database reached **by name**, rows read with plain ``sqlite3``.
"""

from __future__ import annotations

from pathlib import Path

from backend.test_scripts.test_db.alembic_harness import _connect, _create_all, _full_shape, _migrate, _revision, _table_info
from backend.test_scripts.test_utils import print_success

REV_006 = "006_release_1_4_0_schema"
REV_007 = "007_release_1_5_0_schema"
TABLE = "account_tokens"
COLUMN = "sent_at"

TOKEN_COLUMNS = "id, purpose, token_hash, user_id, email, grants_admin, created_by_user_id, created_at, expires_at, consumed_at, revoked_at, consumed_by_user_id"
#: Invitations, which need no account: a live one, a spent one, a revoked one.
TOKEN_ROWS = [
    (1, "invite", "a" * 64, None, "guest@example.com", 0, None, "2026-01-02 10:00:00.000000", "2026-01-09 10:00:00.000000", None, None, None),
    (2, "invite", "b" * 64, None, None, 1, None, "2026-01-02 10:00:00.000000", "2026-01-09 10:00:00.000000", "2026-01-03 10:00:00.000000", None, None),
    (3, "invite", "c" * 64, None, None, 0, None, "2026-01-02 10:00:00.000000", "2026-01-09 10:00:00.000000", None, "2026-01-04 10:00:00.000000", None),
]


def _database_at_1_4(tmp_path: Path) -> Path:
    db = tmp_path / "app.db"
    _migrate(db, "upgrade", REV_006)
    assert _revision(db) == REV_006, f"setup: the new database is at {_revision(db)}, not at {REV_006}"
    assert COLUMN not in _table_info(db, TABLE), "setup: a 1.4 database has no sent_at"
    with _connect(db) as conn:
        conn.executemany(f"INSERT INTO {TABLE} ({TOKEN_COLUMNS}) VALUES ({', '.join('?' * 12)})", TOKEN_ROWS)
        conn.commit()
    return db


def _token_rows(db: Path) -> list[tuple]:
    with _connect(db) as conn:
        return conn.execute(f"SELECT {TOKEN_COLUMNS} FROM {TABLE} ORDER BY id").fetchall()


def _stamp(db: Path, revision: str) -> None:
    with _connect(db) as conn:
        conn.execute("UPDATE alembic_version SET version_num = ?", (revision,))
        conn.commit()


def test_a_1_4_database_gains_the_column_empty_and_keeps_every_token(tmp_path):
    db = _database_at_1_4(tmp_path)

    _migrate(db, "upgrade", "head")

    declared = _table_info(db, TABLE)
    assert COLUMN in declared, "the upgrade adds account_tokens.sent_at"
    assert (declared[COLUMN].type, declared[COLUMN].not_null) == ("DATETIME", False), f"a nullable moment: {declared[COLUMN]}"
    assert _token_rows(db) == TOKEN_ROWS, "every token is kept as it was"
    with _connect(db) as conn:
        assert conn.execute(f"SELECT {COLUMN} FROM {TABLE} ORDER BY id").fetchall() == [(None,)] * len(TOKEN_ROWS), "nobody knows whether the old links went: empty"
    print_success("1.4 → head: account_tokens.sent_at added, empty, tokens kept")


def test_the_upgrade_run_again_changes_nothing(tmp_path):
    db = _database_at_1_4(tmp_path)
    _migrate(db, "upgrade", "head")
    with _connect(db) as conn:
        conn.execute(f"UPDATE {TABLE} SET {COLUMN} = '2026-01-05 10:00:00.000000' WHERE id = 1")
        conn.commit()
    shape, rows = _full_shape(db, TABLE), _token_rows(db)

    # The step run again on its own work: the stamp back to 1.4, the column already there.
    _stamp(db, REV_006)
    _migrate(db, "upgrade", "head")

    assert (_full_shape(db, TABLE), _token_rows(db)) == (shape, rows)
    with _connect(db) as conn:
        assert conn.execute(f"SELECT {COLUMN} FROM {TABLE} WHERE id = 1").fetchone() == ("2026-01-05 10:00:00.000000",), "a moment already written stays"
    print_success("the upgrade run again changes nothing")


def test_the_downgrade_drops_the_column_and_keeps_every_token(tmp_path):
    db = _database_at_1_4(tmp_path)
    before = _full_shape(db, TABLE)
    _migrate(db, "upgrade", "head")

    _migrate(db, "downgrade", REV_006)

    assert _full_shape(db, TABLE) == before, "the table is 1.4's again"
    assert _token_rows(db) == TOKEN_ROWS

    # Run again from a database stamped at 007 without the column: nothing to drop, nothing fails.
    _stamp(db, REV_007)
    _migrate(db, "downgrade", REV_006)
    assert _full_shape(db, TABLE) == before and _token_rows(db) == TOKEN_ROWS
    print_success("downgrade: the column gone, tokens kept; run again, nothing happens")


def test_the_models_and_the_migration_build_the_same_token_table(tmp_path):
    migrated = tmp_path / "migrated.db"
    _migrate(migrated, "upgrade", "head")
    built = _create_all(tmp_path / "models.db")

    assert COLUMN in _table_info(built, TABLE), "the model declares the column"
    assert _full_shape(built, TABLE) == _full_shape(migrated, TABLE)
    print_success("create_all and upgrade head build the same account_tokens table")
