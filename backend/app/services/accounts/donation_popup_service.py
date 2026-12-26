"""
Donation Popup Service

Decides, on each successful login, whether the frontend should show the
"support LibreFolio" popup (Buy Me a Coffee CTA).

Trigger rules (baseline = donation_popup_last_shown_at, or created_at if never shown):
- Forced re-prompt if >= 60 days have passed since the baseline.
- Otherwise, prompt if >= 10 logins have happened since the baseline AND
  >= 7 days have passed since the baseline (cooldown, avoids nagging too soon).

login_count and donation_popup_logins_since_shown are incremented on every login,
unconditionally — even when the popup signal itself is suppressed (see below) — so the
counters stay accurate and ready to resume normal behaviour if the suppression is lifted.

Hidden switch (intentionally undocumented — reserved for a future paid/hosted tier):
setting LIBREFOLIO_DISABLE_DONATION_POPUP forces the emitted signal to False, but does
NOT stop the counters above from being tracked. This variable is never exposed via any
API response and must never be added to .env.example or the docs.
"""

from datetime import datetime
from typing import Optional

from backend.app.config import get_settings
from backend.app.config.accounts import donation_popup_disabled
from backend.app.db.models import User
from backend.app.utils.datetime_utils import utcnow

MIN_LOGINS_BETWEEN_PROMPTS = 10
MIN_DAYS_BETWEEN_PROMPTS = 7
MAX_DAYS_WITHOUT_PROMPT = 60


def is_donation_popup_disabled() -> bool:
    """
    Whether the popup never shows: always on a managed instance (F05, D-A8: a hosting provider's customers get no
    invitation to donate, whatever the hidden switch says); on a self-hosted one, the hidden switch
    LIBREFOLIO_DISABLE_DONATION_POPUP, read in backend.app.config.accounts (never part of Settings/.env.example, D-A7).
    """
    return get_settings().LIBREFOLIO_PROFILE == "managed" or donation_popup_disabled()


def should_show_donation_popup(
    logins_since_shown: int,
    last_shown_at: Optional[datetime],
    created_at: datetime,
    now: datetime,
) -> bool:
    """
    Pure decision function (no DB/HTTP), easy to unit test.

    Args:
        logins_since_shown: donation_popup_logins_since_shown counter
        last_shown_at: donation_popup_last_shown_at (None if never shown)
        created_at: user's account creation date (baseline fallback for "never shown")
        now: current time (UTC)

    Returns:
        True if the popup should be shown on this login.
    """
    # Both come from UtcDateTime columns, so they carry the UTC zone (D-UTC); ``now`` is aware too (``utcnow()``).
    baseline = last_shown_at or created_at
    days_since_baseline = (now - baseline).days

    if days_since_baseline >= MAX_DAYS_WITHOUT_PROMPT:
        return True

    return logins_since_shown >= MIN_LOGINS_BETWEEN_PROMPTS and days_since_baseline >= MIN_DAYS_BETWEEN_PROMPTS


def count_login(user: User) -> None:
    """Count a login of ``user``, in place, without deciding anything about the popup: a sign-in through a provider has no
    answer to carry it, and it must not be marked as shown when nobody saw it."""
    user.login_count += 1
    user.donation_popup_logins_since_shown += 1


def record_login_and_maybe_show_popup(user: User, now: Optional[datetime] = None) -> bool:
    """
    Updates the user's login/popup counters for this login and decides whether the
    frontend should show the donation popup. Mutates `user` in place; caller is
    responsible for session.add(user) + commit.

    Args:
        user: the User who just logged in successfully
        now: override for the current time (tests); defaults to utcnow()

    Returns:
        True if the frontend should show the popup on this login.
    """
    now = now or utcnow()

    # Unconditional counters — kept accurate regardless of the hidden suppression switch.
    count_login(user)

    if is_donation_popup_disabled():
        return False

    show_popup = should_show_donation_popup(
        user.donation_popup_logins_since_shown,
        user.donation_popup_last_shown_at,
        user.created_at,
        now,
    )

    if show_popup:
        user.donation_popup_last_shown_at = now
        user.donation_popup_logins_since_shown = 0

    return show_popup
