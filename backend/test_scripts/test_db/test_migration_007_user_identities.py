"""Migration ``007_release_1_5_0_schema``, step ``user_identities``: the table that links an account to an identity of an
external sign-in provider (lot OD-1, plan 06_oidcAccess of 1.5).

Subject. One row is one link: the account, the provider (``issuer``) and the person there (``subject``). Two rules live in
the database, so that two requests at once cannot break them: one identity opens one account, and an account holds one
link per provider. The account's deletion takes its links away. The step creates the table when it is missing; the
downgrade drops it when it is there; every account of a 1.4 database stays as it was.

How. As ``test_migration_007_token_sent_at.py``: databases under ``tmp_path``, Alembic in this process on that file alone,
a 1.4 database reached **by name**, rows read with plain ``sqlite3``.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from backend.test_scripts.test_db.alembic_harness import _connect, _create_all, _foreign_keys_on, _full_shape, _migrate, _revision, _table_info, _tables, _violations
from backend.test_scripts.test_utils import print_success

REV_006 = "006_release_1_4_0_schema"
REV_007 = "007_release_1_5_0_schema"
TABLE = "user_identities"
NOW = "2026-01-02 10:00:00.000000"
HOME, OTHER = "https://auth.casa.example", "https://login.other.example/"

USER_COLUMNS = "id, username, email, hashed_password, created_at, updated_at"
USER_ROWS = [(1, "anna", "anna@example.com", "hash-of-anna", NOW, NOW), (2, "bruno", "bruno@example.com", "hash-of-bruno", NOW, NOW)]


def _database_at_1_4(tmp_path: Path) -> Path:
    db = tmp_path / "app.db"
    _migrate(db, "upgrade", REV_006)
    assert _revision(db) == REV_006, f"setup: the new database is at {_revision(db)}, not at {REV_006}"
    assert TABLE not in _tables(db), "setup: a 1.4 database has no user_identities"
    with _connect(db) as conn:
        conn.executemany(f"INSERT INTO users ({USER_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?)", USER_ROWS)
        conn.commit()
    return db


def _database_at_head(tmp_path: Path) -> Path:
    db = _database_at_1_4(tmp_path)
    _migrate(db, "upgrade", "head")
    assert TABLE in _tables(db), "the upgrade creates user_identities"
    return db


def _user_rows(db: Path) -> list[tuple]:
    with _connect(db) as conn:
        return conn.execute(f"SELECT {USER_COLUMNS} FROM users ORDER BY id").fetchall()


def _links(db: Path) -> list[tuple]:
    with _connect(db) as conn:
        return conn.execute(f"SELECT user_id, issuer, subject, created_at, last_login_at FROM {TABLE} ORDER BY id").fetchall()


def _link(conn: sqlite3.Connection, user_id: int, issuer: str, subject: str) -> None:
    conn.execute(f"INSERT INTO {TABLE} (user_id, issuer, subject, created_at) VALUES (?, ?, ?, ?)", (user_id, issuer, subject, NOW))


def _stamp(db: Path, revision: str) -> None:
    with _connect(db) as conn:
        conn.execute("UPDATE alembic_version SET version_num = ?", (revision,))
        conn.commit()


def test_a_1_4_database_gains_the_empty_table_and_keeps_every_account(tmp_path):
    db = _database_at_head(tmp_path)

    declared = {name: (column.type, column.not_null) for name, column in _table_info(db, TABLE).items() if name != "id"}
    assert declared == {
        "user_id": ("INTEGER", True),
        "issuer": ("VARCHAR(500)", True),
        "subject": ("VARCHAR(255)", True),
        "created_at": ("DATETIME", True),
        "last_login_at": ("DATETIME", False),
    }
    assert _links(db) == [], "nobody is linked by an upgrade"
    assert _user_rows(db) == USER_ROWS, "every account is kept as it was"
    print_success("1.4 → head: user_identities created, empty; accounts kept")


def test_one_identity_opens_one_account(tmp_path):
    db = _database_at_head(tmp_path)
    with _foreign_keys_on(db) as conn:
        _link(conn, 1, HOME, "subject-1")
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            _link(conn, 2, HOME, "subject-1")
        _link(conn, 2, OTHER, "subject-1")  # the same word at another provider is another person
        conn.commit()
    assert [(user, issuer) for user, issuer, *_ in _links(db)] == [(1, HOME), (2, OTHER)]
    print_success("(issuer, subject) is unique")


def test_an_account_holds_one_link_per_provider(tmp_path):
    db = _database_at_head(tmp_path)
    with _foreign_keys_on(db) as conn:
        _link(conn, 1, HOME, "subject-1")
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            _link(conn, 1, HOME, "subject-2")
        _link(conn, 1, OTHER, "subject-2")
        conn.commit()
    assert [(user, issuer) for user, issuer, *_ in _links(db)] == [(1, HOME), (1, OTHER)]
    print_success("(user_id, issuer) is unique")


def test_the_links_go_with_their_account_and_need_one(tmp_path):
    db = _database_at_head(tmp_path)
    with _foreign_keys_on(db) as conn:
        _link(conn, 1, HOME, "subject-1")
        _link(conn, 2, HOME, "subject-2")
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            _link(conn, 99, HOME, "subject-3")
        conn.execute("DELETE FROM users WHERE id = 1")
        conn.commit()
    assert [user for user, *_ in _links(db)] == [2], "only the deleted account's links go"
    assert _violations(db) == []
    print_success("ON DELETE CASCADE; no link without an account")


def test_both_reads_use_the_indexes_of_the_constraints(tmp_path):
    """No index of its own: the sign-in looks an identity up, everything else the links of an account."""
    db = _database_at_head(tmp_path)
    with _connect(db) as conn:
        for where in ("issuer = 'x' AND subject = 'y'", "user_id = 1", "user_id = 1 AND issuer = 'x'"):
            plan = " ".join(row[3] for row in conn.execute(f"EXPLAIN QUERY PLAN SELECT id FROM {TABLE} WHERE {where}"))
            assert plan.startswith(f"SEARCH {TABLE} USING"), f"{where}: {plan}"
        assert conn.execute("SELECT count(*) FROM sqlite_master WHERE type = 'index' AND tbl_name = ? AND sql IS NOT NULL", (TABLE,)).fetchone() == (0,), "no index beside the two constraints"
    print_success("both lookups are SEARCHes on the constraints' indexes")


def test_the_upgrade_run_again_changes_nothing(tmp_path):
    db = _database_at_head(tmp_path)
    with _foreign_keys_on(db) as conn:
        _link(conn, 1, HOME, "subject-1")
        conn.commit()
    shape, links = _full_shape(db, TABLE), _links(db)

    # The step run again on its own work: the stamp back to 1.4, the table already there.
    _stamp(db, REV_006)
    _migrate(db, "upgrade", "head")

    assert (_full_shape(db, TABLE), _links(db), _user_rows(db)) == (shape, links, USER_ROWS)
    print_success("the upgrade run again changes nothing")


def test_the_downgrade_drops_the_table_and_keeps_every_account(tmp_path):
    db = _database_at_head(tmp_path)
    with _foreign_keys_on(db) as conn:
        _link(conn, 1, HOME, "subject-1")
        conn.commit()

    _migrate(db, "downgrade", REV_006)
    assert TABLE not in _tables(db) and _user_rows(db) == USER_ROWS

    # Run again from a database stamped at 007 without the table: nothing to drop, nothing fails.
    _stamp(db, REV_007)
    _migrate(db, "downgrade", REV_006)
    assert TABLE not in _tables(db) and _user_rows(db) == USER_ROWS

    _migrate(db, "upgrade", "head")
    assert _links(db) == [] and _user_rows(db) == USER_ROWS, "and up again: an empty table"
    print_success("downgrade: the table gone, accounts kept; run again, nothing happens; up again")


def test_the_models_and_the_migration_build_the_same_table(tmp_path):
    migrated = tmp_path / "migrated.db"
    _migrate(migrated, "upgrade", "head")
    built = _create_all(tmp_path / "models.db")

    assert TABLE in _tables(built), "a model declares the table"
    assert _full_shape(built, TABLE) == _full_shape(migrated, TABLE)
    print_success("create_all and upgrade head build the same user_identities table")
