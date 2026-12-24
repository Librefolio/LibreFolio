"""
Settings schemas for LibreFolio.

Schemas for user settings and global settings management, plus
SETTINGS_REGISTRY: the declarative catalogue of every known setting key.
"""

import json
import re
import zoneinfo
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Literal, Optional

import pycountry
from pydantic import BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer

from backend.app.db.models import OnboardingFlow, OnboardingStatus
from backend.app.schemas.common import BaseListResponse, IconAddress, IsoCurrencyCode, StoredIconAddress
from backend.app.utils.datetime_utils import UTCDateTime

# ============================================================================
# USER SETTINGS
# ============================================================================


#: The themes the web app knows. ``auto`` is a value, not a source: the user's browser decides, from the system's light or
#: dark preference.
ThemePreference = Literal["light", "dark", "auto"]
#: The shapes a chart line can take (FB-3): straight segments, steps, a smooth curve that never leaves its neighbours.
ChartLineShape = Literal["segments", "steps", "spline"]

#: The largest ``user_settings.ui_preferences`` a write may leave, as JSON text: a guard against a column grown by hand.
UI_PREFERENCES_MAX_BYTES = 2048


class UIPreferences(BaseModel):
    """The user's own interface preferences; a key left out follows the administrator's global default."""

    # Kept as JSON in user_settings.ui_preferences. Every key is optional; an absent key follows the global default
    # (UIPreferenceDefaults). A response lists only the keys the user chose. In a PUT /settings/user it is a partial
    # write: only the keys it names change, and a key sent as null is removed, so it follows the global default again.
    # A new preference is one more field here, then ./dev.py api sync: no migration.

    theme: Optional[ThemePreference] = Field(None, description="UI theme; auto lets the browser follow the system")
    chart_line_shape: Optional[ChartLineShape] = Field(None, description="Shape of the chart lines that have none of their own")

    model_config = ConfigDict(extra="forbid")

    @model_serializer(mode="wrap")
    def _own_keys_only(self, handler: SerializerFunctionWrapHandler):  # noqa: ANN202 — no return type: the schema stays the model's
        """Only the keys the user chose: a key the response leaves out follows the global default."""
        return {key: value for key, value in handler(self).items() if value is not None}


class UIPreferenceDefaults(BaseModel):
    """The value each interface preference takes when the user has not chosen it: the instance's global settings."""

    theme: ThemePreference = Field(..., description="The global default_theme")
    chart_line_shape: ChartLineShape = Field(..., description="The global default_chart_line_shape")

    model_config = ConfigDict(extra="forbid")


class UserSettingsRead(BaseModel):
    """User settings response schema."""

    language: str = Field(..., description="Preferred language (en, it, fr, es)")
    base_currency: str = Field(..., description="Base currency for display (ISO 4217)")
    avatar_url: Optional[IconAddress] = Field(None, description="URL to user avatar image")
    ui_preferences: UIPreferences = Field(default_factory=UIPreferences, description="The interface preferences the user chose; a key left out follows ui_preference_defaults")
    ui_preference_defaults: UIPreferenceDefaults = Field(..., description="The global default of every interface preference")


class UserSettingsUpdate(BaseModel):
    """User settings update request. All fields optional; ``ui_preferences`` merges key by key, ``null`` removes a key."""

    language: Optional[str] = Field(None, min_length=2, max_length=5)
    base_currency: Optional[IsoCurrencyCode] = Field(None, min_length=3, max_length=3)
    avatar_url: Optional[StoredIconAddress] = Field(None, description="URL to user avatar image")
    ui_preferences: Optional[UIPreferences] = Field(None, description="The interface preferences to change: a key sent with a value is set, a key sent as null is removed, a key left out is kept")

    model_config = ConfigDict(extra="forbid")


# ============================================================================
# USER ONBOARDING
# ============================================================================


class OnboardingStepProgressItem(BaseModel):
    """Versioned state for one step inside a step-managed onboarding flow."""

    step_id: str
    status: OnboardingStatus
    version: int = Field(..., ge=1)
    current_version: int = Field(..., ge=1)
    update_available: bool
    created_at: UTCDateTime
    updated_at: UTCDateTime
    completed_at: Optional[UTCDateTime] = Field(None, exclude=True)  # CF-7b: off the wire, kept in the process
    skipped_at: Optional[UTCDateTime] = Field(None, exclude=True)

    model_config = ConfigDict(extra="forbid")


class OnboardingProgressItem(BaseModel):
    """Versioned state for one independent onboarding flow."""

    flow: OnboardingFlow
    status: OnboardingStatus
    version: int = Field(..., ge=1, description="Content version recorded for this user")
    current_version: int = Field(..., ge=1, description="Current content version supported by the server")
    update_available: bool = Field(..., description="A newer flow version is available for optional replay")
    created_at: UTCDateTime
    updated_at: UTCDateTime
    completed_at: Optional[UTCDateTime] = Field(None, exclude=True)  # CF-7b: off the wire, kept in the process
    skipped_at: Optional[UTCDateTime] = Field(None, exclude=True)
    steps: Optional[list[OnboardingStepProgressItem]] = None

    model_config = ConfigDict(extra="forbid")


class OnboardingProgressResponse(BaseModel):
    """Current user's onboarding state, ordered by the server flow registry."""

    flows: list[OnboardingProgressItem]

    model_config = ConfigDict(extra="forbid")


class OnboardingWelcomeSettings(BaseModel):
    """Preferences committed atomically when the welcome flow finishes."""

    language: Literal["en", "it", "fr", "es"]
    base_currency: IsoCurrencyCode = Field(..., min_length=3, max_length=3)
    avatar_url: Optional[StoredIconAddress] = Field(None)

    model_config = ConfigDict(extra="forbid")


class OnboardingTransitionRequest(BaseModel):
    """Complete or skip a flow rendered from a specific content version."""

    expected_version: int = Field(..., ge=1)
    welcome_settings: Optional[OnboardingWelcomeSettings] = None

    model_config = ConfigDict(extra="forbid")


class OnboardingStepTransitionRequest(BaseModel):
    """Complete or skip one step rendered from a specific content version."""

    expected_version: int = Field(..., ge=1)

    model_config = ConfigDict(extra="forbid")


# ============================================================================
# GLOBAL SETTINGS
# ============================================================================


class GlobalSettingRead(BaseModel):
    """Global setting response schema."""

    key: str = Field(..., description="Setting key")
    value: str = Field(..., description="Setting value (as string)")
    value_type: str = Field(..., description="Value type: string, int, bool, json")
    description: Optional[str] = Field(None, description="Human-readable description")
    updated_at: Optional[UTCDateTime] = Field(None, description="Last update timestamp")
    updated_by: Optional[int] = Field(None, exclude=True)  # CF-7b: off the wire, kept in the process

    model_config = {"from_attributes": True}


class GlobalSettingBulkItem(BaseModel):
    """Single global setting update item."""

    key: str
    value: str

    model_config = ConfigDict(extra="forbid")


class GlobalSettingBulkUpdate(BaseModel):
    """Bulk global setting update request."""

    items: list[GlobalSettingBulkItem]

    model_config = ConfigDict(extra="forbid")


PasswordLoginMode = Literal["on", "admins", "off"]
#: Why a password sign-in mode counts (``services/accounts/password_login.py``, ``password_login_state``).
PasswordLoginReason = Literal["setting", "variable", "no_provider", "not_proven", "managed", "invalid"]


class PasswordLoginAccountRead(BaseModel):
    """An account a choice would leave without a way in."""

    id: int
    username: str


class PasswordLoginChoiceRead(BaseModel):
    """One mode the administrator may choose, and what it would do."""

    mode: PasswordLoginMode
    refusal: Optional[str] = Field(None, description="Why it cannot be saved now, as a code: PASSWORD_LOGIN_NO_ADMIN, PASSWORD_LOGIN_NOT_PROVEN or PASSWORD_LOGIN_OFF_MANAGED")
    left_out: list[PasswordLoginAccountRead] = Field(..., description="The active accounts it would leave without a way in, by username")


class PasswordLoginRead(BaseModel):
    """Who may sign in with a password: the mode chosen, the one that counts now and why, and each choice."""

    chosen: PasswordLoginMode = Field(..., description="The mode the setting, or the variable that pins it, says")
    mode: PasswordLoginMode = Field(..., description="The mode in force")
    reason: PasswordLoginReason = Field(..., description="Why it is in force: setting, variable, no_provider, not_proven (off counts as admins until an administrator signs in from the provider), managed (off never counts) or invalid")
    locked: bool = Field(..., description="LIBREFOLIO_PASSWORD_LOGIN is set: the setting cannot be changed here")
    choices: list[PasswordLoginChoiceRead]


class GlobalSettingsListResponse(BaseListResponse[GlobalSettingRead]):
    """Response for listing all global settings."""


class GlobalSettingsInitializeResponse(BaseModel):
    """Response after initializing global settings with default values."""

    message: str = Field(..., description="Human-readable summary of the operation")


# ============================================================================
# SCHEDULER (ADMIN)
# ============================================================================


class SchedulerJobStateInfo(BaseModel):
    """Last-execution info for a single scheduler job."""

    last_run_at: Optional[str] = Field(None, description="ISO-8601 datetime (with timezone) of the last run")
    # CF-7b: the duration and the counts of the last run are off the wire: the log shows each run's.
    last_duration_s: Optional[float] = Field(None, exclude=True)
    last_status: Optional[str] = Field(None, description="Outcome of the last run: ok, partial, or error")
    last_items_ok: int | None = Field(default=None, exclude=True)
    last_items_err: int | None = Field(default=None, exclude=True)
    last_items_deferred: int = Field(0, exclude=True)
    retry_at: Optional[str] = Field(None, description="ISO-8601 datetime when the deferred items are retried, before the regular round; null when none")
    consecutive_failures: int = Field(0, description="Runs in a row that raised")
    next_attempt_at: Optional[str] = Field(None, description="ISO-8601 datetime before which the job does not run again after a run that raised; null when none")


class SchedulerStateResponse(BaseModel):
    """Scheduler state: last-run info for each job plus server/scheduler clocks."""

    current_price: SchedulerJobStateInfo
    history_sync: SchedulerJobStateInfo
    profile_read: SchedulerJobStateInfo = Field(..., description="The weekly read of the asset profiles from the enrichers (plan 68)")
    server_tz: str = Field(..., description="Server timezone (always UTC)")
    server_now_utc: str = Field(..., description="Current server UTC wall clock, HH:MM")
    scheduler_timezone: str = Field(..., description="IANA timezone used to evaluate scheduler days/times")


class SchedulerLogCurrentPriceItem(BaseModel):
    """Per-asset result inside a current-price refresh log entry."""

    asset_id: int | None = Field(default=None, exclude=True)  # CF-7b: the log shows the name
    name: str
    ok: bool
    icon_url: Optional[IconAddress] = None
    error: Optional[str] = None
    deferred: bool = Field(False, description="The provider was paused after too many requests: the item is retried later, neither ok nor failed")
    retry_after: Optional[float] = Field(None, description="With deferred: seconds of the provider's pause, when known")


class SchedulerLogHistoryAssetItem(BaseModel):
    """Per-asset result inside a history-sync log entry."""

    asset_id: int | None = Field(default=None, exclude=True)  # CF-7b: the log shows the name
    name: str
    status: str
    icon_url: Optional[IconAddress] = None
    errors: Optional[list[str]] = None
    provider: Optional[str] = None
    prices_changed: Optional[int] = None
    events_changed: Optional[int] = None
    points_changed: Optional[int] = Field(None, description="Legacy field name used by log entries written before prices_changed/events_changed existed")
    deferred: bool = Field(False, description="The provider was paused after too many requests: the item is retried later, neither ok nor failed")
    retry_after: Optional[float] = Field(None, description="With deferred: seconds of the provider's pause, when known")


class SchedulerLogHistoryFxItem(BaseModel):
    """Per-FX-pair result inside a history-sync log entry."""

    pair: str
    status: str
    base: Optional[str] = None
    quote: Optional[str] = None
    errors: Optional[list[str]] = None
    provider: Optional[str] = None
    points_changed: int
    deferred: bool = Field(False, description="The provider was paused after too many requests: the pair is retried later, neither ok nor failed")
    retry_after: Optional[float] = Field(None, description="With deferred: seconds of the provider's pause, when known")


class SchedulerLogCurrentPriceSummary(BaseModel):
    """Aggregate counts for a current-price refresh run."""

    ok: int
    err: int
    deferred: int = Field(0, description="Items deferred by a provider's pause, counted in neither ok nor err")


class SchedulerLogHistorySyncSummary(BaseModel):
    """Aggregate counts for a history-sync run."""

    assets_ok: int
    assets_err: int
    fx_ok: int
    fx_err: int
    assets_deferred: int = Field(0, description="Assets deferred by a provider's pause, counted in neither assets_ok nor assets_err")
    fx_deferred: int = Field(0, description="FX pairs deferred by a provider's pause, counted in neither fx_ok nor fx_err")


class SchedulerLogCurrentPriceEntry(BaseModel):
    """JSONL log entry for a current-price refresh run."""

    ts: str = Field(..., description="ISO-8601 timestamp (with timezone)")
    job: Literal["current_price"] = Field(json_schema_extra={"enum": ["current_price"]})
    duration_s: float
    status: str
    summary: SchedulerLogCurrentPriceSummary
    retry_at: Optional[str] = Field(None, description="ISO-8601 datetime when the deferred items are retried; null when none")
    items: list[SchedulerLogCurrentPriceItem]


class SchedulerLogHistorySyncEntry(BaseModel):
    """JSONL log entry for a history-sync run."""

    ts: str = Field(..., description="ISO-8601 timestamp (with timezone)")
    job: Literal["history_sync"] = Field(json_schema_extra={"enum": ["history_sync"]})
    duration_s: float
    status: str
    summary: SchedulerLogHistorySyncSummary
    retry_at: Optional[str] = Field(None, description="ISO-8601 datetime when the deferred items are retried; null when none")
    assets: list[SchedulerLogHistoryAssetItem]
    fx: list[SchedulerLogHistoryFxItem]


class SchedulerLogProfileReadItem(BaseModel):
    """One asset of a profile-read log entry: how its enrichers' read went."""

    asset_id: int | None = Field(default=None, exclude=True)  # CF-7b: the log shows the name
    name: str
    status: Literal["ok", "error", "deferred"] = Field(..., description="deferred: an enricher refused for too many requests")
    voices_written: int = Field(0, description="Profile voices written for the asset")
    error: Optional[str] = None
    icon_url: Optional[IconAddress] = None


class SchedulerLogProfileReadSummary(BaseModel):
    """Counts of a profile-read run, per asset."""

    ok: int = 0
    err: int = 0
    deferred: int = 0


class SchedulerLogProfileReadEntry(BaseModel):
    """JSONL log entry for a profile-read run (plan 68, B6)."""

    ts: str = Field(..., description="ISO-8601 timestamp (with timezone)")
    job: Literal["profile_read"] = Field(json_schema_extra={"enum": ["profile_read"]})
    duration_s: float
    status: str
    summary: SchedulerLogProfileReadSummary
    retry_at: Optional[str] = Field(None, description="ISO-8601 datetime when the deferred reads are retried; null when none")
    items: list[SchedulerLogProfileReadItem]


SchedulerLogEntry = Annotated[
    SchedulerLogCurrentPriceEntry | SchedulerLogHistorySyncEntry | SchedulerLogProfileReadEntry,
    Field(discriminator="job"),
]
"""Scheduler log entry, discriminated by the ``job`` field."""


class SchedulerLogResponse(BaseModel):
    """Scheduler job log entries, newest first."""

    entries: list[SchedulerLogEntry]


# ============================================================================
# PREDEFINED GLOBAL SETTINGS
# ============================================================================

GLOBAL_SETTINGS_DEFAULTS = {
    # Authentication & Security
    "session_ttl_hours": {
        "value": "24",
        "type": "int",
        "description": "Session cookie TTL in hours (default: 24)",
    },
    # Who may create an account; LIBREFOLIO_REGISTRATION, when set, pins it and the row is read-only. A new install
    # starts by invitation (decision 36): its first account can always be created, and an install upgraded with
    # accounts but no row keeps registration open (the data migration registration_invite_default).
    "registration_mode": {
        "value": "invite",
        "type": "str",
        "description": "Who may create an account: open, invite or disabled",
    },
    # Who may sign in with a password (services/accounts/password_login.py). It shows, saves and counts only with a
    # sign-in provider configured (LIBREFOLIO_OIDC_ISSUER); LIBREFOLIO_PASSWORD_LOGIN, when set, pins it.
    "password_login": {
        "value": "on",
        "type": "str",
        "description": "Who may sign in with a password: on (everyone), admins (administrators only) or off (nobody)",
    },
    # Read by services/email/verification.py (workstream E, developer decision 44): every account but the first waits for
    # an emailed link before it can sign in. It turns on only while an email with a link can go out.
    "require_email_verification": {
        "value": "false",
        "type": "bool",
        "description": "Require email verification for new users",
    },
    # File Upload
    "max_file_upload_mb": {
        "value": "10",
        "type": "int",
        "description": "Max file upload size in MB",
    },
    # Backup clean-up (FB-24): the kept backups, by total size and by age; 0 switches a rule off. A managed instance
    # gives rows nobody saved 250 MB and 30 days (global_settings_service), and refuses 0 MB.
    "backup_cleanup_max_mb": {
        "value": "0",
        "type": "int",
        "description": "Most megabytes the kept backups may take; the oldest go first, the latest is always kept (0 = no limit)",
    },
    "backup_cleanup_max_days": {
        "value": "0",
        "type": "int",
        "description": "Days a kept backup stays before it is removed, the latest is always kept (0 = keep for ever)",
    },
    # Space of the instance (FB-29): the limit of the space bar; 0 = no limit. LIBREFOLIO_STORAGE_LIMIT_MB wins over it.
    "storage_limit_mb": {
        "value": "0",
        "type": "int",
        "description": "Most megabytes the instance may take, for the space bar of the Files page (0 = no limit)",
    },
    # The check for a newer release (PV-U1): off and locked on a managed instance
    "update_check_enabled": {
        "value": "true",
        "type": "bool",
        "description": "The server asks GitHub for the latest release once an hour, when an administrator opens LibreFolio; off, only an administrator's explicit check asks",
    },
    # Market Data Scheduler
    "scheduler_enabled": {
        "value": "true",
        "type": "bool",
        "description": "Enable automatic market data sync (scheduler daemon)",
    },
    "scheduler_current_price_frequency_minutes": {
        "value": "10",
        "type": "int",
        "description": "Minutes between current-price refresh cycles (1-1440)",
    },
    "scheduler_history_sync_times": {
        "value": "06:00,23:00",
        "type": "str",
        "description": "Comma-separated HH:MM local times for history sync in scheduler_timezone",
    },
    "scheduler_history_sync_days": {
        "value": "mon,tue,wed,thu,fri,sat",
        "type": "str",
        "description": "Comma-separated days of week for history sync (mon,tue,wed,thu,fri,sat,sun)",
    },
    "scheduler_history_sync_horizon_days": {
        "value": "14",
        "type": "int",
        "description": "Rolling horizon in days for history sync (1-365)",
    },
    "scheduler_profile_read_days": {
        "value": "sat",
        "type": "str",
        "description": "Comma-separated days of week of the weekly read of the asset profiles from the enrichers (mon,…,sun)",
    },
    "scheduler_profile_read_times": {
        "value": "03:00",
        "type": "str",
        "description": "Comma-separated HH:MM local times of the weekly read of the asset profiles, in scheduler_timezone",
    },
    "scheduler_timezone": {
        "value": "UTC",
        "type": "str",
        "description": "IANA timezone used to store and evaluate scheduler history-sync days and times",
    },
    # Display
    "default_currency": {
        "value": "EUR",
        "type": "str",
        "description": "Default display currency for new users",
    },
    "default_language": {
        "value": "en",
        "type": "str",
        "description": "Default language for new users (en, it, fr, es)",
    },
    "default_theme": {
        "value": "auto",
        "type": "str",
        "description": "Theme of every user who has not chosen one (light, dark, auto)",
    },
    "default_chart_line_shape": {
        "value": "segments",
        "type": "str",
        "description": "Chart line shape of every user who has not chosen one (segments, steps, spline)",
    },
}


# ============================================================================
# GLOBAL SETTINGS CONSTRAINTS
# ============================================================================


@dataclass(frozen=True, slots=True)
class SettingConstraint:
    """What a global setting value may be beyond its storage type. Unset fields mean "no constraint"."""

    min: int | None = None
    max: int | None = None
    choices: tuple[str, ...] = ()
    format: Literal["hhmm_list", "weekday_list", "timezone", "currency"] | None = None


# The single source of the values a save accepts, one entry per key of GLOBAL_SETTINGS_DEFAULTS that
# has more than a type. Booleans need no entry: their type is their constraint.
GLOBAL_SETTINGS_CONSTRAINTS: dict[str, SettingConstraint] = {
    "session_ttl_hours": SettingConstraint(min=1, max=8760),
    "max_file_upload_mb": SettingConstraint(min=1, max=1024),
    "backup_cleanup_max_mb": SettingConstraint(min=0, max=1048576),
    "backup_cleanup_max_days": SettingConstraint(min=0, max=3650),
    "storage_limit_mb": SettingConstraint(min=0, max=10485760),
    "scheduler_current_price_frequency_minutes": SettingConstraint(min=1, max=1440),
    "scheduler_history_sync_times": SettingConstraint(format="hhmm_list"),
    "scheduler_history_sync_days": SettingConstraint(format="weekday_list"),
    "scheduler_history_sync_horizon_days": SettingConstraint(min=1, max=365),
    "scheduler_profile_read_days": SettingConstraint(format="weekday_list"),
    "scheduler_profile_read_times": SettingConstraint(format="hhmm_list"),
    "scheduler_timezone": SettingConstraint(format="timezone"),
    "default_currency": SettingConstraint(format="currency"),
    "default_language": SettingConstraint(choices=("en", "it", "fr", "es")),
    "default_theme": SettingConstraint(choices=("light", "dark", "auto")),
    "default_chart_line_shape": SettingConstraint(choices=("segments", "steps", "spline")),
    "registration_mode": SettingConstraint(choices=("open", "invite", "disabled")),
    "password_login": SettingConstraint(choices=("on", "admins", "off")),
}

_BOOL_WORDS = {"true": "true", "1": "true", "yes": "true", "on": "true", "false": "false", "0": "false", "no": "false", "off": "false"}
_WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_INT_RE = re.compile(r"[+-]?\d+")
_HHMM_RE = re.compile(r"(\d{1,2}):(\d{2})")
_CURRENCY_RE = re.compile(r"[A-Z]{3}")


@lru_cache(maxsize=1)
def _server_timezones() -> frozenset[str]:
    """The IANA names this server can resolve; empty when it has no timezone database."""
    return frozenset(zoneinfo.available_timezones())


def _check_int(text: str, constraint: SettingConstraint) -> str:
    if not _INT_RE.fullmatch(text):
        raise ValueError("must be an integer")
    number = int(text)
    if (constraint.min is not None and number < constraint.min) or (constraint.max is not None and number > constraint.max):
        raise ValueError(f"must be an integer from {constraint.min} to {constraint.max}")
    return str(number)


def _check_hhmm_list(text: str) -> str:
    times = [part.strip() for part in text.split(",") if part.strip()]
    if not times:
        raise ValueError("must list at least one HH:MM time")
    for part in times:
        match = _HHMM_RE.fullmatch(part)
        if match is None or int(match[1]) > 23 or int(match[2]) > 59:
            raise ValueError(f"'{part}' is not an HH:MM time")
    return text


def _check_weekday_list(text: str) -> str:
    days = [part.strip().lower() for part in text.split(",") if part.strip()]
    if not days:
        raise ValueError("must list at least one day")
    for day in days:
        if day not in _WEEKDAYS:
            raise ValueError(f"'{day}' is not one of {','.join(_WEEKDAYS)}")
    return text


def _check_timezone(text: str) -> str:
    # Without a timezone database the server cannot tell; the scheduler then treats times as UTC, as before.
    known = _server_timezones()
    if not text or (known and text not in known):
        raise ValueError(f"'{text}' is not an IANA timezone known to the server")
    return text


def _check_currency(text: str) -> str:
    code = text.upper()
    if not _CURRENCY_RE.fullmatch(code) or pycountry.currencies.get(alpha_3=code) is None:
        raise ValueError(f"'{text}' is not an ISO 4217 currency code")
    return code


_FORMAT_CHECKS: dict[str, Callable[[str], str]] = {
    "hhmm_list": _check_hhmm_list,
    "weekday_list": _check_weekday_list,
    "timezone": _check_timezone,
    "currency": _check_currency,
}


def validate_global_setting_value(key: str, value: str, value_type: str) -> str:
    """The value to store for a global setting, or ValueError saying why it is refused.

    The storage type is checked first, then the key's entry in GLOBAL_SETTINGS_CONSTRAINTS. Stored values are
    normalised where the meaning cannot change: booleans as ``true``/``false``, integers as plain digits,
    currencies upper-case, surrounding whitespace removed.
    """
    constraint = GLOBAL_SETTINGS_CONSTRAINTS.get(key, SettingConstraint())
    text = value.strip()
    if value_type == "int":
        return _check_int(text, constraint)
    if value_type == "bool":
        canonical = _BOOL_WORDS.get(text.lower())
        if canonical is None:
            raise ValueError("must be true or false")
        return canonical
    if value_type == "json":
        try:
            json.loads(value)
        except json.JSONDecodeError:
            raise ValueError("must be valid JSON") from None
        return value
    if constraint.choices and text not in constraint.choices:
        raise ValueError(f"must be one of {', '.join(constraint.choices)}")
    return _FORMAT_CHECKS[constraint.format](text) if constraint.format else text


# ============================================================================
# SETTINGS REGISTRY
# ============================================================================


@dataclass(frozen=True, slots=True)
class SettingSpec:
    """
    Declarative metadata for one known setting.

    Attributes:
        key: Storage key — the `GlobalSetting` row key for global settings,
            the `UserSettings` column name for per-user settings.
        location: Where the setting lives: "user" (typed column on the
            per-user UserSettings row) or "global" (key-value row in the
            admin-managed GlobalSetting table).
        value_type: Stored value type ("str", "int", "bool", "json").
        description: One-line human-readable summary.
    """

    key: str
    location: Literal["user", "global"]
    value_type: str
    description: str


def _global_spec(key: str) -> SettingSpec:
    """Build a global SettingSpec, deriving type/description from GLOBAL_SETTINGS_DEFAULTS (single source)."""
    config = GLOBAL_SETTINGS_DEFAULTS[key]
    return SettingSpec(key=key, location="global", value_type=config["type"], description=config["description"])


class SETTINGS_REGISTRY:
    """
    Central registry of every known setting key.

    Two storage models, one lookup point:

    - `SETTINGS_REGISTRY.user` — per-user preferences held as typed columns on
      the UserSettings row (one row per user);
    - `SETTINGS_REGISTRY.global_` — instance-wide settings held as key-value
      rows in the GlobalSetting table (admin-managed; defaults seeded from
      GLOBAL_SETTINGS_DEFAULTS, which stays the single source of defaults).

    Call sites reference registry constants instead of re-declaring raw string
    literals:

        await get_setting_value(session, SETTINGS_REGISTRY.global_.DEFAULT_CURRENCY.key, "EUR")

    Alembic migrations and tests that deliberately exercise raw keys are the
    legitimate exceptions.
    """

    class user:
        """Per-user settings — typed columns on the UserSettings row."""

        BASE_CURRENCY = SettingSpec(key="base_currency", location="user", value_type="str", description="Base currency for display (ISO 4217)")
        LANGUAGE = SettingSpec(key="language", location="user", value_type="str", description="Preferred language (en, it, fr, es)")
        UI_PREFERENCES = SettingSpec(key="ui_preferences", location="user", value_type="json", description="Interface preferences the user chose (UIPreferences); an absent key follows its global default")
        AVATAR_URL = SettingSpec(key="avatar_url", location="user", value_type="str", description="URL to user avatar image")

        @classmethod
        def all(cls) -> tuple[SettingSpec, ...]:
            """All registered per-user setting specs."""
            return tuple(v for v in vars(cls).values() if isinstance(v, SettingSpec))

    class global_:
        """Global settings — key-value rows in the GlobalSetting table."""

        # Authentication & Security
        SESSION_TTL_HOURS = _global_spec("session_ttl_hours")
        REGISTRATION_MODE = _global_spec("registration_mode")
        PASSWORD_LOGIN = _global_spec("password_login")
        REQUIRE_EMAIL_VERIFICATION = _global_spec("require_email_verification")
        # File Upload
        MAX_FILE_UPLOAD_MB = _global_spec("max_file_upload_mb")
        # Backup clean-up
        BACKUP_CLEANUP_MAX_MB = _global_spec("backup_cleanup_max_mb")
        BACKUP_CLEANUP_MAX_DAYS = _global_spec("backup_cleanup_max_days")
        # Space of the instance
        STORAGE_LIMIT_MB = _global_spec("storage_limit_mb")
        UPDATE_CHECK_ENABLED = _global_spec("update_check_enabled")
        # Market Data Scheduler
        SCHEDULER_ENABLED = _global_spec("scheduler_enabled")
        SCHEDULER_CURRENT_PRICE_FREQUENCY_MINUTES = _global_spec("scheduler_current_price_frequency_minutes")
        SCHEDULER_HISTORY_SYNC_TIMES = _global_spec("scheduler_history_sync_times")
        SCHEDULER_HISTORY_SYNC_DAYS = _global_spec("scheduler_history_sync_days")
        SCHEDULER_HISTORY_SYNC_HORIZON_DAYS = _global_spec("scheduler_history_sync_horizon_days")
        SCHEDULER_PROFILE_READ_DAYS = _global_spec("scheduler_profile_read_days")
        SCHEDULER_PROFILE_READ_TIMES = _global_spec("scheduler_profile_read_times")
        SCHEDULER_TIMEZONE = _global_spec("scheduler_timezone")
        # Display
        DEFAULT_CURRENCY = _global_spec("default_currency")
        DEFAULT_LANGUAGE = _global_spec("default_language")
        DEFAULT_THEME = _global_spec("default_theme")
        DEFAULT_CHART_LINE_SHAPE = _global_spec("default_chart_line_shape")

        @classmethod
        def all(cls) -> tuple[SettingSpec, ...]:
            """All registered global setting specs (one per GLOBAL_SETTINGS_DEFAULTS entry)."""
            return tuple(v for v in vars(cls).values() if isinstance(v, SettingSpec))


# ============================================================================
# CACHE ADMIN
# ============================================================================


class CacheStatusEntry(BaseModel):
    """Status of a single named cache."""

    name: str = Field(..., description="Unique cache name")
    current_size: int = Field(..., description="Current number of entries")
    maxsize: int = Field(..., description="Maximum number of entries before W-TinyLFU eviction")
    ttl_seconds: float = Field(..., description="Default time-to-live for entries, in seconds")


class CacheStatusResponse(BaseListResponse[CacheStatusEntry]):
    """Response for listing all registered caches with their stats."""


class CacheClearResponse(BaseModel):
    """Response after clearing one or all caches."""

    cleared_count: int = Field(..., description="Number of caches cleared (1 for a single-cache clear)")
    name: Optional[str] = Field(None, description="Name of the cleared cache (null when clearing all)")
    message: str = Field(..., description="Human-readable summary of the operation")
