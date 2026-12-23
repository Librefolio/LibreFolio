"""Schemas of the plugin settings API: ``GET /api/v1/settings/plugins`` and ``PATCH /api/v1/settings/plugins/bulk``.

The catalogue lists, for each plugin that declares settings, whether it is configured, and its fields with their state
for the caller: the value of a plain field, and for a secret only whether it is set and readable. **A secret never
travels back**: no read schema has a field for its value. It is written in ``secret_value`` (``format: password``,
write-only), which no response and no validation message ever repeats: the route also drops the ``input`` FastAPI would
echo in a 422.

A write is all or nothing (the contract of the settings write path): every item is checked, each refusal gets its
code, and when one item is refused nothing is written — the answer is a 422 whose ``detail.results`` lists every item.
"""

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AllowInfNan, Field, SecretStr

from backend.app.schemas.common import IconAddress, StrictModel


# ``group`` is a shared settings group: the values several plugins read (project 76), listed and written like a plugin
# of its own. Kept out of the docstring: a multi-line docstring breaks the generated client (lot E2b).
class PluginSettingFamily(StrEnum):
    """The plugin families whose plugins may declare settings, and group, a shared settings group."""

    ASSET = "asset"
    FX = "fx"
    BRIM = "brim"
    TOOL = "tool"
    ENRICHER = "enricher"
    GROUP = "group"


class PluginSettingScope(StrEnum):
    """``system``: one value for the instance, written by an administrator; ``user``: each user's own value."""

    USER = "user"
    SYSTEM = "system"


class PluginSettingType(StrEnum):
    STRING = "string"
    NUMBER = "number"
    INTEGER = "integer"
    BOOLEAN = "boolean"
    SELECT = "select"


class PluginSettingSource(StrEnum):
    """Where a field's value comes from: an environment variable, a saved value, the declared default, or nowhere."""

    ENV = "env"
    DB = "db"
    DEFAULT = "default"
    NONE = "none"


class PluginSettingProblem(StrEnum):
    """Why a field has no usable value although something sets it.

    ``unreadable``: a saved secret the current instance key cannot read (a lost or replaced key, a restore without it):
    enter it again. ``invalid_env``: the variable that sets it holds a value the field refuses, or a ``_FILE`` that
    cannot be read. ``invalid_stored``: a saved value the field refuses now; the default applies.
    """

    UNREADABLE = "unreadable"
    INVALID_ENV = "invalid_env"
    INVALID_STORED = "invalid_stored"


class PluginSettingErrorCode(StrEnum):
    """Why a write item is refused."""

    UNKNOWN_FIELD = "UNKNOWN_FIELD"
    FORBIDDEN_SCOPE = "FORBIDDEN_SCOPE"
    LOCKED_BY_ENV = "LOCKED_BY_ENV"
    INVALID_VALUE = "INVALID_VALUE"


#: A plain value as it travels in JSON. A number is finite: infinity and NaN are refused here, at the edge (H-32), as
#: ``fields.validate_value`` refuses them before a value is saved.
PluginSettingPlainValue = str | int | Annotated[float, AllowInfNan(False)] | bool


class PluginSettingOptionRead(StrictModel):
    """One choice of a ``select`` field."""

    value: str
    label: str = Field(..., description="English label, the fallback when the interface has no translation")
    label_key: str | None = Field(None, description="i18n key of the label, declared by the plugin")


class PluginSettingFieldRead(StrictModel):
    """One field of a plugin, as the caller sees it."""

    key: str
    type: PluginSettingType
    scope: PluginSettingScope
    secret: bool
    required: bool = Field(..., description="Without a value the plugin answers NOT_CONFIGURED")
    label: str = Field(..., description="English label, the fallback when the interface has no translation")
    description: str
    label_key: str | None = None
    description_key: str | None = None
    missing_key: str | None = Field(None, description="i18n key of the field named in a sentence, with its article («the API key»): the «to configure» window's text; the label when null (project 76, N3a2)")
    options: list[PluginSettingOptionRead] = Field(default_factory=list)
    min_length: int | None = None
    max_length: int | None = None
    minimum: float | None = None
    maximum: float | None = None
    default: PluginSettingPlainValue | None = Field(None, description="The declared default; a secret has none")
    value: PluginSettingPlainValue | None = Field(None, description="The current value of a plain field; never set for a secret")
    is_set: bool = Field(..., description="An environment variable or a saved value sets the field (readable or not); a default does not count")
    source: PluginSettingSource
    locked: bool = Field(..., description="An environment variable sets the field: it cannot be written here")
    env_variable: str | None = Field(None, description="The variable that sets a locked field (administrators only)")
    editable: bool = Field(..., description="The caller may write this field now")
    problem: PluginSettingProblem | None = None
    updated_at: datetime | None = Field(None, description="When the saved value last changed")


class PluginSettingsPluginRef(StrictModel):
    """A plugin named by another entry: the plugins that read a shared group."""

    family: PluginSettingFamily
    plugin_code: str
    plugin_name: str


class PluginCallWindow(StrictModel):
    """One window of a plugin's call counter (project 76, U4): its calls now, its limit, when it ends."""

    window: Literal["minute", "hour", "day", "week", "month"] = Field(..., description="The calendar window, UTC")
    count: int = Field(..., ge=0, description="The calls counted in the window of now (0 when its stored window is older)")
    limit: int | None = Field(None, description="The instance's limit of the window; null when there is none, or when the managed profile hides it (its variable locks it)")
    resets_at: datetime = Field(..., description="The end of the window of now, aware UTC: when the count starts again")
    full: bool = Field(..., description="The window is full (count at its limit): calls are refused until resets_at. Judged on the real limit, a hidden one too")


class PluginCallUsage(StrictModel):
    """The call counter of the entry that owns it (project 76, U4): a plugin that reaches an external service and reads no
    credit-sharing group, or a group with ``shares_credits``. Read from the database only, never from the source."""

    family: str = Field(..., description="The owner's family: a plugin family, or `group`")
    plugin_code: str = Field(..., description="The owner: the plugin's code, or the group's name")
    windows: list[PluginCallWindow] = Field(default_factory=list, description="minute, hour, day, week, month, in that order")


class PluginSettingsPluginRead(StrictModel):
    """A plugin and its fields; or a shared settings group (``family="group"``, ``plugin_code`` its name) and its fields."""

    family: PluginSettingFamily
    plugin_code: str
    plugin_name: str
    icon_url: IconAddress | None = Field(None, description="The plugin's icon, as its family's provider list publishes it (a remote URL or a path of this instance); for a shared group, the icon of the first plugin that reads it; null when there is none, and the app shows a neutral icon")
    configured: bool = Field(
        ...,
        description="Every required field has a usable value and no environment variable is invalid: otherwise the plugin answers its calls with NOT_CONFIGURED. Judged on every field, the ones not listed here too, and for a plugin on the fields of the groups it reads",
    )
    fields: list[PluginSettingFieldRead]
    groups: list[str] = Field(default_factory=list, description="The shared settings groups the plugin reads, by name: their fields are listed in the groups' own entries")
    used_by: list[PluginSettingsPluginRef] = Field(default_factory=list, description="For a group: the plugins that read it")
    name_key: str | None = Field(None, description="For a group: the i18n key of its name; plugin_name is the English fallback")
    call_usage: PluginCallUsage | None = Field(None, description="The calls counted and the limits, on the entry that owns the count (project 76, U4); null elsewhere, and when the counts cannot be read")
    reason: Literal["missing_fields", "invalid_locked_setting"] | None = Field(
        None,
        description="Why it is not configured, the reason of the boundary's own check (N1/N2): `missing_fields` (a value to set) or `invalid_locked_setting` (an environment variable that locks a field has an invalid value, fixed on the server); null when configured (project 76, U5b)",
    )
    description: str | None = Field(None, description="The plugin's own description in English, as its family's list publishes it (an exchange-rate source, an import plugin, a shared group); null when it has none. The search of the Plugins tab reads it (project 76, S2a)")
    description_key: str | None = Field(None, description="For a group: the i18n key of its description; description is the English fallback")
    description_i18n: dict[str, str] = Field(default_factory=dict, description="The description's translations by language code, when the plugin has them (the exchange-rate sources); empty otherwise")


class PluginSettingsCatalogResponse(StrictModel):
    """Every plugin that declares settings the caller can see, with their state for the caller."""

    plugins: list[PluginSettingsPluginRead]


class PluginSettingWriteItem(StrictModel):
    """One field to write or to clear.

    A plain value goes in ``value``, a secret in ``secret_value``; ``clear`` deletes the saved value, so the default
    (or nothing) applies again. Exactly one of the three.
    """

    family: PluginSettingFamily
    plugin_code: str = Field(..., min_length=1, max_length=64)
    field_key: str = Field(..., min_length=1, max_length=64)
    scope: PluginSettingScope
    value: PluginSettingPlainValue | None = Field(None, description="The new value of a plain field")
    secret_value: SecretStr | None = Field(None, description="The new value of a secret field: write-only, never returned")
    clear: bool = Field(False, description="Delete the saved value")


class PluginSettingsBulkWrite(StrictModel):
    """The items of one write: all are applied, or none."""

    items: list[PluginSettingWriteItem] = Field(..., min_length=1, max_length=100)


class PluginSettingWriteResult(StrictModel):
    """The outcome of one item. ``message`` says why it was refused, never with the value."""

    family: PluginSettingFamily
    plugin_code: str
    field_key: str
    scope: PluginSettingScope
    success: bool
    error_code: PluginSettingErrorCode | None = None
    message: str | None = None


class PluginSettingsWriteResponse(StrictModel):
    """Every item written. A refused write answers 422 with the same shape in ``detail``, and writes nothing."""

    results: list[PluginSettingWriteResult]
    success_count: int
