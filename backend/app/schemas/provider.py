"""
Provider Assignment Schemas (FA + FX).

This module contains Pydantic models for provider assignment operations across
both Financial Assets (FA) and Foreign Exchange (FX) systems.

**Naming Conventions**:
- FA prefix: Financial Assets (asset pricing providers like yfinance, cssscraper)
- FX prefix: Foreign Exchange (FX rate providers like ECB, FED, BOE, SNB)

**Domain Coverage**:
- Provider discovery and metadata (ProviderInfo classes)
- Provider assignment to assets/pairs (Assignment classes)
- Bulk assignment operations (BulkAssign/Remove classes)

**Design Notes**:
- No backward compatibility maintained during refactoring
- All models use Pydantic v2 with strict validation
- Field descriptions included for OpenAPI documentation

**Structure**:
- Provider Info: Discovery and metadata retrieval
- Assignment Operations: Assign/remove providers to/from assets
- Bulk Operations: Batch processing for efficiency
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, List, Literal, Optional

from pydantic import ConfigDict, Field, field_validator, model_validator

from backend.app.db.models import IdentifierType, ProviderInputType
from backend.app.schemas.common import BaseBulkResponse, BaseDeleteResult, IconAddress, SafeDecimal, StrictModel
from backend.app.utils.json_utils import ensure_json_safe

# Note: AssetProviderRegistry is imported inside validators to avoid circular imports

# ============================================================================
# FA PROVIDER KIND
# ============================================================================


class FAProviderKind(StrEnum):
    """
    Classifies an asset pricing provider by how it produces its data.

    Semantic classification consumed by backend (to gate algorithmic branches
    without hardcoding provider codes) and frontend (to choose labels like
    'Sync' vs 'Regenerate', or to decide whether a params change requires a
    destructive confirm).

    Values:
    - 'online_scraper': Fetches raw data from an external source (HTTP API,
      web scraping, market data feed). Examples: yfinance, justetf, cssscraper,
      mockprov. Changing provider_params does NOT invalidate historical data.
    - 'parametric_generation': Generates the series deterministically from
      provider_params (no external source). Examples: scheduled_investment
      (BTP-style fixed-income schedules). Changing provider_params means the
      previous series is obsolete by definition — callers must wipe existing
      data + regenerate to stay consistent.

    Future kinds may include 'manual_only' (no sync) or 'hybrid_cash_account'.
    """

    ONLINE_SCRAPER = "online_scraper"
    PARAMETRIC_GENERATION = "parametric_generation"


# ============================================================================
# FA PROVIDER TIER
# ============================================================================


#: The search priority of a provider that declares none: lower comes first (F21).
DEFAULT_SEARCH_PRIORITY = 100


class FAProviderTier(StrEnum):
    """Where an asset pricing provider stands in the asset search (F21).

    Values:
    - 'premium': a source the instance vouches for, typically licensed data with a contract behind it. When at least
      one premium provider is available, the search lists its results first.
    - 'community': every other source: public web pages, unofficial APIs, a plugin added to the instance. The default.

    The plugin declares it (AssetSourceProvider.tier); LIBREFOLIO_ASSET_PROVIDERS_PREMIUM overrides it
    (services/assets/provider_policy.py). No backticks here: this text reaches the generated client inside a
    JavaScript template literal.
    """

    PREMIUM = "premium"
    COMMUNITY = "community"


# ============================================================================
# FA VOLUME KIND
# ============================================================================


class FAVolumeKind(StrEnum):
    """Semantic meaning of a provider's volume field, when meaningful.

    Mirrors backend.app.schemas.signals.SignalVolumeKind but is kept as an
    independent enum so asset-provider schemas do not depend on the signal
    contract module; the two are mapped 1:1 by value where capability is
    propagated into signal execution (see AssetSourceService).
    """

    UNKNOWN = "unknown"
    TRADED_SHARES = "traded_shares"


# ============================================================================
# FA PROVIDER PARAM FIELD
# ============================================================================


class FAProviderParamField(StrictModel):
    """Single field definition for provider_params form.

    Used by the frontend to generate dynamic forms for provider configuration.
    """

    key: str = Field(..., description="Parameter key name")
    type: str = Field(..., description="Field type: 'string', 'number', 'select', 'json'")
    required: bool = Field(..., description="Whether this field is required")
    label: Optional[str] = Field(None, description="Short inline caption; when present, shown as the field label and `description` moves to the info tooltip")
    description: str = Field("", description="Human-readable help text (long form, shown in tooltip when `label` is set)")
    options: Optional[List[str]] = Field(None, description="Options for 'select' type")
    option_labels: Optional[dict[str, str]] = Field(None, description="Display labels for select options (value → label)")
    default: Optional[Any] = Field(None, description="Default value")
    placeholder: Optional[str] = Field(None, description="Placeholder text for the input field")
    help_url: Optional[str] = Field(None, description="URL to documentation or help page for this field")


# ============================================================================
# FA PROVIDER INFO
# ============================================================================


class FAProviderAttribution(StrictModel):
    """The line a provider's terms ask the interface to show with its prices (project 76, P4): a short text and the
    link to the provider's site, e.g. CoinGecko's «Powered by CoinGecko». A constant of the plugin: never a setting,
    never built from an identifier."""

    text: str = Field(..., min_length=1, max_length=80, description="The words the provider's terms ask for, shown as they are (a brand phrase, not translated)")
    url: str = Field(..., max_length=200, description="The provider's site, https only")

    @field_validator("url")
    @classmethod
    def https_only(cls, value: str) -> str:
        """A link the interface opens: https only, never a script, a relative path or plain http."""
        if not value.startswith("https://") or len(value) <= len("https://"):
            raise ValueError("an attribution link is an https:// address")
        return value


class FAProviderInfo(StrictModel):
    """Information about a single Financial Asset pricing provider.

    Used for provider discovery and capability inspection.
    """

    code: str = Field(..., description="Provider code (e.g., yfinance, cssscraper)")
    name: str = Field(..., description="Provider full name")
    description: str = Field(..., description="Provider description")
    icon_url: Optional[IconAddress] = Field(None, description="Provider icon URL (hardcoded)")
    kind: FAProviderKind = Field(
        default=FAProviderKind.ONLINE_SCRAPER,
        description=(
            "Provider kind: 'online_scraper' for providers that fetch raw data from an external "
            "source (yfinance, justetf, cssscraper), 'parametric_generation' for providers that "
            "generate the series deterministically from provider_params (scheduled_investment). "
            "Consumers use this to gate destructive-confirm flows (params change on a parametric "
            "provider requires wipe+regenerate) and to pick UI labels."
        ),
    )
    supports_search: bool = Field(..., description="Whether provider supports asset search")
    tier: FAProviderTier = Field(
        FAProviderTier.COMMUNITY,
        description="Where the provider stands in the asset search (F21): 'premium' results come first when at least one premium provider is available. The plugin's declaration, or LIBREFOLIO_ASSET_PROVIDERS_PREMIUM when it is set",
    )
    priority: int = Field(
        DEFAULT_SEARCH_PRIORITY,
        ge=0,
        description="The provider's position in the asset search, lower first (F21). The plugin's search_priority; with LIBREFOLIO_ASSET_PROVIDERS_ORDER, the listed providers get 0, 1, 2… in that order, and the others follow, at the length of the list plus their declared priority",
    )
    params_schema: List[FAProviderParamField] = Field(default_factory=list, description="Form field definitions for provider_params")
    accepted_identifier_types: List[str] = Field(default_factory=list, description="Identifier types accepted by this provider")
    provider_help_url: Optional[str] = Field(None, description="URL to provider documentation")
    attribution: Optional[FAProviderAttribution] = Field(None, description="The line its terms ask the interface to show with its prices, with its link (CoinGecko: «Powered by CoinGecko»); null when its terms ask none (project 76, P4)")
    configured: bool = Field(True, description="False when a required setting of the plugin, or of a shared group it reads, has no value for the caller: every call would answer NOT_CONFIGURED (plan 76, N1). The same rule as the call")
    missing_settings: list[str] = Field(default_factory=list, description="The settings to set, `<group>.<field>` for a shared group's; in the managed profile a field an environment variable locks is never named (decision N2)")
    missing_reason: Optional[str] = Field(None, description="Why it is not configured (N2b): `missing_fields` (a value to set) or `invalid_locked_setting` (an environment variable that locks a field has an invalid value: it is fixed on the server); null when configured")
    invalid_variables: list[str] = Field(default_factory=list, description="The environment variables with an invalid value, outside the managed profile; empty otherwise")
    supports_meaningful_volume: bool = Field(
        False,
        exclude=True,
        description=(
            "Whether this provider's `volume` field represents real, comparable "
            "trading activity (e.g. exchange-traded share volume) rather than being "
            "absent, synthetic, or of unverified origin. Declared authoritatively only "
            "when the source's semantics are unambiguous (e.g. Yahoo Finance, Borsa "
            "Italiana traded instruments); defaults to False for NAV-based, synthetic, "
            "or unknown sources so volume-dependent signals (e.g. MFI, OBV) fail closed."
        ),
    )
    volume_kind: FAVolumeKind = Field(
        FAVolumeKind.UNKNOWN,
        exclude=True,
        description="Semantic kind of the volume field when supports_meaningful_volume is true.",
    )

    @model_validator(mode="after")
    def validate_volume_capability(self) -> FAProviderInfo:
        if not self.supports_meaningful_volume and self.volume_kind != FAVolumeKind.UNKNOWN:
            raise ValueError("volume_kind requires supports_meaningful_volume=true")
        return self


# ============================================================================
# FX PROVIDER INFO
# ============================================================================


class FXProviderInfo(StrictModel):
    """Information about a single FX rate provider.

    Used for FX provider discovery and capability inspection.
    """

    code: str = Field(..., description="Provider code (e.g., ECB, FED, BOE, SNB)")
    name: str = Field(..., description="Provider full name")
    base_currencies: List[str] = Field(..., description="Supported base currencies")
    description: Optional[str] = Field(None, description="Provider description")


# ============================================================================
# FA PROVIDER CONFIG BASE
# ============================================================================


class FAProviderConfigBase(StrictModel):
    """Base provider configuration — minimal set for probe/test operations.

    Contains only the fields needed to identify and configure a provider,
    without persistence-related fields (asset_id, etc.).

    Used as input for probe/test-config endpoint.
    Child classes extend this for assignment (FAProviderAssignmentItem)
    and probe requests (FAProviderProbeRequest).
    """

    provider_code: str = Field(..., description="Provider code (yfinance, cssscraper, scheduled_investment, etc.)")
    identifier: str = Field(..., description="Asset identifier for this provider (ticker, ISIN, UUID, URL, etc.)")
    identifier_type: str = Field(..., description="Provider input type (TICKER, ISIN, URL, AUTO_GENERATED, COINGECKO_ID) — mapped to IdentifierType on save")
    provider_params: Optional[dict[str, Any]] = Field(None, description="Provider-specific configuration (JSON)")

    @field_validator("provider_params", mode="before")
    @classmethod
    def validate_provider_params_json(cls, value: Any) -> Any:
        """JSON values only, a finite number included (H-34): a NaN or an Infinity inside would be stored as it is and read
        back as null."""
        return ensure_json_safe(value, "provider_params")

    @model_validator(mode="after")
    def validate_provider_params_with_plugin(self):
        """Validate provider_params using the plugin's validate_params method."""
        from backend.app.services.assets.base import AssetSourceError  # noqa: PLC0415 — lazy import / avoid circular
        from backend.app.services.assets.registry import AssetProviderRegistry  # noqa: PLC0415 — avoid circular import

        provider = AssetProviderRegistry.get_provider_instance(self.provider_code)
        if not provider:
            raise ValueError(f"Unknown provider code: {self.provider_code}")

        try:
            provider.validate_params(self.provider_params)
        except AssetSourceError as e:
            raise ValueError(f"Invalid provider_params for {self.provider_code}: {e.message}") from e
        except Exception as e:
            raise ValueError(f"Provider validation error for {self.provider_code}: {e!s}") from e

        return self


# ============================================================================
# FA PROVIDER ASSIGNMENT
# ============================================================================


class FAProviderAssignmentItem(FAProviderConfigBase):
    """FA provider assignment — extends config base with persistence fields.

    Links an asset to a pricing provider with identifier and parameters.

    Fields:
    - identifier: How the provider identifies this asset (ticker, ISIN, UUID, URL, etc.)
    - identifier_type: Type of identifier (TICKER, ISIN, UUID, OTHER, etc.)
    - provider_params: Provider-specific configuration (e.g., FAScheduledInvestmentSchedule for scheduled_investment)
    """

    asset_id: int = Field(..., description="Asset ID")


class FAProviderAssignmentReadItem(StrictModel):
    """Provider assignment read response (includes all fields).

    Used for GET /assets/provider/assignments endpoint.
    """

    asset_id: int = Field(..., description="Asset ID")
    provider_code: str = Field(..., description="Provider code")
    identifier: Optional[str] = Field(None, description="Asset identifier for provider (NULL for AUTO_GENERATED providers like scheduled_investment)")
    identifier_type: ProviderInputType = Field(..., description=f"Provider input type ({', '.join([a.value for a in ProviderInputType])})")
    provider_params: Optional[dict[str, Any]] = Field(None, description="Provider configuration")
    last_fetch_at: Optional[str] = Field(None, description="Last fetch timestamp (ISO format)")
    provider_url: Optional[str] = Field(None, description="Auto-generated URL to provider page")


class FAProviderAssignmentResult(StrictModel):
    """Result of single FA provider assignment."""

    asset_id: int
    success: bool
    message: str


class FABulkAssignResponse(BaseBulkResponse[FAProviderAssignmentResult]):
    """Response for bulk FA provider assignment."""


# ============================================================================
# FA PROVIDER REMOVAL
# ============================================================================


class FAProviderRemovalResult(BaseDeleteResult):
    """Result of single FA provider removal."""

    model_config = ConfigDict(extra="forbid")

    asset_id: int = Field(..., description="Asset ID")
    # CF-7a-bis: off the wire since CF-2, and optional so the model reads back its answer. It stays on the model only
    # because `BaseDeleteResult` declares it for every delete result; nothing reads it.
    deleted_count: int | None = Field(default=None, ge=0, exclude=True, description="Number of assignments removed: always 0 or 1")
    # Inherits from BaseDeleteResult:
    # - success: bool
    # - message: Optional[str]


class FABulkRemoveResponse(BaseBulkResponse[FAProviderRemovalResult]):
    """Response for bulk FA provider removal."""


# ============================================================================
# FA PROVIDER CHANGE IMPACT (DRY-RUN, X5-1)
# ============================================================================


class FAProviderImpactRequest(StrictModel):
    """What the user is about to do to the providers of some assets: the assignments to save and the ones to remove.

    The assignments are the items ``POST /assets/provider`` takes; the removals are the asset ids ``DELETE
    /assets/provider`` takes. Nothing is written.
    """

    assignments: List[FAProviderAssignmentItem] = Field(default_factory=list, description="Assignments to save (change of provider or of its parameters)")
    removals: List[int] = Field(default_factory=list, description="Asset ids whose provider assignment would be removed")


class FAProviderImpactSplit(StrictModel):
    """A SPLIT the change would delete while incoming adjustments linked to it have no purchase cost (the hard refusal)."""

    event_id: int | None = Field(default=None, exclude=True)
    date: str = Field(..., description="Event date (ISO)")
    transaction_ids: List[int] = Field(..., description="The adjustments the caller can see")
    hidden_transactions_count: int = Field(..., description="The adjustments on brokers the caller has no access to")


class FAProviderImpactResult(StrictModel):
    """What one assignment or removal would delete, counted before anything is written.

    ``reason``: ``params_changed`` / ``provider_changed`` — a parametric provider's series is invented from its parameters,
    so new parameters or leaving it deletes every price and the events the provider generated; ``provider_removed`` — the
    events the provider generated go, the prices stay; ``none`` — nothing is lost. The transactions linked to the deleted
    events lose the link (they are not deleted). Manual events stay.
    """

    asset_id: int
    action: Literal["assign", "remove"]
    reason: Literal["none", "params_changed", "provider_changed", "provider_removed"]
    prices_deleted: int = Field(..., ge=0)
    events_deleted: int = Field(..., ge=0)
    transactions_unlinked: int = Field(..., ge=0, description="Transactions linked to the deleted events, those the caller cannot see included")
    blocking_splits: List[FAProviderImpactSplit] = Field(default_factory=list, description="Not empty: the change is refused (a SPLIT with adjustments without a cost)")


class FAProviderImpactResponse(StrictModel):
    """One result per assignment, then one per removal, in the order of the request."""

    results: List[FAProviderImpactResult]


# ============================================================================
# FA PROVIDER PROBE (DRY-RUN)
# ============================================================================


class ProbeOperation(StrEnum):
    """Operations available for provider probe endpoint."""

    CURRENT_PRICE = "current_price"
    HISTORY = "history"
    METADATA = "metadata"


# Build field description dynamically from enum values
_PROBE_OPS_ALLOWED = ", ".join(f"'{op.value}'" for op in ProbeOperation)


class FAProviderProbeRequest(FAProviderConfigBase):
    """Probe request — extends config base with operation selection.

    Inherits provider_code, identifier, identifier_type, provider_params
    from FAProviderConfigBase. Adds operations list to select which
    probe operations to execute.
    """

    operations: List[ProbeOperation] = Field(
        ...,
        min_length=1,
        description=f"Operations to execute. Allowed values: {_PROBE_OPS_ALLOWED}",
    )


class FAQuoteBaseSuggestion(StrictModel):
    """How many units one market price refers to, as a provider suggests it (Z-32 d): the asset's quote_base_quantity
    ("Units per single price") for the line found.

    Optional wherever it appears: a plugin suggests only what its own data says (Yahoo Finance: 100 for a line it quotes
    in pence, GBp). The web app's asset form puts it before the asset type's default (100 for a bond, 1 otherwise) when a
    search result is chosen or the provider is asked; a stored asset changes only when the user saves. Never part of a
    metadata patch, which the metadata refresh writes on stored assets without asking.
    """

    quantity: int = Field(..., ge=1, description="Units one price refers to: 100 for a line quoted in pence; 1 (per unit) is a suggestion too")
    quote_currency: Optional[str] = Field(None, description="The quote currency as the provider reports it, not normalized (Yahoo's GBp): why the quantity is suggested")


class BaseProbeOperationResult(StrictModel):
    """Base class for all probe operation results.

    Shared fields for every probe sub-operation (current_price, history, metadata).
    Child classes add operation-specific fields only.

    Design follows the same inheritance pattern as BaseDeleteResult in common.py.
    """

    success: bool = Field(..., description="Whether the operation succeeded")
    error: Optional[str] = Field(None, description="Error message if failed (English technical fallback)")
    error_code: Optional[str] = Field(None, description="Structured provider error code (e.g. 'NO_DATA', 'NOT_IMPLEMENTED', 'FETCH_ERROR') — lets the UI treat expected-empty results as a warning rather than a hard failure")
    # I3: the parameters the message was built from (e.g. {"nav_date": ...}),
    # so the frontend can render a LOCALIZED message from code + params instead
    # of the raw English `error`. JSON-safe (non-primitives stringified).
    error_details: Optional[dict] = Field(None, description="Structured error parameters for frontend i18n (e.g. nav_date for NO_DATA)")
    retry_after: Optional[float] = Field(None, ge=0, description="With error_code 'RATE_LIMITED': seconds until the provider may be called again")
    execution_time_ms: int = Field(..., description="Backend execution time in milliseconds")


class ProbeCurrentPriceResult(BaseProbeOperationResult):
    """Result of current_price probe operation."""

    value: Optional[SafeDecimal] = Field(None, description="Current price value")
    currency: Optional[str] = Field(None, description="Price currency")
    as_of_date: Optional[str] = Field(None, description="Date of the price (ISO format)")


class ProbeHistoryResult(BaseProbeOperationResult):
    """Result of history probe operation."""

    points_count: Optional[int] = Field(None, description="Number of price points found")
    date_range: Optional[str] = Field(None, description="Date range of found data (start → end)")
    sample_prices: Optional[list[dict]] = Field(None, description="Sample price points [{date: str, close: float}], max 10")


class ProbeMetadataResult(BaseProbeOperationResult):
    """Result of metadata probe operation."""

    patch_data: Optional[dict] = Field(None, description="Asset metadata patch: asset_type, currency, display_name and identifiers (never the description, sectors or countries)")
    quote_base_suggestion: Optional[FAQuoteBaseSuggestion] = Field(None, description="The plugin's quote base suggestion (Z-32 d), beside the patch and never inside it; null when it suggests nothing")


class FAProviderProbeResponse(StrictModel):
    """Response for provider probe endpoint.

    Contains results for each requested operation, with per-operation
    execution time and a total execution time.
    """

    provider_code: str = Field(...)
    identifier: str = Field(...)
    total_execution_time_ms: int = Field(..., description="Total backend execution time")
    provider_url: Optional[str] = Field(None, description="URL to asset page on provider site")

    current_price: Optional[ProbeCurrentPriceResult] = Field(None, description="Present only if current_price was requested")
    history: Optional[ProbeHistoryResult] = Field(None, description="Present only if history was requested")
    metadata: Optional[ProbeMetadataResult] = Field(None, description="Present only if metadata was requested")


# ============================================================================
# FA PROVIDER SEARCH
# ============================================================================


class FAProviderSearchResultItem(StrictModel):
    """Single search result from a provider.

    Contains the asset identifier and metadata from the provider's search.
    The identifier_type field is required so the result can be used directly
    for asset creation without needing to look up the identifier type.
    """

    identifier: str = Field(..., description="Asset identifier (ISIN, ticker, URL, etc.)")
    identifier_type: IdentifierType = Field(..., description="Type of identifier (ISIN, TICKER, URL, etc.)")
    display_name: str = Field(..., description="Human-readable asset name")
    provider_code: str = Field(..., description="Provider that returned this result")
    currency: Optional[str] = Field(None, description="Asset currency if known")
    asset_type: Optional[str] = Field(None, description="Asset type (ETF, stock, bond, etc.)")
    provider_url: Optional[str] = Field(None, description="URL to asset page on provider site")
    provider_params: Optional[dict[str, Any]] = Field(None, description="Provider-specific params to carry over (e.g. language)")
    quote_base_suggestion: Optional[FAQuoteBaseSuggestion] = Field(None, description="The plugin's quote base suggestion for this line (Z-32 d); null when it suggests nothing")
    via_web: bool = Field(False, description="True if resolved via the external web link-finder (last-resort), not the provider's native on-site search")
    icon_url: Optional[IconAddress] = Field(None, description="The asset's icon, when the provider knows it at search time (an http(s) address or a path of this instance; CoinGecko's coin logo); null otherwise (project 76, S3)")


class FAProviderSearchResponse(StrictModel):
    """Response for provider search endpoint.

    Returns aggregated search results from one or more providers.
    """

    query: str = Field(..., description="Original search query")
    results: List[FAProviderSearchResultItem] = Field(..., description="Search results")
    providers_queried: List[str] = Field(..., description="Provider codes that were queried")
    providers_with_errors: List[str] = Field(default_factory=list, description="Providers that returned errors")
    providers_not_configured: List[str] = Field(
        default_factory=list,
        description="Providers not called because a required setting has no value (NOT_CONFIGURED): also in providers_with_errors. Their settings: GET /api/v1/settings/plugins",
    )
