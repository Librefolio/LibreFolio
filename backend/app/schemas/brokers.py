"""
Broker schemas for LibreFolio.

DTOs for Broker CRUD operations.
These schemas provide strict validation for API input/output.

**Naming Convention**:
- BR prefix: Broker-related schemas
- Item suffix: Single item in a list (e.g., BRCreateItem)

**Design Notes**:
- Broker no longer has explicit currency list - currencies are derived from transactions
- initial_balances in BRCreateItem auto-creates DEPOSIT transactions
- Uses Currency from common.py for cash validation
- Uses BaseBulkResponse/BaseDeleteResult from common.py for consistency
"""

from __future__ import annotations

from datetime import date as date_type
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.db.models import UserRole
from backend.app.schemas.broker_profile import BrokerOperatingProfile, stored_operating_profile
from backend.app.schemas.common import (
    BaseBulkDeleteResponse,
    BaseBulkResponse,
    BaseDeleteResult,
    BaseListResponse,
    Currency,
    IconAddress,
    SafeDecimal,
    StoredIconAddress,
    StrictModel,
)
from backend.app.utils.datetime_utils import UTCDateTime
from backend.app.utils.runtime.origins import favicon_address

# =============================================================================
# BROKER CREATE
# =============================================================================


class BRCreateItem(StrictModel):
    """
    DTO for creating a new broker.

    Used by POST /api/v1/brokers endpoint.

    initial_balances: Optional list of Currency objects.
    Creates automatic DEPOSIT transactions for each.
    Example: [Currency(code="EUR", amount=10000), Currency(code="USD", amount=5000)]
    """

    name: str = Field(..., min_length=1, max_length=100, description="Broker name (must be unique)")
    description: Optional[str] = Field(default=None, max_length=500, description="Broker description")
    portal_url: Optional[str] = Field(default=None, max_length=255, description="URL to broker's web portal")
    icon_url: Optional[StoredIconAddress] = Field(default=None, description="Custom icon URL for the broker")
    default_import_plugin: Optional[str] = Field(default=None, max_length=100, description="Default BRIM plugin for importing transactions")

    allow_cash_overdraft: bool = Field(default=False, description="Allow leveraged buying (negative cash balance)")
    allow_asset_shorting: bool = Field(default=False, description="Allow short selling (negative asset quantities)")

    is_active: bool = Field(default=True, description="Whether the broker account is currently active")
    opened_at: Optional[date_type] = Field(default=None, description="Date when the account was opened in reality")

    # Auto-creates DEPOSIT transactions - using Currency objects
    initial_balances: Optional[List[Currency]] = Field(default=None, description="Initial cash balances. Creates DEPOSIT transactions.")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        """Ensure name is not just whitespace."""
        v = v.strip()
        if not v:
            raise ValueError("Broker name cannot be empty or whitespace")
        return v

    @field_validator("initial_balances")
    @classmethod
    def validate_initial_balances(cls, v):
        """Validate initial_balances - only keep positive amounts."""
        if v is None:
            return v

        # Filter out zero/negative amounts
        valid = [c for c in v if c.is_positive()]
        return valid if valid else None


# =============================================================================
# BROKER READ
# =============================================================================


class BRReadItem(StrictModel):
    """
    DTO for reading broker basic data.

    Response format for GET operations.
    Maps directly from Broker SQLModel.
    """

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    portal_url: Optional[str] = None
    portal_icon_url: Optional[IconAddress] = Field(default=None, description="The icon of the portal's site, computed from portal_url: what to show when the broker has no icon of its own; null without a usable portal_url")
    icon_url: Optional[IconAddress] = None
    default_import_plugin: Optional[str] = None

    allow_cash_overdraft: bool
    allow_asset_shorting: bool

    is_active: bool
    opened_at: Optional[date_type] = None

    created_at: UTCDateTime
    updated_at: UTCDateTime

    # User-specific: the current user's role on this broker
    user_role: Optional[str] = Field(None, description="Current user's role on this broker (OWNER/EDITOR/VIEWER)")
    user_share_percentage: Optional[SafeDecimal] = Field(default=None, description="Current user's ownership percentage")

    operating_profile: Optional[BrokerOperatingProfile] = Field(
        default=None,
        description="The broker's operating profile (order modes and fees per currency, conversion mode, tax regime); null when there is none or the stored one cannot be read",
    )

    @model_validator(mode="after")
    def _icon_of_the_portal(self) -> BRReadItem:
        self.portal_icon_url = favicon_address(self.portal_url)
        return self

    @field_validator("operating_profile", mode="before")
    @classmethod
    def _stored_profile(cls, value):
        """The column holds the profile's JSON text: read it tolerantly, so an unreadable one is «no profile» and never breaks a list."""
        return stored_operating_profile(value) if isinstance(value, str) else value


class BRDiscoveryItem(BaseModel):
    """Minimal broker payload for discovery of inaccessible brokers."""

    id: int = Field(..., description="Broker ID")
    name: str = Field(..., description="Broker name")
    icon_url: Optional[IconAddress] = Field(default=None, description="Custom icon URL for the broker")


class BRListResponse(BaseListResponse[BRReadItem]):
    """Response for listing accessible brokers plus optional discovery items."""

    inaccessible: List[BRDiscoveryItem] = Field(default_factory=list, description="Existing brokers without access for current user")


# =============================================================================
# BROKER UPDATE
# =============================================================================


class BRUpdateItem(StrictModel):
    """
    DTO for updating a broker.

    All fields are optional.
    Only provided fields will be updated.

    Note: Changing flags from True to False triggers balance validation.
    """

    name: Optional[str] = Field(default=None, min_length=1, max_length=100, description="New broker name")
    description: Optional[str] = Field(default=None, max_length=500, description="New description")
    portal_url: Optional[str] = Field(default=None, max_length=255, description="New portal URL")
    icon_url: Optional[StoredIconAddress] = Field(default=None, description="Custom icon URL for the broker")
    default_import_plugin: Optional[str] = Field(default=None, max_length=100, description="Default BRIM plugin for importing transactions")

    allow_cash_overdraft: Optional[bool] = Field(default=None, description="Update leveraged buying permission")
    allow_asset_shorting: Optional[bool] = Field(default=None, description="Update short selling permission")

    is_active: Optional[bool] = Field(default=None, description="Update account active status")
    opened_at: Optional[date_type] = Field(default=None, description="Update account opening date")

    # D5: the key absent leaves the stored profile as it is; an object replaces the whole document; null clears it. The
    # service tells absent from null through ``model_fields_set``.
    operating_profile: Optional[BrokerOperatingProfile] = Field(default=None, description="Replace the operating profile (null clears it; leave the key out to keep it)")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        """Ensure name is not just whitespace."""
        if v is None:
            return v
        v = v.strip()
        if not v:
            raise ValueError("Broker name cannot be empty or whitespace")
        return v

    @field_validator("portal_url", "icon_url")
    @classmethod
    def validate_urls(cls, v):
        """Handle empty strings as explicit clear (convert to empty string, not None)."""
        if v is None:
            return None  # Don't update field
        if isinstance(v, str):
            v = v.strip()
            if not v:
                return ""  # Explicit clear - empty string means "remove value"
            return v
        return v


# =============================================================================
# BROKER DELETE
# =============================================================================


class BRDeleteItem(StrictModel):
    """
    Single broker deletion request.

    Behavior:
    - force=False (default): Delete fails if broker has any transactions.
      Returns error "Broker has N transactions. Use force=True to delete all."
    - force=True: Deletes broker AND all associated transactions.
      transactions_deleted in BRDeleteResult shows how many were removed.
    """

    id: int = Field(..., gt=0, description="Broker ID to delete")
    force: bool = Field(
        default=False,
        description="If True, cascade delete all transactions. If False, fail if transactions exist.",
    )


class BRDeleteResult(BaseDeleteResult):
    """
    Result for a single broker deletion attempt.

    Extends BaseDeleteResult with broker-specific fields.
    - transactions_deleted: Count of transactions removed (only >0 when force=True was used)
    """

    id: int = Field(..., description="Broker ID")
    deleted_count: int | None = Field(default=None, ge=0, exclude=True, description="Number of brokers deleted: always 0 or 1")
    transactions_deleted: int = Field(default=0, ge=0, description="Number of transactions cascade-deleted (only when force=True)")
    transaction_count: int = Field(default=0, ge=0, description="Number of transactions blocking deletion (when success=false and force was not used)")


class BRBulkDeleteResponse(BaseBulkDeleteResponse[BRDeleteResult]):
    """Response for bulk broker deletion."""


# =============================================================================
# BULK CREATE RESPONSE
# =============================================================================


class BRCreateResult(StrictModel):
    """Result for a single broker creation attempt."""

    success: bool
    broker_id: Optional[int] = None
    name: str  # Echo back for client correlation
    deposits_created: int = Field(default=0, ge=0, description="Number of DEPOSIT transactions created")
    error: Optional[str] = None
    icon_url: Optional[IconAddress] = Field(default=None, description="The broker's icon after the save; null when it has none or the save was refused")
    portal_icon_url: Optional[IconAddress] = Field(default=None, description="The icon of the portal's site after the save, as the broker reads give it; null without one or when the save was refused")


class BRBulkCreateResponse(BaseBulkResponse[BRCreateResult]):
    """Response for bulk broker creation."""


# =============================================================================
# BULK UPDATE RESPONSE
# =============================================================================


class BRUpdateResult(StrictModel):
    """Result for a single broker update attempt."""

    id: int
    success: bool
    validation_triggered: bool = Field(default=False, description="Whether balance validation was triggered due to flag change")
    error: Optional[str] = None
    icon_url: Optional[IconAddress] = Field(default=None, description="The broker's icon after the save; null when it has none or the save was refused")
    portal_icon_url: Optional[IconAddress] = Field(default=None, description="The icon of the portal's site after the save, as the broker reads give it; null without one or when the save was refused")


class BRBulkUpdateResponse(BaseBulkResponse[BRUpdateResult]):
    """Response for bulk broker update."""


# =============================================================================
# BROKER USER ACCESS
# =============================================================================


class BRAccessItem(StrictModel):
    """
    DTO for broker access with user details.
    Used in list responses to show who has access.
    """

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    user_id: int = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="User email")
    role: UserRole = Field(..., description="Access role")
    share_percentage: SafeDecimal = Field(..., description="Ownership fraction (0.0-1.0) for portfolio aggregation")
    avatar_url: Optional[IconAddress] = Field(None, description="User avatar URL")
    created_at: UTCDateTime = Field(..., description="When access was granted")


class BRAccessListResponse(BaseListResponse[BRAccessItem]):
    """Response for listing broker accesses."""


class BRAccessBulkItem(BaseModel):
    """
    Single item in a bulk access update.

    Rules:
    - share_percentage is only valid for OWNER role (enforced by validator)
    - EDITOR and VIEWER always have share_percentage = 0
    """

    user_id: int = Field(..., gt=0, description="User ID")
    role: UserRole = Field(..., description="Access role (OWNER/EDITOR/VIEWER)")
    share_percentage: SafeDecimal = Field(
        default=Decimal("0"),
        ge=0,
        le=1,
        description="Ownership fraction (0.0-1.0). Only valid for OWNER role. Frontend displays as %.",
    )

    @model_validator(mode="after")
    def validate_share_for_role(self):
        """Enforce: only OWNERs can have share_percentage > 0."""
        if self.role != UserRole.OWNER and self.share_percentage > 0:
            raise ValueError(f"share_percentage must be 0 for role {self.role.value}. " f"Only OWNERs can have ownership percentage.")
        return self


class BRAccessBulkResponse(BaseBulkResponse[BRAccessItem]):
    """
    Response for bulk access update.

    Extends BaseBulkResponse[BRAccessItem] for atomic access operations.
    Since the operation is atomic (all-or-nothing), success_count equals
    len(results) on success, and on failure an HTTPException is raised.
    """


class BRSelfRoleUpdate(StrictModel):
    """Self-service role change (F4) — demotion only, enforced by the service."""

    model_config = ConfigDict(extra="forbid")

    role: UserRole = Field(..., description="New own role (EDITOR/VIEWER for an OWNER, VIEWER for an EDITOR)")


class BRSelfAccessResponse(BaseModel):
    """Response for self-service access operations (leave / self-demote)."""

    success: bool = Field(..., description="Whether the operation succeeded")
    message: str = Field(..., description="Human-readable outcome")
    broker_deleted: bool = Field(False, description="True when the last OWNER left and the broker was cascade-deleted")
