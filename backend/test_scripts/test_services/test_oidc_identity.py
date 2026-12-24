"""Who comes in from the sign-in provider, once its ticket is believed (lot OD-2, plan 06_oidcAccess of release 1.5).

``oidc_identity.sign_in`` on a private database, with an ``Identity`` the test writes. Pinned:

1. **The group**, asked at every sign-in and before anything else.
2. **An account already linked**: found by issuer and subject, never by its address; its role never moves.
3. **A new account**: the registration mode, the invitation, the limit and the first administrator, as with a password;
   no password, one link; a username that fits the rule. A refusal writes nothing and spends no invitation.
4. **An address that is already an account's** links nothing. Verified by the provider: told first. Not verified: told only
   to who the registration rule lets through.
5. **The email verification** of the instance: skipped when the provider did it, else the account waits and each return
   sends the link again.
6. **The address that follows the provider**: verified, of an account without a password, never the owner's. The log names
   nobody, and the start says when everyone the provider knows can register.
7. **The round's cookie** and the page to land on.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel
from structlog.testing import capture_logs

from backend.app.config.oidc import OidcConfig
from backend.app.db.models import AccountToken, AccountTokenPurpose, GlobalSetting, User, UserIdentity
from backend.app.services.accounts import auth_service, oidc_flow, oidc_identity, registration_service, settings_service, token_service
from backend.app.services.accounts.oidc_client import Identity, OidcProtocolError
from backend.app.services.accounts.oidc_flow import Flow, FlowExpiredError
from backend.app.services.accounts.oidc_identity import SignInRefusedError
from backend.app.services.email import delivery, flows, verification
from backend.app.services.platform.client_address import client_rate_key
from backend.app.utils.datetime_utils import utcnow
from backend.app.utils.runtime.rate_window import SlidingWindowLimiter
from backend.test_scripts.fixtures.email.fake_smtp import FakeSmtpServer

CLIENT = "203.0.113.7"
ISSUER = "https://auth.casa.example"
CONFIG = OidcConfig(issuer=ISSUER, client_id="librefolio", client_secret=None, scopes=("openid",), button_label="SSO", groups_claim="groups", allowed_group=None)
CARLA = Identity(issuer=ISSUER, subject="subject-of-carla", email="carla@casa.example", email_verified=True, username="carla", groups=())
UNVERIFIED = replace(CARLA, email_verified=False)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in list(os.environ):
        if name.startswith("LIBREFOLIO_") and name not in ("LIBREFOLIO_TEST_MODE",):
            monkeypatch.delenv(name)
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(auth_service, "BCRYPT_ROUNDS", 4)
    monkeypatch.setattr(delivery, "ADDRESS_BUDGET", SlidingWindowLimiter(20, 3600))
    monkeypatch.setattr(delivery, "INSTANCE_BUDGET", SlidingWindowLimiter(50, 3600, max_keys=1))


@pytest_asyncio.fixture
async def engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """A database with one administrator: an instance somebody already uses."""
    private = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'oidc.db'}", poolclass=NullPool)
    try:
        async with private.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(private) as session:
            await settings_service.initialize_global_settings(session)
        await _add(private, "zq-admin", admin=True)
        yield private
    finally:
        await private.dispose()


async def _add(engine: AsyncEngine, username: str, *, email: str | None = None, admin: bool = False, active: bool = True, password: bool = True, linked: Identity | None = None, owner: bool = False) -> int:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        hashed = auth_service.hash_password("Correct-Horse-9!") if password else auth_service.NO_PASSWORD
        user = User(username=username, email=email or f"{username}@zq.example.com", hashed_password=hashed, is_active=active, is_superuser=admin, is_instance_owner=owner)
        session.add(user)
        await session.flush()
        if linked:
            session.add(UserIdentity(user_id=user.id, issuer=linked.issuer, subject=linked.subject))
        await session.commit()
    return user.id


async def _set(engine: AsyncEngine, key: str, value: str) -> None:
    async with AsyncSession(engine) as session:
        assert (await session.execute(update(GlobalSetting).where(GlobalSetting.key == key).values(value=value))).rowcount == 1
        await session.commit()


async def _invite(engine: AsyncEngine, **arguments: Any) -> str:
    async with AsyncSession(engine) as session:
        issued = await registration_service.create_invite(session, created_by_user_id=None, **arguments)
        await session.commit()
        return issued.token


class Arrival:
    """One return from the provider: the account that came in or the code of the refusal, and the tasks left for later."""

    def __init__(self) -> None:
        self.user: User | None = None
        self.code: str | None = None
        self.tasks: list[tuple[Any, tuple[Any, ...]]] = []


async def _arrive(engine: AsyncEngine, identity: Identity = CARLA, config: OidcConfig = CONFIG, *, invite: str | None = None, **more: Any) -> Arrival:
    arrival = Arrival()
    async with AsyncSession(engine, expire_on_commit=False) as session:
        try:
            arrival.user = await oidc_identity.sign_in(session, identity, config, invite_token=invite, address=CLIENT, schedule=lambda work, *args, **_: arrival.tasks.append((work, args)), **more)
        except SignInRefusedError as exc:
            arrival.code = exc.code
    return arrival


async def _users(engine: AsyncEngine) -> int:
    async with AsyncSession(engine) as session:
        return (await session.execute(select(func.count()).select_from(User))).scalar_one()


async def _read(engine: AsyncEngine, user_id: int) -> tuple[User, list[UserIdentity]]:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        links = (await session.execute(select(UserIdentity).where(UserIdentity.user_id == user_id))).scalars().all()
        return await session.get(User, user_id), list(links)


async def _invite_is_valid(engine: AsyncEngine, token: str) -> bool:
    async with AsyncSession(engine) as session:
        return (await token_service.inspect_token(session, token, AccountTokenPurpose.INVITE)).status == token_service.TokenStatus.VALID


# =============================================================================
# 1. THE GROUP
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(("groups", "code"), [(("casa", "librefolio"), None), (("casa",), "OIDC_GROUP_REQUIRED"), (("LibreFolio",), "OIDC_GROUP_REQUIRED"), ((), "OIDC_GROUP_REQUIRED")])
async def test_the_required_group_is_asked_at_every_sign_in(engine: AsyncEngine, groups: tuple[str, ...], code: str | None) -> None:
    await _add(engine, "carla", linked=CARLA)
    arrival = await _arrive(engine, replace(CARLA, groups=groups), replace(CONFIG, allowed_group="librefolio"))
    assert arrival.code == code


# =============================================================================
# 2. AN ACCOUNT ALREADY LINKED
# =============================================================================


@pytest.mark.asyncio
async def test_a_linked_account_comes_in_with_its_role_whatever_its_address(engine: AsyncEngine) -> None:
    user_id = await _add(engine, "zq-other-name", email="old@zq.example.com", linked=CARLA)
    before = await _users(engine)
    arrival = await _arrive(engine, replace(CARLA, email=None))
    user, links = await _read(engine, user_id)
    assert (arrival.user.id, await _users(engine)) == (user_id, before)
    assert (user.is_superuser, user.email, user.login_count, user.donation_popup_logins_since_shown) == (False, "old@zq.example.com", 1, 1)
    assert links[0].last_login_at is not None, "the sign-in is what proves the way in"


@pytest.mark.asyncio
@pytest.mark.parametrize("other", [{"issuer": "https://auth.casa.example/"}, {"subject": "Subject-of-carla"}], ids=["issuer", "subject"])
async def test_the_link_is_the_exact_issuer_and_subject(engine: AsyncEngine, other: dict[str, str]) -> None:
    await _add(engine, "carla", email=CARLA.email, linked=CARLA)
    assert (await _arrive(engine, replace(CARLA, **other))).code == "OIDC_EMAIL_TAKEN"


@pytest.mark.asyncio
async def test_a_deactivated_account_stays_out(engine: AsyncEngine) -> None:
    user_id = await _add(engine, "carla", active=False, linked=CARLA)
    assert (await _arrive(engine)).code == "ACCOUNT_DISABLED"
    assert (await _read(engine, user_id))[1][0].last_login_at is None


# =============================================================================
# 3. A NEW ACCOUNT
# =============================================================================


@pytest.mark.asyncio
async def test_the_first_account_of_an_instance_is_an_administrator(engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as session:
        await session.delete((await session.execute(select(User))).scalar_one())
        await session.commit()
    await _set(engine, "registration_mode", "disabled")
    assert (await _arrive(engine)).user.is_superuser is True


@pytest.mark.asyncio
async def test_a_new_account_has_a_link_and_no_password(engine: AsyncEngine) -> None:
    await _set(engine, "registration_mode", "open")
    arrival = await _arrive(engine)
    user, links = await _read(engine, arrival.user.id)
    assert (user.username, user.email, user.is_active, user.is_superuser) == ("carla", CARLA.email, True, False)
    assert auth_service.has_password(user.hashed_password) is False
    assert user.email_verified_at is not None
    assert [(link.issuer, link.subject) for link in links] == [(ISSUER, CARLA.subject)]
    assert (await _arrive(engine)).user.id == user.id, "the second time it is the same account"


@pytest.mark.asyncio
@pytest.mark.parametrize(("mode", "code"), [("invite", "OIDC_NO_ACCOUNT"), ("disabled", "OIDC_REGISTRATION_CLOSED")])
async def test_the_registration_mode_counts_for_the_provider_too(engine: AsyncEngine, mode: str, code: str) -> None:
    await _set(engine, "registration_mode", mode)
    before = await _users(engine)
    assert ((await _arrive(engine)).code, await _users(engine)) == (code, before)


@pytest.mark.asyncio
@pytest.mark.parametrize("admin", [False, True])
async def test_an_invitation_opens_the_account_with_its_role_and_is_spent(engine: AsyncEngine, admin: bool) -> None:
    await _set(engine, "registration_mode", "invite")
    token = await _invite(engine, grants_admin=admin, email="written-by-who-invited@zq.example.com")
    assert (await _arrive(engine, invite=token)).user.is_superuser is admin
    assert await _invite_is_valid(engine, token) is False
    assert (await _arrive(engine, replace(CARLA, subject="another", email="dino@casa.example"), invite=token)).code == "INVITE_INVALID"


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["already-linked", "address-taken", "no-address"])
async def test_an_invitation_that_opens_nothing_is_not_spent(engine: AsyncEngine, case: str) -> None:
    await _set(engine, "registration_mode", "invite")
    token = await _invite(engine)
    if case != "no-address":
        await _add(engine, "carla", email=CARLA.email, linked=CARLA if case == "already-linked" else None)
    arrival = await _arrive(engine, replace(CARLA, email=None) if case == "no-address" else CARLA, invite=token)
    assert arrival.code == {"already-linked": None, "address-taken": "OIDC_EMAIL_TAKEN", "no-address": "OIDC_EMAIL_MISSING"}[case]
    assert await _invite_is_valid(engine, token)


@pytest.mark.asyncio
async def test_the_limit_of_users_counts(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    await _set(engine, "registration_mode", "open")
    monkeypatch.setenv("LIBREFOLIO_MAX_USERS", "1")
    assert ((await _arrive(engine)).code, await _users(engine)) == ("USER_LIMIT_REACHED", 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("email", [None, "not-an-address", "Carla <carla@casa.example>", "carla@localhost"])
async def test_a_new_account_needs_an_address(engine: AsyncEngine, email: str | None) -> None:
    await _set(engine, "registration_mode", "open")
    assert (await _arrive(engine, replace(CARLA, email=email))).code == "OIDC_EMAIL_MISSING"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("username", "taken", "expected"),
    [
        ("carla", (), "carla"),
        ("carla", ("Carla",), "carla-2"),
        ("carla", ("carla", "carla-2"), "carla-3"),
        ("carla@casa.example", (), "carla_casa.example"),
        ("  carla\x00\n ", (), "carla"),
        ("ca", (), "ca-2"),
        ("x" * 60, (), "x" * 50),
        ("x" * 49 + " yz", (), "x" * 49),
        ("x" * 60, ("x" * 50,), "x" * 48 + "-2"),
        (None, (), "carla.rossi"),
        ("\x07", (), "carla.rossi"),
    ],
)
async def test_the_username_fits_the_rule_and_is_free(engine: AsyncEngine, username: str | None, taken: tuple[str, ...], expected: str) -> None:
    await _set(engine, "registration_mode", "open")
    for name in taken:
        await _add(engine, name, email=f"zq{len(name)}{name[:9]}@zq.example.com")
    assert (await _arrive(engine, replace(CARLA, username=username, email="carla.rossi@casa.example"))).user.username == expected


@pytest.mark.asyncio
async def test_two_first_sign_ins_at_once_open_one_account(engine: AsyncEngine) -> None:
    await _set(engine, "registration_mode", "open")
    before = await _users(engine)
    first, second = await asyncio.gather(_arrive(engine), _arrive(engine))
    assert (first.code, second.code, await _users(engine)) == (None, None, before + 1)
    assert first.user.id == second.user.id


# =============================================================================
# 4. AN ADDRESS THAT IS ALREADY AN ACCOUNT'S
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["open", "invite", "disabled"])
@pytest.mark.parametrize("written", ["carla@casa.example", "CARLA@casa.example"])
async def test_a_verified_address_of_an_account_is_told_in_every_mode_and_links_nothing(engine: AsyncEngine, mode: str, written: str) -> None:
    await _set(engine, "registration_mode", mode)
    user_id = await _add(engine, "carla", email=CARLA.email)
    assert (await _arrive(engine, replace(CARLA, email=written))).code == "OIDC_EMAIL_TAKEN"
    assert (await _read(engine, user_id))[1] == []


@pytest.mark.asyncio
async def test_the_administrator_who_waits_for_the_setup_link_keeps_the_address(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    """The initial administrator before its setup, and the owner's address the host only named: neither goes to who comes
    from the provider with that address."""
    await _set(engine, "registration_mode", "open")
    waiting = await _add(engine, "zq-waiting", email=CARLA.email, admin=True, active=False)
    async with AsyncSession(engine) as session:
        await token_service.issue_token(session, AccountTokenPurpose.ADMIN_SETUP, user_id=waiting)
        await session.commit()
    assert (await _arrive(engine)).code == "OIDC_EMAIL_TAKEN"
    assert (await _read(engine, waiting))[1] == []
    monkeypatch.setenv("LIBREFOLIO_ADMIN_EMAIL", "owner@casa.example")
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "managed")
    assert (await _arrive(engine, replace(CARLA, subject="another", email="owner@casa.example"))).code == "OIDC_EMAIL_TAKEN"


@pytest.mark.asyncio
@pytest.mark.parametrize(("mode", "code"), [("open", "OIDC_EMAIL_TAKEN"), ("invite", "OIDC_NO_ACCOUNT"), ("disabled", "OIDC_REGISTRATION_CLOSED")])
async def test_an_unverified_address_tells_nothing_the_registration_would_not(engine: AsyncEngine, mode: str, code: str) -> None:
    await _set(engine, "registration_mode", mode)
    await _add(engine, "carla", email=CARLA.email)
    assert (await _arrive(engine, UNVERIFIED)).code == code


# =============================================================================
# 5. THE EMAIL VERIFICATION OF THE INSTANCE
# =============================================================================


@pytest_asyncio.fixture
async def verifying(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Registration open, addresses to verify, email able to go; the accounts a link is «sent» to again."""
    await _set(engine, "registration_mode", "open")
    await _set(engine, "require_email_verification", "true")
    monkeypatch.setenv("LIBREFOLIO_SMTP_HOST", "smtp.zq-host.example.com")
    monkeypatch.setenv("LIBREFOLIO_SMTP_FROM", "LibreFolio <noreply@example.com>")
    monkeypatch.setenv("LIBREFOLIO_PUBLIC_URL", "https://soldi.casa.example")
    sent: list[int] = []

    async def send(session: AsyncSession, user: User, moment: Any, address: str | None) -> str:
        sent.append(user.id)
        return user.email

    monkeypatch.setattr(verification, "_send_again", send)
    return sent


async def _waiting_id(engine: AsyncEngine) -> int:
    async with AsyncSession(engine) as session:
        return (await session.execute(select(UserIdentity.user_id).where(UserIdentity.subject == CARLA.subject))).scalar_one()


@pytest.mark.asyncio
async def test_an_address_the_provider_verified_needs_no_link_of_ours(engine: AsyncEngine, verifying: list[int]) -> None:
    arrival = await _arrive(engine)
    assert (arrival.user.is_active, arrival.tasks) == (True, [])


@pytest.mark.asyncio
async def test_an_unverified_address_waits_and_each_return_sends_the_link_again(engine: AsyncEngine, verifying: list[int]) -> None:
    first = await _arrive(engine, UNVERIFIED)
    user_id = await _waiting_id(engine)
    assert (first.code, first.tasks, verifying) == ("EMAIL_NOT_VERIFIED", [(verification.registration_email_work, (user_id,))], [])
    assert ((await _arrive(engine, UNVERIFIED)).code, verifying) == ("EMAIL_NOT_VERIFIED", [user_id])
    user, links = await _read(engine, user_id)
    assert (user.is_active, user.login_count, links[0].last_login_at) == (False, 0, None)


@pytest.mark.asyncio
async def test_a_waiting_account_comes_in_once_the_provider_verified_its_address(engine: AsyncEngine, verifying: list[int]) -> None:
    await _arrive(engine, UNVERIFIED)
    arrival = await _arrive(engine)
    assert (arrival.code, arrival.user.is_active, arrival.user.email_verified_at is not None, verifying) == (None, True, True, [])
    async with AsyncSession(engine) as session:
        live = select(func.count()).select_from(AccountToken).where(AccountToken.user_id == arrival.user.id, AccountToken.revoked_at.is_(None))
        assert (await session.execute(live)).scalar_one() == 0, "the link sent before opens nothing any more"


@pytest.mark.asyncio
async def test_an_address_nobody_confirmed_is_not_told_that_the_account_left_it(engine: AsyncEngine, verifying: list[int]) -> None:
    await _arrive(engine, replace(UNVERIFIED, email="typed-wrong@zq.example.com"))
    arrival = await _arrive(engine)
    assert (arrival.user.email, arrival.tasks) == (CARLA.email, [])


@pytest.mark.asyncio
async def test_a_waiting_account_whose_place_expired_does_not_pass_the_limit(engine: AsyncEngine, verifying: list[int], monkeypatch: pytest.MonkeyPatch) -> None:
    await _arrive(engine, UNVERIFIED)
    user_id = await _waiting_id(engine)
    monkeypatch.setenv("LIBREFOLIO_MAX_USERS", "1")
    assert (await _arrive(engine, now=utcnow() + timedelta(days=2))).code == "USER_LIMIT_REACHED"
    assert (await _read(engine, user_id))[0].is_active is False


@pytest.mark.asyncio
async def test_a_link_that_cannot_go_is_told_with_its_own_code(engine: AsyncEngine, verifying: list[int], monkeypatch: pytest.MonkeyPatch) -> None:
    before = await _users(engine)
    monkeypatch.delenv("LIBREFOLIO_SMTP_HOST")
    assert ((await _arrive(engine, UNVERIFIED)).code, await _users(engine)) == ("EMAIL_VERIFICATION_UNAVAILABLE", before)
    monkeypatch.setenv("LIBREFOLIO_SMTP_HOST", "smtp.zq-host.example.com")
    full = SlidingWindowLimiter(1, 3600)
    full.hit(client_rate_key(CLIENT))
    monkeypatch.setattr(delivery, "ADDRESS_BUDGET", full)
    monkeypatch.setenv("LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS", "1")
    held = await _arrive(engine, UNVERIFIED)
    assert (held.code, held.tasks) == ("EMAIL_RATE_LIMITED", [])
    assert (await _arrive(engine, UNVERIFIED)).code == "EMAIL_RATE_LIMITED", "coming back does not go round the limit"


@pytest.mark.asyncio
async def test_the_link_really_goes_again_within_the_limits_of_any_other(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    """The real sending, to an SMTP server on this machine: nothing of it is replaced."""
    monkeypatch.setattr(verification, "VERIFICATION_BY_MAILBOX", SlidingWindowLimiter(3, 3600))
    await _set(engine, "registration_mode", "open")
    await _set(engine, "require_email_verification", "true")
    now = utcnow()
    with FakeSmtpServer() as smtp:
        for name, value in {"SMTP_HOST": smtp.host, "SMTP_PORT": str(smtp.port), "SMTP_TLS": "none", "SMTP_FROM": "LibreFolio <noreply@example.com>", "PUBLIC_URL": "https://soldi.casa.example"}.items():
            monkeypatch.setenv(f"LIBREFOLIO_{name}", value)
        await _arrive(engine, UNVERIFIED, now=now)
        assert ((await _arrive(engine, UNVERIFIED, now=now)).code, len(smtp.messages)) == ("EMAIL_NOT_VERIFIED", 1)
        assert ((await _arrive(engine, UNVERIFIED, now=now + timedelta(minutes=1))).code, len(smtp.messages)) == ("EMAIL_RATE_LIMITED", 1)
        assert ((await _arrive(engine, UNVERIFIED, now=now + timedelta(minutes=6))).code, len(smtp.messages)) == ("EMAIL_NOT_VERIFIED", 2)
        smtp.refuse_data = True
        assert (await _arrive(engine, UNVERIFIED, now=now + timedelta(minutes=12))).code == "EMAIL_VERIFICATION_UNAVAILABLE"
    assert (await _read(engine, await _waiting_id(engine)))[0].is_active is False


# =============================================================================
# 6. THE ADDRESS THAT FOLLOWS THE PROVIDER
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("account", "identity", "moves"),
    [
        pytest.param({"password": False}, {}, True, id="follows"),
        pytest.param({"password": False}, {"email_verified": False}, False, id="not-verified"),
        pytest.param({"password": True}, {}, False, id="with-a-password"),
        pytest.param({"password": False, "owner": True}, {}, False, id="the-owner"),
        pytest.param({"password": False}, {"email": "ZQ-Taken@zq.example.com"}, False, id="somebody-elses"),
        pytest.param({"password": False}, {"email": None}, False, id="none-given"),
    ],
)
async def test_the_address_of_an_account_without_a_password_follows_the_provider(engine: AsyncEngine, account: dict[str, bool], identity: dict[str, Any], moves: bool) -> None:
    await _add(engine, "zq-taken")
    user_id = await _add(engine, "carla", email="before@zq.example.com", linked=CARLA, **account)
    session_before = (await _read(engine, user_id))[0].session_version
    arrival = await _arrive(engine, replace(CARLA, **identity))
    user = (await _read(engine, user_id))[0]
    assert (arrival.code, user.email) == (None, CARLA.email if moves else "before@zq.example.com")
    assert user.session_version == session_before + moves, "sessions opened with the old address end"
    assert arrival.user.session_version == user.session_version, "and the new one is of this version"
    assert arrival.tasks == ([(flows.email_changed_work, (user_id, "before@zq.example.com", CARLA.email))] if moves else []), "the mailbox it leaves is told"


@pytest.mark.asyncio
async def test_the_log_holds_nothing_about_the_person(engine: AsyncEngine) -> None:
    await _set(engine, "registration_mode", "open")
    with capture_logs() as logs:
        await _arrive(engine, replace(CARLA, username=None))
        await _arrive(engine, replace(CARLA, email="new@casa.example"))
        await _arrive(engine, replace(CARLA, email="not-an-address", subject="another"))
    ours = [line for line in logs if "provider" in line["event"].lower()]
    assert ours
    for private in ("casa.example", CARLA.subject, "not-an-address"):
        assert private not in repr(logs)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("saved", "variables", "warned"),
    [
        ("open", {}, True),
        ("invite", {}, False),
        ("invite", {"LIBREFOLIO_REGISTRATION": "open"}, True),
        ("open", {"LIBREFOLIO_REGISTRATION": "invite"}, False),
        ("open", {"LIBREFOLIO_OIDC_ALLOWED_GROUP": "famiglia"}, False),
        ("open", {"LIBREFOLIO_OIDC_ISSUER": ""}, False),
        ("open", {"LIBREFOLIO_OIDC_CLIENT_ID": ""}, False),
    ],
)
async def test_the_start_warns_when_everyone_the_provider_knows_can_register(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch, saved: str, variables: dict[str, str], warned: bool) -> None:
    await _set(engine, "registration_mode", saved)
    for name, value in ({"LIBREFOLIO_OIDC_ISSUER": ISSUER, "LIBREFOLIO_OIDC_CLIENT_ID": "librefolio", "LIBREFOLIO_PUBLIC_URL": "https://soldi.casa.example"} | variables).items():
        monkeypatch.setenv(name, value)
    with capture_logs() as logs:
        async with AsyncSession(engine) as session:
            await oidc_identity.warn_open_to_the_provider(session)
    assert any("LIBREFOLIO_OIDC_ALLOWED_GROUP" in line["event"] for line in logs) is warned


# =============================================================================
# 7. THE ROUND'S COOKIE
# =============================================================================


FLOW = Flow(kind="invite", issuer=ISSUER, landing="/assets/34", invite_token="the-invitation")


def test_a_round_comes_back_as_it_left_and_is_no_session() -> None:
    packed = oidc_flow.pack(FLOW)
    assert oidc_flow.unpack(packed) == FLOW
    assert auth_service.decode_jwt_token(packed) is None, "never a session"
    assert "the-invitation" not in repr(FLOW)
    assert len({Flow(kind="login", issuer=ISSUER, landing="/").state for _ in range(5)}) == 5


def test_a_cookie_that_is_not_a_round() -> None:
    for nothing in (None, ""):
        with pytest.raises(FlowExpiredError):
            oidc_flow.unpack(nothing)
    session = auth_service.create_jwt_token(1, 1, 0)
    other_purpose = auth_service.create_purpose_token("another", {"flow": {}}, timedelta(minutes=5))
    other_shape = auth_service.create_purpose_token("oidc_flow", {"flow": {"kind": "login"}}, timedelta(minutes=5))
    for wrong in ("abc", session, other_purpose, other_shape, oidc_flow.pack(FLOW)[:-3] + "abc"):
        with pytest.raises(OidcProtocolError):
            oidc_flow.unpack(wrong)


def test_a_round_lasts_ten_minutes(monkeypatch: pytest.MonkeyPatch) -> None:
    now = utcnow()
    monkeypatch.setattr(auth_service, "utcnow", lambda: now - timedelta(minutes=9))
    recent = oidc_flow.pack(FLOW)
    monkeypatch.setattr(auth_service, "utcnow", lambda: now - timedelta(minutes=11))
    late = oidc_flow.pack(FLOW)
    monkeypatch.setattr(auth_service, "utcnow", lambda: now)
    assert oidc_flow.unpack(recent) == FLOW
    with pytest.raises(FlowExpiredError) as over:
        oidc_flow.unpack(late)
    assert over.value.flow == FLOW, "the page it began from is still known"


@pytest.mark.parametrize("page", ["/assets/34?tab=risk", "/dashboard", "/welcome?returnTo=%2Fassets", "/assets/34?tab=risk#chart"])
def test_a_page_of_the_app_is_kept(page: str) -> None:
    assert oidc_flow.safe_landing(page) == page


@pytest.mark.parametrize("page", ["//evil.example", "https://evil.example", "/\\evil", "/\t/evil.example", "/\n/evil", "javascript:alert(1)", "assets/34", "", None, "/assets/\x00", "/assets/\x1f", "/assets/\x7f", "/" + "a" * 1000, "/" + "\u00e8" * 200])
def test_anything_else_lands_on_the_dashboard(page: str | None) -> None:
    """The table of the frontend's ``internalPath.test.ts``, and a page too long for a cookie."""
    assert oidc_flow.safe_landing(page) == "/dashboard"
