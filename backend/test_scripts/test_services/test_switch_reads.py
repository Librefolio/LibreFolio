"""
Test: one rule for an on/off switch (DF-7, DEC-8.2, H-6 of the D0 duplicates).

A switch — an environment variable or a stored global setting that turns something on or off — is on for ``1``,
``true``, ``on`` or ``yes``, in any case, spaces around ignored; anything else is off. Before, five sites read their
switch with four different rules: ``" true"`` was off in ``config/accounts.py`` and on in ``config/plugins.py``, ``on``
was off for the test mode and on for a global setting, and ``1`` was off for the scheduler. Each site is driven here
through its own public function, so a site that keeps a rule of its own fails here.

Pure: environment variables through ``monkeypatch``, the scheduler's settings through a fake reader. No database, no
server.
"""

import pytest

from backend.app.config import is_test_mode
from backend.app.config.accounts import donation_popup_disabled, whats_new_disabled
from backend.app.config.plugins import web_link_finder_enabled
from backend.app.services.accounts.global_settings_service import _convert_value
from backend.app.services.platform.scheduler import settings as scheduler_settings
from backend.app.utils.switch import switch_on
from backend.test_scripts.test_utils import print_success

ON = ["1", "true", "TRUE", "True", "on", "On", "yes", "YES", " true", "true ", "  on\t", "\n1\n"]
OFF = ["", "   ", "0", "false", "off", "no", "2", "enabled", "tru", "y", "t", "1.0", "true!"]


@pytest.mark.parametrize("value", ON)
def test_switch_on_for_the_four_words_in_any_case_and_spaces(value):
    assert switch_on(value) is True
    print_success(f"switch_on({value!r}) is True")


@pytest.mark.parametrize("value", OFF)
def test_switch_off_for_anything_else(value):
    assert switch_on(value) is False
    print_success(f"switch_on({value!r}) is False")


@pytest.mark.parametrize(("value", "expected"), [(None, False), (True, True), (False, False), (1, True), (0, False)])
def test_switch_reads_a_value_already_typed(value, expected):
    """A setting may arrive already converted (a bool, a number) or missing (None)."""
    assert switch_on(value) is expected
    print_success(f"switch_on({value!r}) is {expected}")


ENV_SWITCHES = [
    pytest.param("LIBREFOLIO_DISABLE_DONATION_POPUP", donation_popup_disabled, id="donation-popup"),
    pytest.param("LIBREFOLIO_DISABLE_WHATS_NEW", whats_new_disabled, id="whats-new"),
    pytest.param("LIBREFOLIO_TEST_MODE", is_test_mode, id="test-mode"),
    pytest.param("LIBREFOLIO_WEB_LINK_FINDER_ENABLED", web_link_finder_enabled, id="link-finder"),
]


@pytest.mark.parametrize(("name", "read"), ENV_SWITCHES)
@pytest.mark.parametrize("value", ON)
def test_every_environment_switch_is_on_by_the_one_rule(monkeypatch, name, read, value):
    monkeypatch.setenv(name, value)
    assert read() is True, f"{name}={value!r} must be on"
    print_success(f"{name}={value!r}: on")


@pytest.mark.parametrize(("name", "read"), ENV_SWITCHES)
@pytest.mark.parametrize("value", OFF)
def test_every_environment_switch_is_off_by_the_one_rule(monkeypatch, name, read, value):
    monkeypatch.setenv(name, value)
    assert read() is False, f"{name}={value!r} must be off"
    print_success(f"{name}={value!r}: off")


@pytest.mark.parametrize(
    ("name", "read", "expected"),
    [
        pytest.param("LIBREFOLIO_DISABLE_DONATION_POPUP", donation_popup_disabled, False, id="donation-popup"),
        pytest.param("LIBREFOLIO_DISABLE_WHATS_NEW", whats_new_disabled, False, id="whats-new"),
        pytest.param("LIBREFOLIO_TEST_MODE", is_test_mode, False, id="test-mode"),
        pytest.param("LIBREFOLIO_WEB_LINK_FINDER_ENABLED", web_link_finder_enabled, True, id="link-finder-unset-is-on"),
    ],
)
def test_an_unset_switch_keeps_its_default(monkeypatch, name, read, expected):
    monkeypatch.delenv(name, raising=False)
    assert read() is expected
    print_success(f"{name} unset: {'on' if expected else 'off'}")


@pytest.mark.parametrize("value", ON)
def test_a_bool_global_setting_is_on_by_the_one_rule(value):
    assert _convert_value(value, "bool") is True
    print_success(f"global setting bool {value!r}: on")


@pytest.mark.parametrize("value", [*OFF, None])
def test_a_bool_global_setting_is_off_by_the_one_rule(value):
    assert _convert_value(value, "bool") is False
    print_success(f"global setting bool {value!r}: off")


class _NoSession:
    """Stands for the scheduler's own session: the fake reader below never touches it."""

    def __init__(self, *_args, **_kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc):
        return False


@pytest.mark.asyncio
@pytest.mark.parametrize(("stored", "expected"), [*[(v, True) for v in ON], *[(v, False) for v in OFF], (True, True), (False, False), (None, False)])
async def test_the_scheduler_switch_is_read_by_the_one_rule(monkeypatch, stored, expected):
    """``scheduler_enabled`` as stored, whether the reader gives it typed or as text."""
    enabled_key = scheduler_settings.SETTINGS_REGISTRY.global_.SCHEDULER_ENABLED.key

    async def fake_value(_session, key, *_args, **_kwargs):
        return stored if key == enabled_key else None

    monkeypatch.setattr(scheduler_settings, "get_async_engine", lambda: None)
    monkeypatch.setattr(scheduler_settings, "AsyncSession", _NoSession)
    monkeypatch.setattr(scheduler_settings, "get_setting_value", fake_value)

    loaded = await scheduler_settings.load_scheduler_settings()

    assert loaded.scheduler_enabled is expected
    print_success(f"scheduler_enabled stored as {stored!r}: {'on' if expected else 'off'}")
