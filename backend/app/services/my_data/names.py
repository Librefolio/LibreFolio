"""Names for the folders and files of the ZIP: safe on every system, one of a kind, still readable.

A broker, an asset or an uploaded file is named by a person: the name may hold a path (``../x``), a character or a word
Windows refuses (``CON``, ``a:b``), or be the same as another one but for its capitals. Extracted as written, such a name
would leave the folder, fail, or overwrite its twin.
"""

from __future__ import annotations

import unicodedata

#: The longest name, in UTF-8 bytes: file systems stop at 255, and Windows at 260 characters for the whole path.
MAX_NAME_BYTES = 100
#: The longest text after the last dot still taken for an extension, dot included.
_MAX_EXTENSION = 12
#: What Windows refuses in a name, the two separators included.
_FORBIDDEN = frozenset('<>:"/\\|?*')
#: The names Windows keeps for its devices, with any extension: ``CON.txt`` is ``CON``.
_DEVICES = frozenset({"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$", *(f"{port}{number}" for port in ("COM", "LPT") for number in "0123456789¹²³")})
#: Characters that turn the direction of the text: ``cod.gpj`` could be shown as ``cod.jpg``.
_BIDI = frozenset("\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")


def _cut(text: str, limit: int) -> str:
    """``text`` within ``limit`` UTF-8 bytes, no character cut in half."""
    return text.encode("utf-8")[: max(limit, 0)].decode("utf-8", errors="ignore")


def _split(name: str) -> tuple[str, str]:
    """``name`` as its stem and its extension (dot included), an empty one when what follows the last dot is no extension."""
    stem, dot, extension = name.rpartition(".")
    if not dot or not stem or not extension or len(extension) >= _MAX_EXTENSION or not extension.isalnum():
        return name, ""
    return stem, dot + extension


def safe_name(name: str, fallback: str) -> str:
    """``name`` as one path component any system accepts; ``fallback`` when nothing of it is left.

    A separator or a character Windows refuses becomes ``_``; control and direction characters go; spaces and dots at the
    ends go, so ``..`` is empty; a device name takes a ``_`` in front. The extension survives the cut of a long name.
    """
    kept = "".join("_" if char in _FORBIDDEN else char for char in unicodedata.normalize("NFC", name) if char not in _BIDI and unicodedata.category(char) not in ("Cc", "Cs", "Zl", "Zp"))
    text = kept.strip().strip(".").strip() if not kept.strip().startswith(".") else "_" + kept.strip().lstrip(".").rstrip(". ")
    if not text.strip("_. "):
        text = fallback
    if text.split(".", 1)[0].strip().upper() in _DEVICES:
        text = "_" + text
    stem, extension = _split(text)
    return _cut(stem, MAX_NAME_BYTES - len(extension.encode("utf-8"))).rstrip(". ") + extension


class NameBook:
    """The names already given in one folder. Two names that differ only in capitals are one, as on Windows and macOS."""

    def __init__(self) -> None:
        self._taken: set[str] = set()

    def take(self, name: str, unique: object, fallback: str = "item") -> str:
        """A safe name for ``name``, not given before here; the second of two equal ones carries ``unique`` (its id)."""
        wanted = safe_name(name, fallback)
        stem, extension = _split(wanted)
        given, attempt = wanted, 0
        while given.casefold() in self._taken:
            attempt += 1
            mark = f" ({unique})" if attempt == 1 else f" ({unique}-{attempt})"
            given = _cut(stem, MAX_NAME_BYTES - len((mark + extension).encode("utf-8"))).rstrip(". ") + mark + extension
        self._taken.add(given.casefold())
        return given
