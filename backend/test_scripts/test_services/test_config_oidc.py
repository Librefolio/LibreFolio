"""The configuration of the sign-in through an external provider (lot OD-1, plan 06_oidcAccess of release 1.5).

Under test: ``backend/app/config/oidc.py``, ``password_login_override()`` of ``backend/app/config/accounts.py`` and what
``log_configuration_audit()`` makes of them at the start. The contract:

1. ``LIBREFOLIO_OIDC_ISSUER`` turns the sign-in on; unset or blank it is off, whatever the other variables hold. The issuer
   is kept character by character, the trailing slash included: the provider's tokens are compared with it. ``https`` only,
   ``http`` inside a test lane; no user info, query, fragment, whitespace.
2. With the issuer, the client id and ``LIBREFOLIO_PUBLIC_URL`` are mandatory; the secret is optional, from its variable or
   its ``_FILE``; ``openid`` is always among the scopes; the label, the claim and the group have the plan's defaults.
3. A value that cannot be used raises, naming its variable; the client secret is in no message and in no ``repr``.
4. ``LIBREFOLIO_PASSWORD_LOGIN`` is ``on``, ``admins`` or ``off`` in any case; unset or blank, the app's setting decides.
5. The start stops on every value of 3 and 4 that cannot be used, on ``off`` without a provider and on ``off`` in the
   managed profile. It warns about variables without an issuer, about open registration without a group, and about an
   initial administrator who would choose a password nobody accepts.

Pure: every variable is set through ``monkeypatch``, files in ``tmp_path``. No database, no server, no network.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

import pytest

from backend.app.config import SecretFileError, oidc
from backend.app.config.accounts import password_login_override, password_login_pinned
from backend.app.services.platform import config_audit

ISSUER = "https://auth.casa.example"
PUBLIC = "https://soldi.casa.example"
SECRET = "zq-never-in-a-message-7f3a"
LANE_ID = "a-test-lane-of-this-file-0001"
OIDC = {"LIBREFOLIO_OIDC_ISSUER": ISSUER, "LIBREFOLIO_OIDC_CLIENT_ID": "librefolio", "LIBREFOLIO_PUBLIC_URL": PUBLIC}

Configure = Callable[..., None]


@pytest.fixture
def configure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Configure:
    """An environment with no LibreFolio variable but those given, outside a test lane, its data in ``tmp_path``."""
    for name in list(os.environ):
        if name.startswith("LIBREFOLIO_") or name in ("JWT_SECRET", "JWT_SECRET_FILE"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "1")
    monkeypatch.setenv("LIBREFOLIO_TEST_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JWT_SECRET", "x" * 40)

    def set_variables(variables: dict[str, str] | None = None, **more: str) -> None:
        for name, value in {**(variables or {}), **more}.items():
            monkeypatch.setenv(name, value)

    return set_variables


# =============================================================================
# 1. THE ISSUER
# =============================================================================


@pytest.mark.parametrize("value", [None, "", "   "], ids=["unset", "empty", "blank"])
def test_without_an_issuer_the_sign_in_is_off(configure: Configure, value: str | None) -> None:
    configure({"LIBREFOLIO_OIDC_CLIENT_ID": "librefolio", "LIBREFOLIO_OIDC_SCOPES": "not checked \x07 either"})
    if value is not None:
        configure(LIBREFOLIO_OIDC_ISSUER=value)
    assert oidc.oidc_issuer() is None
    assert oidc.oidc_config() is None


@pytest.mark.parametrize("value", [ISSUER, ISSUER + "/", "https://auth.casa.example:8443/realms/Casa/", "HTTPS://Auth.casa.example"])
def test_the_issuer_is_kept_character_by_character(configure: Configure, value: str) -> None:
    configure(OIDC, LIBREFOLIO_OIDC_ISSUER=f"  {value} ")
    assert oidc.oidc_issuer() == value
    config = oidc.oidc_config()
    assert config is not None and config.issuer == value


@pytest.mark.parametrize(
    "value",
    ["auth.casa.example", "http://auth.casa.example", "ftp://auth.casa.example", "https://", "https://[::1", "https://auth.casa.example/a b", "https://auth.casa.example/?realm=casa", "https://auth.casa.example/#casa", "https://auth.casa.example?", "https://auth.casa.example/" + "x" * 500],
    ids=["no-scheme", "http", "ftp", "no-host", "open-bracket", "a-space", "a-query", "a-fragment", "an-empty-query", "too-long-for-the-table"],
)
def test_an_issuer_that_cannot_be_used_raises_naming_the_variable(configure: Configure, value: str) -> None:
    configure(OIDC, LIBREFOLIO_OIDC_ISSUER=value)
    for read in (oidc.oidc_issuer, oidc.oidc_config):
        with pytest.raises(ValueError, match="LIBREFOLIO_OIDC_ISSUER"):
            read()


def test_an_issuer_with_user_info_is_refused_without_being_quoted(configure: Configure) -> None:
    configure(OIDC, LIBREFOLIO_OIDC_ISSUER=f"https://anna:{SECRET}@auth.casa.example")
    with pytest.raises(ValueError, match="LIBREFOLIO_OIDC_ISSUER") as refused:
        oidc.oidc_issuer()
    assert SECRET not in str(refused.value)


def test_a_plain_http_issuer_is_for_a_test_lane_only(configure: Configure) -> None:
    configure(OIDC, LIBREFOLIO_OIDC_ISSUER="http://localhost:6226/provider", LIBREFOLIO_TEST_LANE_ID=LANE_ID)
    assert oidc.oidc_issuer() == "http://localhost:6226/provider"
    configure(LIBREFOLIO_TEST_MODE="0")
    with pytest.raises(ValueError, match="LIBREFOLIO_OIDC_ISSUER"):
        oidc.oidc_issuer()


# =============================================================================
# 2. THE OTHER VARIABLES
# =============================================================================


def test_the_defaults(configure: Configure) -> None:
    configure(OIDC)
    assert oidc.oidc_config() == oidc.OidcConfig(issuer=ISSUER, client_id="librefolio", client_secret=None, scopes=("openid", "email", "profile"), button_label="SSO", groups_claim="groups", allowed_group=None)


def test_every_variable_is_read(configure: Configure) -> None:
    configure(
        OIDC,
        LIBREFOLIO_OIDC_CLIENT_SECRET=SECRET,
        LIBREFOLIO_OIDC_SCOPES="  email groups  email openid ",
        LIBREFOLIO_OIDC_BUTTON_LABEL=" Rauthy di casa ",
        LIBREFOLIO_OIDC_GROUPS_CLAIM=" roles ",
        LIBREFOLIO_OIDC_ALLOWED_GROUP=" famiglia ",
    )
    config = oidc.oidc_config()
    assert config is not None and config.client_secret == SECRET
    assert (config.scopes, config.button_label, config.groups_claim, config.allowed_group) == (("openid", "email", "groups"), "Rauthy di casa", "roles", "famiglia")
    assert SECRET not in repr(config)


def test_openid_is_added_when_the_operator_leaves_it_out(configure: Configure) -> None:
    configure(OIDC, LIBREFOLIO_OIDC_SCOPES="email groups")
    config = oidc.oidc_config()
    assert config is not None and config.scopes == ("openid", "email", "groups")


def test_blank_variables_count_as_unset(configure: Configure) -> None:
    configure(OIDC, **{f"LIBREFOLIO_OIDC_{name}": "  " for name in ("CLIENT_SECRET", "SCOPES", "BUTTON_LABEL", "GROUPS_CLAIM", "ALLOWED_GROUP")})
    config = oidc.oidc_config()
    assert config is not None
    assert (config.client_secret, config.scopes, config.button_label, config.groups_claim, config.allowed_group) == (None, ("openid", "email", "profile"), "SSO", "groups", None)


def test_the_secret_may_come_from_a_file(configure: Configure, tmp_path: Path) -> None:
    path = tmp_path / "client-secret"
    path.write_text(SECRET + "\n", encoding="utf-8")
    configure(OIDC, LIBREFOLIO_OIDC_CLIENT_SECRET_FILE=str(path))
    config = oidc.oidc_config()
    assert config is not None and config.client_secret == SECRET

    path.unlink()
    with pytest.raises(SecretFileError, match="LIBREFOLIO_OIDC_CLIENT_SECRET_FILE"):
        oidc.oidc_config()
    assert oidc.oidc_issuer() == ISSUER, "whether a provider is configured does not need its secret"


# =============================================================================
# 3. WHAT CANNOT BE USED
# =============================================================================

UNUSABLE = [
    pytest.param({"LIBREFOLIO_OIDC_CLIENT_ID": ""}, "LIBREFOLIO_OIDC_CLIENT_ID", id="no-client-id"),
    pytest.param({"LIBREFOLIO_OIDC_CLIENT_ID": "libre\x07folio"}, "LIBREFOLIO_OIDC_CLIENT_ID", id="a-control-character-in-the-client-id"),
    pytest.param({"LIBREFOLIO_PUBLIC_URL": ""}, "LIBREFOLIO_PUBLIC_URL", id="no-public-address"),
    pytest.param({"LIBREFOLIO_PUBLIC_URL": "casa"}, "LIBREFOLIO_PUBLIC_URL", id="a-public-address-that-is-none"),
    pytest.param({"LIBREFOLIO_OIDC_SCOPES": 'openid "email"'}, "LIBREFOLIO_OIDC_SCOPES", id="a-scope-with-quotes"),
    pytest.param({"LIBREFOLIO_OIDC_SCOPES": "openid è-mail"}, "LIBREFOLIO_OIDC_SCOPES", id="a-scope-outside-ascii"),
    pytest.param({"LIBREFOLIO_OIDC_BUTTON_LABEL": "x" * 41}, "LIBREFOLIO_OIDC_BUTTON_LABEL", id="a-label-too-long"),
    pytest.param({"LIBREFOLIO_OIDC_BUTTON_LABEL": "Casa\nmia"}, "LIBREFOLIO_OIDC_BUTTON_LABEL", id="a-label-on-two-lines"),
    pytest.param({"LIBREFOLIO_OIDC_GROUPS_CLAIM": "gro\tups"}, "LIBREFOLIO_OIDC_GROUPS_CLAIM", id="a-tab-in-the-claim"),
    pytest.param({"LIBREFOLIO_OIDC_ALLOWED_GROUP": "fami\nglia"}, "LIBREFOLIO_OIDC_ALLOWED_GROUP", id="a-line-break-in-the-group"),
]


@pytest.mark.parametrize(("variables", "named"), UNUSABLE)
def test_a_value_that_cannot_be_used_raises_naming_its_variable_and_never_the_secret(configure: Configure, variables: dict[str, str], named: str) -> None:
    configure({**OIDC, "LIBREFOLIO_OIDC_CLIENT_SECRET": SECRET, **variables})
    with pytest.raises(ValueError, match=named) as refused:
        oidc.oidc_config()
    assert SECRET not in str(refused.value)


# =============================================================================
# 4. LIBREFOLIO_PASSWORD_LOGIN
# =============================================================================


@pytest.mark.parametrize(("value", "mode"), [(None, None), ("", None), ("  ", None), ("on", "on"), (" Admins ", "admins"), ("OFF", "off")])
def test_the_password_login_variable(configure: Configure, value: str | None, mode: str | None) -> None:
    if value is not None:
        configure(LIBREFOLIO_PASSWORD_LOGIN=value)
    assert password_login_override() == mode
    assert password_login_pinned() is (mode is not None)


def test_another_word_in_the_password_login_variable_raises_and_still_pins_the_setting(configure: Configure) -> None:
    configure(LIBREFOLIO_PASSWORD_LOGIN="false")
    with pytest.raises(ValueError, match="LIBREFOLIO_PASSWORD_LOGIN.*on, admins, off"):
        password_login_override()
    assert password_login_pinned() is True


# =============================================================================
# 5. THE START
# =============================================================================


class Recorder:
    def __init__(self) -> None:
        self.warnings: list[str] = []
        self.everything: list[str] = []

    def _take(self, event: str, **fields: object) -> None:
        self.everything.append(f"{event} {fields}")

    info = error = _take

    def warning(self, event: str, **fields: object) -> None:
        self._take(event, **fields)
        self.warnings.append(event)


@pytest.fixture
def log(monkeypatch: pytest.MonkeyPatch) -> Recorder:
    recorder = Recorder()
    monkeypatch.setattr(config_audit, "logger", recorder)
    return recorder


@pytest.mark.parametrize(
    ("variables", "named"),
    [
        *UNUSABLE,
        pytest.param({"LIBREFOLIO_OIDC_ISSUER": "http://auth.casa.example"}, "LIBREFOLIO_OIDC_ISSUER", id="an-http-issuer"),
        pytest.param({"LIBREFOLIO_PASSWORD_LOGIN": "false"}, "LIBREFOLIO_PASSWORD_LOGIN", id="a-word-that-is-no-mode"),
        pytest.param({"LIBREFOLIO_PASSWORD_LOGIN": "off", "LIBREFOLIO_OIDC_ISSUER": ""}, "LIBREFOLIO_PASSWORD_LOGIN.*LIBREFOLIO_OIDC_ISSUER", id="off-without-a-provider"),
        pytest.param({"LIBREFOLIO_PASSWORD_LOGIN": "off", "LIBREFOLIO_PROFILE": "managed", "LIBREFOLIO_TEST_LANE_ID": LANE_ID}, "LIBREFOLIO_PASSWORD_LOGIN.*managed", id="off-in-the-managed-profile"),
    ],
)
def test_the_start_stops_and_the_secret_is_nowhere(configure: Configure, log: Recorder, variables: dict[str, str], named: str) -> None:
    configure({**OIDC, "LIBREFOLIO_OIDC_CLIENT_SECRET": SECRET, **variables})
    with pytest.raises(ValueError, match=named) as stopped:
        config_audit.log_configuration_audit()
    assert SECRET not in str(stopped.value) + " ".join(log.everything)


@pytest.mark.parametrize("mode", ["on", "admins"])
@pytest.mark.parametrize("profile", ["selfhosted", "managed"])
def test_the_start_goes_on_with_a_provider_and_a_mode_that_lets_someone_in(configure: Configure, log: Recorder, profile: str, mode: str) -> None:
    configure(OIDC, LIBREFOLIO_OIDC_CLIENT_SECRET=SECRET, LIBREFOLIO_PASSWORD_LOGIN=mode, LIBREFOLIO_PROFILE=profile, LIBREFOLIO_TEST_LANE_ID=LANE_ID)
    config_audit.log_configuration_audit()
    assert SECRET not in " ".join(log.everything)


@pytest.mark.parametrize(
    ("variables", "words"),
    [
        pytest.param({"LIBREFOLIO_OIDC_ISSUER": "", "LIBREFOLIO_PUBLIC_URL": ""}, "without LIBREFOLIO_OIDC_ISSUER", id="variables-without-an-issuer"),
        pytest.param({"LIBREFOLIO_PASSWORD_LOGIN": "admins", "LIBREFOLIO_OIDC_ISSUER": ""}, "only administrators can sign in", id="admins-without-a-provider"),
        pytest.param({"LIBREFOLIO_REGISTRATION": "open"}, "LIBREFOLIO_OIDC_ALLOWED_GROUP", id="open-registration-without-a-group"),
        pytest.param({"LIBREFOLIO_PASSWORD_LOGIN": "off", "LIBREFOLIO_ADMIN_EMAIL": "admin@casa.example"}, "LIBREFOLIO_ADMIN_EMAIL", id="a-setup-link-for-a-password-nobody-accepts"),
    ],
)
def test_the_start_warns_and_goes_on(configure: Configure, log: Recorder, variables: dict[str, str], words: str) -> None:
    configure({**OIDC, **variables})
    config_audit.log_configuration_audit()
    assert [text for text in log.warnings if words in text], f"no warning names {words}: {log.warnings}"


def test_the_start_says_nothing_of_a_sound_configuration(configure: Configure, log: Recorder) -> None:
    configure(OIDC, LIBREFOLIO_REGISTRATION="open", LIBREFOLIO_OIDC_ALLOWED_GROUP="famiglia", LIBREFOLIO_PASSWORD_LOGIN="off")
    config_audit.log_configuration_audit()
    assert not [text for text in log.warnings if "OIDC" in text or "PASSWORD_LOGIN" in text], log.warnings
