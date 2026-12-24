"""
Configuration checks at startup (workstream H, platform, checkpoint CP3).

Under test: ``backend/app/services/platform/config_audit.py``. Each check reads the configuration and returns a
``ConfigCheck``: an id, a severity, the i18n key of its message for the admin interface, the parameters of that message
and an English summary for the log. ``log_configuration_audit()`` runs them at startup, from the lifespan of
``backend/app/services/platform/app_lifespan.py``. The contract:

(a) Every check in every state: id, severity, i18n key and detail. ``JWT_SECRET`` unset, empty or blank is only info (a
    new signing key at every start is the default), shorter than 32 characters a warning naming where the key comes from
    (``JWT_SECRET`` or ``JWT_SECRET_FILE (<path>)``), a ``JWT_SECRET_FILE`` that cannot be read an error; a secret set
    both as ``NAME`` and as ``NAME_FILE``, neither blank, a warning; an unusable instance key an error (a key file that
    cannot be reached included), a generated one open to group or others a warning; ``SESSION_COOKIE_SECURE=never`` a
    warning; a ``DEBUG`` or ``TRACE`` log level info. Every other state of these checks is ok; (f) and (g) give the
    states of the client address check and of the two managed switches.
(b) A check never puts a secret in its result: recognisable values for ``JWT_SECRET``, the instance key and the content
    of the secret files appear in no field of any result, in no log record and in no startup error, with the test mode
    check of (h) speaking beside them too (H-46).
(c) A check changes nothing: ``run_config_checks`` evaluates every check in the order of ``CONFIG_CHECKS``, leaves the
    environment as it was and generates no key file. ``CONFIG_CHECKS`` is the platform's checks (the two of (g) right
    after the client address check, the hosting panel check of (k) then the test mode check of (h) last), then
    workstream B's ``BACKUP_CONFIG_CHECKS``, then workstream A's ``ACCOUNTS_CONFIG_CHECKS``, then E's three, which end
    it; it holds no check without an id here (a new check comes with its tests), and each result carries the id of its
    check.
(d) ``log_configuration_audit``: a ``JWT_SECRET_FILE`` that cannot be read stops the start (``SecretFileError``), and so
    does a configured instance key that cannot be used (``InstanceKeyError``), since the admin asked for that source and
    the server must not start without it; nothing is logged first, and a blank ``NAME`` beside the file hides nothing. A
    generated key file gone bad, or one that cannot be reached, is logged as an error and the start goes on. Every check
    that is not ok is logged at the level of its severity, in order, with its id and detail; an ok check is not logged.
(e) The profile and the instance block (CP6). ``check_jwt_secret`` gives a short ``JWT_SECRET`` the severity of the
    profile: an error in ``managed``, a warning in ``selfhosted``. At startup, in ``managed``, a short key stops the start
    (``WeakSecretError``, a ``ValueError``) with a message naming its origin and length and never the key, nothing logged
    first; in ``selfhosted`` it is a warning and the start goes on. A ``LIBREFOLIO_BLOCKED`` or ``LIBREFOLIO_DELETION_DATE``
    that cannot be read stops the start (``ValueError`` naming the variable), blocked or not, nothing logged first. A
    blocked instance is logged as a warning carrying the deletion date (ISO, or ``None``) before the checks; an instance
    that is not blocked logs nothing about the block, a deletion date alone included.
(f) The client address check (H-36, decision N70). ``check_client_address`` reads what ``forwarded_by_untrusted_proxy``
    noted (``untrusted_forwarding_seen`` of ``backend/app/services/platform/client_address.py``) and changes nothing.
    Forwarding headers noted from a local peer are a warning, ``instance.checks.clientAddress.untrustedProxy``, whose
    summary is ``UNTRUSTED_PROXY_SUMMARY`` word for word: requests come through a reverse proxy LibreFolio does not trust,
    and the limits per client address skip them. Noted from a public peer only, they are info,
    ``instance.checks.clientAddress.publicForwarding``, summary ``PUBLIC_FORWARDING_SUMMARY``. The detail ``headers``
    lists the noted names in the order X-Forwarded-For, Forwarded, X-Real-IP, joined by ``", "``; when both classes are
    noted the warning wins, with the local names only. Nothing noted is ok, ``instance.checks.clientAddress.ok`` with no
    detail: the state at startup, since nothing is noted before the first request. The check runs right after
    ``check_session_cookie``. Its tests set what was noted with ``monkeypatch.setitem`` on ``_untrusted_forwarding``, put
    back after each test (H-22: no production reset). ``_configure`` starts every test with nothing noted (H-35),
    whatever another test of the same process left behind.
(g) The switches the managed profile turns on (H-39, security reviewer E after H-37). ``PROFILE_DEFAULTS`` gives the
    ``managed`` profile ``LIBREFOLIO_FRAME_PROTECTION`` and ``LIBREFOLIO_CSP_REPORT_ONLY`` on, while their code defaults
    are off: an entry lost from that table, or a hosting panel that switches one off by mistake, would silently leave a
    managed instance without that protection. Nothing switches them back on at runtime; two checks show it instead, in
    the startup log and in the admin's security checks. ``check_frame_protection`` (``platform.frame_protection``) reads
    ``get_settings()``: the switch on is ok, ``instance.checks.frameProtection.on``, whatever the profile; off in the
    ``managed`` profile, a warning, ``instance.checks.frameProtection.offManaged``, whose summary is this file's
    ``FRAME_PROTECTION_OFF_MANAGED`` word for word; off otherwise (``selfhosted``, the profile unset included), ok,
    ``instance.checks.frameProtection.offSelfHosted``. ``check_csp_report_only`` (``platform.csp_report_only``) is the
    same on ``LIBREFOLIO_CSP_REPORT_ONLY``, with ``instance.checks.cspReportOnly.on``, ``.offManaged`` and
    ``.offSelfHosted``, but off in ``managed`` it is info, summary ``CSP_REPORT_ONLY_OFF_MANAGED``. The detail is empty
    in every state. A switch is read as ``Settings`` reads it (``true``/``false``, ``1``/``0``, ``yes``/``no``,
    ``on``/``off``, in any case), and so is the profile (``MANAGED`` and `` Managed `` are ``managed``); in ``managed``
    a switch left unset takes the profile's default, on, so its check is ok with its ``.on`` key. The managed
    expectation is written in the checks, not read from ``PROFILE_DEFAULTS``: read from the table, a lost entry would
    change the expectation along with the value, and the check would stay ok on the very instance it is for. One test
    removes such an entry with ``monkeypatch.delitem``, put back after it. A check changes nothing: no variable, no
    entry of the table, no file. Both run right after ``check_client_address``, frame protection first, then the
    report-only policy, before ``check_log_level``. At startup, in ``managed`` with both switches off, the warning then
    the info are logged, in that order, and the start goes on; self-hosted with both off, its default, logs neither.
(h) Test mode outside a test lane (H-46). A test lane always owns ``LIBREFOLIO_TEST_LANE_ID``
    (``scripts/cli_base.configure_test_runtime``) and ``dev.py server`` turns test mode off, but the Docker image starts
    uvicorn itself: a ``LIBREFOLIO_TEST_MODE`` left on in a container's environment serves the test-only providers, keeps
    the data in the test data directory and stops ``.env`` from being read. ``check_test_mode`` (``platform.test_mode``)
    gives the same result in every profile. Test mode off, as ``is_test_mode()`` reads it (unset, ``0``, ``on``, `` 1``
    included), is ok, ``instance.checks.testMode.off``, whatever the lane id holds; on in a test lane, ok,
    ``instance.checks.testMode.testLane``; on outside one — the lane id unset, empty or blank, or, since H-49, out of the
    bounds of (i) —, an error, ``instance.checks.testMode.outsideTestLane``, whose detail ``data_dir`` is the test data
    directory (``get_data_dir()``) and whose summary is ``TEST_MODE_OUTSIDE_LANE_SUMMARY`` filled with it. An ok state
    has no detail and no summary. The check runs last of the platform's, right before workstream B's first; it used to
    follow ``check_log_level``, and since H-61 the hosting panel check of (k) runs between the two. At startup, in
    ``managed``, its error stops the start (``ManagedTestModeError``, a ``RuntimeError``, its message word for word)
    right after the short-key stop of (e), which stays first: before the block's warning, nothing logged first.
    Self-hosted, the profile unset included, it is logged as an error and the start goes on. ``_configure`` puts every
    test-mode configuration in this file's own lane, ``FAKE_LANE_ID``, and production in none, so no case depends on the
    runner's environment.
(i) The test lane id within the readiness probe's bounds (H-49). The runner makes the lane id with
    ``secrets.token_hex(16)``, 32 characters (``scripts/cli_base.ensure_test_lane_id``), and the readiness probe
    ``GET /api/v1/system/test-lane-health`` (``backend/app/api/v1/system/health.py``) takes a ``token`` of 16 to 128
    characters: a lane id the probe would refuse is no working lane. ``backend/app/config/platform.py`` holds the two
    bounds beside ``owning_test_lane_id()``, which stays the variable as set: ``TEST_LANE_ID_MIN_LENGTH``, 16, and
    ``TEST_LANE_ID_MAX_LENGTH``, 128; the ``Query`` of the probe's ``token`` takes the same values. Test mode on is in a
    test lane when the lane id, stripped, holds between the two bounds of characters, both included: 16 and 128
    characters are a lane, 15 and 129 are not, a 16-character id padded with spaces to 20 is one, a 15-character id
    padded to 20 is not. Out of the bounds the check is the error of (h), its detail and its summary as there, and a
    managed start stops with the ``ManagedTestModeError`` of (h), its message word for word, nothing logged first;
    within them the check is ok, ``testLane``, and a managed start goes on with nothing logged about test mode.
    ``FAKE_LANE_ID``, 30 characters, is within the bounds, so no case of (h) changes its outcome.
(j) Every server check has a guide (N69d, the «Guide» button of each check in the «Security» tab, workstream A). The map
    from each check to the page and anchor of its guide in the admin docs is data,
    ``frontend/src/lib/features/instance/checkGuides.json``, which ``checkGuides.ts`` wraps for the frontend: a
    ``server`` half, one key per check of ``GET /api/v1/security/checks``, and a ``browser`` half, the findings the
    browser adds. Under the ``configuration`` fixture, the ids of ``run_config_checks()`` then
    ``plugin_secrets_check.CHECK_ID`` then (H5-7) ``platform.instance_key_check``, the list that endpoint returns, are the keys of ``server``, in order. The file is
    read with ``json.load`` from the repository root, located from this file, and never written: no TS parsing in
    Python. A failure names the ids without a guide and the guide entries without a check, since a new check needs a
    guide there; while the file does not exist, the test fails naming the lot and listing the keys it must hold. The
    values and the ``browser`` half are the frontend's own test, ``checkGuides.test.ts``.
(k) The hosting panel's tokens (H-61, checkpoint 1, contract §5, 20/10). ``check_hosting_panel``
    (``platform.hosting_panel``) reads the scheduled wake-up's token, ``LIBREFOLIO_WAKE_TOKEN``
    (``config.sleep_wake.wake_token``), and the panel status route's, ``LIBREFOLIO_PANEL_STATUS_TOKEN``
    (``config.hosting_panel.panel_status_token``, H-61 §1): each from its variable or its ``_FILE``, a blank or empty
    value counting as unset. Neither set is ok, ``instance.checks.hostingPanel.off``; the set ones all usable, ok,
    ``instance.checks.hostingPanel.ok``; both with no detail. Any unusable — shorter than 32 characters, holding a space,
    a tab or a character outside visible ASCII, or a ``_FILE`` that cannot give its secret — is an error,
    ``instance.checks.hostingPanel.unusable``, whose detail is exactly ``{"variables": ...}``, the unusable variables
    joined by ``", "`` (as ``secretsSetTwice.found`` joins its own) in the order wake, status, and whose summary names
    each of them and, for an error of its reader, its code (``WAKE_TOKEN_TOO_SHORT``, ``WAKE_TOKEN_NOT_VISIBLE_ASCII``,
    ``PANEL_STATUS_TOKEN_TOO_SHORT``, ``PANEL_STATUS_TOKEN_NOT_VISIBLE_ASCII``; a ``SecretFileError`` has no code).
    Never a value: no token, usable or not, is in a field of a result or in a record of the startup audit, which logs an
    unusable one once, as an error with the check's summary, id and detail, and goes on. The hosting panel's backup
    token stays B's own check, ``backup.panel_token``: this one does not read it. The check changes nothing. In
    ``CONFIG_CHECKS`` it runs right after ``check_log_level`` and right before ``check_test_mode``, which stays the
    platform's last. Its three messages are in the four catalogues of ``frontend/src/lib/features/instance/i18n``: ``unusable``
    naming exactly ``{variables}``, ``off`` and ``ok`` nothing; the control is ``secretsSetTwice.found``, which names
    exactly ``{variables}`` in each. ``_configure`` leaves both tokens unset, whatever the environment holds, so the
    check is ok (off) in every other case of this file. The guide of the check, ``admin/hosting_panel_api/#panel-api``,
    is (j)'s and ``checkGuides.test.ts``'s.

Pure: the data directory is in ``tmp_path``, every variable the checks read is set or removed through ``monkeypatch``
(environment values win over a ``.env``), the forwarding notes of (f) are emptied the same way, and the module's logger
is replaced by a recorder. No database, no server, no network, nothing written in the repository. A key file that cannot
be reached is set up in a production data directory in ``tmp_path`` (``LIBREFOLIO_TEST_MODE=0``): in test mode the guard
of test roots stops on it first, by a rule of its own. The names H-46 adds to the module (``check_test_mode``,
``ManagedTestModeError``, ``TEST_MODE_OUTSIDE_LANE_SUMMARY``) are read by name, with ``getattr``, in the tests that need
them (``_h46``), as ``test_managed_headers.py`` reads H-42's ``PAGE_POLICY``: before H-46 those tests fail naming it,
while every other test still collects and runs. So are the two bounds H-49 adds to ``backend/app/config/platform.py``
(``_h49``), and H-61's ``check_hosting_panel`` (``_h61``), which ``CHECK_IDS`` leaves out while the module has none. The
tokens of (k) are set through ``monkeypatch``, their files written in ``tmp_path``. The probe's own bounds are read from
the ``Annotated`` metadata of the ``token`` parameter of ``test_lane_health``, imported and never called, so no request
is made: FastAPI's ``Query`` is a pydantic ``FieldInfo``, which keeps ``min_length`` and ``max_length`` as
``annotated_types.MinLen`` and ``MaxLen``.
"""

from __future__ import annotations

import errno
import json
import os
import re
import traceback
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, get_args, get_origin, get_type_hints

import pytest
from annotated_types import MaxLen, MinLen
from fastapi import params as fastapi_params

from backend.app.api.v1.system import health as health_api
from backend.app.config import PROFILE_DEFAULTS, SECRET_FILE_MAX_BYTES, SecretFileError, get_data_dir, get_settings, is_test_mode
from backend.app.config import platform as platform_config
from backend.app.config.platform import instance_blocked
from backend.app.services.accounts import checks as accounts_checks
from backend.app.services.accounts.checks import ACCOUNTS_CONFIG_CHECKS, check_login_limit
from backend.app.services.email.checks import EMAIL_CONFIG_CHECKS, check_email_links, check_smtp_configuration, check_smtp_encryption
from backend.app.services.platform import config_audit, plugin_secrets_check
from backend.app.services.platform.client_address import PUBLIC_FORWARDING_SUMMARY, UNTRUSTED_PROXY_SUMMARY, _untrusted_forwarding
from backend.app.services.platform.config_audit import (
    CONFIG_CHECKS,
    JWT_SECRET_MIN_LENGTH,
    ConfigCheck,
    WeakSecretError,
    check_client_address,
    check_csp_report_only,
    check_frame_protection,
    check_instance_key,
    check_jwt_secret,
    check_log_level,
    check_secrets_set_twice,
    check_session_cookie,
    log_configuration_audit,
    run_config_checks,
)
from backend.app.services.platform.instance_backup import checks as backup_checks
from backend.app.services.platform.instance_backup.checks import BACKUP_CONFIG_CHECKS, check_panel_token, check_restore_limit, check_upload_limit
from backend.app.services.platform.instance_key import INSTANCE_KEY_FILE, InstanceKeyError, derive_key, instance_key_path
from backend.test_scripts.test_utils import print_section, print_success

POSIX = os.name != "nt"
needs_posix_modes = pytest.mark.skipif(not POSIX, reason="file modes are POSIX only")
needs_permission_checks = pytest.mark.skipif(not POSIX or os.geteuid() == 0, reason="needs POSIX permissions, which root bypasses")
needs_posix_paths = pytest.mark.skipif(not POSIX, reason="Windows reports a path below a file as missing, not as ENOTDIR")

#: H-46: the test mode check of (h), read by name so that this file collects before the module has it. ``None`` until
#: then: ``CHECK_IDS`` leaves it out, and the tests of its place, in (c) and (h), fail naming H-46 (``_h46``).
_TEST_MODE_CHECK: Callable[[], ConfigCheck] | None = getattr(config_audit, "check_test_mode", None)
#: H-61: the check of the hosting panel's tokens of (k), read by name in the same way. ``None`` until then: ``CHECK_IDS``
#: leaves it out, and the tests of (k), and of its place in (c), fail naming H-61 (``_h61``).
_HOSTING_PANEL_CHECK: Callable[[], ConfigCheck] | None = getattr(config_audit, "check_hosting_panel", None)
#: Lot L3 checkpoint 2: the check of the instance's age recipients (B's ``backup.recipients``, the last of
#: ``BACKUP_CONFIG_CHECKS``), read by name in the same way. ``None`` until then: ``CHECK_IDS`` leaves it out, and the
#: test of the whole tuple in (c) fails naming L3 (``_l3``).
_RECIPIENTS_CHECK: Callable[[], ConfigCheck] | None = getattr(backup_checks, "check_recipients", None)

#: H5-4: A's check of the owner's email change (``accounts.owner_email_change``), listed right after the login limit's, read by
#: name in the same way. ``None`` until then: ``CHECK_IDS`` leaves it out, and the test of the whole tuple in (c) fails naming H5-4.
_OWNER_EMAIL_CHANGE_CHECK: Callable[[], ConfigCheck] | None = getattr(accounts_checks, "check_owner_email_change", None)

#: The id of every check, in the order of ``CONFIG_CHECKS`` (c): the platform's, then workstream B's, A's and E's.
CHECK_IDS: dict[Callable[[], ConfigCheck], str] = {
    check_jwt_secret: "platform.jwt_secret",
    check_secrets_set_twice: "platform.secrets_set_twice",
    check_instance_key: "platform.instance_key",
    check_session_cookie: "platform.session_cookie",
    check_client_address: "platform.client_address",
    check_frame_protection: "platform.frame_protection",
    check_csp_report_only: "platform.csp_report_only",
    check_log_level: "platform.log_level",
    # H-61: the hosting panel's tokens, right after the log level's, right before test mode's; left out while the module
    # has no check_hosting_panel
    **({_HOSTING_PANEL_CHECK: "platform.hosting_panel"} if _HOSTING_PANEL_CHECK is not None else {}),
    # H-46: the platform's last check, right after the hosting panel's (H-61); left out while the module has no
    # check_test_mode
    **({_TEST_MODE_CHECK: "platform.test_mode"} if _TEST_MODE_CHECK is not None else {}),
    check_panel_token: "backup.panel_token",
    check_upload_limit: "backup.upload_limit",
    check_restore_limit: "backup.restore_limit",
    # L3: the instance's age recipients, the last of B's checks; left out while the module has no check_recipients
    **({_RECIPIENTS_CHECK: "backup.recipients"} if _RECIPIENTS_CHECK is not None else {}),
    check_login_limit: "accounts.login_limit",
    # H5-4: the owner's email change, right after the login limit's; left out while the module has no check_owner_email_change
    **({_OWNER_EMAIL_CHANGE_CHECK: "accounts.owner_email_change"} if _OWNER_EMAIL_CHANGE_CHECK is not None else {}),
    check_smtp_configuration: "email.smtp",
    check_smtp_encryption: "email.smtp_encryption",
    check_email_links: "email.links",
}
SEVERITIES = ("ok", "info", "warning", "error")
I18N_PREFIX = "instance.checks."

GOOD_JWT_SECRET = "jwt-signing-key-of-a-careful-admin-0123456789"
GOOD_INSTANCE_KEY = "instance-key-of-a-careful-admin-0123456789"
#: Marks every secret of the leak tests: no field of a result, no log record, no startup error may contain it.
CANARY = "Zq7canary"
#: H-46: the lane of every test-mode configuration here (``_configure``), so that no case depends on the runner's
#: environment; clearly fake, and not the 32 hexadecimal characters ``ensure_test_lane_id()`` makes. H-49: 30
#: characters, within the bounds of (i), so it stays a lane.
FAKE_LANE_ID = "h46-fake-lane-0123456789abcdef"
#: H-46: the names the module gains, each with what it is, for the message of a test that reads one before it exists.
H46_NAMES = {
    "check_test_mode": "the check of LIBREFOLIO_TEST_MODE outside a test lane (platform.test_mode), the platform's last check, right after check_log_level",
    "ManagedTestModeError": "the RuntimeError that stops a managed start with LIBREFOLIO_TEST_MODE on outside a test lane, right after the short-key stop",
    "TEST_MODE_OUTSIDE_LANE_SUMMARY": "the summary of check_test_mode outside a test lane, with the data directory as {data_dir}",
}
#: H-49: the bounds ``backend/app/config/platform.py`` gains beside ``owning_test_lane_id()``, each with what it is, for
#: the message of a test that reads one before it exists.
H49_NAMES = {
    "TEST_LANE_ID_MIN_LENGTH": "the fewest characters of a LIBREFOLIO_TEST_LANE_ID, once stripped, that make a test lane: 16, the min_length of the token of GET /api/v1/system/test-lane-health",
    "TEST_LANE_ID_MAX_LENGTH": "the most characters of a LIBREFOLIO_TEST_LANE_ID, once stripped, that make a test lane: 128, the max_length of the token of GET /api/v1/system/test-lane-health",
}
#: H-61: the name the module gains, with what it is, for the message of a test that reads it before it exists.
H61_NAMES = {
    "check_hosting_panel": "the check of the hosting panel's tokens, LIBREFOLIO_WAKE_TOKEN and LIBREFOLIO_PANEL_STATUS_TOKEN (platform.hosting_panel), right after check_log_level and right before check_test_mode",
}


@dataclass
class Configuration:
    """What one test configures: variables through ``monkeypatch``, files in ``tmp_path``, and its own data directory."""

    monkeypatch: pytest.MonkeyPatch
    tmp_path: Path
    data_dir: Path

    @property
    def key_file(self) -> Path:
        return self.data_dir / INSTANCE_KEY_FILE

    def set(self, **variables: str) -> None:
        for name, value in variables.items():
            self.monkeypatch.setenv(name, value)

    def file(self, name: str, content: bytes) -> Path:
        path = self.tmp_path / name
        path.write_bytes(content)
        return path

    def generated_key(self) -> Path:
        """Generate the key file as the first use of the instance key does."""
        derive_key("config.audit.v1")
        return self.key_file

    def damaged_key(self, content: bytes) -> Path:
        """A generated key file whose content went bad, in a folder and with a mode as generated."""
        self.key_file.parent.mkdir(mode=0o700, parents=True)
        self.key_file.write_bytes(content)
        self.key_file.chmod(0o600)
        return self.key_file


def _configure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *, production: bool) -> Configuration:
    """No secret set either way, cookie ``auto``, log level ``INFO``, profile ``selfhosted``, frame protection and the report-only policy unset, not blocked, nothing noted about forwarding headers, no key yet, a data directory in ``tmp_path``.
    H-46: test mode in this file's own lane, ``FAKE_LANE_ID``, production in none, whatever the runner exported."""
    for variable in [name for name in os.environ if name.endswith("_FILE") and (name == "JWT_SECRET_FILE" or name.startswith("LIBREFOLIO_"))]:
        monkeypatch.delenv(variable)
    for variable in ("JWT_SECRET", "LIBREFOLIO_INSTANCE_KEY", "LIBREFOLIO_LOG_LEVEL", "LIBREFOLIO_DATA_DIR", "LIBREFOLIO_TEST_DATA_DIR", "LIBREFOLIO_BLOCKED", "LIBREFOLIO_DELETION_DATE"):
        monkeypatch.delenv(variable, raising=False)
    # Workstream E: email off whatever the environment holds, so its three checks are ok
    for variable in [name for name in os.environ if name.startswith("LIBREFOLIO_SMTP_")]:
        monkeypatch.delenv(variable)
    # Workstream B: no panel token, no upload limit and no restore limit (B-35) whatever the environment holds, so its
    # three checks are ok
    # L3: and no age recipients, so its check is ok (off) under selfhosted
    for variable in ("LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN", "LIBREFOLIO_BACKUP_MAX_UPLOAD_MB", "LIBREFOLIO_BACKUP_MAX_RESTORE_MB", "LIBREFOLIO_BACKUP_RECIPIENTS"):
        monkeypatch.delenv(variable, raising=False)
    # Workstream A: the login limit on whatever the environment holds (the lane's server runs with it off), so its check
    # is ok and the variable cannot stop the audit
    monkeypatch.delenv("LIBREFOLIO_LOGIN_LIMIT", raising=False)
    # H-39: the two switches the managed profile turns on, unset whatever the environment holds, so the profile's default
    # decides them and no shell can switch one off under a managed case
    for variable in ("LIBREFOLIO_FRAME_PROTECTION", "LIBREFOLIO_CSP_REPORT_ONLY"):
        monkeypatch.delenv(variable, raising=False)
    # H-61: neither of the hosting panel's tokens of (k), whatever the environment holds, so its check is ok (off); their
    # _FILE variables are gone with every LIBREFOLIO_*_FILE above
    for variable in ("LIBREFOLIO_WAKE_TOKEN", "LIBREFOLIO_PANEL_STATUS_TOKEN"):
        monkeypatch.delenv(variable, raising=False)
    # OD-1: no sign-in provider and no pinned password sign-in, so neither can stop the audit nor add a warning
    for variable in [name for name in os.environ if name.startswith("LIBREFOLIO_OIDC_") or name == "LIBREFOLIO_PASSWORD_LOGIN"]:
        monkeypatch.delenv(variable)
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", "0" if production else "1")
    # H-46: test mode in a lane of this file's own, production in none, whatever the runner exported, so the test mode
    # check is ok
    if production:
        monkeypatch.delenv("LIBREFOLIO_TEST_LANE_ID", raising=False)
    else:
        monkeypatch.setenv("LIBREFOLIO_TEST_LANE_ID", FAKE_LANE_ID)
    monkeypatch.setenv("LIBREFOLIO_DATA_DIR" if production else "LIBREFOLIO_TEST_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "auto")
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    # Set, not removed: a .env may name a profile, and the environment wins over it
    monkeypatch.setenv("LIBREFOLIO_PROFILE", "selfhosted")
    # H-35: nothing noted about forwarding headers, whatever another test of this process left, so the client address
    # check is ok; monkeypatch puts the module's own sets back after the test
    monkeypatch.setitem(_untrusted_forwarding, "local", set())
    monkeypatch.setitem(_untrusted_forwarding, "public", set())
    configuration = Configuration(monkeypatch, tmp_path, (tmp_path / "data").resolve())
    assert instance_key_path() == configuration.key_file, f"the key file must live in the data directory of this test, not at {instance_key_path()}"
    return configuration


@pytest.fixture
def configuration(monkeypatch, tmp_path) -> Configuration:
    """Test mode, in a test lane: every check is ok but JWT_SECRET, which is unset (info)."""
    return _configure(monkeypatch, tmp_path, production=False)


@pytest.fixture
def production_configuration(monkeypatch, tmp_path) -> Configuration:
    """The same, on a production data directory in ``tmp_path``: the guard of test roots stays out of the way."""
    return _configure(monkeypatch, tmp_path, production=True)


class LogRecorder:
    """Stands in for the module's structlog logger: one ``(level, summary, fields)`` per call."""

    def __init__(self) -> None:
        self.records: list[tuple[str, str, dict]] = []

    def info(self, event: str, **fields) -> None:
        self.records.append(("info", event, fields))

    def warning(self, event: str, **fields) -> None:
        self.records.append(("warning", event, fields))

    def error(self, event: str, **fields) -> None:
        self.records.append(("error", event, fields))


@pytest.fixture
def logged(monkeypatch) -> list[tuple[str, str, dict]]:
    recorder = LogRecorder()
    monkeypatch.setattr(config_audit, "logger", recorder)
    return recorder.records


def _assert_check(result: ConfigCheck, check: Callable[[], ConfigCheck], severity: str, message: str, detail: dict) -> None:
    """``result`` is the expected state of ``check``, and has what the admin interface and the log need. For the platform's checks only: ``message`` is a key under ``I18N_PREFIX``."""
    actual = (result.check_id, result.severity, result.i18n_key, result.detail)
    expected = (CHECK_IDS[check], severity, I18N_PREFIX + message, detail)
    assert actual == expected, f"{check.__name__}() must be {expected}, not {actual}"
    assert all(isinstance(value, str | int) for value in result.detail.values()), f"the parameters of an i18n message are strings or integers: {result.detail}"
    if severity != "ok":
        assert result.summary.strip(), f"{check.__name__}() is {severity} without a summary for the log"


def _h46(name: str) -> Any:
    """``config_audit.<name>``, a name H-46 adds, read when the test runs (as ``test_managed_headers.py`` reads H-42's ``PAGE_POLICY``): until the module has it, the test fails naming H-46, while the rest of this file collects and runs."""
    value = getattr(config_audit, name, None)
    assert value is not None, f"H-46: config_audit has no {name}, {H46_NAMES[name]}"
    return value


def _h49(name: str) -> Any:
    """``backend.app.config.platform.<name>``, a bound H-49 adds, read when the test runs, as ``_h46`` reads H-46's names: until the module has it, the test fails naming H-49, while the rest of this file collects and runs."""
    value = getattr(platform_config, name, None)
    assert value is not None, f"H-49: backend.app.config.platform has no {name}, {H49_NAMES[name]}"
    return value


def _l3(name: str) -> Any:
    """``instance_backup.checks.<name>``, a name lot L3 checkpoint 2 adds, read when the test runs, as ``_h46`` reads H-46's: until the module has it, the test fails naming L3, while the rest of this file collects and runs."""
    value = getattr(backup_checks, name, None)
    assert value is not None, f"L3: instance_backup.checks has no {name}, the check of LIBREFOLIO_BACKUP_RECIPIENTS (backup.recipients), the last of BACKUP_CONFIG_CHECKS"
    return value


def _h54(name: str) -> Any:
    """``accounts.checks.<name>``, a name H5-4 adds, read when the test runs, as ``_h46`` reads H-46's: until the module has it, the test fails naming H5-4, while the rest of this file collects and runs."""
    value = getattr(accounts_checks, name, None)
    assert value is not None, f"H5-4: accounts.checks has no {name}, the check of the owner's email change (accounts.owner_email_change), right after check_login_limit in ACCOUNTS_CONFIG_CHECKS"
    return value


def _h61(name: str) -> Any:
    """``config_audit.<name>``, a name H-61 adds, read when the test runs, as ``_h46`` reads H-46's: until the module has it, the test fails naming H-61, while the rest of this file collects and runs."""
    value = getattr(config_audit, name, None)
    assert value is not None, f"H-61: config_audit has no {name}, {H61_NAMES[name]}"
    return value


# =============================================================================
# (a) Every check in every state
# =============================================================================


@pytest.mark.parametrize(
    ("check", "variables", "severity", "message", "detail"),
    [
        pytest.param(check_jwt_secret, {}, "info", "jwtSecret.ephemeral", {}, id="jwt-secret-unset"),
        pytest.param(check_jwt_secret, {"JWT_SECRET": ""}, "info", "jwtSecret.ephemeral", {}, id="jwt-secret-empty-is-unset"),
        pytest.param(check_jwt_secret, {"JWT_SECRET": "   "}, "info", "jwtSecret.ephemeral", {}, id="jwt-secret-blank-is-unset"),
        pytest.param(check_jwt_secret, {"JWT_SECRET": " " * 64}, "info", "jwtSecret.ephemeral", {}, id="jwt-secret-blank-of-any-length-is-unset"),
        pytest.param(check_jwt_secret, {"JWT_SECRET": "x" * 31}, "warning", "jwtSecret.short", {"source": "JWT_SECRET", "length": 31, "minimum": 32}, id="jwt-secret-31-characters"),
        pytest.param(check_jwt_secret, {"JWT_SECRET": "x" * 32}, "ok", "jwtSecret.ok", {}, id="jwt-secret-32-characters"),
        pytest.param(check_secrets_set_twice, {}, "ok", "secretsSetTwice.ok", {}, id="nothing-set-twice"),
        pytest.param(check_secrets_set_twice, {"JWT_SECRET": "   ", "JWT_SECRET_FILE": "/run/secrets/jwt"}, "ok", "secretsSetTwice.ok", {}, id="blank-name-beside-a-file-is-not-set-twice"),
        pytest.param(check_secrets_set_twice, {"JWT_SECRET": GOOD_JWT_SECRET, "JWT_SECRET_FILE": "/run/secrets/jwt"}, "warning", "secretsSetTwice.found", {"variables": "JWT_SECRET"}, id="jwt-secret-set-twice"),
        pytest.param(
            check_secrets_set_twice,
            {"LIBREFOLIO_INSTANCE_KEY": GOOD_INSTANCE_KEY, "LIBREFOLIO_INSTANCE_KEY_FILE": "/run/secrets/key", "JWT_SECRET": GOOD_JWT_SECRET, "JWT_SECRET_FILE": "/run/secrets/jwt"},
            "warning",
            "secretsSetTwice.found",
            {"variables": "JWT_SECRET, LIBREFOLIO_INSTANCE_KEY"},
            id="two-secrets-set-twice-sorted",
        ),
        pytest.param(check_instance_key, {}, "ok", "instanceKey.ok", {"source": "not_created"}, id="instance-key-not-created-yet"),
        pytest.param(check_instance_key, {"LIBREFOLIO_INSTANCE_KEY": GOOD_INSTANCE_KEY}, "ok", "instanceKey.ok", {"source": "configured"}, id="instance-key-configured"),
        pytest.param(
            check_instance_key,
            {"LIBREFOLIO_INSTANCE_KEY": "short-key"},
            "error",
            "instanceKey.unusable",
            {"source": "configured", "reason": "LIBREFOLIO_INSTANCE_KEY: the instance key is 9 characters long, it needs at least 32"},
            id="instance-key-configured-too-short",
        ),
        pytest.param(check_session_cookie, {"SESSION_COOKIE_SECURE": "never"}, "warning", "sessionCookie.never", {}, id="session-cookie-never"),
        pytest.param(check_session_cookie, {"SESSION_COOKIE_SECURE": " NEVER "}, "warning", "sessionCookie.never", {}, id="session-cookie-never-in-any-case"),
        pytest.param(check_session_cookie, {"SESSION_COOKIE_SECURE": "auto"}, "ok", "sessionCookie.ok", {}, id="session-cookie-auto"),
        pytest.param(check_session_cookie, {"SESSION_COOKIE_SECURE": "always"}, "ok", "sessionCookie.ok", {}, id="session-cookie-always"),
        pytest.param(check_log_level, {"LOG_LEVEL": "DEBUG"}, "info", "logLevel.verbose", {"log_level": "DEBUG"}, id="log-level-debug"),
        pytest.param(check_log_level, {"LOG_LEVEL": "debug"}, "info", "logLevel.verbose", {"log_level": "DEBUG"}, id="log-level-debug-in-any-case"),
        pytest.param(check_log_level, {"LOG_LEVEL": "TRACE"}, "info", "logLevel.verbose", {"log_level": "TRACE"}, id="log-level-trace"),
        pytest.param(check_log_level, {"LOG_LEVEL": "INFO"}, "ok", "logLevel.ok", {}, id="log-level-info"),
        pytest.param(check_log_level, {"LOG_LEVEL": "WARNING"}, "ok", "logLevel.ok", {}, id="log-level-warning"),
        pytest.param(check_log_level, {"LOG_LEVEL": "INFO", "LIBREFOLIO_LOG_LEVEL": "debug"}, "info", "logLevel.verbose", {"log_level": "DEBUG"}, id="log-level-debug-from-librefolio-log-level"),
        pytest.param(check_log_level, {"LOG_LEVEL": "DEBUG", "LIBREFOLIO_LOG_LEVEL": "info"}, "ok", "logLevel.ok", {}, id="log-level-librefolio-log-level-wins"),
    ],
)
def test_a_check_in_each_of_its_states(configuration, check, variables, severity, message, detail):
    """(a) The states a variable alone decides."""
    configuration.set(**variables)
    result = check()
    _assert_check(result, check, severity, message, detail)
    print_success(f"{check.__name__} with {sorted(variables)}: {severity} {result.i18n_key}")


@pytest.mark.parametrize(
    ("jwt_secret", "content", "severity", "message", "detail"),
    [
        pytest.param(None, b"y" * 64 + b"\n", "ok", "jwtSecret.ok", {}, id="from-the-file"),
        pytest.param("   ", b"y" * 64 + b"\n", "ok", "jwtSecret.ok", {}, id="a-blank-variable-falls-through-to-the-file"),
        pytest.param(None, b"short-from-the-file\n", "warning", "jwtSecret.short", {"source": "JWT_SECRET_FILE (<file>)", "length": 19, "minimum": 32}, id="short-from-the-file"),
        pytest.param("   ", b"short-from-the-file\n", "warning", "jwtSecret.short", {"source": "JWT_SECRET_FILE (<file>)", "length": 19, "minimum": 32}, id="short-from-the-file-beside-a-blank-variable"),
        pytest.param(None, None, "error", "jwtSecret.unreadable", {"reason": "JWT_SECRET_FILE: <file> does not exist"}, id="file-missing"),
        pytest.param("   ", None, "error", "jwtSecret.unreadable", {"reason": "JWT_SECRET_FILE: <file> does not exist"}, id="a-blank-variable-hides-no-broken-file"),
        pytest.param(None, b"\n", "error", "jwtSecret.unreadable", {"reason": "JWT_SECRET_FILE: <file> is empty or blank"}, id="file-empty"),
        pytest.param(None, b"   \n", "error", "jwtSecret.unreadable", {"reason": "JWT_SECRET_FILE: <file> is empty or blank"}, id="file-blank"),
        pytest.param("x" * 32, None, "ok", "jwtSecret.ok", {}, id="the-variable-wins-over-a-broken-file"),
    ],
)
def test_check_jwt_secret_with_jwt_secret_file(configuration, jwt_secret, content, severity, message, detail):
    """(a) The secret of JWT_SECRET_FILE is checked like the variable, which a blank value does not hide; a file that cannot be read is an error naming it."""
    secret_file = configuration.tmp_path / "jwt-secret" if content is None else configuration.file("jwt-secret", content)
    configuration.set(JWT_SECRET_FILE=str(secret_file))
    if jwt_secret is not None:
        configuration.set(JWT_SECRET=jwt_secret)
    detail = {name: value.replace("<file>", str(secret_file)) if isinstance(value, str) else value for name, value in detail.items()}

    result = check_jwt_secret()

    _assert_check(result, check_jwt_secret, severity, message, detail)
    print_success(f"JWT_SECRET={jwt_secret!r}, JWT_SECRET_FILE {content!r:.30}: {severity} {result.i18n_key}")


def test_the_summary_of_an_unset_jwt_secret_says_the_key_is_random_and_what_to_set(configuration):
    """(a) K-9: the key stays random without JWT_SECRET; the log line says so and names the variable that keeps users signed in."""
    result = check_jwt_secret()

    expected = "The session key is random: every restart signs everyone out. To stay signed in, set JWT_SECRET."
    assert result.summary == expected, f"the summary of an unset JWT secret:\n  expected {expected!r}\n  got      {result.summary!r}"
    print_success(result.summary)


@pytest.mark.parametrize("source", ["variable", "file"])
def test_the_summary_of_a_short_jwt_secret_names_where_it_comes_from(configuration, source):
    """(a) The log line of a short signing key says where the admin set it: the variable, or the file variable with its path."""
    if source == "variable":
        configuration.set(JWT_SECRET="x" * 20)
        origin = "JWT_SECRET"
    else:
        secret_file = configuration.file("jwt-secret", b"x" * 20 + b"\n")
        configuration.set(JWT_SECRET_FILE=str(secret_file))
        origin = f"JWT_SECRET_FILE ({secret_file})"

    summary = check_jwt_secret().summary

    expected = f"The session signing key from {origin} is 20 characters long: use at least 32 random characters"
    assert summary == expected, f"the summary of a short JWT secret must name its origin:\n  expected {expected!r}\n  got      {summary!r}"
    print_success(summary)


def test_check_instance_key_of_a_generated_key(configuration):
    """(a) A generated key, as generated: ok, from the generated source."""
    configuration.generated_key()
    _assert_check(check_instance_key(), check_instance_key, "ok", "instanceKey.ok", {"source": "generated"})
    print_success("generated key: ok")


@pytest.mark.parametrize(
    ("damage", "reason"),
    [
        pytest.param(b"", "instance key file: <file> is empty or blank", id="empty"),
        pytest.param(b" " * 40 + b"\n", "instance key file: <file> is empty or blank", id="blank"),
        pytest.param(b"too-short-key\n", "<file>: the instance key is 13 characters long, it needs at least 32", id="too-short"),
    ],
)
def test_check_instance_key_of_a_damaged_generated_key(configuration, damage, reason):
    """(a) A generated key file gone bad is an error, with the reason naming the file; the file is left as it is."""
    key_file = configuration.damaged_key(damage)
    _assert_check(check_instance_key(), check_instance_key, "error", "instanceKey.unusable", {"source": "generated", "reason": reason.replace("<file>", str(key_file))})
    assert key_file.read_bytes() == damage, "a check must not touch the key file"
    print_success(f"damaged key file {damage!r}: error")


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        pytest.param(None, "LIBREFOLIO_INSTANCE_KEY_FILE: <file> does not exist", id="missing"),
        pytest.param(b"short-key\n", "LIBREFOLIO_INSTANCE_KEY_FILE (<file>): the instance key is 9 characters long, it needs at least 32", id="too-short"),
    ],
)
def test_check_instance_key_of_a_key_file_variable_that_cannot_be_used(configuration, content, reason):
    """(a) A configured LIBREFOLIO_INSTANCE_KEY_FILE missing or too short: an error from the configured source, naming the file."""
    key_file = configuration.tmp_path / "instance-key" if content is None else configuration.file("instance-key", content)
    configuration.set(LIBREFOLIO_INSTANCE_KEY_FILE=str(key_file))
    _assert_check(check_instance_key(), check_instance_key, "error", "instanceKey.unusable", {"source": "configured", "reason": reason.replace("<file>", str(key_file))})
    print_success(f"LIBREFOLIO_INSTANCE_KEY_FILE {content!r}: error")


@pytest.mark.parametrize(
    "shape",
    [
        pytest.param("unsearchable-secrets-folder", marks=needs_permission_checks),
        pytest.param("secrets-is-a-file", marks=needs_posix_paths),
    ],
)
def test_a_key_file_that_cannot_be_reached_is_an_error_and_the_start_goes_on(production_configuration, logged, shape):
    """(a)(d) The key may be there but the server cannot reach it: the check is an error, logged at startup, which goes on."""
    configuration = production_configuration
    if shape == "unsearchable-secrets-folder":
        configuration.generated_key()
        configuration.key_file.parent.chmod(0o000)
        reason = f"{configuration.key_file}: the instance key cannot be reached ({os.strerror(errno.EACCES)})"
    else:
        configuration.data_dir.mkdir()
        (configuration.data_dir / "secrets").write_bytes(b"a file where the key folder should be\n")
        reason = f"{configuration.key_file}: the instance key cannot be reached ({os.strerror(errno.ENOTDIR)})"
    try:
        result = check_instance_key()
        log_configuration_audit()
    finally:
        if shape == "unsearchable-secrets-folder":
            configuration.key_file.parent.chmod(0o700)

    _assert_check(result, check_instance_key, "error", "instanceKey.unusable", {"source": "generated", "reason": reason})
    errors = [(fields["check"], fields["detail"]) for level, _, fields in logged if level == "error"]
    assert errors == [("platform.instance_key", {"source": "generated", "reason": reason})], f"an unreachable key file must be logged once as an error, and the start go on: {logged}"
    print_success(f"{shape}: error logged, the start went on")


@needs_posix_modes
def test_check_instance_key_of_a_generated_key_open_to_others(configuration):
    """(a) A usable generated key in a folder or file group and others can reach: a warning with the modes and the path."""
    key_file = configuration.generated_key()
    key_file.chmod(0o644)
    key_file.parent.chmod(0o755)
    try:
        result = check_instance_key()
    finally:
        key_file.parent.chmod(0o700)
        key_file.chmod(0o600)
    _assert_check(result, check_instance_key, "warning", "instanceKey.permissions", {"path": str(key_file), "directory": "0755", "file": "0644"})
    print_success(f"open key file: {result.summary}")


# =============================================================================
# (b) No secret in any result
# =============================================================================


def _secrets_in_the_variables(configuration: Configuration) -> list[str]:
    """Too-short secrets set both ways: warned about by length and by name only."""
    secrets = [f"jwt-{CANARY}", f"jwt-file-{CANARY}", f"key-{CANARY}", f"key-file-{CANARY}"]
    configuration.set(
        JWT_SECRET=secrets[0],
        JWT_SECRET_FILE=str(configuration.file("jwt-secret", secrets[1].encode() + b"\n")),
        LIBREFOLIO_INSTANCE_KEY=secrets[2],
        LIBREFOLIO_INSTANCE_KEY_FILE=str(configuration.file("instance-key", secrets[3].encode() + b"\n")),
    )
    return secrets


def _secrets_in_files_that_cannot_be_read(configuration: Configuration) -> list[str]:
    """Secret files too large or not UTF-8: refused without being read out."""
    secrets = [f"jwt-file-{CANARY}", f"key-file-{CANARY}"]
    too_large = (secrets[0] * (SECRET_FILE_MAX_BYTES // len(secrets[0]) + 1)).encode()[: SECRET_FILE_MAX_BYTES + 1]
    configuration.set(
        JWT_SECRET_FILE=str(configuration.file("jwt-secret", too_large)),
        LIBREFOLIO_INSTANCE_KEY_FILE=str(configuration.file("instance-key", secrets[1].encode() + b"\xff\xfe")),
    )
    return secrets


def _secret_in_a_damaged_key_file(configuration: Configuration) -> list[str]:
    """A generated key file holding a key too short: an error by length only."""
    secret = f"generated-{CANARY}"
    configuration.damaged_key(secret.encode() + b"\n")
    return [secret]


def _generated_key_open_to_others(configuration: Configuration) -> list[str]:
    """A usable generated key in a loose folder: a warning naming the path and the modes, never the key."""
    key_file = configuration.generated_key()
    if POSIX:
        key_file.parent.chmod(0o755)
    return [key_file.read_text(encoding="ascii").rstrip("\n")]


def _damaged_key_file_outside_a_test_lane(configuration: Configuration) -> list[str]:
    """H-46: the damaged generated key, with test mode on outside a test lane: the test mode check speaks too, naming a path, and the start goes on, so its log is read as well."""
    configuration.monkeypatch.delenv("LIBREFOLIO_TEST_LANE_ID", raising=False)
    return _secret_in_a_damaged_key_file(configuration)


@pytest.mark.parametrize(
    "configure",
    [
        pytest.param(_secrets_in_the_variables, id="short-secrets-set-both-ways"),
        pytest.param(_secrets_in_files_that_cannot_be_read, id="files-that-cannot-be-read"),
        pytest.param(_secret_in_a_damaged_key_file, id="damaged-generated-key"),
        pytest.param(_generated_key_open_to_others, id="generated-key-open-to-others"),
        pytest.param(_damaged_key_file_outside_a_test_lane, id="damaged-generated-key-outside-a-test-lane"),
    ],
)
def test_no_secret_value_reaches_a_result_a_log_record_or_a_startup_error(configuration, logged, configure):
    """(b) Results, log records and the error that stops the start name variables, paths, lengths and modes; never a secret."""
    secrets = configure(configuration)
    try:
        results = run_config_checks()
        try:
            log_configuration_audit()
            startup = repr(logged)
        except (SecretFileError, InstanceKeyError) as exc:
            startup = "".join(traceback.format_exception(exc))
    finally:
        if configuration.key_file.exists():
            configuration.key_file.parent.chmod(0o700)

    flagged = [result.check_id for result in results if result.severity != "ok"]
    assert flagged, "the configuration must make some check speak, or the absence of secrets proves nothing"
    leaks = [f"{result.check_id}: {secret}" for result in results for secret in secrets if secret in repr(result)]
    assert not leaks, f"a configuration check put a secret in its result: {leaks}"
    shown = [secret for secret in secrets if secret in startup]
    assert not shown, f"the startup audit showed a secret in its log or its error: {shown}"
    print_success(f"{len(secrets)} secret(s) behind {flagged}: none shown")


# =============================================================================
# (c) run_config_checks
# =============================================================================


def test_run_config_checks_evaluates_every_check_in_order_and_changes_nothing(configuration):
    """(c) The order of CONFIG_CHECKS, each result what the check alone returns, the hosting panel check's right after the log level's (H-61), then the test mode check's (H-46); no variable changed, no key generated. Which checks CONFIG_CHECKS holds, where, with which ids: the next test."""
    print_section("Configuration checks: run_config_checks")
    environment = dict(os.environ)

    results = run_config_checks()

    assert results == [check() for check in CONFIG_CHECKS], "run_config_checks must return what each check returns on its own, in the order of CONFIG_CHECKS"
    ids = [result.check_id for result in results]
    log_level = ids.index("platform.log_level")
    assert ids[log_level + 1 : log_level + 3] == [
        "platform.hosting_panel",
        "platform.test_mode",
    ], f"H-61, H-46: run_config_checks must evaluate the hosting panel check, platform.hosting_panel, right after the log level check, then the test mode check, platform.test_mode, last of the platform's: {ids}"
    assert all(result.severity in SEVERITIES for result in results), f"unknown severity in {results}"
    assert dict(os.environ) == environment, "a configuration check changed the environment"
    assert not configuration.data_dir.exists(), f"a configuration check created files: {list(configuration.data_dir.rglob('*'))}"
    print_success(f"{len(results)} checks in order, nothing changed")


def test_config_checks_holds_every_check_in_its_place_with_its_id(configuration):
    """(c) ``CONFIG_CHECKS`` is the platform's checks, the hosting panel check (H-61) then the test mode check last (H-46), then workstream B's ``BACKUP_CONFIG_CHECKS``, then workstream A's ``ACCOUNTS_CONFIG_CHECKS`` (the login limit's, then H5-4's owner email change), then E's three, which end it (``test_email_checks.py``, EMK-010); it holds every check with an id here, in the order of ``CHECK_IDS``, and no other — a new check comes with its tests —; ``run_config_checks`` gives each result the id of its check."""
    print_section("Configuration checks: CONFIG_CHECKS whole")
    # H-46: CHECK_IDS holds the test mode check, the platform's last, only once the module has it
    _h46("check_test_mode")
    # H-61: and the hosting panel check, right before it, only once the module has that one
    _h61("check_hosting_panel")
    # L3: and the recipients' check, the last of B's, only once the module has it
    _l3("check_recipients")
    # H5-4: and the owner's email change check, right after the login limit's, only once A's module has it
    _h54("check_owner_email_change")
    assert tuple(ACCOUNTS_CONFIG_CHECKS) == (check_login_limit, _h54("check_owner_email_change")), "H5-4: ACCOUNTS_CONFIG_CHECKS is the login limit's check, then the owner's email change's"
    sections = (*BACKUP_CONFIG_CHECKS, *ACCOUNTS_CONFIG_CHECKS, *EMAIL_CONFIG_CHECKS)
    platform = tuple(check for check in CHECK_IDS if check not in sections)

    results = run_config_checks()

    names = [check.__name__ for check in CONFIG_CHECKS]
    assert tuple(CONFIG_CHECKS) == (*platform, *BACKUP_CONFIG_CHECKS, *ACCOUNTS_CONFIG_CHECKS, *EMAIL_CONFIG_CHECKS), f"CONFIG_CHECKS must be the platform's checks, then B's BACKUP_CONFIG_CHECKS, then A's ACCOUNTS_CONFIG_CHECKS, then E's three email checks: {names}"
    missing = [check.__name__ for check in CHECK_IDS if check not in CONFIG_CHECKS]
    untested = [check.__name__ for check in CONFIG_CHECKS if check not in CHECK_IDS]
    assert tuple(CONFIG_CHECKS) == tuple(CHECK_IDS), f"CONFIG_CHECKS must hold every check with an id here, in the order of CHECK_IDS, and no other: missing {missing}; without an id here, give it its tests: {untested}; CONFIG_CHECKS is {names}"
    assert [result.check_id for result in results] == list(CHECK_IDS.values()), f"each result must carry the id of its check: {[result.check_id for result in results]}"
    print_success(f"{len(results)} checks in their places: {', '.join(names)}")


# =============================================================================
# (d) log_configuration_audit
# =============================================================================


@pytest.mark.parametrize("jwt_secret", [pytest.param(None, id="jwt-secret-unset"), pytest.param("   ", id="jwt-secret-blank")])
@pytest.mark.parametrize(
    ("content", "problem"),
    [
        pytest.param(None, "does not exist", id="missing"),
        pytest.param(b"", "is empty or blank", id="empty"),
        pytest.param(b"\xff\xfe", "is not UTF-8 text", id="not-utf8"),
    ],
)
def test_startup_stops_on_a_jwt_secret_file_that_cannot_be_read(configuration, logged, content, problem, jwt_secret):
    """(d) The admin asked for that file: without it the server must not start with a signing key of its own, a blank JWT_SECRET beside it or not."""
    secret_file = configuration.tmp_path / "jwt-secret" if content is None else configuration.file("jwt-secret", content)
    configuration.set(JWT_SECRET_FILE=str(secret_file))
    if jwt_secret is not None:
        configuration.set(JWT_SECRET=jwt_secret)

    with pytest.raises(SecretFileError) as raised:
        log_configuration_audit()

    assert str(raised.value) == f"JWT_SECRET_FILE: {secret_file} {problem}", f"the startup error must name JWT_SECRET_FILE, the path and the problem: {raised.value}"
    assert logged == [], f"nothing is logged before the start is stopped: {logged}"
    print_success(f"start stopped: {raised.value}")


@pytest.mark.parametrize(
    ("variables", "problem"),
    [
        pytest.param({"LIBREFOLIO_INSTANCE_KEY": "short-key"}, "LIBREFOLIO_INSTANCE_KEY: the instance key is 9 characters long, it needs at least 32", id="key-too-short"),
        pytest.param({"LIBREFOLIO_INSTANCE_KEY_FILE": "<short file>"}, "LIBREFOLIO_INSTANCE_KEY_FILE (<short file>): the instance key is 9 characters long, it needs at least 32", id="key-file-too-short"),
        pytest.param({"LIBREFOLIO_INSTANCE_KEY_FILE": "<missing file>"}, "LIBREFOLIO_INSTANCE_KEY_FILE: <missing file> does not exist", id="key-file-missing"),
        pytest.param({"LIBREFOLIO_INSTANCE_KEY": "   ", "LIBREFOLIO_INSTANCE_KEY_FILE": "<missing file>"}, "LIBREFOLIO_INSTANCE_KEY_FILE: <missing file> does not exist", id="key-file-missing-beside-a-blank-key"),
    ],
)
def test_startup_stops_on_a_configured_instance_key_that_cannot_be_used(configuration, logged, variables, problem):
    """(d) A configured key the server cannot use stops the start: generating another would encrypt with the wrong key."""
    files = {"<short file>": str(configuration.file("short-instance-key", b"short-key\n")), "<missing file>": str(configuration.tmp_path / "missing-instance-key")}
    configuration.set(**{name: files.get(value, value) for name, value in variables.items()})
    for placeholder, path in files.items():
        problem = problem.replace(placeholder, path)

    with pytest.raises(InstanceKeyError) as raised:
        log_configuration_audit()

    assert str(raised.value) == problem, f"the startup error must say which source and why:\n  expected {problem!r}\n  got      {raised.value!r}"
    assert logged == [], f"nothing is logged before the start is stopped: {logged}"
    assert not configuration.data_dir.exists(), "a configured key that cannot be used must not make the start generate a key file"
    print_success(f"start stopped: {raised.value}")


def test_startup_goes_on_with_a_damaged_generated_key_and_logs_an_error(configuration, logged):
    """(d) A generated key file gone bad is an error in the log, not a stop: the file is left for the admin to restore."""
    key_file = configuration.damaged_key(b"")

    log_configuration_audit()

    errors = [(fields["check"], fields["detail"]["source"]) for level, _, fields in logged if level == "error"]
    assert errors == [("platform.instance_key", "generated")], f"a damaged generated key must be logged once as an error of the instance key check: {logged}"
    assert key_file.read_bytes() == b"", "the startup audit must not touch the key file"
    print_success("logged as an error, the start went on")


def test_startup_logs_nothing_when_every_check_is_ok(configuration, logged):
    """(d) An ok check is not logged: a well-configured instance starts with a quiet log."""
    configuration.set(JWT_SECRET=GOOD_JWT_SECRET, LIBREFOLIO_INSTANCE_KEY=GOOD_INSTANCE_KEY)
    assert all(result.severity == "ok" for result in run_config_checks()), f"the configuration of this test must be all ok: {run_config_checks()}"

    log_configuration_audit()

    assert logged == [], f"ok checks must not be logged: {logged}"
    print_success("all ok, nothing logged")


def test_startup_logs_every_check_that_is_not_ok_at_the_level_of_its_severity(configuration, logged):
    """(d) In the order of the checks, each with its summary, its id and its detail."""
    print_section("Configuration checks: the startup log")
    configuration.set(
        LIBREFOLIO_INSTANCE_KEY=GOOD_INSTANCE_KEY,
        LIBREFOLIO_INSTANCE_KEY_FILE=str(configuration.file("instance-key", GOOD_INSTANCE_KEY.encode())),
        SESSION_COOKIE_SECURE="never",
        LOG_LEVEL="DEBUG",
    )

    log_configuration_audit()

    levels = [(level, fields["check"]) for level, _, fields in logged]
    assert levels == [("info", "platform.jwt_secret"), ("warning", "platform.secrets_set_twice"), ("warning", "platform.session_cookie"), ("info", "platform.log_level")], f"each check that is not ok must be logged once, in order, at the level of its severity: {levels}"
    expected = [(result.severity, result.summary, {"check": result.check_id, "detail": result.detail}) for result in run_config_checks() if result.severity != "ok"]
    assert logged == expected, "each record must carry the summary of its check, its id and its detail"
    print_success(f"{len(logged)} records: {levels}")


def test_startup_does_not_generate_the_instance_key(configuration, logged):
    """(d) The key is generated by its first use, not by the audit: no key yet is fine and not logged."""
    configuration.set(JWT_SECRET=GOOD_JWT_SECRET)

    log_configuration_audit()

    assert logged == [], f"no key yet is the normal state of a new instance: nothing to log, got {logged}"
    assert not configuration.data_dir.exists(), f"the startup audit must not generate the key: {list(configuration.data_dir.rglob('*'))}"
    print_success("no key generated, nothing logged")


@pytest.mark.parametrize(("variable", "value"), [pytest.param("JWT_SECRET", GOOD_JWT_SECRET, id="jwt-secret"), pytest.param("LIBREFOLIO_INSTANCE_KEY", GOOD_INSTANCE_KEY, id="instance-key")])
def test_a_set_variable_wins_over_its_broken_file_at_startup(configuration, logged, variable, value):
    """(d) NAME wins, so its broken NAME_FILE is never read and stops nothing; being set twice is still a warning."""
    configuration.set(**{variable: value, f"{variable}_FILE": str(configuration.tmp_path / "missing")})

    log_configuration_audit()

    warnings = [fields["detail"] for level, _, fields in logged if level == "warning"]
    assert warnings == [{"variables": variable}], f"{variable} set both ways must be one warning naming it: {logged}"
    print_success(f"{variable} won over its broken file, warned as set twice")


# =============================================================================
# (e) The profile and the instance block
# =============================================================================


@pytest.mark.parametrize(
    ("profile", "jwt_secret", "severity", "message", "detail"),
    [
        pytest.param("selfhosted", "x" * 31, "warning", "jwtSecret.short", {"source": "JWT_SECRET", "length": 31, "minimum": 32}, id="selfhosted-31-characters-warning"),
        pytest.param("managed", "x" * 31, "error", "jwtSecret.short", {"source": "JWT_SECRET", "length": 31, "minimum": 32}, id="managed-31-characters-error"),
        pytest.param("managed", "x", "error", "jwtSecret.short", {"source": "JWT_SECRET", "length": 1, "minimum": 32}, id="managed-1-character-error"),
        pytest.param("managed", "x" * 32, "ok", "jwtSecret.ok", {}, id="managed-32-characters-ok"),
        pytest.param("managed", None, "info", "jwtSecret.ephemeral", {}, id="managed-unset-info"),
        pytest.param(" MANAGED ", "x" * 31, "error", "jwtSecret.short", {"source": "JWT_SECRET", "length": 31, "minimum": 32}, id="managed-in-any-case-error"),
    ],
)
def test_the_severity_of_a_short_jwt_secret_follows_the_profile(configuration, profile, jwt_secret, severity, message, detail):
    """(e) The same short key, the same detail: an error in the managed profile, a warning in selfhosted; the profile changes nothing else."""
    configuration.set(LIBREFOLIO_PROFILE=profile)
    if jwt_secret is not None:
        configuration.set(JWT_SECRET=jwt_secret)

    result = check_jwt_secret()

    _assert_check(result, check_jwt_secret, severity, message, detail)
    print_success(f"LIBREFOLIO_PROFILE={profile!r}, JWT_SECRET of {len(jwt_secret or '')} characters: {severity}")


@pytest.mark.parametrize("source", ["variable", "file"])
def test_startup_stops_on_a_short_jwt_secret_in_the_managed_profile(configuration, logged, source):
    """(e) Managed: a short key stops the start, nothing logged first; the message names the origin and the length, never the key."""
    secret = f"jwt-{CANARY}"
    assert len(secret) < JWT_SECRET_MIN_LENGTH, f"Precondition: the key of this test must be short, it is {len(secret)} characters"
    configuration.set(LIBREFOLIO_PROFILE="managed")
    if source == "variable":
        configuration.set(JWT_SECRET=secret)
        origin = "JWT_SECRET"
    else:
        secret_file = configuration.file("jwt-secret", secret.encode() + b"\n")
        configuration.set(JWT_SECRET_FILE=str(secret_file))
        origin = f"JWT_SECRET_FILE ({secret_file})"

    with pytest.raises(WeakSecretError) as raised:
        log_configuration_audit()

    expected = f"In the managed profile the session signing key from {origin} must be at least 32 characters long; it is {len(secret)}"
    assert str(raised.value) == expected, f"the startup error must name the origin and the length:\n  expected {expected!r}\n  got      {str(raised.value)!r}"
    assert isinstance(raised.value, ValueError), "WeakSecretError is a ValueError: a caller stopping on configuration errors stops on it too"
    shown = "".join(traceback.format_exception(raised.value))
    assert CANARY not in shown, f"the startup error showed the key: {shown}"
    assert logged == [], f"nothing is logged before the start is stopped: {logged}"
    print_success(f"start stopped: {raised.value}")


def test_startup_goes_on_with_a_short_jwt_secret_in_the_selfhosted_profile(configuration, logged):
    """(e) Selfhosted: the same short key is a warning in the log, without the key, and the start goes on."""
    secret = f"jwt-{CANARY}"
    configuration.set(LIBREFOLIO_PROFILE="selfhosted", JWT_SECRET=secret)

    log_configuration_audit()

    flagged = [(level, fields["check"], fields["detail"]) for level, _, fields in logged]
    assert flagged == [("warning", "platform.jwt_secret", {"source": "JWT_SECRET", "length": len(secret), "minimum": 32})], f"a short key in selfhosted must be logged once, as a warning of its check: {logged}"
    assert CANARY not in repr(logged), f"the startup log showed the key: {logged}"
    print_success("selfhosted: warned, the start went on")


@pytest.mark.parametrize(
    ("variables", "variable"),
    [
        pytest.param({"LIBREFOLIO_BLOCKED": "maybe"}, "LIBREFOLIO_BLOCKED", id="blocked-maybe"),
        pytest.param({"LIBREFOLIO_BLOCKED": "2"}, "LIBREFOLIO_BLOCKED", id="blocked-2"),
        pytest.param({"LIBREFOLIO_BLOCKED": "maybe", "LIBREFOLIO_DELETION_DATE": "2026-11-14"}, "LIBREFOLIO_BLOCKED", id="blocked-maybe-with-a-good-date"),
        pytest.param({"LIBREFOLIO_DELETION_DATE": "14/11/2026"}, "LIBREFOLIO_DELETION_DATE", id="date-day-first-not-blocked"),
        pytest.param({"LIBREFOLIO_BLOCKED": "false", "LIBREFOLIO_DELETION_DATE": "2026-02-30"}, "LIBREFOLIO_DELETION_DATE", id="date-out-of-range-not-blocked"),
        pytest.param({"LIBREFOLIO_BLOCKED": "true", "LIBREFOLIO_DELETION_DATE": "next month"}, "LIBREFOLIO_DELETION_DATE", id="date-a-word-blocked"),
    ],
)
def test_startup_stops_on_a_block_variable_that_cannot_be_read(configuration, logged, variables, variable):
    """(e) A typo in either variable stops the start, blocked or not, before anything is logged: the block is never left to chance."""
    configuration.set(JWT_SECRET=GOOD_JWT_SECRET, LIBREFOLIO_INSTANCE_KEY=GOOD_INSTANCE_KEY, **variables)

    with pytest.raises(ValueError, match=variable) as raised:
        log_configuration_audit()

    assert not isinstance(raised.value, WeakSecretError), f"the stop must come from the block variables, not from the key: {raised.value!r}"
    assert logged == [], f"nothing is logged before the start is stopped: {logged}"
    print_success(f"start stopped: {raised.value}")


@pytest.mark.parametrize(
    ("blocked", "deletion_date", "logged_date"),
    [
        pytest.param("true", "2026-11-14", "2026-11-14", id="blocked-with-a-date"),
        pytest.param(" ON ", " 2026-11-14 ", "2026-11-14", id="blocked-with-a-date-stripped"),
        pytest.param("1", None, None, id="blocked-without-a-date"),
        pytest.param("yes", "   ", None, id="blocked-with-a-blank-date"),
    ],
)
def test_startup_logs_a_blocked_instance_with_its_deletion_date(configuration, logged, blocked, deletion_date, logged_date):
    """(e) A blocked instance is one warning naming LIBREFOLIO_BLOCKED, with the deletion date in ISO or None; the start goes on."""
    configuration.set(JWT_SECRET=GOOD_JWT_SECRET, LIBREFOLIO_INSTANCE_KEY=GOOD_INSTANCE_KEY, LIBREFOLIO_BLOCKED=blocked)
    if deletion_date is not None:
        configuration.set(LIBREFOLIO_DELETION_DATE=deletion_date)
    assert all(result.severity == "ok" for result in run_config_checks()), f"Precondition: every check ok, so the block is the only record: {run_config_checks()}"

    log_configuration_audit()

    assert [(level, fields) for level, _, fields in logged] == [("warning", {"deletion_date": logged_date})], f"a blocked instance must be logged once, as a warning with its deletion date: {logged}"
    assert "LIBREFOLIO_BLOCKED" in logged[0][1], f"the warning must name the variable that blocks: {logged[0][1]!r}"
    print_success(f"LIBREFOLIO_BLOCKED={blocked!r}: {logged[0][1]} {logged[0][2]}")


def test_startup_logs_the_block_before_the_checks(configuration, logged):
    """(e) The block comes first in the log, then the checks that are not ok, in their order."""
    configuration.set(LIBREFOLIO_INSTANCE_KEY=GOOD_INSTANCE_KEY, LIBREFOLIO_BLOCKED="true", LIBREFOLIO_DELETION_DATE="2026-11-14")

    log_configuration_audit()

    order = [(level, fields.get("check", "block")) for level, _, fields in logged]
    assert order == [("warning", "block"), ("info", "platform.jwt_secret")], f"the block, then the unset key's info: {logged}"
    print_success(f"{order}")


@pytest.mark.parametrize(
    "variables",
    [
        pytest.param({}, id="unset"),
        pytest.param({"LIBREFOLIO_BLOCKED": ""}, id="blank"),
        pytest.param({"LIBREFOLIO_BLOCKED": "off"}, id="off"),
        pytest.param({"LIBREFOLIO_BLOCKED": "false", "LIBREFOLIO_DELETION_DATE": "2026-11-14"}, id="false-with-a-date"),
        pytest.param({"LIBREFOLIO_DELETION_DATE": "2026-11-14"}, id="a-date-alone"),
    ],
)
def test_startup_logs_nothing_about_the_block_when_not_blocked(configuration, logged, variables):
    """(e) Not blocked: no record about the block, a valid deletion date alone included."""
    configuration.set(JWT_SECRET=GOOD_JWT_SECRET, LIBREFOLIO_INSTANCE_KEY=GOOD_INSTANCE_KEY, **variables)

    log_configuration_audit()

    assert logged == [], f"an instance that is not blocked logs nothing about the block: {logged}"
    print_success(f"{variables or 'unset'}: nothing logged")


# =============================================================================
# (f) The client address check (H-36)
# =============================================================================


#: (f) The forwarding headers, as the check names them.
XFF, FORWARDED, REAL_IP = "X-Forwarded-For", "Forwarded", "X-Real-IP"
#: (f) The summaries of the check, word for word: the module's own texts, by the name the cases give them.
SUMMARIES = {"UNTRUSTED_PROXY_SUMMARY": UNTRUSTED_PROXY_SUMMARY, "PUBLIC_FORWARDING_SUMMARY": PUBLIC_FORWARDING_SUMMARY}


def _noted(monkeypatch: pytest.MonkeyPatch, local: set[str], public: set[str]) -> None:
    """(f) What ``forwarded_by_untrusted_proxy`` noted, for this test only: both sets replaced by copies, put back after it."""
    monkeypatch.setitem(_untrusted_forwarding, "local", set(local))
    monkeypatch.setitem(_untrusted_forwarding, "public", set(public))


@pytest.mark.parametrize(
    ("local", "public", "severity", "message", "detail", "summary"),
    [
        pytest.param(set(), set(), "ok", "clientAddress.ok", {}, None, id="nothing-noted-ok-as-at-startup"),
        pytest.param({REAL_IP}, set(), "warning", "clientAddress.untrustedProxy", {"headers": REAL_IP}, "UNTRUSTED_PROXY_SUMMARY", id="local-one-header-warning"),
        pytest.param({REAL_IP, XFF, FORWARDED}, set(), "warning", "clientAddress.untrustedProxy", {"headers": "X-Forwarded-For, Forwarded, X-Real-IP"}, "UNTRUSTED_PROXY_SUMMARY", id="local-every-header-in-order"),
        pytest.param(set(), {XFF}, "info", "clientAddress.publicForwarding", {"headers": XFF}, "PUBLIC_FORWARDING_SUMMARY", id="public-only-info"),
        pytest.param(set(), {REAL_IP, XFF}, "info", "clientAddress.publicForwarding", {"headers": "X-Forwarded-For, X-Real-IP"}, "PUBLIC_FORWARDING_SUMMARY", id="public-two-headers-in-order"),
        pytest.param({FORWARDED}, {XFF, REAL_IP}, "warning", "clientAddress.untrustedProxy", {"headers": FORWARDED}, "UNTRUSTED_PROXY_SUMMARY", id="local-wins-over-public-with-the-local-names-only"),
    ],
)
def test_check_client_address_in_each_of_its_states(configuration, monkeypatch, local, public, severity, message, detail, summary):
    """(f) What was noted decides: local a warning, public alone info, nothing ok; the detail lists the names in order, the
    local ones only when both are noted, and the summary is the module's own text."""
    _noted(monkeypatch, local, public)

    result = check_client_address()

    _assert_check(result, check_client_address, severity, message, detail)
    if summary is not None:
        expected = SUMMARIES[summary]
        assert result.summary == expected, f"check_client_address() is {severity}: its summary must be {summary}, word for word:\n  expected {expected!r}\n  got      {result.summary!r}"
    print_success(f"local {sorted(local)}, public {sorted(public)}: {severity} {result.i18n_key}")


@pytest.mark.parametrize(
    ("local", "public"),
    [
        pytest.param(set(), set(), id="nothing-noted"),
        pytest.param({XFF, REAL_IP}, set(), id="local"),
        pytest.param(set(), {FORWARDED}, id="public"),
        pytest.param({FORWARDED}, {XFF, REAL_IP}, id="both"),
    ],
)
def test_check_client_address_changes_nothing(configuration, monkeypatch, local, public):
    """(f) The check reads what was noted and leaves it as it was: the same sets, holding the same names."""
    _noted(monkeypatch, local, public)
    state = _untrusted_forwarding
    held = {peer_class: state[peer_class] for peer_class in ("local", "public")}
    before = {peer_class: set(names) for peer_class, names in state.items()}

    results = [check_client_address(), check_client_address()]

    assert results[0] == results[1], f"the same state gives the same result: {results}"
    after = {peer_class: set(names) for peer_class, names in state.items()}
    assert after == before, f"check_client_address() changed what was noted: {before} became {after}"
    replaced = [peer_class for peer_class, names in held.items() if state[peer_class] is not names]
    assert not replaced, f"check_client_address() replaced the set of {replaced} in _untrusted_forwarding"
    print_success(f"local {sorted(local)}, public {sorted(public)}: unchanged")


def test_the_client_address_check_runs_right_after_the_session_cookie_check():
    """(f) Registered in CONFIG_CHECKS right after check_session_cookie; what follows it is pinned by (g) (H-39)."""
    index = CONFIG_CHECKS.index(check_session_cookie)

    following = CONFIG_CHECKS[index + 1 : index + 2]

    assert following == (check_client_address,), f"CONFIG_CHECKS must run check_client_address right after check_session_cookie: {[check.__name__ for check in CONFIG_CHECKS]}"
    print_success(f"{[check.__name__ for check in CONFIG_CHECKS[index : index + 2]]}")


def test_a_forwarding_note_left_by_another_test_does_not_reach_the_audit(monkeypatch, tmp_path):
    """(f) H-35: notes another test of the same process left behind, local and public, do not reach the checks of this
    file: ``_configure`` starts from nothing noted, so the client address check is ok and the audit is this
    configuration's own, every check ok but the unset JWT secret's info. Not through the ``configuration`` fixture: the
    notes come first, as they would."""
    # Left behind as another test could leave them: X-Forwarded-For from a local peer, X-Real-IP from a public one. In
    # sets of this test's own, so the module's sets are never written to
    monkeypatch.setitem(_untrusted_forwarding, "local", {XFF})
    monkeypatch.setitem(_untrusted_forwarding, "public", {REAL_IP})
    left = check_client_address()
    assert (left.severity, left.i18n_key) == ("warning", "instance.checks.clientAddress.untrustedProxy"), f"Precondition: the notes left behind must make the check a warning, or its silence after _configure proves nothing: {left}"

    # _configure empties both with monkeypatch.setitem too. Monkeypatch undoes in reverse order: _configure's two first,
    # back to the sets above, then the two above, back to the module's own sets, untouched
    _configure(monkeypatch, tmp_path, production=False)

    _assert_check(check_client_address(), check_client_address, "ok", "clientAddress.ok", {})
    flagged = [(result.check_id, result.severity) for result in run_config_checks() if result.severity != "ok"]
    assert flagged == [("platform.jwt_secret", "info")], f"with the notes left behind emptied, every check must be ok but the unset JWT secret's info: {flagged}"
    print_success(f"{XFF} from a local peer, {REAL_IP} from a public one, left behind: emptied, not ok only {flagged}")


# =============================================================================
# (g) The switches the managed profile turns on (H-39)
# =============================================================================


#: (g) PV-F1: the protection is off while LIBREFOLIO_FRAME_ANCESTORS names origins: the list has no effect (any profile).
FRAME_PROTECTION_OFF_WITH_LIST = "LIBREFOLIO_FRAME_PROTECTION is off: LIBREFOLIO_FRAME_ANCESTORS has no effect, and any site can show LibreFolio in a frame"
#: (g) The summary of each check with its switch off in the managed profile, word for word.
FRAME_PROTECTION_OFF_MANAGED = "LIBREFOLIO_FRAME_PROTECTION is off in the managed profile: any site can show LibreFolio in a frame; the managed profile turns it on"
CSP_REPORT_ONLY_OFF_MANAGED = "LIBREFOLIO_CSP_REPORT_ONLY is off in the managed profile: browsers list no Content-Security-Policy violation; the managed profile turns it on"


@dataclass(frozen=True)
class Switch:
    """(g) A setting the managed profile turns on, as its check reports it: the variable, the stem of the check's i18n
    keys, and the severity and the summary of the switch off in the managed profile."""

    variable: str
    stem: str
    severity: str
    summary: str
    #: What the switch is when nobody sets it, outside the managed profile.
    on_by_default: bool
    #: The severity of the switch off in the self-hosted profile.
    selfhosted_off_severity: str


#: (g) The switch of each check.
SWITCHES: dict[Callable[[], ConfigCheck], Switch] = {
    check_frame_protection: Switch("LIBREFOLIO_FRAME_PROTECTION", "frameProtection", "warning", FRAME_PROTECTION_OFF_MANAGED, True, "info"),
    check_csp_report_only: Switch("LIBREFOLIO_CSP_REPORT_ONLY", "cspReportOnly", "info", CSP_REPORT_ONLY_OFF_MANAGED, False, "ok"),
}
#: (g) The two checks, one case each.
SWITCH_CHECKS = [pytest.param(check_frame_protection, id="frame-protection"), pytest.param(check_csp_report_only, id="csp-report-only")]


def _profile(configuration: Configuration, profile: str | None) -> None:
    """(g) ``LIBREFOLIO_PROFILE`` as the case writes it; ``None`` removes it, and test mode reads no ``.env``, so the profile is the code default, ``selfhosted``."""
    if profile is None:
        configuration.monkeypatch.delenv("LIBREFOLIO_PROFILE")
    else:
        configuration.set(LIBREFOLIO_PROFILE=profile)


@pytest.mark.parametrize(
    ("profile", "value", "state"),
    [
        pytest.param(None, None, "default", id="profile-unset-switch-unset"),
        pytest.param(None, "true", "on", id="profile-unset-true"),
        pytest.param(None, "false", "offSelfHosted", id="profile-unset-false"),
        pytest.param("selfhosted", None, "default", id="selfhosted-switch-unset"),
        pytest.param("selfhosted", "true", "on", id="selfhosted-true"),
        pytest.param("selfhosted", "YES", "on", id="selfhosted-yes-in-any-case"),
        pytest.param("selfhosted", "false", "offSelfHosted", id="selfhosted-false"),
        pytest.param("selfhosted", "0", "offSelfHosted", id="selfhosted-0"),
        pytest.param("selfhosted", "off", "offSelfHosted", id="selfhosted-off"),
        pytest.param("managed", None, "on", id="managed-switch-unset-on-by-the-profile"),
        pytest.param("managed", "true", "on", id="managed-true"),
        pytest.param("managed", "YES", "on", id="managed-yes-in-any-case"),
        pytest.param("managed", "false", "offManaged", id="managed-false"),
        pytest.param("managed", "0", "offManaged", id="managed-0"),
        pytest.param("managed", "off", "offManaged", id="managed-off"),
        pytest.param("MANAGED", None, "on", id="managed-in-capitals-switch-unset-on-by-the-profile"),
        pytest.param("MANAGED", "false", "offManaged", id="managed-in-capitals-false"),
        pytest.param(" Managed ", None, "on", id="managed-padded-switch-unset-on-by-the-profile"),
        pytest.param(" Managed ", "off", "offManaged", id="managed-padded-off"),
    ],
)
@pytest.mark.parametrize("check", SWITCH_CHECKS)
def test_the_switch_checks_in_each_of_their_states(configuration, check, profile, value, state):
    """(g) On is ok whatever the profile; off is the switch's severity in the managed profile, with its summary word for
    word, and its self-hosted severity otherwise; unset takes the profile's default, on in managed, elsewhere the code
    default (PV-F1: frame protection on, the report-only policy off). No detail in any state."""
    switch = SWITCHES[check]
    if state == "default":
        state = "on" if switch.on_by_default else "offSelfHosted"
    _profile(configuration, profile)
    if value is not None:
        configuration.set(**{switch.variable: value})
    expected_on = state == "on"
    assert getattr(get_settings(), switch.variable) is expected_on, f"Precondition: with LIBREFOLIO_PROFILE={profile!r} and {switch.variable}={value!r}, Settings must read the switch as {expected_on}"

    result = check()

    severity = {"on": "ok", "offManaged": switch.severity, "offSelfHosted": switch.selfhosted_off_severity}[state]
    _assert_check(result, check, severity, f"{switch.stem}.{state}", {})
    if state == "offManaged":
        assert result.summary == switch.summary, f"{check.__name__}() is {severity}: its summary must be, word for word:\n  expected {switch.summary!r}\n  got      {result.summary!r}"
    print_success(f"LIBREFOLIO_PROFILE={profile!r}, {switch.variable}={value!r}: {severity} {result.i18n_key}")


@pytest.mark.parametrize("check", [pytest.param(check_csp_report_only, id="csp-report-only")])
def test_a_switch_lost_from_the_managed_profile_defaults_is_still_reported(configuration, monkeypatch, check):
    """(g) The managed expectation is the check's own: with its entry lost from ``PROFILE_DEFAULTS``, a managed instance
    that leaves the switch unset falls back to the code default, off, and the check reports it instead of following the
    table that lost it. Frame protection is on in the code since PV-F1, so losing its entry cannot turn it off."""
    switch = SWITCHES[check]
    monkeypatch.delitem(PROFILE_DEFAULTS["managed"], switch.variable, raising=False)
    configuration.set(LIBREFOLIO_PROFILE="managed")
    assert getattr(get_settings(), switch.variable) is False, f"Precondition: without its managed entry, {switch.variable} unset must fall back to its code default, off"

    result = check()

    _assert_check(result, check, switch.severity, f"{switch.stem}.offManaged", {})
    assert result.summary == switch.summary, f"{check.__name__}() is {switch.severity}: its summary must be, word for word:\n  expected {switch.summary!r}\n  got      {result.summary!r}"
    print_success(f"{switch.variable} lost from the managed defaults: {result.severity} {result.i18n_key}")


@pytest.mark.parametrize(
    ("profile", "value", "severity", "state"),
    [
        pytest.param("selfhosted", "false", "warning", "offWithList", id="selfhosted-off-with-a-list"),
        pytest.param("managed", "false", "warning", "offWithList", id="managed-off-with-a-list"),
        pytest.param("selfhosted", None, "ok", "on", id="selfhosted-on-with-a-list"),
        pytest.param("managed", None, "ok", "on", id="managed-on-with-a-list"),
    ],
)
def test_the_frame_protection_check_says_a_list_has_no_effect_with_the_protection_off(configuration, profile, value, severity, state):
    """(g) PV-F1: a list of origins with the protection off is a warning in every profile; with it on, the list is how it
    works, and the check is ok."""
    _profile(configuration, profile)
    configuration.set(LIBREFOLIO_FRAME_ANCESTORS="https://ha.casa.lan:8123")
    if value is not None:
        configuration.set(LIBREFOLIO_FRAME_PROTECTION=value)

    result = check_frame_protection()

    _assert_check(result, check_frame_protection, severity, f"frameProtection.{state}", {})
    if state == "offWithList":
        assert result.summary == FRAME_PROTECTION_OFF_WITH_LIST
    print_success(f"LIBREFOLIO_PROFILE={profile!r}, protection {value!r}, one origin: {severity} {result.i18n_key}")


@pytest.mark.parametrize(
    ("profile", "value"),
    [
        pytest.param("managed", "false", id="managed-off"),
        pytest.param("managed", None, id="managed-unset-on-by-the-profile"),
        pytest.param("selfhosted", "false", id="selfhosted-off"),
        pytest.param("selfhosted", "true", id="selfhosted-on"),
    ],
)
@pytest.mark.parametrize("check", SWITCH_CHECKS)
def test_the_switch_checks_change_nothing(configuration, check, profile, value):
    """(g) A check reads the settings and leaves everything as it was: the environment (no switch turned on, no profile
    changed), the profiles' table, and no file written; the same configuration gives the same result."""
    switch = SWITCHES[check]
    configuration.set(LIBREFOLIO_PROFILE=profile)
    if value is not None:
        configuration.set(**{switch.variable: value})
    environment = dict(os.environ)
    table = {name: dict(values) for name, values in PROFILE_DEFAULTS.items()}

    results = [check(), check()]

    assert results[0] == results[1], f"the same configuration gives the same result: {results}"
    assert dict(os.environ) == environment, f"{check.__name__}() changed the environment"
    assert {name: dict(values) for name, values in PROFILE_DEFAULTS.items()} == table, f"{check.__name__}() changed PROFILE_DEFAULTS"
    assert not configuration.data_dir.exists(), f"{check.__name__}() created files: {list(configuration.data_dir.rglob('*'))}"
    print_success(f"LIBREFOLIO_PROFILE={profile!r}, {switch.variable}={value!r}: unchanged")


def test_the_switch_checks_run_right_after_the_client_address_check():
    """(g) Registered in CONFIG_CHECKS right after check_client_address, frame protection first, then the report-only
    policy, before check_log_level."""
    index = CONFIG_CHECKS.index(check_client_address)

    following = CONFIG_CHECKS[index + 1 : index + 4]

    assert following == (check_frame_protection, check_csp_report_only, check_log_level), f"CONFIG_CHECKS must run check_frame_protection, then check_csp_report_only, right after check_client_address and before check_log_level: {[check.__name__ for check in CONFIG_CHECKS]}"
    print_success(f"{[check.__name__ for check in CONFIG_CHECKS[index : index + 4]]}")


def test_startup_logs_the_switches_off_in_the_managed_profile_and_goes_on(configuration, logged, monkeypatch):
    """(g)(d) Managed, both switches off: the frame protection warning, then the report-only info, in the order of
    CONFIG_CHECKS, each once with its summary word for word, its id and no detail; the start goes on."""
    print_section("Configuration checks: the managed profile's switches at startup")
    _noted(monkeypatch, set(), set())
    # L3: a valid age recipient (TEST ONLY, fixtures/backup_l3), since unset in the managed profile B's recipients check is an error
    configuration.set(LIBREFOLIO_PROFILE="managed", JWT_SECRET=GOOD_JWT_SECRET, LIBREFOLIO_FRAME_PROTECTION="false", LIBREFOLIO_CSP_REPORT_ONLY="false", LIBREFOLIO_BACKUP_RECIPIENTS="age1r7hr6nule5dwh69r76kn65y70dudk6xuyf2vel5g5kv8mvlszf8qrdp3av")
    switch_ids = {CHECK_IDS[check] for check in SWITCHES}
    others = [(result.check_id, result.severity) for result in run_config_checks() if result.severity != "ok" and result.check_id not in switch_ids]
    assert others == [], f"Precondition: every other check ok, so the two switches are the only records: {others}"

    log_configuration_audit()

    expected = [
        ("warning", FRAME_PROTECTION_OFF_MANAGED, {"check": "platform.frame_protection", "detail": {}}),
        ("info", CSP_REPORT_ONLY_OFF_MANAGED, {"check": "platform.csp_report_only", "detail": {}}),
    ]
    assert logged == expected, f"managed with both switches off: the frame protection warning, then the report-only info, each once, with its summary, id and detail:\n  expected {expected}\n  got      {logged}"
    print_success(f"{[(level, fields['check']) for level, _, fields in logged]}")


@pytest.mark.parametrize(
    ("profile", "variables", "frame"),
    [
        pytest.param("selfhosted", {}, ("ok", "on"), id="selfhosted-both-unset-the-default"),
        pytest.param("selfhosted", {"LIBREFOLIO_FRAME_PROTECTION": "false", "LIBREFOLIO_CSP_REPORT_ONLY": "false"}, ("info", "offSelfHosted"), id="selfhosted-both-false"),
        pytest.param(None, {"LIBREFOLIO_FRAME_PROTECTION": "off", "LIBREFOLIO_CSP_REPORT_ONLY": "0"}, ("info", "offSelfHosted"), id="profile-unset-both-off"),
    ],
)
def test_startup_logs_only_frame_protection_off_in_the_selfhosted_profile(configuration, logged, monkeypatch, profile, variables, frame):
    """(g)(d) Self-hosted: frame protection is on by default and ok; switched off it is info, so it is logged (PV-F1). The
    report-only policy off is the default there and is never logged. Barriers: the audit runs both checks, and its record
    of the unset JWT secret reaches the recorder, so the silence about the switches is heard, not assumed."""
    _noted(monkeypatch, set(), set())
    _profile(configuration, profile)
    configuration.set(**variables)
    states = {result.check_id: (result.severity, result.i18n_key) for result in run_config_checks() if result.check_id in ("platform.frame_protection", "platform.csp_report_only")}
    severity, state = frame
    expected_states = {"platform.frame_protection": (severity, f"instance.checks.frameProtection.{state}"), "platform.csp_report_only": ("ok", "instance.checks.cspReportOnly.offSelfHosted")}
    assert states == expected_states, f"Precondition: the audit runs both checks: {states}"

    log_configuration_audit()

    flagged = [(level, fields.get("check")) for level, _, fields in logged]
    expected = [("info", "platform.jwt_secret")] + ([("info", "platform.frame_protection")] if severity == "info" else [])
    assert sorted(flagged) == sorted(expected), f"self-hosted: the unset JWT secret, and frame protection only when it is off: {logged}"
    print_success(f"LIBREFOLIO_PROFILE={profile!r}, {variables or 'both unset'}: neither switch logged")


# =============================================================================
# (h) Test mode outside a test lane (H-46)
# =============================================================================


#: (h) The summary of the test mode check outside a test lane, word for word, its ``{data_dir}`` to fill
#: (``config_audit.TEST_MODE_OUTSIDE_LANE_SUMMARY``).
TEST_MODE_OUTSIDE_LANE = "LIBREFOLIO_TEST_MODE is on outside a test lane: test-only providers are served, the data are kept in the test data directory {data_dir} and .env is not read; unset it on a production instance"
#: (h) The error that stops a managed start with test mode on outside a test lane, word for word, its ``{data_dir}`` to
#: fill (``config_audit.ManagedTestModeError``). Since H-49 it names the lane id's bounds: an id can be set and still
#: give no lane.
MANAGED_TEST_MODE_STOP = "In the managed profile LIBREFOLIO_TEST_MODE must not be on outside a test lane (no LIBREFOLIO_TEST_LANE_ID of 16 to 128 characters): test-only providers would be served and the data kept in the test data directory {data_dir}; unset LIBREFOLIO_TEST_MODE"
#: (h) A lane id that gives no lane: unset, empty or blank; (i) has the lane ids out of the bounds (H-49).
NO_LANE = [pytest.param(None, id="lane-unset"), pytest.param("", id="lane-empty"), pytest.param("   ", id="lane-blank")]


def _outside_a_test_lane(configuration: Configuration, lane: str | None = None) -> str:
    """(h) Test mode on without a lane: ``LIBREFOLIO_TEST_LANE_ID`` removed (``None``) or set to ``lane``, empty or blank.
    Returns the data directory the check names, verified to be this test's own test data directory."""
    if lane is None:
        configuration.monkeypatch.delenv("LIBREFOLIO_TEST_LANE_ID", raising=False)
    else:
        configuration.set(LIBREFOLIO_TEST_LANE_ID=lane)
    assert is_test_mode(), f"Precondition: LIBREFOLIO_TEST_MODE={os.environ.get('LIBREFOLIO_TEST_MODE')!r} must turn test mode on"
    data_dir = str(get_data_dir())
    assert data_dir == str(configuration.data_dir), f"Precondition: in test mode the data directory must be this test's test data directory, {configuration.data_dir}, not {data_dir}"
    return data_dir


def test_the_test_mode_summary_is_pinned_by_value():
    """(h) H-46: ``TEST_MODE_OUTSIDE_LANE_SUMMARY`` is this string, word for word: what test mode outside a lane serves,
    where it keeps the data, and what the admin must do."""
    print_section("H-46: test mode outside a test lane")

    summary = _h46("TEST_MODE_OUTSIDE_LANE_SUMMARY")

    assert summary == TEST_MODE_OUTSIDE_LANE, f"H-46: config_audit.TEST_MODE_OUTSIDE_LANE_SUMMARY must be, word for word:\n  expected {TEST_MODE_OUTSIDE_LANE!r}\n  got      {summary!r}"
    print_success(f"TEST_MODE_OUTSIDE_LANE_SUMMARY = {summary!r}")


def test_managed_test_mode_error_is_a_runtime_error():
    """(h) H-46: ``ManagedTestModeError``, the managed start's stop on test mode outside a lane, is a ``RuntimeError``,
    as ``SecretFileError`` and ``InstanceKeyError`` are."""
    error = _h46("ManagedTestModeError")

    assert isinstance(error, type) and issubclass(error, RuntimeError), f"H-46: config_audit.ManagedTestModeError must be a class derived from RuntimeError, not {error!r}"
    print_success(f"{error.__name__}: {[cls.__name__ for cls in error.__mro__]}")


def test_the_test_mode_check_runs_last_of_the_platform_checks():
    """(h) H-46: registered in CONFIG_CHECKS as the platform's last check, right before workstream B's first. It used to
    follow check_log_level; since H-61 the hosting panel check runs between the two, the place (k) pins."""
    check_test_mode = _h46("check_test_mode")
    index = CONFIG_CHECKS.index(check_test_mode)

    following = CONFIG_CHECKS[index + 1 : index + 2]

    assert following == (BACKUP_CONFIG_CHECKS[0],), f"H-46: CONFIG_CHECKS must run check_test_mode last of the platform's checks, right before B's first check, {BACKUP_CONFIG_CHECKS[0].__name__}: {[check.__name__ for check in CONFIG_CHECKS]}"
    print_success(f"{[check.__name__ for check in CONFIG_CHECKS[index : index + 2]]}")


@pytest.mark.parametrize("lane", [pytest.param(FAKE_LANE_ID, id="with-a-lane"), pytest.param(None, id="without-a-lane")])
@pytest.mark.parametrize(
    "value",
    [
        pytest.param(None, id="test-mode-unset"),
        pytest.param("", id="test-mode-empty"),
        pytest.param("0", id="test-mode-0"),
        pytest.param("false", id="test-mode-false"),
        pytest.param("no", id="test-mode-no"),
        pytest.param("off", id="test-mode-off"),
        pytest.param("2", id="test-mode-2-is-no-switch-word"),
    ],
)
def test_the_test_mode_check_is_ok_with_test_mode_off(production_configuration, value, lane):
    """(h) H-46: test mode off, as ``is_test_mode()`` reads it (``switch_on``, DF-7: any value but ``1``, ``true``, ``on``, ``yes``), is ok,
    ``instance.checks.testMode.off``, with no detail and no summary, whatever the lane id holds."""
    check_test_mode = _h46("check_test_mode")
    configuration = production_configuration
    if value is None:
        configuration.monkeypatch.delenv("LIBREFOLIO_TEST_MODE", raising=False)
    else:
        configuration.set(LIBREFOLIO_TEST_MODE=value)
    if lane is None:
        configuration.monkeypatch.delenv("LIBREFOLIO_TEST_LANE_ID", raising=False)
    else:
        configuration.set(LIBREFOLIO_TEST_LANE_ID=lane)
    assert not is_test_mode(), f"Precondition: is_test_mode() must read LIBREFOLIO_TEST_MODE={value!r} as off"

    result = check_test_mode()

    _assert_check(result, check_test_mode, "ok", "testMode.off", {})
    assert result.summary == "", f"an ok check has no summary: {result.summary!r}"
    print_success(f"LIBREFOLIO_TEST_MODE={value!r}, LIBREFOLIO_TEST_LANE_ID={lane!r}: ok {result.i18n_key}")


@pytest.mark.parametrize("value", [pytest.param(value, id=f"test-mode-{value}") for value in ("1", "true", "TRUE", "yes", "Yes", "on", " 1 ")])
def test_the_test_mode_check_is_ok_in_a_test_lane(configuration, value):
    """(h) H-46: test mode on, in each spelling ``is_test_mode()`` reads as on, in a lane, as the runner always gives it:
    ok, ``instance.checks.testMode.testLane``, with no detail and no summary."""
    check_test_mode = _h46("check_test_mode")
    configuration.set(LIBREFOLIO_TEST_MODE=value)
    assert is_test_mode(), f"Precondition: is_test_mode() must read LIBREFOLIO_TEST_MODE={value!r} as on"
    assert os.environ.get("LIBREFOLIO_TEST_LANE_ID") == FAKE_LANE_ID, "Precondition: _configure puts every test-mode configuration in this file's own lane"

    result = check_test_mode()

    _assert_check(result, check_test_mode, "ok", "testMode.testLane", {})
    assert result.summary == "", f"an ok check has no summary: {result.summary!r}"
    print_success(f"LIBREFOLIO_TEST_MODE={value!r} in a test lane: ok {result.i18n_key}")


@pytest.mark.parametrize("lane", NO_LANE)
@pytest.mark.parametrize("value", [pytest.param("1", id="test-mode-1"), pytest.param("TRUE", id="test-mode-TRUE")])
def test_the_test_mode_check_is_an_error_outside_a_test_lane(configuration, value, lane):
    """(h) H-46: test mode on with the lane id unset, empty or blank, as in a container started with it: an error,
    ``instance.checks.testMode.outsideTestLane``, naming the test data directory in its detail and in its summary."""
    check_test_mode = _h46("check_test_mode")
    summary = _h46("TEST_MODE_OUTSIDE_LANE_SUMMARY")
    configuration.set(LIBREFOLIO_TEST_MODE=value)
    data_dir = _outside_a_test_lane(configuration, lane)

    result = check_test_mode()

    _assert_check(result, check_test_mode, "error", "testMode.outsideTestLane", {"data_dir": data_dir})
    expected = summary.format(data_dir=data_dir)
    assert result.summary == expected, f"check_test_mode() outside a test lane: its summary must be TEST_MODE_OUTSIDE_LANE_SUMMARY with the data directory, word for word:\n  expected {expected!r}\n  got      {result.summary!r}"
    print_success(f"LIBREFOLIO_TEST_MODE={value!r}, LIBREFOLIO_TEST_LANE_ID={lane!r}: error {result.i18n_key}")


@pytest.mark.parametrize("profile", [pytest.param(None, id="profile-unset"), pytest.param("selfhosted", id="selfhosted"), pytest.param("managed", id="managed")])
def test_the_profile_does_not_change_the_test_mode_check(configuration, profile):
    """(h) H-46: outside a lane the check is the same ``ConfigCheck`` in every profile, managed included: the profile
    decides what the start does with it, not what it says."""
    check_test_mode = _h46("check_test_mode")
    summary = _h46("TEST_MODE_OUTSIDE_LANE_SUMMARY")
    data_dir = _outside_a_test_lane(configuration)
    _profile(configuration, profile)
    assert get_settings().LIBREFOLIO_PROFILE == (profile or "selfhosted"), f"Precondition: Settings must read LIBREFOLIO_PROFILE={profile!r} as {profile or 'selfhosted'}"

    result = check_test_mode()

    expected = ConfigCheck("platform.test_mode", "error", "instance.checks.testMode.outsideTestLane", {"data_dir": data_dir}, summary.format(data_dir=data_dir))
    assert result == expected, f"LIBREFOLIO_PROFILE={profile!r}: check_test_mode() outside a test lane must be the same in every profile:\n  expected {expected}\n  got      {result}"
    print_success(f"LIBREFOLIO_PROFILE={profile!r}: {result.severity} {result.i18n_key}")


@pytest.mark.parametrize("state", [pytest.param("off", id="test-mode-off"), pytest.param("testLane", id="in-a-test-lane"), pytest.param("outsideTestLane", id="outside-a-test-lane")])
def test_the_test_mode_check_changes_nothing(monkeypatch, tmp_path, state):
    """(h) H-46: the check reads the environment and, outside a lane, the test data directory, and leaves both as they
    were: no variable changed, no file written, the same result twice."""
    check_test_mode = _h46("check_test_mode")
    configuration = _configure(monkeypatch, tmp_path, production=state == "off")
    if state == "outsideTestLane":
        _outside_a_test_lane(configuration)
    environment = dict(os.environ)

    results = [check_test_mode(), check_test_mode()]

    assert results[0] == results[1], f"the same configuration gives the same result: {results}"
    assert results[0].i18n_key == f"instance.checks.testMode.{state}", f"the check must be in the state of this case, {state}: {results[0]}"
    assert dict(os.environ) == environment, "check_test_mode() changed the environment"
    assert not configuration.data_dir.exists(), f"check_test_mode() created files: {list(configuration.data_dir.rglob('*'))}"
    print_success(f"{state}: unchanged")


@pytest.mark.parametrize("profile", [pytest.param(None, id="profile-unset"), pytest.param("selfhosted", id="selfhosted")])
def test_startup_logs_test_mode_outside_a_test_lane_as_an_error_and_goes_on(configuration, logged, profile):
    """(h)(d) H-46: self-hosted, the profile unset included, test mode outside a lane is logged once as an error, with its
    summary and the data directory, in the order of the checks; the start goes on."""
    print_section("Configuration checks: test mode outside a test lane at startup")
    summary = _h46("TEST_MODE_OUTSIDE_LANE_SUMMARY")
    data_dir = _outside_a_test_lane(configuration)
    _profile(configuration, profile)
    assert get_settings().LIBREFOLIO_PROFILE == "selfhosted", f"Precondition: Settings must read LIBREFOLIO_PROFILE={profile!r} as selfhosted"

    returned = log_configuration_audit()

    assert returned is None, f"self-hosted, the start goes on: log_configuration_audit() returns None, not {returned!r}"
    order = [(level, fields.get("check")) for level, _, fields in logged]
    assert order == [("info", "platform.jwt_secret"), ("error", "platform.test_mode")], f"the unset JWT secret's info, then the test mode error, each once, in the order of the checks: {logged}"
    expected = ("error", summary.format(data_dir=data_dir), {"check": "platform.test_mode", "detail": {"data_dir": data_dir}})
    records = [record for record in logged if record[2].get("check") == "platform.test_mode"]
    assert records == [expected], f"one error record for platform.test_mode, with its summary, its id and its detail:\n  expected {[expected]}\n  got      {records}"
    print_success(f"LIBREFOLIO_PROFILE={profile!r}: {order}, the start went on")


@pytest.mark.parametrize(
    ("profile", "production", "state"),
    [
        pytest.param(None, False, "testLane", id="profile-unset-in-a-test-lane"),
        pytest.param("selfhosted", False, "testLane", id="selfhosted-in-a-test-lane"),
        pytest.param("managed", False, "testLane", id="managed-in-a-test-lane"),
        pytest.param("selfhosted", True, "off", id="selfhosted-test-mode-off"),
        pytest.param("managed", True, "off", id="managed-test-mode-off"),
    ],
)
def test_startup_goes_on_and_logs_nothing_about_test_mode_in_a_test_lane_or_off(monkeypatch, tmp_path, logged, profile, production, state):
    """(h)(d) H-46: in a test lane, or with test mode off as in production, the start goes on in every profile, managed
    included, with nothing logged about test mode; barriers: the check evaluated ok, the JWT secret's info heard."""
    _h46("check_test_mode")
    configuration = _configure(monkeypatch, tmp_path, production=production)
    _profile(configuration, profile)
    states = {result.check_id: (result.severity, result.i18n_key) for result in run_config_checks() if result.check_id == "platform.test_mode"}
    expected_states = {"platform.test_mode": ("ok", f"instance.checks.testMode.{state}")}
    assert states == expected_states, f"Precondition: the audit evaluates check_test_mode, ok here as {state}: {states}"

    returned = log_configuration_audit()

    assert returned is None, f"the start goes on: log_configuration_audit() returns None, not {returned!r}"
    checks = [fields.get("check") for _, _, fields in logged]
    assert "platform.jwt_secret" in checks, f"Barrier: the audit's record of the unset JWT secret must reach the recorder, or the silence about test mode proves nothing: {logged}"
    assert "platform.test_mode" not in checks, f"test mode {state}: nothing about it is logged: {logged}"
    print_success(f"LIBREFOLIO_PROFILE={profile!r}, test mode {state}: the start went on, nothing logged about it")


@pytest.mark.parametrize(
    ("lane", "blocked", "profile"),
    [
        pytest.param(None, None, "managed", id="lane-unset"),
        pytest.param("", None, "managed", id="lane-empty"),
        pytest.param("   ", None, "managed", id="lane-blank"),
        pytest.param(None, "true", "managed", id="lane-unset-instance-blocked"),
        pytest.param(None, None, " MANAGED ", id="lane-unset-managed-in-any-case"),
    ],
)
def test_startup_stops_on_test_mode_outside_a_test_lane_in_the_managed_profile(configuration, logged, lane, blocked, profile):
    """(h)(e) H-46: managed, as Settings reads it, test mode outside a lane stops the start with ``ManagedTestModeError``,
    its message word for word, right after the short-key stop: before the block's warning, with nothing logged."""
    error = _h46("ManagedTestModeError")
    data_dir = _outside_a_test_lane(configuration, lane)
    configuration.set(LIBREFOLIO_PROFILE=profile)
    if blocked is not None:
        configuration.set(LIBREFOLIO_BLOCKED=blocked)
    assert get_settings().LIBREFOLIO_PROFILE == "managed", f"Precondition: Settings must read LIBREFOLIO_PROFILE={profile!r} as managed"
    assert instance_blocked() == (blocked is not None), f"Precondition: with LIBREFOLIO_BLOCKED={blocked!r} instance_blocked() must be {blocked is not None}: a blocked instance logs a warning unless the stop comes first"
    assert getattr(config_audit.logger, "records", None) is logged, "Precondition: the module's logger is this test's recorder, so a record logged before the stop would be heard"

    with pytest.raises(error) as raised:
        log_configuration_audit()

    expected = MANAGED_TEST_MODE_STOP.format(data_dir=data_dir)
    assert str(raised.value) == expected, f"the startup error must say why and what to do, word for word:\n  expected {expected!r}\n  got      {str(raised.value)!r}"
    assert logged == [], f"nothing is logged before the start is stopped, the block's warning included: {logged}"
    print_success(f"start stopped: {raised.value}")


def test_a_short_jwt_secret_stops_a_managed_start_before_test_mode_outside_a_test_lane(configuration, logged):
    """(h)(e) H-46: managed with both stops armed, a JWT_SECRET of 31 characters and test mode outside a lane: the short
    key's ``WeakSecretError`` still comes first, with nothing logged."""
    check_test_mode = _h46("check_test_mode")
    stops = (WeakSecretError, _h46("ManagedTestModeError"))
    _outside_a_test_lane(configuration)
    configuration.set(LIBREFOLIO_PROFILE="managed", JWT_SECRET="x" * 31)
    armed = [(result.check_id, result.severity) for result in (check_jwt_secret(), check_test_mode())]
    assert armed == [("platform.jwt_secret", "error"), ("platform.test_mode", "error")], f"Precondition: both stops armed, each check an error on its own: {armed}"

    with pytest.raises(stops) as raised:
        log_configuration_audit()

    assert isinstance(raised.value, WeakSecretError), f"the short key's stop stays first, before the test mode's: {raised.value!r}"
    expected = "In the managed profile the session signing key from JWT_SECRET must be at least 32 characters long; it is 31"
    assert str(raised.value) == expected, f"the startup error must be the short key's:\n  expected {expected!r}\n  got      {str(raised.value)!r}"
    assert logged == [], f"nothing is logged before the start is stopped: {logged}"
    print_success(f"start stopped first by the short key: {raised.value}")


# =============================================================================
# (i) The test lane id within the readiness probe's bounds (H-49)
# =============================================================================


def _lane_id(length: int) -> str:
    """(i) A lane id of ``length`` characters, clearly fake and without whitespace: ``h49-lane-``, then hexadecimal digits."""
    return ("h49-lane-" + "0123456789abcdef" * 8)[:length]


#: (i) Lane ids within the bounds, so a test lane: each with its length as set and once stripped.
LANES_WITHIN_THE_BOUNDS = [
    pytest.param(_lane_id(16), 16, 16, id="16-characters-the-minimum"),
    pytest.param(_lane_id(128), 128, 128, id="128-characters-the-maximum"),
    pytest.param(f"  {_lane_id(16)}  ", 20, 16, id="16-characters-padded-with-spaces-to-20"),
]
#: (i) Lane ids out of the bounds, so no test lane: the same shape.
LANES_OUT_OF_THE_BOUNDS = [
    pytest.param(_lane_id(15), 15, 15, id="15-characters-one-below-the-minimum"),
    pytest.param(_lane_id(129), 129, 129, id="129-characters-one-above-the-maximum"),
    pytest.param(f"  {_lane_id(15)}   ", 20, 15, id="15-characters-padded-with-spaces-to-20"),
]


def _with_lane_id(configuration: Configuration, lane: str, length: int, stripped: int) -> str:
    """(i) Test mode on with ``LIBREFOLIO_TEST_LANE_ID`` set to ``lane``, verified to hold ``length`` characters as set and
    ``stripped`` once stripped. Returns the data directory the check names, verified to be this test's own test data
    directory."""
    configuration.set(LIBREFOLIO_TEST_LANE_ID=lane)
    assert (len(lane), len(lane.strip())) == (length, stripped), f"Precondition: the lane id of this case must hold {length} characters, {stripped} once stripped, not {len(lane)} and {len(lane.strip())}"
    assert is_test_mode(), f"Precondition: LIBREFOLIO_TEST_MODE={os.environ.get('LIBREFOLIO_TEST_MODE')!r} must turn test mode on"
    data_dir = str(get_data_dir())
    assert data_dir == str(configuration.data_dir), f"Precondition: in test mode the data directory must be this test's test data directory, {configuration.data_dir}, not {data_dir}"
    return data_dir


@pytest.mark.parametrize(("name", "expected"), [pytest.param("TEST_LANE_ID_MIN_LENGTH", 16, id="minimum-16"), pytest.param("TEST_LANE_ID_MAX_LENGTH", 128, id="maximum-128")])
def test_the_lane_id_bounds_are_pinned_by_value(name, expected):
    """(i) H-49: the bounds of a test lane id are these integers, the bounds the readiness probe has always given its
    token: 16 and 128 characters."""
    print_section("H-49: the test lane id within the readiness probe's bounds")

    bound = _h49(name)

    assert (type(bound), bound) == (int, expected), f"H-49: backend.app.config.platform.{name} must be the integer {expected}, not {bound!r}"
    print_success(f"{name} = {bound}")


def test_the_readiness_probe_takes_a_token_within_the_same_bounds():
    """(i) H-49: the ``token`` of ``GET /api/v1/system/test-lane-health`` is a ``str`` whose ``Query`` has
    ``TEST_LANE_ID_MIN_LENGTH`` as its ``min_length`` and ``TEST_LANE_ID_MAX_LENGTH`` as its ``max_length``: a lane id
    the check counts as a lane is a token the probe takes, and one the probe refuses is no lane. Read from the
    ``Annotated`` metadata of the parameter, where pydantic keeps the two as ``MinLen`` and ``MaxLen``;
    ``test_lane_health`` is never called."""
    bounds = (_h49("TEST_LANE_ID_MIN_LENGTH"), _h49("TEST_LANE_ID_MAX_LENGTH"))
    token = get_type_hints(health_api.test_lane_health, include_extras=True).get("token")
    assert get_origin(token) is Annotated, f"Precondition: the token of test_lane_health must be Annotated with its Query, not {token!r}"
    queries = [extra for extra in get_args(token)[1:] if isinstance(extra, fastapi_params.Query)]
    assert get_args(token)[0] is str and len(queries) == 1, f"Precondition: the token of test_lane_health must be a str with one Query: {token!r}"

    metadata = queries[0].metadata
    probe = ([item.min_length for item in metadata if isinstance(item, MinLen)], [item.max_length for item in metadata if isinstance(item, MaxLen)])

    assert probe == ([bounds[0]], [bounds[1]]), f"H-49: the probe must take a token of TEST_LANE_ID_MIN_LENGTH to TEST_LANE_ID_MAX_LENGTH characters, {bounds[0]} to {bounds[1]}: its Query has the minimum lengths {probe[0]} and the maximum lengths {probe[1]}"
    print_success(f"test_lane_health's token: {bounds[0]} to {bounds[1]} characters, the bounds of a lane id")


def test_the_lane_of_this_file_stays_within_the_bounds():
    """(i) H-49: ``FAKE_LANE_ID``, the lane ``_configure`` gives every test-mode configuration of this file, is within the
    bounds: every case of (h) in a test lane stays in one, and none changes its outcome."""
    minimum, maximum = _h49("TEST_LANE_ID_MIN_LENGTH"), _h49("TEST_LANE_ID_MAX_LENGTH")

    length = len(FAKE_LANE_ID.strip())

    assert minimum <= length <= maximum, f"FAKE_LANE_ID must stay a test lane: it holds {length} characters once stripped, the bounds are {minimum} to {maximum}"
    print_success(f"FAKE_LANE_ID: {length} characters, within {minimum} to {maximum}")


@pytest.mark.parametrize(("lane", "length", "stripped"), LANES_WITHIN_THE_BOUNDS)
def test_the_test_mode_check_is_ok_with_a_lane_id_within_the_bounds(configuration, lane, length, stripped):
    """(i) H-49: test mode on with a lane id that holds, once stripped, between the two bounds of characters, both
    included, is in a test lane: ok, ``instance.checks.testMode.testLane``, with no detail and no summary. A control,
    green before H-49 and after: a cure off by one at a bound, or refusing an id padded with spaces, turns it red."""
    check_test_mode = _h46("check_test_mode")
    _with_lane_id(configuration, lane, length, stripped)

    result = check_test_mode()

    _assert_check(result, check_test_mode, "ok", "testMode.testLane", {})
    assert result.summary == "", f"an ok check has no summary: {result.summary!r}"
    print_success(f"LIBREFOLIO_TEST_LANE_ID of {length} characters, {stripped} once stripped: ok {result.i18n_key}")


@pytest.mark.parametrize(("lane", "length", "stripped"), LANES_OUT_OF_THE_BOUNDS)
def test_the_test_mode_check_is_an_error_with_a_lane_id_out_of_the_bounds(configuration, lane, length, stripped):
    """(i) H-49: test mode on with a lane id that holds, once stripped, fewer characters than the minimum or more than the
    maximum is outside a test lane, as without a lane id (h): an error, ``instance.checks.testMode.outsideTestLane``,
    naming the test data directory in its detail and in its summary."""
    check_test_mode = _h46("check_test_mode")
    summary = _h46("TEST_MODE_OUTSIDE_LANE_SUMMARY")
    data_dir = _with_lane_id(configuration, lane, length, stripped)

    result = check_test_mode()

    _assert_check(result, check_test_mode, "error", "testMode.outsideTestLane", {"data_dir": data_dir})
    expected = summary.format(data_dir=data_dir)
    assert result.summary == expected, f"check_test_mode() outside a test lane: its summary must be TEST_MODE_OUTSIDE_LANE_SUMMARY with the data directory, word for word:\n  expected {expected!r}\n  got      {result.summary!r}"
    print_success(f"LIBREFOLIO_TEST_LANE_ID of {length} characters, {stripped} once stripped: error {result.i18n_key}")


@pytest.mark.parametrize(("lane", "length", "stripped"), LANES_OUT_OF_THE_BOUNDS)
def test_startup_stops_on_a_lane_id_out_of_the_bounds_in_the_managed_profile(configuration, logged, lane, length, stripped):
    """(i)(h) H-49: managed, test mode on with a lane id out of the bounds stops the start as outside a test lane:
    ``ManagedTestModeError``, the message of (h) word for word, nothing logged first."""
    error = _h46("ManagedTestModeError")
    data_dir = _with_lane_id(configuration, lane, length, stripped)
    configuration.set(LIBREFOLIO_PROFILE="managed")
    assert get_settings().LIBREFOLIO_PROFILE == "managed", "Precondition: Settings must read LIBREFOLIO_PROFILE=managed as managed"
    assert getattr(config_audit.logger, "records", None) is logged, "Precondition: the module's logger is this test's recorder, so a record logged before the stop would be heard"

    with pytest.raises(error) as raised:
        log_configuration_audit()

    expected = MANAGED_TEST_MODE_STOP.format(data_dir=data_dir)
    assert str(raised.value) == expected, f"the startup error must be the one of test mode outside a test lane, word for word:\n  expected {expected!r}\n  got      {str(raised.value)!r}"
    assert logged == [], f"nothing is logged before the start is stopped: {logged}"
    print_success(f"LIBREFOLIO_TEST_LANE_ID of {length} characters, {stripped} once stripped: start stopped")


@pytest.mark.parametrize(("lane", "length", "stripped"), LANES_WITHIN_THE_BOUNDS)
def test_a_managed_start_goes_on_with_a_lane_id_within_the_bounds(configuration, logged, lane, length, stripped):
    """(i)(h) H-49: managed, test mode on with a lane id within the bounds is in a test lane: the start goes on, with
    nothing logged about test mode. Barriers: the check evaluated ok, the unset JWT secret's info heard. A control, green
    before H-49 and after."""
    _h46("check_test_mode")
    _with_lane_id(configuration, lane, length, stripped)
    configuration.set(LIBREFOLIO_PROFILE="managed")
    assert get_settings().LIBREFOLIO_PROFILE == "managed", "Precondition: Settings must read LIBREFOLIO_PROFILE=managed as managed"
    states = {result.check_id: (result.severity, result.i18n_key) for result in run_config_checks() if result.check_id == "platform.test_mode"}
    assert states == {"platform.test_mode": ("ok", "instance.checks.testMode.testLane")}, f"Precondition: the audit evaluates check_test_mode, ok in a test lane: {states}"

    returned = log_configuration_audit()

    assert returned is None, f"the start goes on: log_configuration_audit() returns None, not {returned!r}"
    checks = [fields.get("check") for _, _, fields in logged]
    assert "platform.jwt_secret" in checks, f"Barrier: the audit's record of the unset JWT secret must reach the recorder, or the silence about test mode proves nothing: {logged}"
    assert "platform.test_mode" not in checks, f"in a test lane, nothing about test mode is logged: {logged}"
    print_success(f"LIBREFOLIO_TEST_LANE_ID of {length} characters, {stripped} once stripped: the start went on, nothing logged about test mode")


# =============================================================================
# (j) Every server check has a guide (N69d)
# =============================================================================


#: (j) The repository root, located from this file: ``backend/test_scripts/test_services/`` is three folders below it.
REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
#: (j) The map from each check of the «Security» tab to its guide, relative to ``REPOSITORY_ROOT``: frontend data, read
#: here with ``json.load``, so there is no TS parsing in Python.
CHECK_GUIDES_JSON = "frontend/src/lib/features/instance/checkGuides.json"
#: (j) H5-7: the check of the instance key (``services/platform/instance_key_check.py``), listed by the endpoint after the plugin secrets'.
INSTANCE_KEY_CHECK_ID = "platform.instance_key_check"  # not platform.instance_key: that id is the key file's own check (ID COLLISION, see test_instance_key_check.py)


def test_every_server_check_has_a_guide(configuration):
    """(j) N69d: the ids of ``GET /security/checks``, ``run_config_checks()`` then the stored plugin secrets' check, then (H5-7) the instance key's, are
    the keys of the map's ``server`` half, in order: an id without a guide, or a guide entry without a check, is named.
    Barrier: the repository root located from this file holds the map's folder, so a missing map is the map's absence,
    never a wrong path."""
    print_section("N69d: every server check has a guide")
    ids = [result.check_id for result in run_config_checks()] + [plugin_secrets_check.CHECK_ID, INSTANCE_KEY_CHECK_ID]
    path = REPOSITORY_ROOT / CHECK_GUIDES_JSON
    folder = Path(CHECK_GUIDES_JSON).parent.as_posix()
    assert path.parent.is_dir(), f"Precondition: the repository root located from this file, {REPOSITORY_ROOT}, must hold the map's folder, {folder}: else a missing map would only mean a wrong root"
    assert path.is_file(), f"N69d (the guide of each check): {CHECK_GUIDES_JSON} does not exist; it maps each check of the Security tab to its guide in the admin docs (the Guide button), and its server half must hold, in order, {ids}"

    with path.open(encoding="utf-8") as file:
        guides = json.load(file)

    assert isinstance(guides, dict) and isinstance(guides.get("server"), dict), f"{CHECK_GUIDES_JSON} must be an object whose server half maps each check id to its guide: {guides!r:.300}"
    keys = list(guides["server"])
    without_a_guide = [check_id for check_id in ids if check_id not in keys]
    without_a_check = [key for key in keys if key not in ids]
    assert keys == ids, f"a new check needs a guide in {CHECK_GUIDES_JSON} (the Security tab's Guide button, N69d): ids without a guide {without_a_guide}; guide entries without a check {without_a_check}; in order, the checks are {ids} and the guides {keys}"
    print_success(f"{len(ids)} server checks, each with its guide, in order: {', '.join(ids)}")


# =============================================================================
# (k) The hosting panel's tokens (H-61)
# =============================================================================


#: (k) The two tokens the check reads, spelled out as ``.env.example`` writes them, so a rename shows: the scheduled
#: wake-up's (``config/sleep_wake.py``) and the panel status route's (``config/hosting_panel.py``, H-61 §1).
WAKE_TOKEN_VARIABLE = "LIBREFOLIO_WAKE_TOKEN"
STATUS_TOKEN_VARIABLE = "LIBREFOLIO_PANEL_STATUS_TOKEN"
#: (k) Usable tokens: visible ASCII, more than 32 characters. Each holds ``CANARY``, as every token of (k) does, so no
#: field of a result and no log record may contain it.
USABLE_WAKE_TOKEN = f"{CANARY}-wake-0123456789abcdef0123456789abcdef"
USABLE_STATUS_TOKEN = f"{CANARY}-status-0123456789abcdef0123456789abcdef"
USABLE_BACKUP_TOKEN = f"{CANARY}-backup-0123456789abcdef0123456789abcdef"
#: (k) Visible ASCII, 20 characters: too short.
SHORT_TOKEN = f"{CANARY}-short-0123"
#: (k) Long enough, but holding spaces, or a character outside ASCII: not visible ASCII, which the readers check first.
SPACED_TOKEN = f"{CANARY} holds spaces 0123456789abcdef0123456789"
NON_ASCII_TOKEN = f"{CANARY}-é-0123456789abcdef0123456789abcdef"


@dataclass(frozen=True)
class Token:
    """(k) One token as a case sets it: ``written`` in the variable itself; else ``content`` in a file its ``_FILE``
    names; with neither, a ``_FILE`` naming a file that does not exist."""

    written: str | None = None
    content: bytes | None = None


#: (k) A ``_FILE`` naming a file that does not exist: the reader raises ``SecretFileError``, which carries no code.
MISSING_FILE = Token()


def _in_file(token: str) -> Token:
    """(k) ``token`` in a file, as a Docker secret mounts one: followed by a line break, which the reader drops."""
    return Token(content=f"{token}\n".encode())


def _set_tokens(configuration: Configuration, wake: Token | None, status: Token | None) -> None:
    """(k) Both tokens as the case sets them; ``None`` leaves one unset, as ``_configure`` left it. A file is
    ``<variable>-file`` in ``tmp_path``: its path holds no token."""
    for variable, token in ((WAKE_TOKEN_VARIABLE, wake), (STATUS_TOKEN_VARIABLE, status)):
        if token is None:
            continue
        if token.written is not None:
            configuration.set(**{variable: token.written})
            continue
        name = f"{variable.lower()}-file"
        path = configuration.tmp_path / name if token.content is None else configuration.file(name, token.content)
        configuration.set(**{f"{variable}_FILE": str(path)})


#: (k) Every state of the check: the two tokens as set, the state (the end of its i18n key), and the unusable variables,
#: in the order wake, status, each with the code its reader raises (``None`` for a ``_FILE`` that cannot give the
#: secret, whose ``SecretFileError`` has no code).
HOSTING_PANEL_STATES = [
    pytest.param(None, None, "off", [], id="neither-set"),
    pytest.param(Token(written="   "), Token(written=""), "off", [], id="blank-and-empty-count-as-unset"),
    pytest.param(Token(written=USABLE_WAKE_TOKEN), None, "ok", [], id="wake-usable"),
    pytest.param(None, Token(written=USABLE_STATUS_TOKEN), "ok", [], id="status-usable"),
    pytest.param(Token(written=USABLE_WAKE_TOKEN), Token(written=USABLE_STATUS_TOKEN), "ok", [], id="both-usable"),
    pytest.param(_in_file(USABLE_WAKE_TOKEN), _in_file(USABLE_STATUS_TOKEN), "ok", [], id="both-usable-from-their-files"),
    pytest.param(Token(written=SHORT_TOKEN), None, "unusable", [(WAKE_TOKEN_VARIABLE, "WAKE_TOKEN_TOO_SHORT")], id="wake-too-short"),
    pytest.param(Token(written=SPACED_TOKEN), None, "unusable", [(WAKE_TOKEN_VARIABLE, "WAKE_TOKEN_NOT_VISIBLE_ASCII")], id="wake-with-spaces"),
    pytest.param(Token(written=NON_ASCII_TOKEN), None, "unusable", [(WAKE_TOKEN_VARIABLE, "WAKE_TOKEN_NOT_VISIBLE_ASCII")], id="wake-outside-ascii"),
    pytest.param(_in_file(SHORT_TOKEN), None, "unusable", [(WAKE_TOKEN_VARIABLE, "WAKE_TOKEN_TOO_SHORT")], id="wake-too-short-from-its-file"),
    pytest.param(MISSING_FILE, None, "unusable", [(WAKE_TOKEN_VARIABLE, None)], id="wake-file-missing"),
    pytest.param(None, Token(written=SHORT_TOKEN), "unusable", [(STATUS_TOKEN_VARIABLE, "PANEL_STATUS_TOKEN_TOO_SHORT")], id="status-too-short"),
    pytest.param(None, Token(written=SPACED_TOKEN), "unusable", [(STATUS_TOKEN_VARIABLE, "PANEL_STATUS_TOKEN_NOT_VISIBLE_ASCII")], id="status-with-spaces"),
    pytest.param(None, Token(written=NON_ASCII_TOKEN), "unusable", [(STATUS_TOKEN_VARIABLE, "PANEL_STATUS_TOKEN_NOT_VISIBLE_ASCII")], id="status-outside-ascii"),
    pytest.param(None, _in_file(SPACED_TOKEN), "unusable", [(STATUS_TOKEN_VARIABLE, "PANEL_STATUS_TOKEN_NOT_VISIBLE_ASCII")], id="status-with-spaces-from-its-file"),
    pytest.param(None, MISSING_FILE, "unusable", [(STATUS_TOKEN_VARIABLE, None)], id="status-file-missing"),
    pytest.param(Token(written=SHORT_TOKEN), Token(written=USABLE_STATUS_TOKEN), "unusable", [(WAKE_TOKEN_VARIABLE, "WAKE_TOKEN_TOO_SHORT")], id="wake-unusable-beside-a-usable-status"),
    pytest.param(Token(written=USABLE_WAKE_TOKEN), MISSING_FILE, "unusable", [(STATUS_TOKEN_VARIABLE, None)], id="status-unusable-beside-a-usable-wake"),
    pytest.param(
        Token(written=SPACED_TOKEN),
        Token(written=SHORT_TOKEN),
        "unusable",
        [(WAKE_TOKEN_VARIABLE, "WAKE_TOKEN_NOT_VISIBLE_ASCII"), (STATUS_TOKEN_VARIABLE, "PANEL_STATUS_TOKEN_TOO_SHORT")],
        id="both-unusable-wake-first",
    ),
]


@pytest.mark.parametrize(("wake", "status", "state", "unusable"), HOSTING_PANEL_STATES)
def test_check_hosting_panel_in_each_of_its_states(configuration, wake, status, state, unusable):
    """(k) H-61: neither token set is ok, ``off``, blank and empty values counting as unset; the set ones all usable, ok,
    ``ok``; both with no detail. Any unusable is an error, ``unusable``, whose detail names exactly the unusable
    variables, in the order wake, status, and whose summary names each of them with its reader's code; no token in any
    field."""
    check_hosting_panel = _h61("check_hosting_panel")
    _set_tokens(configuration, wake, status)

    result = check_hosting_panel()

    detail = {"variables": ", ".join(variable for variable, _ in unusable)} if unusable else {}
    _assert_check(result, check_hosting_panel, "error" if unusable else "ok", f"hostingPanel.{state}", detail)
    unnamed = [name for variable, code in unusable for name in (variable, code) if name is not None and name not in result.summary]
    assert unnamed == [], f"the summary of an unusable token must name its variable and its reader's code: {unnamed} missing from {result.summary!r}"
    assert CANARY not in repr(result), f"check_hosting_panel() put a token in its result: {result!r}"
    print_success(f"{result.severity} {result.i18n_key} {result.detail}")


#: (k) Both tokens set, each holding ``CANARY``, usable or not, in the variable or in its file, with the state the check
#: must be in: what the leak test reads.
TOKEN_LEAK_CASES = [
    pytest.param(Token(written=USABLE_WAKE_TOKEN), Token(written=USABLE_STATUS_TOKEN), "ok", id="both-usable"),
    pytest.param(_in_file(USABLE_WAKE_TOKEN), _in_file(USABLE_STATUS_TOKEN), "ok", id="both-usable-from-their-files"),
    pytest.param(Token(written=SHORT_TOKEN), Token(written=SPACED_TOKEN), "unusable", id="too-short-and-with-spaces"),
    pytest.param(Token(written=NON_ASCII_TOKEN), _in_file(SHORT_TOKEN), "unusable", id="outside-ascii-and-too-short-from-its-file"),
    pytest.param(_in_file(SPACED_TOKEN), Token(content=CANARY.encode() + b"\xff\xfe"), "unusable", id="with-spaces-from-its-file-and-a-file-not-utf8"),
]


@pytest.mark.parametrize(("wake", "status", "state"), TOKEN_LEAK_CASES)
def test_no_hosting_panel_token_reaches_a_result_or_the_startup_log(configuration, logged, wake, status, state):
    """(k)(b)(d) H-61: no token, usable or not, from its variable or from its file, is in a field of the check's result,
    of ``run_config_checks()``, or in a record of the startup audit. The audit logs an unusable token once, as an error
    with the check's summary, id and detail, and goes on; a usable one is not logged. Barriers: the check is in the
    state of the case, so both tokens were read, and the audit's record of the unset JWT secret reaches the recorder."""
    check_hosting_panel = _h61("check_hosting_panel")
    _set_tokens(configuration, wake, status)
    result = check_hosting_panel()
    expected_state = ("error" if state == "unusable" else "ok", f"{I18N_PREFIX}hostingPanel.{state}")
    assert (result.severity, result.i18n_key) == expected_state, f"Barrier: the check must be {expected_state}, or the silence about the tokens proves nothing: {result}"

    results = run_config_checks()
    returned = log_configuration_audit()

    assert returned is None, f"the start goes on: log_configuration_audit() returns None, not {returned!r}"
    assert any(fields.get("check") == "platform.jwt_secret" for _, _, fields in logged), f"Barrier: the audit's record of the unset JWT secret must reach the recorder: {logged}"
    records = [record for record in logged if record[2].get("check") == "platform.hosting_panel"]
    expected = [("error", result.summary, {"check": "platform.hosting_panel", "detail": result.detail})] if state == "unusable" else []
    assert records == expected, f"the startup audit logs an unusable token once, as an error with the check's summary, id and detail, and a usable one not at all:\n  expected {expected}\n  got      {records}"
    shown = [where for where, text in (("the check's result", repr(result)), ("run_config_checks()", repr(results)), ("the startup log", repr(logged))) if CANARY in text]
    assert shown == [], f"a hosting panel token reached {shown}"
    print_success(f"{result.severity} {result.i18n_key}: no token in the result or in the log")


def test_the_hosting_panel_check_runs_right_before_the_test_mode_check():
    """(k) H-61: registered in CONFIG_CHECKS right after check_log_level and right before check_test_mode, which stays the
    platform's last check, right before workstream B's first."""
    print_section("H-61: the hosting panel's tokens")
    check_hosting_panel = _h61("check_hosting_panel")
    check_test_mode = _h46("check_test_mode")
    index = CONFIG_CHECKS.index(check_log_level)

    following = CONFIG_CHECKS[index + 1 : index + 4]

    assert following == (
        check_hosting_panel,
        check_test_mode,
        BACKUP_CONFIG_CHECKS[0],
    ), f"H-61: CONFIG_CHECKS must run check_hosting_panel right after check_log_level, then check_test_mode, the platform's last, then B's first check, {BACKUP_CONFIG_CHECKS[0].__name__}: {[check.__name__ for check in CONFIG_CHECKS]}"
    print_success(f"{[check.__name__ for check in CONFIG_CHECKS[index : index + 4]]}")


@pytest.mark.parametrize(
    ("token", "backup_state"),
    [
        pytest.param(USABLE_BACKUP_TOKEN, ("ok", "backup.checks.panelToken.ok"), id="backup-token-usable"),
        pytest.param(SHORT_TOKEN, ("error", "backup.checks.panelToken.tooShort"), id="backup-token-too-short"),
    ],
)
def test_the_backup_token_stays_with_its_own_check(configuration, token, backup_state):
    """(k) H-61: the hosting panel's backup token, ``LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN``, keeps B's own check,
    ``backup.panel_token``: with it set, usable or not, and neither token of (k), the hosting panel check is ok,
    ``off``. Barrier: B's check reads the token."""
    check_hosting_panel = _h61("check_hosting_panel")
    configuration.set(LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN=token)
    backup = check_panel_token()
    assert (backup.severity, backup.i18n_key) == backup_state, f"Barrier: B's check must read the backup token as {backup_state}: {backup}"

    result = check_hosting_panel()

    _assert_check(result, check_hosting_panel, "ok", "hostingPanel.off", {})
    print_success(f"backup token {backup.severity}: {result.severity} {result.i18n_key}")


def _files(root: Path) -> dict[str, bytes]:
    """(k) Every file under ``root``, by its path below it, with its bytes."""
    return {str(path.relative_to(root)): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


@pytest.mark.parametrize(
    ("wake", "status"),
    [
        pytest.param(None, None, id="neither-set"),
        pytest.param(Token(written=USABLE_WAKE_TOKEN), _in_file(USABLE_STATUS_TOKEN), id="usable-in-the-variable-and-in-a-file"),
        pytest.param(_in_file(SHORT_TOKEN), MISSING_FILE, id="unusable-from-a-file-and-a-file-missing"),
    ],
)
def test_check_hosting_panel_changes_nothing(configuration, wake, status):
    """(k) H-61: the check reads the two variables and the files they name, and leaves everything as it was: no variable
    changed, no file written or removed, nothing in the data directory; the same configuration gives the same result."""
    check_hosting_panel = _h61("check_hosting_panel")
    _set_tokens(configuration, wake, status)
    environment = dict(os.environ)
    files = _files(configuration.tmp_path)

    results = [check_hosting_panel(), check_hosting_panel()]

    assert results[0] == results[1], f"the same configuration gives the same result: {results}"
    assert dict(os.environ) == environment, "check_hosting_panel() changed the environment"
    assert _files(configuration.tmp_path) == files, "check_hosting_panel() wrote or removed a file"
    assert not configuration.data_dir.exists(), f"check_hosting_panel() created files: {list(configuration.data_dir.rglob('*'))}"
    print_success(f"{results[0].severity} {results[0].i18n_key}: unchanged")


#: (k) The instance's catalogues, one per language, from which ``dev.py i18n`` builds the web app's: where the messages of
#: ``instance.checks.*`` live.
INSTANCE_CATALOGUES = REPOSITORY_ROOT / "frontend" / "src" / "lib" / "features" / "instance" / "i18n"
CATALOGUE_LANGUAGES = ("en", "it", "fr", "es")
#: (k) A placeholder of an ICU message: ``{name}``, or the name of ``{name, plural, ...}``; never the ``{#`` of a plural
#: branch.
PLACEHOLDER = re.compile(r"\{\s*([A-Za-z_]\w*)\s*[,}]")
#: (k) The three messages of the check, each with the placeholders its detail fills.
HOSTING_PANEL_MESSAGES: dict[str, set[str]] = {
    f"{I18N_PREFIX}hostingPanel.off": set(),
    f"{I18N_PREFIX}hostingPanel.ok": set(),
    f"{I18N_PREFIX}hostingPanel.unusable": {"variables"},
}
#: (k) The control of the reader: a message every catalogue has, naming exactly the placeholder ``unusable`` names.
KNOWN_MESSAGE = (f"{I18N_PREFIX}secretsSetTwice.found", {"variables"})


def _flattened(catalogue: object, prefix: str = "") -> dict[str, object]:
    """(k) A catalogue as ``{dotted key: message}``, nested objects walked."""
    if not isinstance(catalogue, dict):
        return {prefix: catalogue}
    found: dict[str, object] = {}
    for name, value in catalogue.items():
        found.update(_flattened(value, f"{prefix}.{name}" if prefix else name))
    return found


@pytest.mark.parametrize("language", CATALOGUE_LANGUAGES)
def test_the_hosting_panel_messages_are_in_the_four_catalogues(language):
    """(k) H-61: the three keys of the check are messages of ``frontend/src/lib/features/instance/i18n/<language>.json``:
    ``unusable`` names exactly ``{variables}``, which its detail fills, ``off`` and ``ok`` nothing, as they come without
    a detail; the Security tab renders each with the detail as it comes. Control: the reader finds
    ``secretsSetTwice.found`` there, naming exactly ``{variables}``."""
    path = INSTANCE_CATALOGUES / f"{language}.json"
    assert path.is_file(), f"Precondition: the repository root located from this file, {REPOSITORY_ROOT}, must hold the catalogue {path.relative_to(REPOSITORY_ROOT)}"
    messages = _flattened(json.loads(path.read_text(encoding="utf-8")))
    known_key, known_placeholders = KNOWN_MESSAGE
    known = messages.get(known_key)
    assert isinstance(known, str) and set(PLACEHOLDER.findall(known)) == known_placeholders, f"Control: the reader must find {known_key} naming exactly {sorted(known_placeholders)}: {known!r}"

    problems = []
    for key, placeholders in HOSTING_PANEL_MESSAGES.items():
        message = messages.get(key)
        if not isinstance(message, str) or not message.strip():
            problems.append(f"{key}: no message")
        elif set(PLACEHOLDER.findall(message)) != placeholders:
            problems.append(f"{key}: names {sorted(set(PLACEHOLDER.findall(message)))}, its detail fills {sorted(placeholders)}")

    assert problems == [], f"H-61: {path.relative_to(REPOSITORY_ROOT)} (dev.py i18n add):\n- " + "\n- ".join(problems)
    print_success(f"{language}: the {len(HOSTING_PANEL_MESSAGES)} messages of platform.hosting_panel")
