"""
User schemas for search and public-facing user info.

These schemas are separate from auth.py to keep authentication-specific
schemas distinct from general user info schemas.
"""

from typing import Literal, Optional

from pydantic import EmailStr, Field, model_validator

from backend.app.db.models import OnboardingFlow
from backend.app.schemas.common import BaseListResponse, IconAddress, StrictModel
from backend.app.utils.datetime_utils import UTCDateTime


class UserSearchItem(StrictModel):
    """Minimal user info for search results. Email only with admins=True (ask-admin window)."""

    id: int = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    avatar_url: Optional[IconAddress] = Field(None, description="User avatar URL")
    is_admin: Optional[bool] = Field(None, description="Present only when the request asks for it (admins=True) — for the update-check hint that points non-admins to an administrator")
    email: Optional[str] = Field(None, description="Admin email, present only with admins=True (the ask-admin banner links/copies it). Endpoint is auth-gated, so emails reach logged-in users only.")


class UserSearchResponse(BaseListResponse[UserSearchItem]):
    """Response for user search endpoint."""


# =============================================================================
# Administration (admin only: GET/PATCH /users, invitations, links, sessions, onboarding)
# =============================================================================


class UserUsageRead(StrictModel):
    """Places taken against the limit of the instance; administrators only."""

    used: int = Field(..., description="Active accounts plus live invitations")
    max_users: Optional[int] = Field(None, description="LIBREFOLIO_MAX_USERS; null when there is no limit")
    billing_url: Optional[str] = Field(None, description="LIBREFOLIO_BILLING_URL: where the subscription of a managed instance is managed")


class AdminUserRead(StrictModel):
    """An account as the administrator sees it."""

    id: int
    username: str
    email: str
    is_active: bool
    is_superuser: bool
    created_at: UTCDateTime
    protected: bool = Field(..., description="Nobody may delete, deactivate or demote this account (the paying administrator of a managed instance)")
    holds_place: bool = Field(default=False, description="Inactive and waiting for its email verification with a live link: it already holds its place, so reactivating it needs none")
    pending_setup: bool = Field(
        default=False,
        description="The initial administrator of LIBREFOLIO_ADMIN_EMAIL waiting for its setup (F02): inactive, with a setup link never used; it activates through that link, never with a reactivation",
    )
    pending_verification: bool = Field(
        default=False,
        description="Inactive and waiting for its email verification (E-7): a verification link neither used nor revoked, live or expired; holds_place says whether it still holds a place",
    )
    pending_email_change: bool = Field(default=False, description="A change of address asked from Profile waits for its link: the address is not the account's yet, and the link can be revoked in the account links")
    avatar_url: Optional[IconAddress] = Field(default=None, description="The account's avatar from its user settings (an uploaded image or an address); null without one (N69-4)")
    has_password: bool = Field(default=True, description="False for an account that only comes in from the sign-in provider")
    password_allowed: bool = Field(default=True, description="Whether the account may use a password here (the password_login setting)")
    provider_linked: bool = Field(default=False, description="Linked to today's sign-in provider: a link to an earlier one does not count")
    provider_last_login_at: Optional[UTCDateTime] = Field(default=None, description="The last sign-in from the provider; null when there was none")
    has_way_in: bool = Field(default=True, description="False when the account, active or not, has neither a password it may use nor a link to the provider: a reset link brings it back")


class AdminUserListResponse(BaseListResponse[AdminUserRead]):
    """Every account, oldest first, with the usage of the instance."""

    usage: UserUsageRead


class AdminUserUpdateRequest(StrictModel):
    """Change whether an account is active and an administrator; an omitted field stays as it is."""

    is_active: Optional[bool] = None
    is_superuser: Optional[bool] = None
    cancel_setup: bool = Field(
        False,
        description="True when this deactivation is the cancellation of the setup link of the initial administrator waiting for it: refused with 409 SETUP_COMPLETED when the account no longer waits. Only with is_active false.",
    )

    @model_validator(mode="after")
    def _cancel_setup_is_a_deactivation(self) -> "AdminUserUpdateRequest":
        """``cancel_setup`` deactivates the waiting administrator: it goes only with ``is_active`` false (A-51)."""
        if self.cancel_setup and self.is_active is not False:
            raise ValueError("cancel_setup goes only with is_active false")
        return self


class InviteRead(StrictModel):
    """A live invitation."""

    id: int
    grants_admin: bool = Field(..., description="The account it creates is an administrator")
    email: Optional[str] = Field(None, description="The address the administrator wrote, if any")
    created_at: UTCDateTime
    expires_at: UTCDateTime
    created_by_user_id: Optional[int] = Field(None, description="Who created it; null for the command line or a deleted account")


class AccountLinkRead(StrictModel):
    """One account link of the instance (lot UA3), as administrators see it: never its token nor its hash."""

    id: int
    purpose: Literal["invite", "password_reset", "email_verification", "admin_setup", "email_change"] = Field(..., description="What the link is for")
    state: Literal["open", "used", "expired", "revoked"] = Field(..., description="Revoked, used, expired or open, read in that order (a retired link reads as revoked)")
    revocable: bool = Field(..., description="Open, and of a kind an administrator revokes from the Users tab: an invitation, a password reset, an email verification, or a change of address asked from Profile")
    username: Optional[str] = Field(None, description="That account's username")
    email: Optional[str] = Field(None, description="The address the link carries, if any: an invitation's, the new address of an email change or of a verification")
    grants_admin: bool = Field(..., description="An invitation that creates an administrator")
    created_by_username: Optional[str] = None
    created_at: UTCDateTime
    expires_at: UTCDateTime
    used_at: Optional[UTCDateTime] = Field(None, description="When it was used; null unless the state is used")
    used_by_username: Optional[str] = None
    revoked_at: Optional[UTCDateTime] = Field(None, description="When it was revoked; null unless the state is revoked")


class AccountLinkListResponse(BaseListResponse[AccountLinkRead]):
    """Every account link, newest first."""


class InviteCreateRequest(StrictModel):
    """Create an invitation."""

    grants_admin: bool = Field(False, description="The account it creates is an administrator")
    email: Optional[EmailStr] = Field(None, description="Who it is for, if known: kept for reference, not enforced")


class LinkTokenResponse(StrictModel):
    """A single-use link, shown once: the token, its path and, with LIBREFOLIO_PUBLIC_URL, the full address."""

    token: str
    path: str = Field(..., description="The path of the page that takes the token, the token in the fragment")
    url: Optional[str] = Field(None, description="LIBREFOLIO_PUBLIC_URL followed by the path; null when the variable is not set")
    expires_at: UTCDateTime


class InviteCreateResponse(StrictModel):
    """The invitation created, and its link, shown once."""

    invite: InviteRead
    token: str
    path: str = Field(..., description="The path of the page that takes the token, the token in the fragment")
    url: Optional[str] = Field(None, description="LIBREFOLIO_PUBLIC_URL followed by the path; null when the variable is not set")


class BrokerDeletionItemRead(StrictModel):
    """A broker that goes with the account, with its transactions."""

    id: int
    name: str
    transactions: int


class BrokerAccessItemRead(StrictModel):
    """A broker that stays: only the account's access to it goes."""

    id: int
    name: str
    role: str = Field(..., description="The account's role on it: OWNER, EDITOR or VIEWER")


class AccountDeletionPreviewRead(StrictModel):
    """What deleting the account would take with it, before anything is deleted."""

    user_id: int | None = Field(default=None, exclude=True, description="The account previewed: the request names it")
    username: str
    brokers_deleted: list[BrokerDeletionItemRead] = Field(..., description="The brokers the account is the last owner of: deleted with their transactions and report files")
    brokers_left: list[BrokerAccessItemRead] = Field(..., description="The other brokers: only the account's access goes")
    transfers_unpaired: int = Field(..., description="Transactions that stay but lose the other half of their transfer, which goes with a deleted broker")


class AddressProbeIssued(StrictModel):
    """A nonce for the address probe: send it to ``GET <address>/api/v1/auth/address-probe``."""

    nonce: str
    expires_at: UTCDateTime


class OnboardingResetRequest(StrictModel):
    """Which onboarding flow to put back to pending; all of them when omitted."""

    flow: Optional[OnboardingFlow] = None


class OverLimitUserRead(StrictModel):
    """An active account in the choice of who keeps the access (A5-7). No password, no token: what the administrator needs to choose."""

    id: int
    username: str
    email: str
    is_superuser: bool
    protected: Optional[Literal["owner", "you"]] = Field(None, description="owner: the paying administrator of a managed instance, who always stays; you: the administrator who chooses, when there is no owner to protect")
    owned_brokers_alone: int = Field(..., ge=0, description="How many brokers this account is the only owner of: the others lose their access to them until it is reactivated")


class OverLimitRead(StrictModel):
    """The state over the user limit and what to choose from; ``users`` is empty when the instance is not over the limit."""

    over_limit: bool
    active: int = Field(..., ge=0, description="Active accounts")
    max_users: Optional[int] = None  # LIBREFOLIO_MAX_USERS. No description: with one the client generator types a nullable number as a number or an array
    live_invites: int = Field(..., ge=0, description="Live invitations: they take places and are revoked, newest first, only as far as the kept accounts need theirs")
    max_keep: int = Field(..., ge=0, description="Most accounts that may be kept: the limit less the accounts that wait")
    users: list[OverLimitUserRead]


class OverLimitResolveRequest(StrictModel):
    """Who keeps the access: every other active account is deactivated, never deleted."""

    keep_user_ids: list[int] = Field(..., description="The ids of the active accounts to keep")


class OverLimitResolveResponse(StrictModel):
    kept: int
    deactivated: int
    revoked_invites: int
