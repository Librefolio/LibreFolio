"""
The limit on failed sign-ins (F15, decision D-A5 of 14/10; A-63 (f), option 1 of 10/12): 10 failures in 15 minutes per
identifier from one address, 50 per address.

- An attempt counts before its password is checked (``check_password``): of any number sent together, no more than the
  limit are checked. A wrong password stays counted, once in each limit; the right one gives its attempt back, and so
  does an error of the check. For as long as a check takes, a right password holds a place too.
- An attempt over either limit is refused before any password is checked (429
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
- The passwords of a backup's accounts, tried before a restore on a managed instance (``check_restored_password``), have
  a limit of their own: 10 wrong ones in 15 minutes per signed-in account and address, by the account's id, which no
  change of name changes. Nothing empties it before: whoever knows one password of the backup would otherwise get ten fresh
  tries at another. A wrong one counts in the address's limit too, never in the identifier's: it closes nobody's sign-in.
- The wait is real time, and the counts are kept in ``attempt_limits.sqlite3`` (``services/platform/attempt_store.py``):
  the time the server slept or was off counts, a restart lets nobody back in early, and every server process shares them.
- ``LIBREFOLIO_LOGIN_LIMIT=off`` turns it off — the test lanes do, for their suites sign in wrongly on purpose from one
  address — and the configuration checks say so (``checks.check_login_limit``: the startup log, ``GET /security/checks``).

The functions read the module's limiters when they run, so a test replaces them with its own. They block (a small
file, bcrypt): async code calls them with ``asyncio.to_thread``. What each asks and counts is one decision.
"""

from collections.abc import Callable, Hashable

from backend.app.config.accounts import login_limit_enabled
from backend.app.services.accounts.user_service import email_fold
from backend.app.services.platform.attempt_store import StoredWindowLimiter, one_decision
from backend.app.services.platform.client_address import client_rate_key
from backend.app.utils.runtime.rate_window import RateDecision, SlidingWindowLimiter

WINDOW_SECONDS = 15 * 60
LOGIN_BY_IDENTIFIER = StoredWindowLimiter("login.identifier", 10, WINDOW_SECONDS)
LOGIN_BY_ADDRESS = StoredWindowLimiter("login.address", 50, WINDOW_SECONDS)
RESTORE_BY_ACCOUNT = StoredWindowLimiter("restore.account", 10, WINDOW_SECONDS)

#: A limit an attempt counts in, and its key there.
type Count = tuple[SlidingWindowLimiter, Hashable]


class TooManyAttemptsError(Exception):
    """The attempt is over a limit: its password was not checked and it was not counted."""

    def __init__(self, retry_after: float):
        super().__init__(f"too many failed attempts: {retry_after:.0f} s to wait")
        self.retry_after = retry_after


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
    counts = _counts(identifier, address)
    return one_decision(lambda: _refused(counts))


def check_password(identifier: str, address: str | None, verify: Callable[[], bool]) -> bool:
    """``verify()``, the check of the password, for an attempt already counted as a failure: whether it is right.

    ``TooManyAttemptsError``, with nothing checked and nothing counted, when either limit is full. Every call counts at
    most one failure in each limit, and keeps it only when the password is wrong. While the limit is off, only the check.
    """
    return _checked(lambda: _counts(identifier, address), verify)


def check_restored_password(account_id: int, address: str | None, verify: Callable[[], bool]) -> bool:
    """``check_password`` for the password of an account of a backup, tried by the signed-in account ``account_id``."""

    def counts() -> list[Count]:
        address_key = client_rate_key(address)
        if address_key is None:
            return [(RESTORE_BY_ACCOUNT, account_id)]
        return [(RESTORE_BY_ACCOUNT, (account_id, address_key)), (LOGIN_BY_ADDRESS, address_key)]

    return _checked(counts, verify)


def _checked(counted_in: Callable[[], list[Count]], verify: Callable[[], bool]) -> bool:
    """``verify()`` for an attempt counted before it in every limit of ``counted_in()``, and kept there only when wrong."""
    if not login_limit_enabled():
        return verify()
    counts = counted_in()

    def reserve() -> tuple[RateDecision | None, list[RateDecision]]:
        refused = _refused(counts)
        return refused, [] if refused else [limiter.hit(key) for limiter, key in counts]

    refused, reserved = one_decision(reserve)
    if refused is not None:
        raise TooManyAttemptsError(refused.retry_after)
    wrong = False
    try:
        wrong = not verify()
    finally:
        if not wrong:
            one_decision(lambda: _give_back(counts, reserved))
    return not wrong


def _counts(identifier: str, address: str | None) -> list[Count]:
    """The limits an attempt counts in, each with its key: the address's only with an address."""
    counts: list[Count] = [(LOGIN_BY_IDENTIFIER, failure_key(identifier, address))]
    address_key = client_rate_key(address)
    if address_key is not None:
        counts.append((LOGIN_BY_ADDRESS, address_key))
    return counts


def _refused(counts: list[Count]) -> RateDecision | None:
    """The refusal with the longest wait, None when every limit has room."""
    refused = [decision for limiter, key in counts if not (decision := limiter.peek(key)).allowed]
    return max(refused, key=lambda decision: decision.retry_after, default=None)


def _give_back(counts: list[Count], reserved: list[RateDecision]) -> None:
    for (limiter, key), decision in zip(counts, reserved, strict=True):
        if decision.counted_at is not None:
            limiter.take_back(key, decision.counted_at)


def record_success(identifier: str, address: str | None) -> None:
    """The right password: the failures of this identifier from this address are forgotten. The identifier from other
    addresses keeps its own, and so does the address."""
    LOGIN_BY_IDENTIFIER.reset(failure_key(identifier, address))
