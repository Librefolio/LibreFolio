"""The plain lines an operator reads last when the database cannot be upgraded.

A failed upgrade prints a long traceback, and the sentence that says what to do is at its end, inside it. The report
repeats it in plain lines, printed when the process ends, so after the traceback and after the server's own closing
lines: LibreFolio did not start, why, what to type, and the page of the guide.

A migration refuses with a ``RuntimeError`` whose message is written for the operator: the report gives it whole, and
repeats on a line of its own each command the message writes in backquotes. Any other failure gets its first line only,
and no command. Nothing is added that the message does not say.

``backend/alembic/env.py`` makes the report for the ``alembic`` command line; ``database_bootstrap`` restates it for the
server's start, which runs that command line as a process of its own.
"""

from __future__ import annotations

import atexit
import re
import sys
import textwrap
from collections.abc import Sequence

GUIDE_URL = "https://librefolio.github.io/LibreFolio/admin/cli_tools/database/"
NOT_STARTED = "LibreFolio did not start: its database could not be upgraded."
NOT_UPGRADED = "LibreFolio could not upgrade its database."

_RULE = "=" * 78
_WIDTH = len(_RULE)


def _wrap(text: str) -> list[str]:
    return textwrap.wrap(text, width=_WIDTH, break_long_words=False, break_on_hyphens=False)


def refusal_body(message: str) -> list[str]:
    """What a migration's refusal says, and each command it writes in backquotes on a line of its own."""
    body = _wrap(message)
    commands = re.findall(r"`([^`]+)`", message)
    if commands:
        body += ["", "To type:", *(f"    {command}" for command in commands)]
    return body


def failure_body(reason: str) -> list[str]:
    """A failure that is no refusal: its first line, and no remedy."""
    first = next((line.strip() for line in reason.splitlines() if line.strip()), "unknown")
    return [*_wrap(f"Reason: {first}"), "The full error is above."]


def body_of(error: BaseException) -> list[str]:
    """The body for an exception a migration stopped on."""
    if isinstance(error, RuntimeError):
        return refusal_body(str(error))
    first = next((line.strip() for line in str(error).splitlines() if line.strip()), "")
    return failure_body(f"{type(error).__name__}: {first}")


def compose(headline: str, body: Sequence[str]) -> str:
    """The report: the headline, the body and the guide's page, between two rules."""
    return "\n".join([_RULE, headline, "", *body, "", f"Guide: {GUIDE_URL}", _RULE])


def split_report(output: str) -> tuple[str, list[str] | None]:
    """``output`` without the report it ends with, and that report's body; ``(output, None)`` when it ends with none."""
    lines = output.rstrip().splitlines()
    rules = [index for index, line in enumerate(lines) if line == _RULE]
    if len(rules) < 2 or rules[-1] != len(lines) - 1:
        return output, None
    # Between the rules: the headline, a blank line, the body, a blank line, the guide's page.
    return "\n".join(lines[: rules[-2]]) + "\n", lines[rules[-2] + 3 : rules[-1] - 2]


def _write(report: str) -> None:
    sys.stdout.flush()  # what was printed before stays before, when both streams go to one place
    print(report, file=sys.stderr, flush=True)


def print_when_the_process_ends(report: str) -> None:
    """Print ``report`` at the interpreter's exit: after whatever the failure still makes others print."""
    atexit.register(_write, report)
