"""What kind of image some bytes are, read from the bytes alone (lot PV-I1): the site's ``Content-Type`` never counts.

The type found here is the one the instance serves the icon with, together with ``nosniff``: a page or a script sent as
an image has none, and is not an icon. An SVG is text a browser can run when it is opened as a page, so it is accepted
only in its plain form: UTF-8, root ``<svg``, no ``DOCTYPE`` and no entity. Nothing is parsed as XML, and every search is
linear in the size of the file.
"""

from __future__ import annotations

import re
import struct

_XML_SPACE = " \t\r\n"
_XML_DECLARATION = re.compile(r"<\?xml[ \t\r\n][^<>]*\?>")
_DECLARED_ENCODING = re.compile(r"""encoding[ \t\r\n]*=[ \t\r\n]*["']([^"']*)["']""")
_SVG_ROOT = re.compile(r"<svg[ \t\r\n/>]")
#: The encodings whose text is what a UTF-8 reader sees: another one could hide a ``DOCTYPE`` from the search.
_PLAIN_ENCODINGS = frozenset({"utf-8", "utf8", "us-ascii", "ascii"})

_ICO_HEADER = struct.Struct("<HHH")
_ICO_ENTRY = struct.Struct("<BBBBHHII")


def image_type(body: bytes) -> str | None:
    """The media type of ``body``: PNG, JPEG, GIF, WebP, ICO or SVG; None for anything else."""
    if body.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if body.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if body.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if body.startswith(b"RIFF") and body[8:12] == b"WEBP":
        return "image/webp"
    if _is_ico(body):
        return "image/x-icon"
    if _is_plain_svg(body):
        return "image/svg+xml"
    return None


def _is_ico(body: bytes) -> bool:
    """An ICO's signature is four common bytes: its first image must also start inside the file, after the directory."""
    if len(body) < _ICO_HEADER.size + _ICO_ENTRY.size:
        return False
    reserved, kind, count = _ICO_HEADER.unpack_from(body)
    if reserved != 0 or kind != 1 or count == 0:
        return False
    offset = _ICO_ENTRY.unpack_from(body, _ICO_HEADER.size)[-1]
    return _ICO_HEADER.size + count * _ICO_ENTRY.size <= offset < len(body)


def _is_plain_svg(body: bytes) -> bool:
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        return False
    lowered = text.lower()
    if "\x00" in text or "<!doctype" in lowered or "<!entity" in lowered:
        return False
    position = _after_prolog(text)
    return position is not None and _SVG_ROOT.match(text, position) is not None


def _after_prolog(text: str) -> int | None:
    """Where the root element starts, after an XML declaration and comments; None when the prolog is not plain."""
    position = _skip_space(text, 0)
    declaration = _XML_DECLARATION.match(text, position)
    if declaration is not None:
        encoding = _DECLARED_ENCODING.search(declaration.group())
        if encoding is not None and encoding.group(1).lower() not in _PLAIN_ENCODINGS:
            return None
        position = _skip_space(text, declaration.end())
    while text.startswith("<!--", position):
        end = text.find("-->", position + 4)
        if end < 0:
            return None
        position = _skip_space(text, end + 3)
    return position


def _skip_space(text: str, position: int) -> int:
    while position < len(text) and text[position] in _XML_SPACE:
        position += 1
    return position
