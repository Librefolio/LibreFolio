"""One rule for an on/off switch: an environment variable or a stored setting that turns something on or off.

On for ``1``, ``true``, ``on`` or ``yes``, in any case, spaces around ignored; off for anything else, the empty value
and ``None`` included (DF-7, DEC-8.2). A value already typed reads as itself: ``True`` is on, ``1`` is on.
"""

_ON_WORDS = frozenset({"1", "true", "on", "yes"})


def switch_on(value: object) -> bool:
    """Whether ``value`` turns a switch on: ``1``, ``true``, ``on`` or ``yes``, in any case, spaces around ignored."""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _ON_WORDS
