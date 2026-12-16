"""Migration ``007_release_1_5_0_schema``, step ``drop_adjusted_close``: ``price_history.adjusted_close`` goes.

Subject. No provider ever wrote the column and nothing read it. Release 1.5's migration drops it with ``ALTER TABLE
price_history DROP COLUMN adjusted_close`` when it is there; the downgrade adds it back empty and last when it is missing.
Every price row of a 1.4 database survives, every other column as it was.

How. Each test owns its databases under ``tmp_path`` (``alembic_harness``: Alembic in this process, on that file alone,
with foreign keys on as production migrates). A 1.4 database is built by upgrading to ``006_release_1_4_0_schema`` **by
name**, so another step added to 007 does not move these tests' starting point. Rows are written and read with plain
``sqlite3``. The comparison with the models is ``_full_shape`` of the harness.
"""

from __future__ import annotations

from pathlib import Path

from backend.test_scripts.test_db.alembic_harness import _connect, _create_all, _full_shape, _migrate, _revision, _scripts, _table_info
from backend.test_scripts.test_utils import print_success

REV_006 = "006_release_1_4_0_schema"
REV_007 = "007_release_1_5_0_schema"
TABLE = "price_history"
COLUMN = "adjusted_close"

ASSET_COLUMNS = "id, display_name, currency, asset_type, active, created_at, updated_at"
ASSET_ROWS = [(1, "Test Stock", "USD", "STOCK", 1, "2026-01-01 10:00:00", "2026-01-01 10:00:00")]

#: Prices as a 1.4 install holds them: a full candle with an adjusted close, one without, a close-only row.
PRICE_COLUMNS = "id, asset_id, date, open, high, low, close, volume, currency, source_plugin_key, fetched_at"
PRICE_ROWS = [
    (1, 1, "2026-01-02", 100.5, 101.25, 99.75, 100.0, 12000, "USD", "yfinance", "2026-01-03 06:00:00"),
    (2, 1, "2026-01-05", 100.0, 102.0, 99.5, 101.5, 9000, "USD", "yfinance", "2026-01-06 06:00:00"),
    (3, 1, "2026-01-06", None, None, None, 0.000012345, None, "USD", "manual", "2026-01-07 06:00:00"),
]
ADJUSTED = [99.5, None, None]


def _database_at_1_4(tmp_path: Path, name: str = "app.db") -> Path:
    db = tmp_path / name
    _migrate(db, "upgrade", REV_006)
    assert _revision(db) == REV_006, f"setup: the new database is at {_revision(db)}, not at {REV_006}"
    assert COLUMN in _table_info(db, TABLE), "setup: a 1.4 database has the adjusted close column"
    with _connect(db) as conn:
        conn.executemany(f"INSERT INTO assets ({ASSET_COLUMNS}) VALUES ({', '.join('?' * 7)})", ASSET_ROWS)
        conn.executemany(f"INSERT INTO {TABLE} ({PRICE_COLUMNS}, {COLUMN}) VALUES ({', '.join('?' * 12)})", [(*row, adjusted) for row, adjusted in zip(PRICE_ROWS, ADJUSTED, strict=True)])
        conn.commit()
    return db


def _price_rows(db: Path) -> list[tuple]:
    with _connect(db) as conn:
        return conn.execute(f"SELECT {PRICE_COLUMNS} FROM {TABLE} ORDER BY id").fetchall()


def test_a_1_4_database_loses_the_column_and_keeps_every_price_row(tmp_path):
    db = _database_at_1_4(tmp_path)

    _migrate(db, "upgrade", "head")

    assert COLUMN not in _table_info(db, TABLE), "the upgrade drops price_history.adjusted_close"
    assert _price_rows(db) == PRICE_ROWS, "every price row is kept, every other column as it was"
    print_success("1.4 → head: price_history.adjusted_close dropped, rows kept")


def test_the_upgrade_run_again_changes_nothing(tmp_path):
    db = _database_at_1_4(tmp_path)
    _migrate(db, "upgrade", "head")
    shape, rows = _full_shape(db, TABLE), _price_rows(db)

    # The step run again on its own work: the stamp back to 1.4, the column already gone.
    with _connect(db) as conn:
        conn.execute("UPDATE alembic_version SET version_num = ?", (REV_006,))
        conn.commit()
    _migrate(db, "upgrade", "head")

    assert (_full_shape(db, TABLE), _price_rows(db)) == (shape, rows)
    print_success("the upgrade run again changes nothing")


def test_the_downgrade_adds_the_column_back_empty_and_last(tmp_path):
    db = _database_at_1_4(tmp_path)
    _migrate(db, "upgrade", "head")

    _migrate(db, "downgrade", REV_006)

    declared = _table_info(db, TABLE)
    assert list(declared)[-1] == COLUMN, "a plain ADD COLUMN puts the column last"
    assert (declared[COLUMN].type, declared[COLUMN].not_null) == ("NUMERIC(24, 12)", False), f"as 001 declares it: {declared[COLUMN]}"
    assert _price_rows(db) == PRICE_ROWS
    with _connect(db) as conn:
        assert conn.execute(f"SELECT {COLUMN} FROM {TABLE} ORDER BY id").fetchall() == [(None,)] * len(PRICE_ROWS), "the column comes back empty"

    # Run again from a database stamped at 007 that still has the column: nothing to add, nothing fails.
    with _connect(db) as conn:
        conn.execute("UPDATE alembic_version SET version_num = ?", (REV_007,))
        conn.commit()
    _migrate(db, "downgrade", REV_006)
    assert list(_table_info(db, TABLE)).count(COLUMN) == 1 and _price_rows(db) == PRICE_ROWS
    print_success("downgrade: the column back, empty and last; run again, nothing happens")


#: What the step changes, of ``_full_shape``: the columns, their nullability and declared types. The rest of the table
#: is not this step's: its foreign key reads ``CASCADE`` in the migration and ``NO ACTION`` in the model, since 001.
SHAPE_OF_THE_STEP = ("columns (name: nullable)", "column types")


def test_the_models_and_the_migration_build_the_same_price_columns(tmp_path):
    migrated = tmp_path / "migrated.db"
    _migrate(migrated, "upgrade", "head")
    built = _create_all(tmp_path / "models.db")

    assert COLUMN not in _table_info(built, TABLE), "the model no longer declares the column"
    models, migration = _full_shape(built, TABLE), _full_shape(migrated, TABLE)
    assert {key: models[key] for key in SHAPE_OF_THE_STEP} == {key: migration[key] for key in SHAPE_OF_THE_STEP}
    print_success("create_all and upgrade head build the same price_history columns")


def test_the_step_is_the_releases_own():
    """The drop belongs to 1.5's one migration: the only child of 1.4's."""
    scripts = _scripts()
    script = scripts.get_revision(REV_007)
    assert script.down_revision == REV_006
    assert [child.revision for child in scripts.walk_revisions() if child.down_revision == REV_006] == [REV_007]
    assert COLUMN in Path(script.path).read_text(encoding="utf-8")
