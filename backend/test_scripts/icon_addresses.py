"""
The icon and avatar addresses in the API's answers, for the tests (lot PV-I3, Privacy). Not a test file.

An answer's JSON never carries the address of an icon on another site: it carries the address the instance serves it at,
``/api/v1/icons/<address>.<signature>``. The signature is the server's: a test process never makes it again, because its
own instance key may be another one. ``stored_icon(answer["icon_url"]) == raw`` is the whole comparison.

``icon_key_of_the_test`` gives the tests that write such JSON in their own process an instance key of their own: without it
the first signature would create ``secrets/instance.key`` in the lane's data directory.
"""

from collections.abc import Iterator

import pytest

from backend.app.services.icons.signing import SERVED_ICON_PREFIX, original_icon_url, signing_key


def is_external(address: object) -> bool:
    """Whether a browser would ask another site for this image: not for nothing, a ``data:`` image or a path of the instance."""
    if not isinstance(address, str) or not address or address[:5].lower() == "data:":
        return False
    return not address.startswith("/") or address.startswith(("//", "/\\"))


def stored_icon(value: object) -> object:
    """What the instance stores for ``value``, an icon or avatar field read from an answer's JSON.

    A served address gives its original; what needs no serving (null, "", ``data:``, a path of the instance) is itself.
    An address the browser would ask another site for, and a served one that hides another served one, give a text that
    says so and equals no address: the comparison with the stored one fails, and shows why.
    """
    if is_external(value):
        return f"<not served by the instance: {value}>"
    if not isinstance(value, str) or not value.startswith(SERVED_ICON_PREFIX):
        return value
    original = original_icon_url(value)
    if original is None or SERVED_ICON_PREFIX in original:
        return f"<served, but its original is not one: {value}>"
    return original


@pytest.fixture
def icon_key_of_the_test(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """An instance key of this test, given by the environment: nothing is written in the data directory, and no key of
    another test stays in memory, nor this one afterwards."""
    monkeypatch.delenv("LIBREFOLIO_INSTANCE_KEY_FILE", raising=False)
    monkeypatch.setenv("LIBREFOLIO_INSTANCE_KEY", "the-instance-key-of-one-test-of-the-icons-0001")
    signing_key.cache_clear()
    yield
    signing_key.cache_clear()
