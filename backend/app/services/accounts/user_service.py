"""
User Service

Business logic for user management, used by both API and CLI.
"""

import asyncio
import itertools
import string
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import structlog
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value

from backend.app.config import get_settings
from backend.app.config.accounts import USERNAME_LENGTH_MESSAGE, USERNAME_MAX_LENGTH, USERNAME_MIN_LENGTH, USERNAME_RESERVED_CHARACTER, USERNAME_RESERVED_MESSAGE, owner_admin_email
from backend.app.db.models import AccountToken, AccountTokenPurpose, Broker, BrokerUserAccess, Transaction, User, UserRole, UserSettings
from backend.app.db.session import begin_writes
from backend.app.services.accounts import token_service, whats_new_service
from backend.app.services.accounts.auth_service import NO_PASSWORD, hash_password
from backend.app.services.brim import storage
from backend.app.services.brokers.broker_service import BrokerService
from backend.app.utils.datetime_utils import utcnow


@dataclass(frozen=True)
class AccountDeletion:
    """What deleting an account took with it (plan 34_accountAndIdReuse §2.1).

    ``deleted_broker_ids``: the brokers the user was the last owner of, deleted with the
    account (their transactions in the same commit, their BRIM files by the caller after it).
    """

    deleted_broker_ids: list[int] = field(default_factory=list)


class AccountDeletionError(Exception):
    """A broker of the account could not be released: nothing was deleted."""


class AccountError(str):
    """A refusal of ``create_user`` or ``update_profile``: the message as before, with its ``code`` (A-47).

    A ``str``, so a caller that reads or compares the message keeps working; the API answers with ``code``, which a change
    of wording cannot break: ``USERNAME_INVALID`` (a new username against its rules), ``USERNAME_TAKEN``, ``EMAIL_TAKEN``,
    ``USER_NOT_FOUND``.
    """

    code: str

    def __new__(cls, code: str, message: str) -> "AccountError":
        error = super().__new__(cls, message)
        error.code = code
        return error

    def __getnewargs__(self) -> tuple[str, str]:  # type: ignore[override]
        """``copy``, ``deepcopy`` and ``pickle`` rebuild it with its code: ``str``'s own hands back the message alone."""
        return self.code, str(self)


def _new_username_refusal(username: str) -> Optional[AccountError]:
    """Why a NEW username cannot be taken, or None: no ``@`` (A-21a, rule 1: the sign-in reads an identifier with one as
    an address first), and 3 to 50 characters (A-46). A username an account keeps is never checked again.
    """
    if USERNAME_RESERVED_CHARACTER in username:
        return AccountError("USERNAME_INVALID", USERNAME_RESERVED_MESSAGE)
    if not USERNAME_MIN_LENGTH <= len(username) <= USERNAME_MAX_LENGTH:
        return AccountError("USERNAME_INVALID", USERNAME_LENGTH_MESSAGE)
    return None


@dataclass(frozen=True)
class BrokerDeletionItem:
    """A broker that goes with the account, which is its last owner, with its transactions."""

    broker_id: int
    name: str
    transactions: int


@dataclass(frozen=True)
class BrokerAccessItem:
    """A broker that stays: only the account's access to it goes."""

    broker_id: int
    name: str
    role: UserRole


@dataclass(frozen=True)
class AccountDeletionPreview:
    """What deleting an account would take with it, by the rule of ``delete_user``, computed without writing.

    ``transfers_unpaired``: the transactions that stay and are linked, in either direction, to one that goes — the
    halves of transfers left alone (backlog V-3).
    """

    user_id: int
    username: str
    brokers_deleted: list[BrokerDeletionItem]
    brokers_left: list[BrokerAccessItem]
    transfers_unpaired: int


@dataclass(frozen=True)
class AccountDeletionResult:
    """What a deletion took with it: the brokers it deleted, and their report files removed after the commit."""

    deleted_broker_ids: list[int]
    files_removed: int


logger = structlog.get_logger(__name__)


async def end_sessions(session: AsyncSession, user: User) -> None:
    """Raise the account's session version: every session token issued before it is refused at its next request.

    One increment in SQL (A-34): two changes that end the sessions at the same time raise it by two, so a session cookie
    issued between them does not survive the second. A Core statement on the session's own connection, in the caller's
    transaction: nothing the caller changed on ``user`` is flushed before its commit, and ``user`` then carries the new
    value without being marked as changed. Not committed: the caller commits it together with the change that asks for
    it.
    """
    users = User.__table__  # type: ignore[attr-defined]
    statement = users.update().where(users.c.id == user.id).values(session_version=users.c.session_version + 1).returning(users.c.session_version)
    connection = await session.connection()
    version = (await connection.execute(statement)).scalar_one()
    set_committed_value(user, "session_version", version)


def first_session_version(largest: Optional[int] = None) -> int:
    """The session version an account is born with: the time in milliseconds, on the scale of a restore's value
    (``instance_backup.apply``), or one more than ``largest``, the largest of the database, when the clock is behind it.
    A time, not a counter: ``end_sessions`` still adds one."""
    return max(int(utcnow().timestamp() * 1000), (largest or 0) + 1)


_ASCII_FOLD = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)


def email_fold(address: str) -> str:
    """``address`` with A–Z folded to a–z and nothing else, as SQLite's ``lower()`` folds it (decision P18).

    Email addresses are unique regardless of case: the database holds a unique index on ``lower(email)``
    (``ux_users_email_lower``, migration 005, step 6). Letters outside ASCII compare as written: a documented limit.
    """
    return address.translate(_ASCII_FOLD)


def same_email(first: str, second: str) -> bool:
    """Whether two addresses are the same, regardless of the case of A–Z (``email_fold``)."""
    return email_fold(first) == email_fold(second)


async def get_user_by_username(session: AsyncSession, username: str) -> Optional[User]:
    """
    Get user by username.

    Args:
        session: Database session
        username: Username to search

    Returns:
        User or None if not found
    """
    stmt = select(User).where(User.username == username)
    result = await session.execute(stmt)
    return result.scalars().first()


async def get_user_by_email(session: AsyncSession, email: str) -> Optional[User]:
    """
    Get user by email, regardless of the case of A–Z (decision P18: the index ``ux_users_email_lower``).

    Args:
        session: Database session
        email: Email to search

    Returns:
        User or None if not found
    """
    stmt = select(User).where(func.lower(User.email) == func.lower(email))
    result = await session.execute(stmt)
    return result.scalars().first()


async def get_user_by_username_or_email(session: AsyncSession, identifier: str) -> Optional[User]:
    """
    The account an identifier typed at sign-in names: an address first, then a username (A-21a, rule 3).

    An identifier holding an ``@`` is the account whose email it is, regardless of the case of A–Z (decision P18); only
    when no account has that address, the account whose username it is exactly — a name from before A-21a, which refuses
    the ``@`` in new names. Without an ``@`` it is a username only, compared exactly, never an address. So no username
    stands in front of another account's address, whichever row was written first. Usernames regardless of case wait
    for a unique index (A-21b builds none): folding the case here would let «Bob» stand in front
    of «bob». The doublets are refused at input instead (``username_is_taken``); accounts already saved are not touched.
    The sign-in, «forgot password» and the verification resend look an identifier up here.

    Args:
        session: Database session
        identifier: Username or email to search

    Returns:
        User or None if not found
    """
    if USERNAME_RESERVED_CHARACTER in identifier:
        user = await get_user_by_email(session, identifier)
        if user is not None:
            return user
    return await get_user_by_username(session, identifier)


def username_candidates(wanted: str) -> Iterator[str]:
    """The names to try for a new account that somebody else names, until one is free: ``wanted``, then the same with
    ``-2``, ``-3``… at its end, shortened where the number would make it too long."""
    yield wanted
    for number in itertools.count(2):
        suffix = f"-{number}"
        yield wanted[: USERNAME_MAX_LENGTH - len(suffix)] + suffix


async def username_is_taken(session: AsyncSession, username: str, *, other_than: int | None = None) -> bool:
    """Whether a NEW username is taken: the same name, or the same name in other capitals (A–Z, as SQLite's ``lower()``).

    Input only (A-21b): «Bob» is refused beside «bob», so no new doublet is written; accounts already saved are left
    as they are, and the sign-in still finds a name by its exact spelling. The account ``other_than`` (the name's own,
    on a profile change) does not count, so it may change the capitals of its own name.
    """
    stmt = select(User.id).where(func.lower(User.username) == func.lower(username))
    if other_than is not None:
        stmt = stmt.where(User.id != other_than)
    return (await session.execute(stmt.limit(1))).first() is not None


async def address_is_a_username(session: AsyncSession, address: str, *, other_than: int | None = None) -> bool:
    """Whether ``address`` is the username of an account, regardless of the case of A–Z (A-21a, rule 2).

    Only a username from before A-21a holds an ``@``. An address equal to one would take that account's sign-in by name
    (``get_user_by_username_or_email`` reads an address first), so no account takes it as its email — the account
    ``other_than``, the name's own, apart. No index serves ``lower(username)``: the accounts of an instance are few.
    """
    stmt = select(User.id).where(func.lower(User.username) == func.lower(address))
    if other_than is not None:
        stmt = stmt.where(User.id != other_than)
    return (await session.execute(stmt.limit(1))).first() is not None


async def new_email_is_taken(session: AsyncSession, address: str, *, reserve_owner_address: bool) -> bool:
    """Whether a NEW account cannot have ``address``: another account's address, the username of one from before A-21a (rule
    2), or, with ``reserve_owner_address``, the one the host named for the owner of a managed instance (A-64 (a))."""
    if await get_user_by_email(session, address) is not None or await address_is_a_username(session, address):
        return True
    return reserve_owner_address and await asyncio.to_thread(owner_address_reserved, address)


async def get_user_by_id(session: AsyncSession, user_id: int) -> Optional[User]:
    """
    Get user by ID.

    Args:
        session: Database session
        user_id: User ID

    Returns:
        User or None if not found
    """
    stmt = select(User).where(User.id == user_id)
    result = await session.execute(stmt)
    return result.scalars().first()


async def list_users(session: AsyncSession) -> list[User]:
    """
    List all users.

    Args:
        session: Database session

    Returns:
        List of all users
    """
    stmt = select(User).order_by(User.id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def avatar_urls(session: AsyncSession, user_ids: list[int]) -> dict[int, Optional[str]]:
    """The avatar of each account in ``user_ids`` that has user settings, in one query (N69-4); an account absent has none."""
    if not user_ids:
        return {}
    result = await session.execute(select(UserSettings.user_id, UserSettings.avatar_url).where(UserSettings.user_id.in_(user_ids)))
    return dict(result.tuples().all())


async def count_users(session: AsyncSession) -> int:
    """
    Count total users in the database.

    Args:
        session: Database session

    Returns:
        Number of users
    """
    stmt = select(func.count()).select_from(User)
    result = await session.execute(stmt)
    return result.scalar() or 0


async def create_user(
    session: AsyncSession,
    username: str,
    email: str,
    password: str | None,
    is_superuser: bool = False,
    is_active: bool = True,
    commit: bool = True,
    reserve_owner_address: bool = False,
) -> tuple[Optional[User], Optional[AccountError]]:
    """
    Create a new user. Every account of the app is born here, at a session version of its own (``first_session_version``).

    ``reserve_owner_address``: registration asks it, so nobody takes the address the host named for the owner of a
    managed instance (A-64 (a)); the command line and the initial administrator's creation do not.

    With ``commit=False`` the user is only flushed (it has its id), and the caller commits it together with what
    else the creation belongs to — an invitation spent, a limit checked.

    Args:
        session: Database session
        username: Username
        email: Email address
        password: Plain text password (will be hashed); None for an account without one, which signs in through a
            provider only (``auth_service.NO_PASSWORD``)
        is_superuser: Whether user is superuser
        is_active: Whether user is active

    Returns:
        Tuple of (User, None) on success or (None, AccountError) on failure: the message, with its code (A-47)
    """
    # A new username: no @ (A-21a, rule 1), 3 to 50 characters (A-46)
    if (refusal := _new_username_refusal(username)) is not None:
        return None, refusal

    # Check if username exists
    if await username_is_taken(session, username):
        return None, AccountError("USERNAME_TAKEN", "Username already taken")

    # Check if email exists, or is the username of an account from before A-21a (rule 2): the same answer
    if await new_email_is_taken(session, email, reserve_owner_address=reserve_owner_address):
        return None, AccountError("EMAIL_TAKEN", "Email already registered")

    # Create user
    largest = (await session.execute(select(func.max(User.session_version)))).scalar()
    user = User(
        username=username,
        email=email,
        hashed_password=NO_PASSWORD if password is None else await asyncio.to_thread(hash_password, password),
        is_active=is_active,
        is_superuser=is_superuser,
        session_version=first_session_version(largest),
        # A new account has seen every release up to the running one (C-54): no «What's new» for it
        last_seen_version=whats_new_service.current_release(),
    )

    session.add(user)
    if commit:
        await session.commit()
        await session.refresh(user)
    else:
        await session.flush()

    logger.info("User created", user_id=user.id, username=user.username, is_superuser=is_superuser)
    return user, None


async def reset_password(
    session: AsyncSession,
    username: str,
    new_password: str,
) -> tuple[bool, Optional[str]]:
    """
    Reset a user's password, and end every open session of the account. Its live password-reset links are revoked, its
    setup links retired, and a change of address it asked for from Profile revoked (``revoke_pending_email_change``).

    Args:
        session: Database session
        username: Username
        new_password: New plain text password (will be hashed)

    Returns:
        Tuple of (success, error_message)
    """
    user = await get_user_by_username(session, username)
    if not user:
        return False, f"User '{username}' not found"

    # Save user_id before commit (to avoid expired attribute access)
    user_id = user.id

    # bcrypt is slow on purpose: it runs off the event loop.
    user.hashed_password = await asyncio.to_thread(hash_password, new_password)
    await end_sessions(session, user)
    # The live password-reset links of the account die with the old password (A-27), in the same commit; a setup link
    # of the initial administrator is retired: given a password another way, the account is set up (A-32).
    await token_service.revoke_tokens(session, user_id=user_id, purpose=AccountTokenPurpose.PASSWORD_RESET)
    await token_service.retire_tokens(session, user_id=user_id, purpose=AccountTokenPurpose.ADMIN_SETUP)
    # A change of address the account asked for from Profile dies with the old password: whoever asked may not be the owner
    await revoke_pending_email_change(session, user_id)
    user.updated_at = utcnow()
    session.add(user)
    await session.commit()

    logger.info("Password reset, sessions ended", user_id=user_id, username=username)
    return True, None


async def create_password_reset(
    session: AsyncSession,
    user: User,
    *,
    created_by_user_id: Optional[int] = None,
    now: Optional[datetime] = None,
    email: Optional[str] = None,
) -> token_service.IssuedToken:
    """Issue a password-reset link for ``user``, revoking the live ones issued before; flushed, not committed.

    ``email`` marks the link with an address, which nothing else reads: the restore's owner assignment (A5-2,
    ``instance_owner.assign_owner_and_send_reset``) finds its own link by the owner's address. A link without it, emailed
    by «forgot password» to the owner, is told by ``emailed_on_request``.
    """
    await token_service.revoke_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.PASSWORD_RESET, now=now)
    issued = await token_service.issue_token(session, AccountTokenPurpose.PASSWORD_RESET, user_id=user.id, email=email, created_by_user_id=created_by_user_id, now=now)
    logger.info("Password reset link created", user_id=user.id, token_id=issued.record.id, created_by_user_id=created_by_user_id)
    return issued


def emailed_on_request(link: AccountToken) -> bool:
    """Whether ``link`` is one «forgot password» emailed to the owner of a managed instance: whoever used it reads the mailbox
    of the account. The mark of the email says it (``sent_at``): a link printed on the command line has none, nor has an
    administrator's, even once the account that made it is gone. A restore's link carries an address: ``instance_owner``'s."""
    return link.purpose == AccountTokenPurpose.PASSWORD_RESET and link.created_by_user_id is None and link.email is None and link.sent_at is not None


async def spend_password_reset(session: AsyncSession, token: str, *, now: Optional[datetime] = None) -> Optional[tuple[AccountToken, User]]:
    """Spend a password-reset link, and end what its account had open: every session, its other live links, a change of
    address asked from Profile. The link and the account, None when the link is not valid. Not committed: the caller writes
    the new way in, a password or a link to the sign-in provider, and commits, or rolls all of it back.

    A link that ``emailed_on_request`` tells also verifies the address, at the instant it was used; any other leaves that
    date as it is.
    """
    record = await token_service.consume_token(session, token, AccountTokenPurpose.PASSWORD_RESET, now=now)
    user = await get_user_by_id(session, record.user_id) if record is not None and record.user_id is not None else None
    if record is None or user is None:
        return None
    await end_sessions(session, user)
    await token_service.revoke_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.PASSWORD_RESET, now=now)
    # Given a way in through another link, the initial administrator is set up: its setup link is retired (A-32)
    await token_service.retire_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.ADMIN_SETUP, now=now)
    # A change of address the account asked for from Profile dies with the old way in
    await revoke_pending_email_change(session, user.id, now=now)
    if emailed_on_request(record):
        user.email_verified_at = record.consumed_at
    return record, user


async def complete_password_reset(session: AsyncSession, token: str, new_password: str, *, now: Optional[datetime] = None) -> Optional[User]:
    """Spend a password-reset link: set the new password, end every session, revoke the other live links and a change of
    address asked from Profile; commits.

    None, and nothing changed, when the link is not valid.
    """
    spent = await spend_password_reset(session, token, now=now)
    if spent is None:
        await session.rollback()
        return None
    user = spent[1]
    # bcrypt is slow on purpose: it runs off the event loop.
    user.hashed_password = await asyncio.to_thread(hash_password, new_password)
    user.updated_at = utcnow()
    session.add(user)
    await session.commit()
    await session.refresh(user)
    logger.info("Password reset through a link, sessions ended", user_id=user.id, username=user.username)
    return user


async def refreshed_under_lock(session: AsyncSession, user: User) -> bool:
    """SQLite's write lock taken, then ``user`` read again: what every decision on an account reads (A-51).

    ``False``, the session rolled back, when the account was deleted since it was loaded (A-54): ``session.refresh``
    would raise ``InvalidRequestError`` there — a 500 —, and the caller answers as for an account that does not exist.
    """
    user_id = user.id
    await begin_writes(session, User)
    if (await session.execute(select(User.id).where(User.id == user_id))).first() is None:
        await session.rollback()
        return False
    await session.refresh(user)
    return True


async def update_user_status(
    session: AsyncSession,
    user: User,
    *,
    is_active: Optional[bool] = None,
    is_superuser: Optional[bool] = None,
    cancel_setup: bool = False,
) -> Optional[str]:
    """Change whether ``user`` is active and an administrator, all or nothing; commits.

    Every decision reads the account under SQLite's write lock, refreshed (A-51): a setup completed, or another change
    committed, since the caller read it is seen here. Returns ``"LAST_ADMIN"``, changing nothing, when the change would
    deactivate or demote the last active administrator; ``"SETUP_COMPLETED"``, changing nothing, when ``cancel_setup``
    asks to cancel the setup link of an account that no longer waits; ``"NOT_FOUND"``, changing nothing, when the
    account was deleted since the caller read it (A-54); None otherwise. Deactivating or demoting ends every session of the account. A value equal to the
    current one changes nothing, except one thing: deactivating an account that waits for its email verification ends
    the wait, as ``user deactivate`` does. Activating or deactivating revokes the account's email-verification links:
    an administrator has decided, so the account no longer waits for one, and an old link cannot wake it (workstream E).
    Activating retires the setup links of the initial administrator: set up another way, it waits no more (A-32).
    Deactivating the initial administrator waiting for its setup, already inactive, revokes its setup links — the
    cancellation: it keeps waiting, and ``./dev.py user setup-link`` gives it a new one —; deactivating any other
    account retires the setup links it never used (A-43). Deactivating, either way, revokes a change of address the
    account asked for from Profile (``revoke_pending_email_change``). Demoting the waiting administrator is refused by the caller.
    """
    if not await refreshed_under_lock(session, user):
        return "NOT_FOUND"
    deactivate = is_active is False and user.is_active
    demote = is_superuser is False and user.is_superuser
    if (deactivate or demote) and await _is_last_active_admin(session, user):
        await session.rollback()
        return "LAST_ADMIN"
    # Read before any change: whether the account is the initial administrator waiting for its setup (F02)
    waiting = is_active is False and await _is_pending_admin(session, user)
    if cancel_setup and not waiting:
        user_id = user.id
        await session.rollback()
        logger.info("Setup cancellation refused: the account does not wait for its setup", user_id=user_id)
        return "SETUP_COMPLETED"
    changed = await _apply_active_flag(session, user, is_active, waiting)
    if is_superuser is not None and is_superuser != user.is_superuser:
        user.is_superuser = is_superuser
        changed = True
    if deactivate or demote:
        await end_sessions(session, user)
    if changed:
        user.updated_at = utcnow()
        session.add(user)
        await session.commit()
        await session.refresh(user)
        logger.info("User status changed", user_id=user.id, username=user.username, is_active=user.is_active, is_superuser=user.is_superuser)
    return None


async def deactivate_for_limit(session: AsyncSession, user: User) -> None:
    """Deactivate an active ``user`` chosen to lose the access because the instance is over its limit of users (A5-7). Not committed.

    The caller holds SQLite's write lock and has decided: the last-administrator rule is its own check (it keeps an
    administrator). As ``update_user_status(is_active=False)`` does: the verification and setup links are retired, a change
    of address asked from Profile is revoked, and the sessions end; nothing is deleted.
    """
    await _apply_active_flag(session, user, False, False)
    await end_sessions(session, user)
    user.updated_at = utcnow()
    session.add(user)


async def _apply_active_flag(session: AsyncSession, user: User, is_active: Optional[bool], waiting: bool) -> bool:
    """The ``is_active`` part of ``update_user_status``, under its lock: whether anything changed. Not committed.

    A new value of the flag revokes the account's email-verification links and retires its setup links. Deactivating an
    account already inactive ends what it waited for: its verification links, and its setup links (``_end_setup_links``:
    revoked for the waiting initial administrator, ``waiting``; retired for any other). Deactivating, either way, revokes
    the change of address the account asked for from Profile (``revoke_pending_email_change``); activating does not.
    """
    if is_active is not None and is_active != user.is_active:
        user.is_active = is_active
        await token_service.revoke_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.EMAIL_VERIFICATION)
        # Activated another way, the initial administrator is set up (A-32); deactivated, a link left behind must not
        # set up the account again (A-43): either way its setup links are retired
        await token_service.retire_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.ADMIN_SETUP)
        if not is_active:
            await revoke_pending_email_change(session, user.id)
        return True
    if is_active is not False:
        return False
    # An account already inactive that waited for its email verification: its links stop working, its place is free.
    revoked = await token_service.revoke_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.EMAIL_VERIFICATION)
    ended = await _end_setup_links(session, user, waiting)
    pending = await revoke_pending_email_change(session, user.id)
    return bool(revoked) or bool(ended) or bool(pending)


async def _is_pending_admin(session: AsyncSession, user: User) -> bool:
    """``registration_service.is_pending_admin``; imported when it runs: registration imports this module."""
    from backend.app.services.accounts.registration_service import is_pending_admin  # noqa: PLC0415

    return await is_pending_admin(session, user)


async def _end_setup_links(session: AsyncSession, user: User, waiting: bool) -> int:
    """Deactivating an account ends its setup links (A-43); how many. Not committed.

    The initial administrator waiting for its setup has its links **revoked**: that is the cancellation of the link handed
    over, and the account still waits, so ``./dev.py user setup-link`` gives it a new one. Any other account has the
    setup links it was never set up with **retired**: they count as used, and none can set it up again.
    """
    if waiting:
        revoked = await token_service.revoke_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.ADMIN_SETUP)
        if revoked:
            logger.warning("Setup link of the initial administrator revoked: its setup was cancelled; ./dev.py user setup-link gives a new one", user_id=user.id)
        return revoked
    return await token_service.retire_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.ADMIN_SETUP)


async def set_user_active(
    session: AsyncSession,
    username: str,
    active: bool,
) -> tuple[bool, Optional[str]]:
    """
    Activate or deactivate a user.

    The last active administrator cannot be deactivated: an inactive user cannot log in, so the
    instance would be left with nobody to administer it. Deactivating ends every session of the account,
    so that a later activation does not bring them back. Either way the account's email-verification links are
    revoked: the operator has decided, so the account no longer waits for one (workstream E). Activating retires the
    setup links of the initial administrator: set up another way, it waits no more (A-32). Deactivating the initial
    administrator waiting for its setup revokes its setup links — the cancellation: it keeps waiting —; deactivating
    any other account retires the setup links it never used (A-43). Deactivating also revokes a change of address the
    account asked for from Profile (``revoke_pending_email_change``). Protection is not checked: the operator's power.

    Args:
        session: Database session
        username: Username
        active: New active state

    Returns:
        Tuple of (success, error_message)
    """
    user = await get_user_by_username(session, username)
    if not user:
        return False, f"User '{username}' not found"

    # The decisions read the account under SQLite's write lock, refreshed (A-51): a setup completed since the read above
    # has made the waiting administrator an active one; an account deleted meanwhile is not found (A-54)
    if not await refreshed_under_lock(session, user):
        return False, f"User '{username}' not found"
    if not active and await _is_last_active_admin(session, user):
        await session.rollback()
        return False, f"User '{username}' is the last active administrator: promote or activate another administrator first"

    # Store user_id before commit (to avoid lazy load after commit)
    user_id = user.id
    # Read before any change: whether the account is the initial administrator waiting for its setup (F02)
    waiting = not active and await _is_pending_admin(session, user)

    user.is_active = active
    if not active:
        await end_sessions(session, user)
    await token_service.revoke_tokens(session, user_id=user_id, purpose=AccountTokenPurpose.EMAIL_VERIFICATION)
    if active:
        # Activated another way, the initial administrator is set up: its setup link is retired (A-32)
        await token_service.retire_tokens(session, user_id=user_id, purpose=AccountTokenPurpose.ADMIN_SETUP)
    else:
        # The waiting administrator's link revoked (the cancellation), any other account's retired (A-43)
        await _end_setup_links(session, user, waiting)
        # A change of address the account asked for from Profile ends with the account's access
        await revoke_pending_email_change(session, user_id)
    user.updated_at = utcnow()
    session.add(user)
    await session.commit()

    status = "activated" if active else "deactivated"
    logger.info(f"User {status}", user_id=user_id, username=username)
    return True, None


async def set_user_admin(
    session: AsyncSession,
    username: str,
    is_admin: bool,
) -> tuple[bool, Optional[str]]:
    """
    Promote or demote a user to/from admin.

    The last active administrator cannot be demoted: the instance would be left with nobody to
    administer it. Demoting an inactive administrator removes no active one, and is allowed, except the initial
    administrator waiting for its setup: it keeps its role until then (A-43). Demoting ends every session of the account.

    Args:
        session: Database session
        username: Username
        is_admin: True to promote, False to demote

    Returns:
        Tuple of (success, error_message)
    """
    user = await get_user_by_username(session, username)
    if not user:
        return False, f"User '{username}' not found"

    if user.is_superuser == is_admin:
        status = "already an admin" if is_admin else "not an admin"
        return False, f"User '{username}' is {status}"

    # The decisions read the account under SQLite's write lock, refreshed (A-51): a setup completed since the read above
    # has made the waiting administrator an active one; an account deleted meanwhile is not found (A-54)
    if not await refreshed_under_lock(session, user):
        return False, f"User '{username}' not found"
    if not is_admin and await _is_last_active_admin(session, user):
        await session.rollback()
        return False, f"User '{username}' is the last active administrator: promote another user first"

    if not is_admin and await _is_pending_admin(session, user):
        await session.rollback()
        return False, f"User '{username}' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users"

    # Store user_id before commit (to avoid lazy load after commit)
    user_id = user.id

    user.is_superuser = is_admin
    if not is_admin:
        await end_sessions(session, user)
    user.updated_at = utcnow()
    session.add(user)
    await session.commit()

    status = "promoted to admin" if is_admin else "demoted from admin"
    logger.info(f"User {status}", user_id=user_id, username=username)
    return True, None


async def email_refusal(session: AsyncSession, user: User, address: str, *, reserve_owner_address: bool = True) -> Optional[AccountError]:
    """Why ``user`` cannot take ``address`` as its email, or None: ``EMAIL_TAKEN`` for another account's address, for another
    account's username (A-21a, rule 2: the sign-in would read it as this address), and for the address the host named for
    the owner of a managed instance (A-64 (a)) unless ``user`` is that owner. The account's own address and username are
    never a refusal.

    ``reserve_owner_address``: the profile reserves the owner's address; the command line passes False.
    """
    existing = await get_user_by_email(session, address)
    if existing is not None and existing.id != user.id:
        return AccountError("EMAIL_TAKEN", "Email already registered")
    if await address_is_a_username(session, address, other_than=user.id):
        return AccountError("EMAIL_TAKEN", "Email already registered")
    if reserve_owner_address and not user.is_instance_owner and await asyncio.to_thread(owner_address_reserved, address):
        return AccountError("EMAIL_TAKEN", "Email already registered")
    return None


async def move_email(session: AsyncSession, user: User, address: str, *, verified_at: Optional[datetime]) -> None:
    """Give ``user`` the address ``address``, verified at ``verified_at`` (None: not verified, E5). Not committed.

    Every session opened with the old address ends (A6e), and so does every live password-reset link (A-27: whoever holds
    the old mailbox cannot use one asked for before), the setup link of the waiting initial administrator, which went to
    the old address too (A-33), and every pending change of address, the host's included (A5-4): its link must not move
    the address again. The caller has checked ``email_refusal`` and commits.
    """
    user.email = address
    user.email_verified_at = verified_at
    await end_sessions(session, user)
    await token_service.revoke_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.PASSWORD_RESET)
    await token_service.revoke_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.ADMIN_SETUP)
    await token_service.revoke_tokens(session, user_id=user.id, purpose=AccountTokenPurpose.EMAIL_CHANGE)


async def revoke_pending_email_change(session: AsyncSession, user_id: int, *, now: Optional[datetime] = None) -> int:
    """Revoke the live change-of-address links ``user_id`` issued for itself from Profile; how many. Not committed.

    Only the links with ``created_by_user_id == user_id``: the link the host issued for the owner of a managed instance
    (A5-1b) carries no creator and stays valid. Called by what ends the owner's trust in a request: a password changed
    or reset, a deactivation.
    """
    statement = (
        update(AccountToken)
        .where(
            AccountToken.purpose == AccountTokenPurpose.EMAIL_CHANGE,
            AccountToken.user_id == user_id,
            AccountToken.created_by_user_id == user_id,
            AccountToken.consumed_at.is_(None),  # type: ignore[union-attr]
            AccountToken.revoked_at.is_(None),  # type: ignore[union-attr]
        )
        .values(revoked_at=now or utcnow())
        .execution_options(synchronize_session=False)
    )
    revoked = (await session.execute(statement)).rowcount
    if revoked:
        logger.info("Pending email change revoked", count=revoked, user_id=user_id)
    return revoked


async def update_profile(
    session: AsyncSession,
    user_id: int,
    username: str | None = None,
    email: str | None = None,
    reserve_owner_address: bool = True,
) -> tuple[Optional[User], Optional[AccountError]]:
    """
    Update user profile (username and/or email).

    ``reserve_owner_address``: the profile refuses the address the host named for the owner of a managed instance
    (A-64 (a)), unless the account is the recorded owner; the command line passes False.

    Validates uniqueness constraints before committing.

    Args:
        session: Database session
        user_id: ID of user to update
        username: New username (optional)
        email: New email (optional)

    Returns:
        Tuple of (updated_user, None) on success or (None, AccountError) on failure: the message, with its code (A-47)
    """
    # Get current user
    user = await get_user_by_id(session, user_id)
    if not user:
        return None, AccountError("USER_NOT_FOUND", "User not found")

    # Nothing to update
    if username is None and email is None:
        return user, None

    # Check username uniqueness (if changing); a new name follows the rules (A-21a, A-46), the name kept keeps its own
    if username is not None and username != user.username:
        if (refusal := _new_username_refusal(username)) is not None:
            return None, refusal
        if await username_is_taken(session, username, other_than=user.id):
            return None, AccountError("USERNAME_TAKEN", "Username already taken")
        user.username = username

    # Check email uniqueness (if changing): the same address in another case is no change (decision P18).
    email_changed = email is not None and not same_email(email, user.email)
    if email_changed:
        if (refusal := await email_refusal(session, user, email, reserve_owner_address=reserve_owner_address)) is not None:
            return None, refusal
        # A new address is not verified (E5): committed below, together with the address
        await move_email(session, user, email, verified_at=None)
    elif email is not None:
        # The same address written in another case: the stored form follows, nothing else changes.
        user.email = email

    # Update timestamp
    user.updated_at = utcnow()

    session.add(user)
    await session.commit()
    await session.refresh(user)

    # Never the address in the log (workstream E's rule): whether it changed is enough.
    logger.info("User profile updated", user_id=user.id, username=user.username, email_changed=email_changed)
    return user, None


async def count_superusers(session: AsyncSession) -> int:
    """
    Count the number of superuser accounts.

    Args:
        session: Database session

    Returns:
        Number of superusers
    """
    stmt = select(func.count(User.id)).where(User.is_superuser == True)  # noqa: E712 — SQLAlchemy filter
    result = await session.execute(stmt)
    return result.scalar() or 0


async def count_active_superusers(session: AsyncSession, *, excluding_user_id: Optional[int] = None) -> int:
    """The active superusers — those who can still administer the instance — with ``excluding_user_id`` left out."""
    stmt = select(func.count(User.id)).where(User.is_superuser == True, User.is_active == True)  # noqa: E712 — SQLAlchemy filter
    if excluding_user_id is not None:
        stmt = stmt.where(User.id != excluding_user_id)
    result = await session.execute(stmt)
    return result.scalar() or 0


async def _is_last_active_admin(session: AsyncSession, user: User) -> bool:
    """True when ``user`` is an active administrator and no other active administrator remains."""
    return bool(user.is_superuser and user.is_active) and await count_active_superusers(session, excluding_user_id=user.id) == 0


async def delete_user(session: AsyncSession, user_id: int) -> Optional[AccountDeletion]:
    """
    Delete a user, applying the last-owner rule to every broker the user can access.

    Broker by broker, the same rule as leaving a broker (``BrokerService.leave_broker``, F4):
    a broker the user was the last OWNER of is deleted with its transactions; on any other
    broker only the user's access goes. Then the user, with the rows that cascade from it
    (settings, onboarding progress), and one commit.

    All or nothing: if a broker cannot be released, or anything fails, the session is rolled
    back and the error propagates — nothing is deleted. The deleted brokers' BRIM files live
    on disk: the caller removes them after this commit.

    Args:
        session: Database session
        user_id: ID of user to delete

    Returns:
        What went with the account, or ``None`` if the user does not exist
    """
    user = await get_user_by_id(session, user_id)
    if not user:
        return None
    username = user.username

    broker_ids = (await session.execute(select(BrokerUserAccess.broker_id).where(BrokerUserAccess.user_id == user_id).order_by(BrokerUserAccess.broker_id))).scalars().all()
    broker_service = BrokerService(session)
    deleted_broker_ids: list[int] = []
    try:
        for broker_id in broker_ids:
            success, message, broker_deleted = await broker_service.leave_broker(broker_id, user_id)
            if not success:
                raise AccountDeletionError(f"Broker {broker_id} could not be released: {message}")
            if broker_deleted:
                deleted_broker_ids.append(broker_id)
        await session.delete(user)
        await session.commit()
    except Exception:
        await session.rollback()
        raise

    logger.warning("User deleted", user_id=user_id, username=username, brokers_deleted=deleted_broker_ids)
    return AccountDeletion(deleted_broker_ids=deleted_broker_ids)


async def _count_unpaired_halves(session: AsyncSession, deleted_broker_ids: list[int]) -> int:
    """The transactions outside ``deleted_broker_ids`` linked, in either direction, to a transaction inside them."""
    if not deleted_broker_ids:
        return 0
    going = select(Transaction.id).where(Transaction.broker_id.in_(deleted_broker_ids))
    pointed_by_going = select(Transaction.related_transaction_id).where(Transaction.broker_id.in_(deleted_broker_ids), Transaction.related_transaction_id.is_not(None))
    staying = Transaction.broker_id.not_in(deleted_broker_ids)
    query = select(func.count(Transaction.id)).where(staying, or_(Transaction.related_transaction_id.in_(going), Transaction.id.in_(pointed_by_going)))
    return (await session.execute(query)).scalar_one()


async def preview_user_deletion(session: AsyncSession, user_id: int) -> Optional[AccountDeletionPreview]:
    """What ``delete_user`` would take with the account, without writing anything; ``None`` for an unknown user.

    The rule is ``BrokerService.leave_broker``'s, the one ``delete_user`` applies broker by broker: a broker the user
    is the last OWNER of goes, with its transactions; on any other broker only the user's access goes. Each broker is
    decided on its own, so evaluating them together gives what the deletion does one at a time.
    """
    user = await get_user_by_id(session, user_id)
    if user is None:
        return None
    accesses = (await session.execute(select(BrokerUserAccess.broker_id, BrokerUserAccess.role, Broker.name).join(Broker, Broker.id == BrokerUserAccess.broker_id).where(BrokerUserAccess.user_id == user_id).order_by(BrokerUserAccess.broker_id))).all()
    broker_ids = [row.broker_id for row in accesses]
    owners: dict[int, int] = {}
    if broker_ids:
        owner_rows = await session.execute(select(BrokerUserAccess.broker_id, func.count()).where(BrokerUserAccess.broker_id.in_(broker_ids), BrokerUserAccess.role == UserRole.OWNER).group_by(BrokerUserAccess.broker_id))
        owners = dict(owner_rows.tuples().all())
    deleted_ids = [row.broker_id for row in accesses if row.role == UserRole.OWNER and owners.get(row.broker_id, 0) <= 1]
    transactions: dict[int, int] = {}
    if deleted_ids:
        count_rows = await session.execute(select(Transaction.broker_id, func.count()).where(Transaction.broker_id.in_(deleted_ids)).group_by(Transaction.broker_id))
        transactions = dict(count_rows.tuples().all())
    deleted = set(deleted_ids)
    return AccountDeletionPreview(
        user_id=user.id,
        username=user.username,
        brokers_deleted=[BrokerDeletionItem(broker_id=row.broker_id, name=row.name, transactions=transactions.get(row.broker_id, 0)) for row in accesses if row.broker_id in deleted],
        brokers_left=[BrokerAccessItem(broker_id=row.broker_id, name=row.name, role=UserRole(row.role)) for row in accesses if row.broker_id not in deleted],
        transfers_unpaired=await _count_unpaired_halves(session, deleted_ids),
    )


async def delete_account(session: AsyncSession, user: User) -> AccountDeletionResult:
    """Delete ``user`` by the rule of ``delete_user``, then remove the report files of the brokers it deleted.

    The files live on disk and go after the commit, off the event loop. A failure there is logged and leaves the
    deletion done: the account and its data are already gone.
    """
    deletion = await delete_user(session, user.id)
    deleted_ids = deletion.deleted_broker_ids if deletion else []
    files_removed = 0
    if deleted_ids:
        try:
            files_removed = await asyncio.to_thread(storage.delete_files_for_brokers, deleted_ids)
        except Exception:
            logger.exception("The report files of the deleted brokers could not be removed", broker_ids=deleted_ids)
    return AccountDeletionResult(deleted_broker_ids=deleted_ids, files_removed=files_removed)


#: Why the account of ``LIBREFOLIO_ADMIN_EMAIL`` on a managed instance is protected: a stable word, sent as ``detail.reason``.
PAYING_ADMINISTRATOR = "paying_administrator"


#: What this process knows of the recorded instance owner (A5-1b): ``_UNKNOWN`` until the startup sync has read it, then the
#: owner's id, or ``None`` when no account is recorded. A plain value, set by ``note_recorded_owner``: ``account_protection``
#: is a function of one ``User`` and runs on every request that touches an account, so it asks no query.
_UNKNOWN: object = object()
_recorded_owner: object = _UNKNOWN


def note_recorded_owner(owner_id: Optional[int]) -> None:
    """Tell the account protection who the recorded owner is (``None``: nobody): the startup sync calls it after reading ``users.is_instance_owner``."""
    global _recorded_owner  # noqa: PLW0603 — the one piece of state of this rule, see ``_recorded_owner``
    _recorded_owner = owner_id


@dataclass(frozen=True)
class ProtectionContext:
    """The two things ``account_protection`` reads from the environment, read once: whether the instance is ``managed`` and the owner's address.

    ``get_settings()`` reads the ``.env`` file at every call: a list of accounts asks the context once and passes it to each row (A-63 (c)).
    """

    managed: bool
    owner_email: Optional[str]


def protection_context() -> ProtectionContext:
    """The profile and the owner's address, as they are now; pass it to ``account_protection`` when asking for many accounts."""
    return ProtectionContext(managed=get_settings().LIBREFOLIO_PROFILE == "managed", owner_email=owner_admin_email())


def owner_address_reserved(address: str, context: Optional[ProtectionContext] = None) -> bool:
    """Whether ``address`` is the one the host named in ``LIBREFOLIO_ADMIN_EMAIL`` of a managed instance (A-64 (a)).

    Until the owner clicks the confirmation link another account could take that address first, and the change of the
    owner's address would find it in use. So registration and the profile refuse it, with the answer of an address in
    use. The owner's own account, the command line and the initial administrator's creation do not ask this.
    """
    context = context or protection_context()
    return context.managed and context.owner_email is not None and same_email(address, context.owner_email)


def account_protection(user: User, context: Optional[ProtectionContext] = None) -> Optional[str]:
    """Why ``user`` may be neither deleted, deactivated nor demoted by anyone from the app; ``None`` when nothing protects it.

    On a managed instance (``LIBREFOLIO_PROFILE=managed``) the paying administrator is protected (``PAYING_ADMINISTRATOR``):

    - the account recorded as the instance owner (``users.is_instance_owner``, A5-1b) is protected by that mark alone: a
      variable that changed, an address not yet confirmed, a variable unset — none of them takes it away;
    - once the startup sync has read the owner (``note_recorded_owner``), the mark decides alone when one is recorded: an
      account that holds the address of a variable changed in conflict is a stranger and never receives the owner's
      protection;
    - when the sync recorded NOBODY, the account with the address of ``LIBREFOLIO_ADMIN_EMAIL`` (A–Z case aside) is protected
      by its address only while it is an active administrator, the criterion by which the sync records an owner: an ordinary
      user, or an inactive administrator, who put that address in their profile is not;
    - before the sync has run in this process (a command, a test, the moments before the startup step) the address rule of
      A5-1 is the fallback, as it was: the address alone protects, administrator or not.

    In any other profile nobody is protected. The routes of ``api/v1/users.py`` ask it; the command line (``./dev.py user``)
    does not: it is the operator's emergency exit. The profile and the variable are read at every call, unless the
    caller passes a ``context`` it read once (a list of accounts).
    """
    context = context or protection_context()
    if not context.managed:
        return None
    if user.is_instance_owner:
        return PAYING_ADMINISTRATOR
    recorded = _recorded_owner
    if isinstance(recorded, int):
        return PAYING_ADMINISTRATOR if user.id == recorded else None
    owner = context.owner_email
    if owner is None or not same_email(user.email, owner):
        return None
    if recorded is None and not (user.is_superuser and user.is_active):
        return None
    return PAYING_ADMINISTRATOR


async def search_users(
    session: AsyncSession,
    query: str,
    exclude_broker_id: Optional[int] = None,
    admins_only: bool = False,
) -> list[dict]:
    """
    Search users by username (ILIKE). Email only with admins_only=True, for the ask-admin window; a normal search has none.

    Optionally excludes users already having access to a specific broker.

    Args:
        session: Database session
        query: Search string matched against username; empty string matches every active user
        exclude_broker_id: If provided, exclude users already on this broker
        admins_only: If provided and True, return only superusers and flag each row
            with is_admin=True (for the update-check hint shown to non-admins)

    Returns:
        List of dicts with id, username, avatar_url (+ is_admin when admins_only)
    """
    stmt = (
        select(User, UserSettings)
        .outerjoin(UserSettings, UserSettings.user_id == User.id)
        .where(
            User.is_active == True,  # noqa: E712 — SQLAlchemy filter
            User.username.ilike(f"%{query}%"),
        )
        .order_by(User.username)
    )

    if admins_only:
        stmt = stmt.where(User.is_superuser == True)  # noqa: E712 — SQLAlchemy filter

    if exclude_broker_id is not None:
        # Subquery to find users already on this broker
        broker_users_subq = (select(BrokerUserAccess.user_id).where(BrokerUserAccess.broker_id == exclude_broker_id)).scalar_subquery()
        stmt = stmt.where(User.id.notin_(broker_users_subq))

    result = await session.execute(stmt)
    rows = result.all()

    return [
        {
            "id": user.id,
            "username": user.username,
            "avatar_url": settings.avatar_url if settings else None,
            **({"is_admin": user.is_superuser, "email": user.email} if admins_only else {}),
        }
        for user, settings in rows
    ]
