"""User accounts: the user, their settings, onboarding progress and account tokens.

Part of the ``backend.app.db.models`` package (split from the former ``db/models.py``, lane K8 of 1.5); the
conventions of every model are in the package docstring.
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import field_validator
from sqlalchemy import (
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlmodel import Field, SQLModel

from backend.app.db.models.enums import AccountTokenPurpose, OnboardingFlow, OnboardingStatus, _validate_currency_field
from backend.app.db.utc_datetime import UtcDateTime
from backend.app.utils.datetime_utils import utcnow

# ============================================================================
# USER MODELS
# ============================================================================


class User(SQLModel, table=True):
    """
    User account for multi-tenancy support.

    Each user can have multiple brokers with different access levels.
    """

    __tablename__ = "users"
    __table_args__ = {"sqlite_autoincrement": True}  # ids leave the backend: never reuse one (plan 34)

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, nullable=False, min_length=3, max_length=50)
    email: str = Field(unique=True, nullable=False)
    # A bcrypt hash, or a marker that is not one for an account without a password (auth_service.NO_PASSWORD): only
    # auth_service.has_password tells them apart.
    hashed_password: str = Field(nullable=False)
    is_active: bool = Field(default=True, sa_column_kwargs={"server_default": text("1")})
    is_superuser: bool = Field(default=False, sa_column_kwargs={"server_default": text("0")})

    # Lifetime login counter — incremented on every successful login, unconditionally.
    # Kept independent from the donation-popup logic below for future/generic use.
    login_count: int = Field(default=0, nullable=False, sa_column_kwargs={"server_default": text("0")})
    # Donation-popup trigger bookkeeping (see services/accounts/donation_popup_service.py).
    donation_popup_last_shown_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    donation_popup_logins_since_shown: int = Field(default=0, nullable=False, sa_column_kwargs={"server_default": text("0")})

    # Session version of the account, carried by the session JWT as `sv`: raising it (user_service.end_sessions)
    # ends every session issued before. A new account gets a value of its own (user_service.first_session_version).
    session_version: int = Field(default=0, nullable=False, sa_column_kwargs={"server_default": text("0")})
    # When the email address was verified; NULL for the accounts that existed before migration 005.
    email_verified_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    # The release whose changelog this user last saw.
    last_seen_version: Optional[str] = Field(default=None, max_length=40, nullable=True)
    # The account that owns this (managed) instance: the paying administrator (A5-1b, migration 005, step 1). At most one account
    # holds it (``ux_users_instance_owner``, partial). Never in an API schema: only ``user_service.account_protection`` and
    # ``instance_owner`` read it. Set by the managed bootstrap and the startup sync, never in another profile.
    is_instance_owner: bool = Field(default=False, nullable=False, sa_column_kwargs={"server_default": text("0")})

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)


# Which administrator's notices an account already saw, as JSON {notice id: event}: read and written only by
# services/platform/admin_notices.py, which tolerates a value it cannot read. Added by migration 007.
# A column of the table that is NOT mapped on ``User``, on purpose: ``./dev.py user set-email``, the remedy the 1.3
# upgrade names when two accounts share an address, reads accounts with ``select(User)`` on a database still at 1.3,
# where a later column does not exist. A column added to ``users`` after 1.3 stays out of the mapper the same way
# (guard: test_migration_005_release_1_3.py).
User.__table__.append_column(Column("seen_admin_notices", Text, nullable=True))  # type: ignore[attr-defined]

# Email addresses are unique regardless of case (P18, migration 005, step 6). SQLite's lower() folds A–Z only, so letters outside
# ASCII compare as written; user_service.email_fold() is the same rule in Python.
Index("ux_users_email_lower", func.lower(User.__table__.c.email), unique=True)  # type: ignore[attr-defined]
# At most one instance owner (A5-1b, migration 005, step 1). The query that reads it, ``SELECT id FROM users WHERE is_instance_owner = 1``,
# plans ``SEARCH users USING COVERING INDEX ux_users_instance_owner`` (pinned by test_migration_005_release_1_3).
Index("ux_users_instance_owner", User.__table__.c.is_instance_owner, unique=True, sqlite_where=text("is_instance_owner = 1"))  # type: ignore[attr-defined]


class UserIdentity(SQLModel, table=True):
    """An account linked to a person of an external sign-in provider (OpenID Connect).

    ``issuer`` is the provider's address exactly as its tokens write it, ``subject`` the person's id there: both compared
    character by character. A link to a provider that is no longer the configured one opens nothing. ``last_login_at`` is
    written only by a sign-in, never by linking: empty means nobody came in through this link yet.
    """

    __tablename__ = "user_identities"
    __table_args__ = (
        UniqueConstraint("issuer", "subject", name="uq_user_identities_issuer_subject"),
        UniqueConstraint("user_id", "issuer", name="uq_user_identities_user_issuer"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", ondelete="CASCADE", nullable=False)
    issuer: str = Field(max_length=500, nullable=False)
    subject: str = Field(max_length=255, nullable=False)
    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    last_login_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)


class UserSettings(SQLModel, table=True):
    """
    User preferences and settings.

    One-to-one relationship with User.
    """

    __tablename__ = "user_settings"
    __table_args__ = (UniqueConstraint("user_id", name="uq_user_settings_user_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", ondelete="CASCADE", nullable=False, unique=True)

    base_currency: str = Field(default="EUR", max_length=3, sa_column_kwargs={"server_default": text("'EUR'")})  # ISO 4217
    language: str = Field(default="en", max_length=5, sa_column_kwargs={"server_default": text("'en'")})  # e.g., "en", "it", "fr", "es"
    avatar_url: Optional[str] = Field(default=None, max_length=500)  # URL to user avatar image

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    # The interface preferences the user chose, as JSON (schemas.settings.UIPreferences: theme, chart_line_shape); NULL or an
    # absent key follows the key's global default. Added last by migration 005 (step 8), which moved ``theme`` into it.
    # Read and written only through settings_service, which tolerates a value it cannot read.
    ui_preferences: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))

    @field_validator("base_currency", mode="before")
    @classmethod
    def validate_base_currency(cls, v: Any) -> str:
        """Validate base_currency against ISO 4217."""
        return _validate_currency_field(v)


class UserOnboardingProgress(SQLModel, table=True):
    """Versioned onboarding state for one user and one independent flow."""

    __tablename__ = "user_onboarding_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "flow", name="uq_user_onboarding_progress_user_flow"),
        CheckConstraint(
            "status IN ('pending', 'completed', 'skipped')",
            name="ck_user_onboarding_progress_status",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_user_onboarding_progress_version",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    flow: OnboardingFlow = Field(sa_column=Column(String(50), nullable=False))
    status: OnboardingStatus = Field(
        default=OnboardingStatus.PENDING,
        sa_column=Column(String(20), nullable=False),
    )
    version: int = Field(default=1, ge=1, nullable=False)

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    completed_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    skipped_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)


class UserOnboardingStepProgress(SQLModel, table=True):
    """Versioned onboarding state for one step inside a step-managed flow."""

    __tablename__ = "user_onboarding_step_progress"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "flow",
            "step_id",
            name="uq_user_onboarding_step_progress_user_flow_step",
        ),
        CheckConstraint(
            "status IN ('pending', 'completed', 'skipped')",
            name="ck_user_onboarding_step_progress_status",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_user_onboarding_step_progress_version",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    flow: OnboardingFlow = Field(sa_column=Column(String(50), nullable=False))
    step_id: str = Field(sa_column=Column(String(100), nullable=False))
    status: OnboardingStatus = Field(
        default=OnboardingStatus.PENDING,
        sa_column=Column(String(20), nullable=False),
    )
    version: int = Field(default=1, ge=1, nullable=False)

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    completed_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    skipped_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)


class AccountToken(SQLModel, table=True):
    """A single-use account link: an invitation, a password reset, an email verification, the admin setup or an email change.

    Only the SHA-256 of the token is stored; the token itself is shown once to whoever asked for it
    (``services/accounts/token_service.py``). ``user_id`` is the account the token acts on, and its
    tokens go with it; an invitation has none, its account does not exist yet.
    """

    __tablename__ = "account_tokens"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_account_tokens_token_hash"),
        CheckConstraint(
            "purpose IN ('invite', 'password_reset', 'email_verification', 'admin_setup', 'email_change')",
            name="ck_account_tokens_purpose",
        ),
        Index("ix_account_tokens_purpose_expires_at", "purpose", "expires_at"),
        Index("ix_account_tokens_user_id", "user_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    purpose: AccountTokenPurpose = Field(sa_column=Column(String(32), nullable=False))
    token_hash: str = Field(sa_column=Column(String(64), nullable=False))
    user_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
    )
    email: Optional[str] = Field(default=None, nullable=True)
    grants_admin: bool = Field(default=False, nullable=False, sa_column_kwargs={"server_default": text("0")})
    created_by_user_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    expires_at: datetime = Field(nullable=False, sa_type=UtcDateTime)
    consumed_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    revoked_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    consumed_by_user_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    #: When the link was emailed, written after the email went. Only the links of a managed instance's owner write it (the
    #: host's, ``services/accounts/instance_owner.py``, and «forgot password»): empty on any other link says nothing of how it
    #: was handed over.
    sent_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
