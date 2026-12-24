"""Release 1.5.0 schema

Revision ID: 007_release_1_5_0_schema
Revises: 006_release_1_4_0_schema
Create Date: 2026-12-16

One migration per release (the developer's decision, 19/10/2026, confirmed 24/10/2026): this is the only migration of
the 1.5 cycle, and every schema change of 1.5 edits this file, never a new revision. Workstreams developed in parallel
each add their own step on their branch, and the steps are merged into this one file at integration (never
``alembic merge``, never a second head). ``006_release_1_4_0_schema`` is inside the v1.4.0 tag: frozen.

How a step is written, as in 006:

- one ``_upgrade_<step>`` and one ``_downgrade_<step>`` function per step, with its constants next to it;
- one line per step in ``upgrade()`` and in ``downgrade()``, the steps independent of each other;
- a section of this docstring named after the step (no progressive numbers: two workstreams would both write «step 2»);
- every part checks before it acts (``_columns``), so a run that stopped half way can be run again;
- columns are added with plain ``ALTER TABLE ADD COLUMN`` and dropped with ``DROP COLUMN``, never with a batch: a batch
  rebuilds the table, and with ``PRAGMA foreign_keys=ON`` dropping the original would fire the foreign-key action of every
  row that points at it (the rule of ``005_release_1_3_0_schema``).

────────────────────────────────────────────────────────────────────────────────
The steps of 1.5.0 follow, one section each.

drop_adjusted_close
───────────────────
``price_history.adjusted_close`` goes: no provider writes it, no reader reads it (a contract field without a consumer,
plan 11_contractFields of 1.5). A column nobody uses is removed, with no deprecation.

- Upgrade: ``ALTER TABLE price_history DROP COLUMN adjusted_close``, when the column is there. It has no index, no
  foreign key and no CHECK, so SQLite drops it in place. A database without the column (a second run) is left as it is.
- Downgrade: the column comes back empty and **last**, ``NUMERIC(24, 12)`` as 001 declares it, when it is missing.

account_token_sent_at
─────────────────────
``account_tokens.sent_at`` comes (lot OD-C6, plan 06_oidcAccess of 1.5): when the link of a managed instance's owner was
emailed, so that the hosting panel tells a link that was sent from one that was not.

- Upgrade: ``ALTER TABLE account_tokens ADD COLUMN sent_at DATETIME``, when the column is missing. Nullable and empty: how
  the links of before were handed over is not known.
- Downgrade: the column is dropped in place, when it is there. It has no index, no foreign key and no CHECK.

seen_admin_notices
──────────────────
``users.seen_admin_notices`` comes (lot CF-7e, plan 11_contractFields of 1.5): which administrator's notices the account
already saw, so that they stay off, on every device, until the next event.

- Upgrade: ``ALTER TABLE users ADD COLUMN seen_admin_notices TEXT``, when the column is missing. Nullable and empty:
  nothing seen yet, so every notice is on.
- Downgrade: the column is dropped in place, when it is there. It has no index, no foreign key and no CHECK.

user_identities
───────────────
``user_identities`` comes (lot OD-1, plan 06_oidcAccess of 1.5): the link between an account and a person of an external
sign-in provider, one row each.

- Upgrade: ``CREATE TABLE user_identities``, when it is missing, empty. Its two unique constraints are the rules of a link
  and its only indexes: (``issuer``, ``subject``), one identity opens one account, is what a sign-in looks up (``SEARCH
  user_identities USING INDEX sqlite_autoindex_user_identities_1 (issuer=? AND subject=?)``); (``user_id``, ``issuer``),
  one link per account and provider, serves the links of an account and the cascade of its deletion.
- Downgrade: the table is dropped, when it is there. An account born from the provider has no password, and 1.4 has no
  other way in: ``./dev.py user reset`` gives it one.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "007_release_1_5_0_schema"
down_revision: Union[str, Sequence[str], None] = "006_release_1_4_0_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _tables(conn: sa.engine.Connection) -> set[str]:
    """Return the names of the tables."""
    return {row[0] for row in conn.execute(sa.text("SELECT name FROM sqlite_master WHERE type = 'table'")).fetchall()}


def _columns(conn: sa.engine.Connection, table: str) -> set[str]:
    """Return the current column names of ``table``."""
    return {row[1] for row in conn.execute(sa.text(f"PRAGMA table_info({table})")).fetchall()}


# ─── step drop_adjusted_close (plan 11_contractFields of 1.5) ────────────────────────────────────────────────────────

_PRICES = "price_history"
_ADJUSTED_CLOSE = "adjusted_close"


def _upgrade_drop_adjusted_close(conn: sa.engine.Connection) -> None:
    """Step ``drop_adjusted_close``: drop ``price_history.adjusted_close``, when there."""
    if _ADJUSTED_CLOSE in _columns(conn, _PRICES):
        conn.execute(sa.text(f"ALTER TABLE {_PRICES} DROP COLUMN {_ADJUSTED_CLOSE}"))


def _downgrade_drop_adjusted_close(conn: sa.engine.Connection) -> None:
    """Step ``drop_adjusted_close`` undone: the column back, empty and last, when missing."""
    if _ADJUSTED_CLOSE not in _columns(conn, _PRICES):
        conn.execute(sa.text(f"ALTER TABLE {_PRICES} ADD COLUMN {_ADJUSTED_CLOSE} NUMERIC(24, 12)"))


# ─── step account_token_sent_at (lot OD-C6, plan 06_oidcAccess of 1.5) ───────────────────────────────────────────────

_TOKENS = "account_tokens"
_SENT_AT = "sent_at"


def _upgrade_account_token_sent_at(conn: sa.engine.Connection) -> None:
    """Step ``account_token_sent_at``: add ``account_tokens.sent_at``, empty, when missing."""
    if _SENT_AT not in _columns(conn, _TOKENS):
        conn.execute(sa.text(f"ALTER TABLE {_TOKENS} ADD COLUMN {_SENT_AT} DATETIME"))


def _downgrade_account_token_sent_at(conn: sa.engine.Connection) -> None:
    """Step ``account_token_sent_at`` undone: drop the column, when there."""
    if _SENT_AT in _columns(conn, _TOKENS):
        conn.execute(sa.text(f"ALTER TABLE {_TOKENS} DROP COLUMN {_SENT_AT}"))


# ─── step seen_admin_notices (lot CF-7e, plan 11_contractFields of 1.5) ──────────────────────────────────────────────
_USERS = "users"
_SEEN = "seen_admin_notices"


def _upgrade_seen_admin_notices(conn: sa.engine.Connection) -> None:
    """Step ``seen_admin_notices``: add ``users.seen_admin_notices``, empty, when missing."""
    if _SEEN not in _columns(conn, _USERS):
        conn.execute(sa.text(f"ALTER TABLE {_USERS} ADD COLUMN {_SEEN} TEXT"))


def _downgrade_seen_admin_notices(conn: sa.engine.Connection) -> None:
    """Step ``seen_admin_notices`` undone: drop the column, when there."""
    if _SEEN in _columns(conn, _USERS):
        conn.execute(sa.text(f"ALTER TABLE {_USERS} DROP COLUMN {_SEEN}"))


# ─── step user_identities (lot OD-1, plan 06_oidcAccess of 1.5) ──────────────────────────────────────────────────────

_IDENTITIES = "user_identities"


def _upgrade_user_identities(conn: sa.engine.Connection) -> None:
    """Step ``user_identities``: create the table, empty, when missing."""
    if _IDENTITIES not in _tables(conn):
        op.create_table(
            _IDENTITIES,
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("issuer", sa.String(length=500), nullable=False),
            sa.Column("subject", sa.String(length=255), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("last_login_at", sa.DateTime(), nullable=True),
            sa.UniqueConstraint("issuer", "subject", name="uq_user_identities_issuer_subject"),
            sa.UniqueConstraint("user_id", "issuer", name="uq_user_identities_user_issuer"),
        )


def _downgrade_user_identities(conn: sa.engine.Connection) -> None:
    """Step ``user_identities`` undone: drop the table, when there."""
    if _IDENTITIES in _tables(conn):
        op.drop_table(_IDENTITIES)


def upgrade() -> None:
    """The steps of the docstring, one line each."""
    conn = op.get_bind()
    _upgrade_drop_adjusted_close(conn)
    _upgrade_account_token_sent_at(conn)
    _upgrade_seen_admin_notices(conn)
    _upgrade_user_identities(conn)


def downgrade() -> None:
    """Back to 1.4, step by step, in the reverse order of ``upgrade``."""
    conn = op.get_bind()
    _downgrade_user_identities(conn)
    _downgrade_seen_admin_notices(conn)
    _downgrade_account_token_sent_at(conn)
    _downgrade_drop_adjusted_close(conn)
