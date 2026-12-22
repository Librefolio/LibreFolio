"""The ``README.md`` of the ZIP, in the user's language: what is in it, and how to import each file back.

One Markdown template per language in ``templates/``, with ``$username`` and ``$date``. Its links go to the public guide:
the reader may have no instance at hand any more.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from string import Template

_TEMPLATES = Path(__file__).parent / "templates"
DEFAULT_LANGUAGE = "en"
LANGUAGES = ("en", "it", "fr", "es")


def readme_text(language: str, username: str, day: date) -> str:
    """The README in ``language``, in English for a language without a template."""
    chosen = language if language in LANGUAGES else DEFAULT_LANGUAGE
    template = Template((_TEMPLATES / f"{chosen}.md").read_text(encoding="utf-8"))
    return template.substitute(username=username, date=day.isoformat())
