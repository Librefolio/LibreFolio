"""A build of the guide counts only if it finished: half a site is never taken for a good one.

``dev.py server`` built the guide when ``mkdocs_src/site/index.html`` was missing or older than a page, and ignored how
``mkdocs`` ended. MkDocs empties the folder, then writes ``index.html`` long before the last page: a build that was
killed or that failed left a fresh ``index.html``, so the next start called it good and served half a guide. The image
build looked at the same file.

The contracts held here:

* a build that was killed (``kill -9`` too, while the folder is emptied or while the pages are written) or that failed is
  made again by the next start; one that finished is not, until a page changes;
* a site that something else wrote (``mkdocs build`` typed by hand, a copy) has no proof that it is whole: it is built again;
* what stops the comparison is said, and the guide is built again; a page that goes away meanwhile is not a problem;
* ``mkdocs build`` and ``mkdocs deploy`` leave the same proof, and ``mkdocs clean`` takes it away;
* ``server --build-only`` ends with the failed build's exit code and the command to type; a plain ``server`` starts all the
  same, and says it;
* the image build does not trust half a site either.

PURE: a project under ``tmp_path``, ``mkdocs`` stood in for by a function that writes three pages. The killed builds are
one real child each, which kills itself. No DB, no server, no network, no real ``mkdocs``.
"""

from __future__ import annotations

import argparse
import os
import re
import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

import dev
import scripts.cli_base as cli_base
from backend.app.utils.runtime import version

DEV_PY = Path(dev.__file__)
ANSI = re.compile(r"\x1b\[[0-9;]*m")
FAILED = 77  #: a failed build's exit code, distinctive enough to be recognised
CHILD_TIMEOUT = 60
PAGES = ("index.html", "user/index.html", "zoo/index.html")

#: A child that starts the server's build of the guide on the project argv[2] and is killed at the point argv[3].
KILLED_BUILD = textwrap.dedent("""\
    import importlib.util, os, signal, sys
    from pathlib import Path

    spec = importlib.util.spec_from_file_location("dev_under_test", sys.argv[1])
    dev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dev)
    root, point = Path(sys.argv[2]), sys.argv[3]
    site = root / "mkdocs_src" / "site"

    def mkdocs(args, **kwargs):
        (site / "zoo" / "index.html").unlink(missing_ok=True)
        if point == "emptying":  # index.html is still the one of the build before
            os.kill(os.getpid(), signal.SIGKILL)
        site.mkdir(parents=True, exist_ok=True)
        (site / "index.html").write_text("half")
        os.kill(os.getpid(), signal.SIGKILL)

    dev.PROJECT_ROOT = root
    dev.copy_docs_assets = lambda: None
    dev.run_pipenv = mkdocs
    dev.auto_build_mkdocs()
    """)


class Guide:
    """A project with one page and a stand-in for ``mkdocs``, which counts the builds and ends as it is told."""

    def __init__(self, root: Path):
        self.root = root
        self.site = root / "mkdocs_src" / "site"
        self.page = root / "mkdocs_src" / "docs" / "index.en.md"
        self.page.parent.mkdir(parents=True)
        self.page.write_text("# Guide\n")
        self.exit_code = 0
        self.commands: list[list[str]] = []
        self.published: list[list[str]] = []

    def mkdocs(self, args: list, **_kwargs) -> int:
        self.commands.append(list(args))
        self.write_site()
        return self.exit_code

    def publish(self, arguments: list[str]) -> int:
        """In the place of ``scripts/pages_site.py``: it only notes what it was asked."""
        self.published.append(arguments)
        return 0

    def write_site(self) -> None:
        for page in PAGES:
            (self.site / page).parent.mkdir(parents=True, exist_ok=True)
            (self.site / page).write_text("<!doctype html><title>page</title>")

    def builds(self) -> int:
        """How many builds since the last time this was asked."""
        done, self.commands = len(self.commands), []
        return done


@pytest.fixture
def guide(tmp_path, monkeypatch) -> Guide:
    guide = Guide(tmp_path / "project")
    monkeypatch.setattr(dev, "PROJECT_ROOT", guide.root)
    monkeypatch.setattr(dev, "run_pipenv", guide.mkdocs)
    monkeypatch.setattr(dev, "copy_docs_assets", lambda: None)
    monkeypatch.setattr(dev.pages_site, "main", guide.publish)  # `mkdocs deploy` would replace the site online
    monkeypatch.setattr(dev, "_check_admonition_empty_lines", lambda: None)
    return guide


def printed(capsys) -> str:
    return ANSI.sub("", capsys.readouterr().out)


def test_a_finished_build_is_used_until_a_page_changes(guide):
    assert not dev.auto_build_mkdocs() and guide.builds() == 1, "no site yet"
    assert not dev.auto_build_mkdocs() and guide.builds() == 0, "it finished: used as it is"
    later = time.time() + 60
    os.utime(guide.page, (later, later))
    dev.auto_build_mkdocs()
    assert guide.builds() == 1, "a page is newer"


@pytest.mark.parametrize("before", [pytest.param(False, id="first-build"), pytest.param(True, id="over-a-whole-site")])
@pytest.mark.parametrize("point", ["emptying", "writing"])
def test_a_killed_build_is_made_again(guide, before, point):
    if before:
        dev.auto_build_mkdocs()
        later = time.time() + 60
        os.utime(guide.page, (later, later))
        guide.builds()
    child = subprocess.run([sys.executable, "-c", KILLED_BUILD, str(DEV_PY), str(guide.root), point], stdin=subprocess.DEVNULL, capture_output=True, timeout=CHILD_TIMEOUT, check=False)
    assert child.returncode == -signal.SIGKILL, f"barrier: killed in the middle\n{child.stderr.decode()}"
    os.utime(guide.page, (1, 1))  # no page is newer than what is left: only the missing proof can tell

    dev.auto_build_mkdocs()

    assert guide.builds() == 1, "half a site was taken for a good one"
    dev.auto_build_mkdocs()
    assert guide.builds() == 0


def test_a_failed_build_gives_its_exit_code_and_is_made_again(guide, capsys):
    guide.exit_code = FAILED
    assert dev.auto_build_mkdocs() == FAILED
    guide.builds()
    printed(capsys)

    guide.exit_code = 0
    assert not dev.auto_build_mkdocs() and guide.builds() == 1
    assert "may be incomplete" in printed(capsys)


def test_a_failed_build_over_a_good_one_takes_its_place(guide):
    dev.auto_build_mkdocs()
    later = time.time() + 60
    os.utime(guide.page, (later, later))
    guide.exit_code = FAILED
    dev.auto_build_mkdocs()
    os.utime(guide.page, (1, 1))
    guide.builds()
    dev.auto_build_mkdocs()
    assert guide.builds() == 1


def test_a_site_written_by_something_else_is_built_again(guide):
    dev.auto_build_mkdocs()
    guide.builds()
    later = time.time() + 60
    guide.write_site()  # mkdocs build typed by hand: it may have been stopped halfway
    os.utime(guide.site / "index.html", (later, later))
    dev.auto_build_mkdocs()
    assert guide.builds() == 1


def test_a_page_that_goes_away_meanwhile_is_no_reason_to_build(guide):
    dev.auto_build_mkdocs()
    guide.builds()
    (guide.page.parent / ".#index.en.md").symlink_to("nowhere")  # an editor's lock, or a page deleted during the comparison
    dev.auto_build_mkdocs()
    assert guide.builds() == 0


def test_what_stops_the_comparison_is_said_and_the_guide_is_built(guide, capsys):
    dev.auto_build_mkdocs()
    guide.builds()
    printed(capsys)
    (guide.page.parent / "loop.md").symlink_to("loop.md")
    dev.auto_build_mkdocs()
    assert guide.builds() == 1
    assert "loop.md" in printed(capsys)


@pytest.mark.parametrize("command", ["cmd_mkdocs_build", "cmd_mkdocs_deploy"])
def test_the_commands_that_write_the_site_leave_the_same_proof(guide, command):
    assert getattr(dev, command)(argparse.Namespace()) == 0
    guide.builds()
    dev.auto_build_mkdocs()
    assert guide.builds() == 0, "it finished: a server uses it"

    guide.exit_code = FAILED
    assert getattr(dev, command)(argparse.Namespace()) == FAILED
    guide.builds()
    guide.exit_code = 0
    dev.auto_build_mkdocs()
    assert guide.builds() == 1, "it failed: a server builds again"
    assert guide.published == ([["guide"]] if command == "cmd_mkdocs_deploy" else []), "only a guide that was built is published"


def test_a_removed_site_leaves_no_proof(guide):
    dev.auto_build_mkdocs()
    assert cli_base.docs_site_is_whole(guide.root)
    dev.cmd_mkdocs_clean(argparse.Namespace())
    assert not cli_base.docs_site_is_whole(guide.root)
    assert [path.name for path in (guide.root / "mkdocs_src").iterdir()] == ["docs"], "nothing of the build stays"


def test_the_proof_is_neither_published_nor_committed(guide):
    dev.auto_build_mkdocs()
    written = {path.relative_to(guide.site).as_posix() for path in guide.site.rglob("*") if path.is_file()}
    assert written == set(PAGES), "the site is copied into the image and published: the proof stays out of it"
    (mark,) = [path for path in (guide.root / "mkdocs_src").iterdir() if path.is_file()]
    ignored = subprocess.run(["git", "check-ignore", "-q", f"mkdocs_src/{mark.name}"], cwd=DEV_PY.parent, check=False)
    assert ignored.returncode == 0, f"{mark.name} must be in .gitignore"


# ---------------------------------------------------------------------------
# dev.py server
# ---------------------------------------------------------------------------


@pytest.fixture
def server(guide, monkeypatch):
    """``dev.cmd_server`` on the fake project; ``server(**options)`` gives what it returned and whether it launched."""
    launched: list[list] = []
    for name in ("configure_server_runtime", "configure_test_runtime"):
        monkeypatch.setattr(dev, name, lambda port=None, data_dir=None, lane_settings=None: (port, guide.root / "data"))
    monkeypatch.setattr(dev, "get_database_path", lambda test_mode=False: "none.db")
    monkeypatch.setattr(dev, "get_data_dir", lambda test_mode=False: guide.root / "data")
    monkeypatch.setattr(dev, "get_server_host", lambda: "127.0.0.1")
    monkeypatch.setattr(dev, "auto_build_frontend", lambda debug=False: None)
    monkeypatch.setattr(dev, "update_js_cache", lambda *_args, **_kwargs: 0)
    monkeypatch.setattr(dev, "check_port_in_use", lambda port: [])
    monkeypatch.setattr(dev, "run_server_live", lambda cmd, **_kwargs: launched.append(cmd) or 0)

    def start(**options):
        return dev.cmd_server(argparse.Namespace(port=6139, **options)), bool(launched)

    return start


RETRY = re.compile(r"^👉 .*:\n\s+\./dev\.py mkdocs build$", re.MULTILINE)


def test_build_only_ends_with_the_failed_build_s_code(guide, server, capsys):
    guide.exit_code = FAILED
    assert server(test=True, build_only=True) == (FAILED, False)
    out = printed(capsys)
    assert re.search(rf"^❌ .*documentation.*exit {FAILED}", out, re.MULTILINE), out
    assert RETRY.search(out), out
    assert "✅" not in out, out


@pytest.mark.parametrize("options", [pytest.param({}, id="server"), pytest.param({"test": True}, id="test-server")])
def test_a_server_starts_without_a_whole_guide_and_says_it(guide, server, capsys, options):
    guide.exit_code = FAILED
    assert server(**options) == (0, True)
    out = printed(capsys)
    warning = re.search(r"^⚠️  .*documentation", out, re.MULTILINE)
    assert warning and warning.start() > out.index("User Doc:"), f"after the addresses, where it is not buried:\n{out}"
    assert RETRY.search(out), out


def test_a_server_with_a_whole_guide_says_nothing_of_it(guide, server, capsys):
    assert server() == (0, True)
    out = printed(capsys)
    assert "👉" not in out and "mkdocs build" not in out, out


# ---------------------------------------------------------------------------
# dev.py docker build
# ---------------------------------------------------------------------------


@pytest.fixture
def image_assets(guide, monkeypatch):
    """The steps of the image build but the guide's, stood in for."""
    monkeypatch.setattr(dev, "update_js_cache", lambda *_args, **_kwargs: 0)
    monkeypatch.setattr(dev, "_docker_ensure_frontend_built", lambda *_args: 0)
    monkeypatch.setattr(dev.subprocess, "run", lambda cmd, **_kwargs: subprocess.CompletedProcess(cmd, 0, stdout="", stderr=""))

    def fixed_version():
        return "0.0.0"

    fixed_version.cache_clear = lambda: None
    monkeypatch.setattr(version, "get_git_version", fixed_version)
    return dev._docker_ensure_assets_built


def test_the_image_never_carries_half_a_guide(guide, image_assets, capsys):
    guide.write_site()  # what a killed build leaves
    guide.exit_code = FAILED
    assert image_assets() == FAILED, "no image without a whole guide"
    assert RETRY.search(printed(capsys))
    guide.exit_code = 0
    guide.builds()
    assert image_assets() == 0 and guide.builds() == 1
    assert image_assets() == 0 and guide.builds() == 0
