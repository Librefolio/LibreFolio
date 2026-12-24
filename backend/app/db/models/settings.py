"""Instance and plugin settings: global settings, plugin system and user settings, plugin call counters.

Part of the ``backend.app.db.models`` package (split from the former ``db/models.py``, lane K8 of 1.5); the
conventions of every model are in the package docstring.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlmodel import Field, SQLModel

from backend.app.db.utc_datetime import UtcDateTime
from backend.app.utils.datetime_utils import utcnow


class GlobalSetting(SQLModel, table=True):
    """
    System-wide settings.

    Key-value store for global configuration.
    Only administrators can modify these settings.

    Predefined keys:
    - session_ttl_hours: Session cookie TTL in hours (int, default: 24)
    - max_file_upload_mb: Max file upload size in MB (int, default: 10)
    - registration_mode: Who may create an account: open, invite or disabled (string, default: invite on a new install)
    - password_login: Who may sign in with a password: on, admins or off (string, default: on); only with a sign-in provider
    """

    __tablename__ = "global_settings"

    key: str = Field(primary_key=True, max_length=100)
    value: str = Field(..., sa_type=Text)  # Stored as string, converted based on value_type; TEXT, as 001 declares it
    value_type: str = Field(max_length=20)  # "string", "int", "bool", "json"
    description: Optional[str] = Field(default=None, sa_type=Text)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id", ondelete="SET NULL", nullable=True)


class PluginSystemSetting(SQLModel, table=True):
    """A plugin setting of the whole instance (``scope = system``), written by an administrator.

    One row per field, named by ``family`` (``asset``, ``fx``), ``plugin_code`` and ``field_key``. A plain value is
    JSON in ``value_json``; a secret is encrypted in ``secret_ciphertext``, with the id of the key that encrypted it in
    ``key_id`` (``services/plugin_settings/crypto.py``): a row holds exactly one of the two. An environment variable
    set for the field wins over the row. Rows of fields that no plugin declares any more stay, ignored.
    """

    __tablename__ = "plugin_system_settings"
    __table_args__ = (
        UniqueConstraint("family", "plugin_code", "field_key", name="uq_plugin_system_settings_field"),
        CheckConstraint("(value_json IS NULL) <> (secret_ciphertext IS NULL)", name="ck_plugin_system_settings_one_value"),
        CheckConstraint("(secret_ciphertext IS NULL) = (key_id IS NULL)", name="ck_plugin_system_settings_key_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    family: str = Field(sa_column=Column(String(16), nullable=False))
    plugin_code: str = Field(sa_column=Column(String(64), nullable=False))
    field_key: str = Field(sa_column=Column(String(64), nullable=False))
    value_json: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    secret_ciphertext: Optional[bytes] = Field(default=None, sa_column=Column(LargeBinary, nullable=True))
    key_id: Optional[str] = Field(default=None, sa_column=Column(String(32), nullable=True))
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_by_user_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )


class PluginCallCounter(SQLModel, table=True):
    """How many calls a plugin (or a shared group, ``family="group"``) made to its external service (project 76, U1).

    One row per ``family`` and ``plugin_code``. Five calendar windows aligned in UTC — minute, hour, day, ISO week, month
    — each with the start of the window its count belongs to (``<window>_since``, epoch seconds) and the count.
    ``services/platform/call_counter.py`` writes it, one atomic statement per call, and reads it for the settings page.
    """

    __tablename__ = "plugin_call_counters"

    family: str = Field(sa_column=Column(String(16), primary_key=True, nullable=False))
    plugin_code: str = Field(sa_column=Column(String(64), primary_key=True, nullable=False))
    minute_since: int = Field(sa_column=Column(Integer, nullable=False))
    minute_count: int = Field(sa_column=Column(Integer, nullable=False))
    hour_since: int = Field(sa_column=Column(Integer, nullable=False))
    hour_count: int = Field(sa_column=Column(Integer, nullable=False))
    day_since: int = Field(sa_column=Column(Integer, nullable=False))
    day_count: int = Field(sa_column=Column(Integer, nullable=False))
    week_since: int = Field(sa_column=Column(Integer, nullable=False))
    week_count: int = Field(sa_column=Column(Integer, nullable=False))
    month_since: int = Field(sa_column=Column(Integer, nullable=False))
    month_count: int = Field(sa_column=Column(Integer, nullable=False))
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime, nullable=False)


class PluginUserSetting(SQLModel, table=True):
    """A plugin setting of one user (``scope = user``): a preference, or a personal secret, written by that user only.

    The same columns as ``PluginSystemSetting``, plus ``user_id``: the rows go with the account. Nobody else reads
    them through the API, an administrator included. The encryption binds a secret to its row, ``user_id`` included,
    so a ciphertext copied to another user's row does not decrypt.
    """

    __tablename__ = "plugin_user_settings"
    __table_args__ = (
        UniqueConstraint("user_id", "family", "plugin_code", "field_key", name="uq_plugin_user_settings_field"),
        CheckConstraint("(value_json IS NULL) <> (secret_ciphertext IS NULL)", name="ck_plugin_user_settings_one_value"),
        CheckConstraint("(secret_ciphertext IS NULL) = (key_id IS NULL)", name="ck_plugin_user_settings_key_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(sa_column=Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False))
    family: str = Field(sa_column=Column(String(16), nullable=False))
    plugin_code: str = Field(sa_column=Column(String(64), nullable=False))
    field_key: str = Field(sa_column=Column(String(64), nullable=False))
    value_json: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    secret_ciphertext: Optional[bytes] = Field(default=None, sa_column=Column(LargeBinary, nullable=True))
    key_id: Optional[str] = Field(default=None, sa_column=Column(String(32), nullable=True))
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
