"""How the commands write (skill ``cli-output``): the colours, the marks, and the shape of a message.

(a) Colours only on a terminal: none in a file or a pipe, none with ``NO_COLOR`` set, on the stream the text really goes to.
(b) Progress is not success: ``dev.py`` and its commands write no green line for work that has just begun, and no message
    repeats the emoji its helper adds.
(c) ``check_server_running``: what did not happen comes first, and nobody is told to kill a process.

``assert_shape`` is the shape itself, for the tests of the commands: this module and its neighbours call it. PURE: no
database, no server; one child process, ``dev.py info version``.
"""

import io
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import cli_base
from scripts.cli_base import Colors

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MARKS = ("✅", "⚠️", "❌", "ℹ️", "⏳", "👉")
#: The colour codes, and any other escape sequence of a terminal.
ESCAPE = re.compile(r"\x1b\[")


def last_message(out: str) -> list[str]:
    """The lines of the last message of ``out``: from the last line that says how it went, to the end."""
    lines = out.rstrip().splitlines()
    return lines[max(at for at, line in enumerate(lines) if line.startswith(MARKS[:-1])) :]


def assert_shape(lines: list[str]) -> None:
    """The rules a program can check: the outcome first, on one line without a final stop; lines under 110 characters, but
    a command or a path, alone on theirs; what to do last, after 👉, a blank line above it."""
    assert lines[0].startswith(MARKS[:-1]) and not lines[0].endswith("."), lines[0]
    for line in lines:
        assert len(line) <= 110 or line.startswith("      "), f"{len(line)} characters: {line}"
        assert "./dev.py" not in line or line.startswith("      ./dev.py"), f"a command inside a sentence: {line}"
        assert "<" not in line, f"a name to fill in by hand: {line}"
    todo = [at for at, line in enumerate(lines) if line.startswith("👉")]
    if todo:
        assert lines[todo[0] - 1] == "", f"a blank line above what to do: {lines}"
        assert not any(line.startswith(MARKS[:-1]) for line in lines[todo[0] :]), f"what to do comes last: {lines}"


# =============================================================================
# (a) Colours
# =============================================================================


class Stream(io.StringIO):
    """A text stream that is, or is not, a terminal."""

    def __init__(self, terminal: bool) -> None:
        super().__init__()
        self.terminal = terminal

    def isatty(self) -> bool:
        return self.terminal


@pytest.mark.parametrize(
    ("terminal", "no_color", "coloured"),
    [
        pytest.param(True, None, True, id="terminal"),
        pytest.param(True, "", True, id="terminal-empty-variable"),
        pytest.param(True, "1", False, id="terminal-no-color"),
        pytest.param(False, None, False, id="file-or-pipe"),
    ],
)
def test_colours_only_on_a_terminal(monkeypatch, terminal, no_color, coloured):
    monkeypatch.delenv("NO_COLOR", raising=False)
    if no_color is not None:
        monkeypatch.setenv("NO_COLOR", no_color)
    out = Stream(terminal)
    monkeypatch.setattr(sys, "stdout", out)
    cli_base.print_success("done")
    cli_base.print_warning("careful")
    cli_base.print_error("failed")
    cli_base.print_info("known")
    print(f"{Colors.CYAN}plain{Colors.NC}" + Colors.bold("bold"))
    written = out.getvalue()
    assert bool(ESCAPE.search(written)) == coloured, repr(written)
    assert re.sub(r"\x1b\[[0-9;]*m", "", written) == "✅ done\n⚠️  careful\n❌ failed\nℹ️  known\nplainbold\n"


@pytest.mark.parametrize("coloured", [True, False])
def test_the_text_for_people_follows_the_stream_it_goes_to(monkeypatch, coloured):
    """With ``--json`` the text goes to standard error: a file there gets no code, whatever standard output is."""
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr(sys, "stdout", Stream(not coloured))
    monkeypatch.setattr(sys, "stderr", Stream(coloured))
    with cli_base.text_to_stderr():
        cli_base.print_success("done")
    assert bool(ESCAPE.search(sys.stderr.getvalue())) == coloured, repr(sys.stderr.getvalue())


def test_a_command_writes_no_colour_into_a_pipe():
    environment = {name: value for name, value in os.environ.items() if name != "NO_COLOR"}
    done = subprocess.run([sys.executable, "dev.py", "info", "version"], cwd=PROJECT_ROOT, env=environment, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0 and done.stdout.strip() and not ESCAPE.search(done.stdout), repr(done.stdout)


# =============================================================================
# (b) Marks
# =============================================================================


COMMANDS = [PROJECT_ROOT / "dev.py", *sorted((PROJECT_ROOT / "scripts").glob("*.py")), *sorted((PROJECT_ROOT / "scripts" / "test_runner").glob("*.py"))]


def lines_like(pattern: str) -> list[str]:
    return [f"{path.name}:{number}: {line.strip()}" for path in COMMANDS for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if re.search(pattern, line)]


def test_no_message_repeats_the_emoji_of_its_helper():
    found = lines_like(r"print_(success|warning|error|info|progress)\(.*[✅❌⚠ℹ⏳]")
    assert found == [], "\n".join(found)


def test_work_just_begun_is_not_green():
    found = lines_like(r"Colors\.(success|GREEN).*(\.\.\.|\b(Start|Check|Creat|Upgrad|Downgrad|Serv)ing\b)")
    assert found == [], "\n".join(found)


def test_progress_is_said_at_once_and_without_a_colour(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    out = Stream(True)
    flushed: list[str] = []
    monkeypatch.setattr(out, "flush", lambda: flushed.append(out.getvalue()))
    monkeypatch.setattr(sys, "stdout", out)
    cli_base.print_progress("Building the site...")
    assert out.getvalue() == "⏳ Building the site...\n" and flushed, "before what the work itself writes"


# =============================================================================
# (c) A server that runs
# =============================================================================


def test_a_running_server_is_said_first_and_nobody_is_told_to_kill_it(monkeypatch, capsys):
    monkeypatch.setattr(cli_base, "is_port_in_use", lambda port: port == 6199)
    assert cli_base.check_server_running("applying migrations", port=6199) is False
    out = capsys.readouterr().out
    lines = out.strip().splitlines()
    assert lines[0].startswith("❌ Nothing done") and "6199" in lines[0], out
    assert "Applying migrations" in out and "kill" not in out, out
    assert_shape(lines)
    assert lines[-1].startswith("👉"), out


def test_no_server_says_nothing(monkeypatch, capsys):
    monkeypatch.setattr(cli_base, "is_port_in_use", lambda _port: False)
    assert cli_base.check_server_running("applying migrations", port=6199) is True
    assert capsys.readouterr().out == ""
