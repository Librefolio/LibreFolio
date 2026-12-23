"""
The limit on failed sign-ins (F15, decision D-A5 of 14/10; A-63 (f), option 1 of 10/12): 10 failures in 15 minutes per
identifier from one address, 50 per address.

- A wrong password counts once in each. An attempt over either limit is refused before any password is checked (429
  ``TOO_MANY_ATTEMPTS``, with ``Retry-After``), and a refusal is not counted: knocking does not push the unlock away.
- The identifier's limit counts per pair, the identifier and the client's address: ten failures for ``alice`` from
  address A refuse ``alice`` from A only. From address B she still signs in, so whoever knows an owner's email cannot
  lock the owner out from somewhere else. Against one account, each address gets its ten tries; the address's own
  limit, fifty over every identifier, still bounds each address.
- Without an address the identifier counts on its own, one count for every request that has none: behind a reverse
  proxy LibreFolio does not trust (decision N70) every visitor shares the proxy's address, so there is nothing to pair
  with, and ten failures through it refuse that identifier to everyone behind it. That count and the pairs are apart:
  failures from an address never refuse a request without one, nor the other way round.
- A sign-in that succeeds forgets the failures of its own pair, not those of the identifier from other addresses —
  else every success of the owner would give an attacker elsewhere ten fresh tries — nor those of its address.
- The other checks of the current password — a change of password, a change of address — count under the account's
  username from the request's address: the same pair a sign-in typed with that username from there uses.
- The identifier counts as typed, stripped, with A–Z folded and nothing else (decision P18), whether an account matches
  it or not: the answer never tells which identifiers exist.
- The address is workstream H's ``client_rate_key()`` of the address the routes pass: ``rate_limit_address()``, None
  behind a reverse proxy LibreFolio does not trust (N70), where 50 failures from anyone would refuse everyone; then only
  the identifier's limit applies. An IPv6 client counts by its /64, in the pair too.
- The wait is real time, and the counts are kept in ``attempt_limits.sqlite3`` (``services/platform/attempt_store.py``):
  the time the server slept or was off counts, a restart lets nobody back in early, and every server process shares them.
- ``LIBREFOLIO_LOGIN_LIMIT=off`` turns it off — the test lanes do, for their suites sign in wrongly on purpose from one
  address — and the configuration checks say so (``checks.check_login_limit``: the startup log, ``GET /security/checks``).

The functions read the module's two limiters when they run, so a test replaces them with its own. They block (a small
file): async code calls them with ``asyncio.to_thread``. Each is one decision, whatever it asks and counts.
"""

from backend.app.config.accounts import login_limit_enabled
from backend.app.services.accounts.user_service import email_fold
from backend.app.services.platform.attempt_store import StoredWindowLimiter, one_decision
from backend.app.services.platform.client_address import client_rate_key
from backend.app.utils.runtime.rate_window import RateDecision

WINDOW_SECONDS = 15 * 60
LOGIN_BY_IDENTIFIER = StoredWindowLimiter("login.identifier", 10, WINDOW_SECONDS)
LOGIN_BY_ADDRESS = StoredWindowLimiter("login.address", 50, WINDOW_SECONDS)


def identifier_key(identifier: str) -> str:
    """The key of what was typed in the identifier field: stripped, A–Z folded (``" Alice "`` and ``"ALICE"`` are one)."""
    return email_fold(identifier.strip())


def failure_key(identifier: str, address: str | None) -> str | tuple[str, str]:
    """The key of the identifier's limit: ``(identifier_key, client_rate_key)`` with an address, ``identifier_key``
    alone without one. A tuple never equals a string, so the pairs and the count without an address stay apart."""
    address_key = client_rate_key(address)
    key = identifier_key(identifier)
    return key if address_key is None else (key, address_key)


def refusal(identifier: str, address: str | None) -> RateDecision | None:
    """The refusal an attempt gets now, without counting it: None while both limits allow another failure.

    When both refuse, the longer wait. Without an address only the identifier's limit applies.
    """
    if not login_limit_enabled():
        return None
    pair_key, address_key = failure_key(identifier, address), client_rate_key(address)

    def look() -> list[RateDecision]:
        decisions = [LOGIN_BY_IDENTIFIER.peek(pair_key)]
        if address_key is not None:
            decisions.append(LOGIN_BY_ADDRESS.peek(address_key))
        return decisions

    refused = [decision for decision in one_decision(look) if not decision.allowed]
    return max(refused, key=lambda decision: decision.retry_after) if refused else None


def record_failure(identifier: str, address: str | None) -> None:
    """One failure for the identifier from this address, and for the address when there is one; nothing while the
    limit is off."""
    if not login_limit_enabled():
        return
    pair_key, address_key = failure_key(identifier, address), client_rate_key(address)

    def count() -> None:
        LOGIN_BY_IDENTIFIER.hit(pair_key)
        if address_key is not None:
            LOGIN_BY_ADDRESS.hit(address_key)

    one_decision(count)


def record_success(identifier: str, address: str | None) -> None:
    """The right password: the failures of this identifier from this address are forgotten. The identifier from other
    addresses keeps its own, and so does the address."""
    LOGIN_BY_IDENTIFIER.reset(failure_key(identifier, address))
