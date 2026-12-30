"""``scripts/pages_site.py``: the one program that writes ``gh-pages``, where the guide and the demo live together.

Each command replaces its own part and keeps the other; the branch is one commit without a past, with ``.nojekyll`` at its
root. The program is run as GitHub runs it: a copy inside a checkout, by a bare interpreter with no installed package.

PURE: every repository is made here, under ``tmp_path``. Git may use the ``file`` protocol alone
(``GIT_ALLOW_PROTOCOL``), so nothing can reach a network even if an address were wrong:
``test_git_itself_refuses_a_remote_repository_in_every_backend_test``. No DB, no server.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from scripts import pages_site

PROJECT_ROOT = Path(__file__).resolve().parents[3]
PROGRAM = Path("scripts/pages_site.py")
VERSION = "v1.5.0"
CLOUD = "https://cloud.example.com/"

SITE = "https://librefolio.github.io/LibreFolio/"
GUIDE = {"index.html": "the guide", "404.html": "not found", "it/index.html": "la guida", "assets/_x.js": "code", "logo.png": "logo"}
DEMO = {
    ".nojekyll": "",
    "index.html": "the demo",
    "dashboard.html": "the demo",
    "_app/immutable/a.js": "the app",
    "demo/manifest.js": "manifest",
    "demo/recording.json": json.dumps({"versions": [VERSION], "missing": []}),
    "demo/links.json": "{}",
    "demo/answers/1.json": "answer",
}
DEMO_ONLINE = {f"demo/{name}": text for name, text in DEMO.items()}

# Before the real push, and only for the program: someone else publishes. $OTHERS holds how many more times.
RACING_GIT = """#!/bin/bash
for word in "$@"; do
  if [ "$word" = push ] && [ -s "$OTHERS" ]; then
    left=$(cat "$OTHERS"); if [ "$left" -gt 1 ]; then echo $((left - 1)) > "$OTHERS"; else : > "$OTHERS"; fi
    (unset OTHERS; PATH="$REAL_PATH" bash "$OTHER_PUBLISHES") >/dev/null 2>&1 || exit 97
  fi
done
exec "$REAL_GIT" "$@"
"""


def write(folder: Path, files: dict[str, str]) -> None:
    shutil.rmtree(folder, ignore_errors=True)
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")


class Pages:
    """A bare repository in the place of GitHub's, and a checkout of the app with its two built sites."""

    def __init__(self, tmp: Path):
        self.tmp, self.origin, self.checkout = tmp, tmp / "origin.git", tmp / "checkout"
        self.env = {"PATH": os.environ["PATH"], "HOME": str(tmp), "TMPDIR": str(tmp), "GIT_CONFIG_NOSYSTEM": "1", "GIT_ALLOW_PROTOCOL": "file", "LC_ALL": "C.UTF-8"}
        self.git("init", "--quiet", "--bare", "--initial-branch=main", str(self.origin), cwd=tmp)
        # What GitHub answers too: a clone may ask for the lists of the files alone.
        self.git("config", "uploadpack.allowFilter", "true", cwd=self.origin)
        self.git("init", "--quiet", "--initial-branch=main", str(self.checkout), cwd=tmp)
        for name, value in {"user.name": "Pages Test", "user.email": "pages-test@example.invalid", "commit.gpgsign": "false"}.items():
            self.git("config", name, value)
        self.git("remote", "add", "origin", self.origin.as_uri())
        (self.checkout / "scripts").mkdir()
        shutil.copy(PROJECT_ROOT / PROGRAM, self.checkout / PROGRAM)
        (self.checkout / "README.md").write_text(f"![the logo]({SITE}logo.png) [the guide]({SITE}user/)", encoding="utf-8")
        (self.checkout / ".gitignore").write_text("mkdocs_src/site/\nfrontend/demo-site/\n", encoding="utf-8")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "The app")
        self.git("tag", "v1.5.0")
        self.git("push", "--quiet", "origin", "main")
        self.guide(GUIDE)
        self.demo(DEMO)

    def git(self, *args: str, cwd: Path | None = None) -> str:
        done = subprocess.run(["git", *args], cwd=cwd or self.checkout, env=self.env, capture_output=True, encoding="utf-8", timeout=30, check=False)
        assert done.returncode == 0, f"git {' '.join(args)}: {done.stderr}"
        return done.stdout.strip()

    def guide(self, files: dict[str, str]) -> None:
        write(self.checkout / "mkdocs_src/site", files)

    def demo(self, files: dict[str, str]) -> None:
        write(self.checkout / "frontend/demo-site", files)

    def run(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        """The program as the job runs it: nothing installed (-S), nothing taken from the shell (-I)."""
        return subprocess.run([sys.executable, "-I", "-S", str(PROGRAM), *args], cwd=self.checkout, env=self.env | env, capture_output=True, encoding="utf-8", timeout=60, check=False)

    def publish(self, *args: str, **env: str) -> str:
        done = self.run(*args, **env)
        assert done.returncode == 0, done.stdout + done.stderr
        return done.stdout

    def publish_both(self) -> None:
        self.publish("guide")
        self.publish("demo", "--version", VERSION)

    def refused(self, *args: str, **env: str) -> str:
        """The program's reason, after checking that it published nothing."""
        before = self.refs()
        done = self.run(*args, **env)
        assert done.returncode == 1, done.stdout + done.stderr
        assert self.refs() == before
        assert "Traceback" not in done.stderr
        assert done.stderr.count("❌ Nothing was published") == 1, done.stderr
        return done.stderr

    def refs(self) -> str:
        return self.git("for-each-ref", cwd=self.origin)

    def online(self) -> dict[str, str]:
        """Each file of the branch with its text."""
        names = self.git("ls-tree", "-r", "-z", "--name-only", "gh-pages", cwd=self.origin).split("\0")
        return {name: self.git("cat-file", "blob", f"gh-pages:{name}", cwd=self.origin) for name in names if name}

    def objects(self) -> dict[str, str]:
        """Each file of the branch with its identifier."""
        lines = self.git("ls-tree", "-r", "-z", "gh-pages", cwd=self.origin).split("\0")
        return {line.partition("\t")[2]: line.split()[2] for line in lines if line}

    def commits(self) -> int:
        return int(self.git("rev-list", "--count", "gh-pages", cwd=self.origin))

    def local_state(self) -> tuple:
        """What belongs to whoever works in the checkout. The copies of the remote's branches (refs/remotes) are git's own."""
        ours = [line for line in self.git("for-each-ref").splitlines() if "refs/remotes/" not in line]
        index = (self.checkout / ".git/index").read_bytes()
        return ours, self.git("symbolic-ref", "HEAD"), self.git("status", "--porcelain", "--ignored"), index, self.git("rev-parse", "--is-shallow-repository"), self.git("config", "--local", "--list")

    def with_a_past(self, times: int) -> dict[str, str]:
        """More commits on the branch, as other programs leave it, and what is online after them."""
        tip = self.git("rev-parse", "gh-pages", cwd=self.origin)
        self.git("fetch", "--quiet", "origin", "gh-pages")
        for time in range(times):
            tip = self.git("commit-tree", f"{tip}^{{tree}}", "-p", tip, "-m", f"version {time}")
        self.git("push", "--quiet", "origin", f"{tip}:refs/heads/gh-pages")
        return self.online()

    def links_by_hand(self, text: str) -> None:
        """Someone writes this in the demo's links.json online, without the program."""
        hand = self.tmp / "hand"
        self.git("clone", "--quiet", "--branch", "gh-pages", self.origin.as_uri(), str(hand), cwd=self.tmp)
        (hand / "demo/demo/links.json").write_text(text, encoding="utf-8")
        self.git("-c", "user.name=Hand", "-c", "user.email=hand@example.invalid", "commit", "--quiet", "--all", "-m", "by hand", cwd=hand)
        self.git("push", "--quiet", "origin", "gh-pages", cwd=hand)

    def others_publish(self, times: int) -> dict[str, str]:
        """The environment of a run during which someone else publishes the guide, another one each time."""
        folder = self.tmp / "racing"
        folder.mkdir()
        (folder / "git").write_text(RACING_GIT, encoding="utf-8")
        (folder / "git").chmod(0o755)
        (self.tmp / "others").write_text(str(times), encoding="utf-8")
        other = self.tmp / "other"
        self.git("clone", "--quiet", "--branch", "main", self.origin.as_uri(), str(other), cwd=self.tmp)
        for name in ("user.name", "user.email"):
            self.git("config", name, self.git("config", name), cwd=other)
        write(other / "mkdocs_src/site", GUIDE | {"other.html": "another run"})
        script = self.tmp / "other.sh"
        script.write_text(f"cd '{other}'; echo again >> mkdocs_src/site/times.html; exec '{sys.executable}' -I -S {PROGRAM} guide\n", encoding="utf-8")
        real = shutil.which("git", path=self.env["PATH"])
        return {"PATH": f"{folder}:{self.env['PATH']}", "REAL_PATH": self.env["PATH"], "REAL_GIT": real, "OTHERS": str(self.tmp / "others"), "OTHER_PUBLISHES": str(script)}

    def allow(self, most: int, warned: int) -> None:
        """Smaller limits in the checkout's copy of the program: a site of 1 GB does not belong in a test."""
        text = (self.checkout / PROGRAM).read_text(encoding="utf-8")
        for name, value in (("MOST_BYTES", most), ("WARNED_BYTES", warned)):
            text, found = re.subn(rf"^{name} = .*$", f"{name} = {value}", text, flags=re.MULTILINE)
            assert found == 1, f"{PROGRAM} has no line «{name} = …»"
        (self.checkout / PROGRAM).write_text(text, encoding="utf-8")


@pytest.fixture
def pages(tmp_path) -> Pages:
    return Pages(tmp_path)


# Stands in for ssh: it notes that it was asked to connect, and connects to nothing.
FAKE_SSH = """#!/bin/sh
echo asked >> '{asked}'
exit 1
"""
# No address below can be reached: «.invalid» names no host, and ssh is the stand-in above.
AWAY = {"ssh": "ssh://git@pages.example.invalid/x.git", "ssh-short": "git@pages.example.invalid:x.git"}


@pytest.fixture
def ssh(tmp_path) -> tuple[Path, dict[str, str]]:
    """The file that says whether git tried to connect, and the environment that makes it use the stand-in."""
    asked, program = tmp_path / "asked-ssh", tmp_path / "fake-ssh"
    program.write_text(FAKE_SSH.format(asked=asked), encoding="utf-8")
    program.chmod(0o755)
    return asked, {"GIT_SSH_COMMAND": str(program)}


@pytest.mark.parametrize("address", [*AWAY.values(), "https://pages.example.invalid/x.git"], ids=[*AWAY, "https"])
def test_git_itself_refuses_a_remote_repository_in_every_backend_test(tmp_path, ssh, address):
    """On 29/12/2026 a test ran `mkdocs deploy` in a checkout that had the key, and replaced the guide online.

    Held by conftest.py, and by the lane of `dev.py test`. This one starts git with the environment of any other test."""
    assert os.environ["GIT_ALLOW_PROTOCOL"] == "file"
    asked, stand_in = ssh
    env = os.environ | stand_in | {"LC_ALL": "C", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    repository = tmp_path / "repository"
    for args in (["init", "--quiet", str(repository)], ["-C", str(repository), "-c", "user.name=x", "-c", "user.email=x@example.invalid", "commit", "--quiet", "--allow-empty", "-m", "one"]):
        subprocess.run(["git", *args], env=env, check=True, timeout=30)

    pushed = subprocess.run(["git", "-C", str(repository), "push", address, "HEAD:refs/heads/gh-pages"], env=env, capture_output=True, encoding="utf-8", timeout=30, check=False)

    assert pushed.returncode != 0
    assert "not allowed" in pushed.stderr
    assert not asked.exists(), "it tried to connect"


class TestNoTestPublishes:
    """The program refuses by itself too: git's own refusal above is held by the environment a test is given."""

    @pytest.mark.parametrize("address", AWAY.values(), ids=AWAY)
    @pytest.mark.parametrize("running", [{"PYTEST_CURRENT_TEST": "a test (call)"}, {"LIBREFOLIO_TEST_MODE": "1"}], ids=["pytest", "test-lane"])
    @pytest.mark.parametrize("command", [("guide",), ("demo", "--version", VERSION), ("demo", "--links-only", "--no-cloud")], ids=["guide", "demo", "links"])
    def test_in_a_test_a_remote_repository_is_refused(self, pages, ssh, command, running, address):
        """Git would let it through here: the refusal is the program's, before a connection and before it stores a file."""
        asked, stand_in = ssh
        pages.git("remote", "set-url", "origin", address)
        stored = pages.git("count-objects")

        reason = pages.refused(*command, **running, **stand_in, GIT_ALLOW_PROTOCOL="file:ssh")

        assert "test" in reason
        assert not asked.exists(), "it tried to connect"
        assert pages.git("count-objects") == stored

    def test_the_address_it_would_push_to_counts_too(self, pages, ssh):
        asked, stand_in = ssh
        pages.git("remote", "set-url", "--push", "origin", AWAY["ssh"])

        pages.refused("guide", PYTEST_CURRENT_TEST="a test (call)", GIT_ALLOW_PROTOCOL="file:ssh", **stand_in)

        assert not asked.exists(), "it tried to connect"

    def test_in_a_test_a_repository_on_this_disk_is_good(self, pages):
        for address in (pages.origin.as_uri(), str(pages.origin), "../origin.git"):
            pages.git("remote", "set-url", "origin", address)
            for command in (("guide",), ("demo", "--version", VERSION)):
                pages.publish(*command, PYTEST_CURRENT_TEST="a test (call)")

    def test_outside_a_test_the_program_goes_where_origin_is(self, pages, ssh):
        """The other way round, or the refusal would stop the real publication: here it is git's connection that fails."""
        asked, stand_in = ssh
        pages.git("remote", "set-url", "origin", AWAY["ssh"])

        pages.refused("guide", GIT_ALLOW_PROTOCOL="file:ssh", **stand_in)

        assert asked.exists()


class TestTwoPartsOnOneBranch:
    def test_the_first_guide_goes_out_before_there_is_a_demo(self, pages):
        pages.publish("guide")

        assert pages.online() == GUIDE | {".nojekyll": ""}

    def test_the_demo_keeps_the_guide_and_the_guide_keeps_the_demo(self, pages):
        pages.publish_both()
        both = pages.online()
        demo = {name: identifier for name, identifier in pages.objects().items() if name.startswith("demo/")}

        pages.guide({"logo.png": "logo", "index.html": "a new guide"})
        pages.publish("guide")

        assert both == GUIDE | DEMO_ONLINE | {".nojekyll": ""}
        # The files the new guide no longer has are gone; the demo is the very same.
        assert {name: text for name, text in pages.online().items() if not name.startswith("demo/")} == {"logo.png": "logo", "index.html": "a new guide", ".nojekyll": ""}
        assert {name: identifier for name, identifier in pages.objects().items() if name.startswith("demo/")} == demo

    def test_a_new_demo_replaces_the_whole_old_one(self, pages):
        pages.publish_both()

        pages.demo({name: text for name, text in DEMO.items() if "answers" not in name} | {"demo/answers/2.json": "another"})
        pages.publish("demo", "--version", VERSION)

        online = pages.online()
        assert "demo/demo/answers/1.json" not in online
        assert online["demo/demo/answers/2.json"] == "another"
        assert {name: text for name, text in online.items() if not name.startswith("demo/")} == GUIDE | {".nojekyll": ""}

    def test_nojekyll_is_at_the_root_even_when_the_branch_and_the_parts_have_none(self, pages):
        """Without it GitHub drops every folder that begins with «_»: all of the demo's code."""
        old = pages.tmp / "old"
        pages.git("init", "--quiet", str(old), cwd=pages.tmp)
        write(old / "site", GUIDE)
        pages.git("--git-dir", str(old / ".git"), "--work-tree", str(old / "site"), "add", "--all", cwd=old / "site")
        pages.git("-c", "user.name=x", "-c", "user.email=x@example.invalid", "commit", "--quiet", "-m", "old", cwd=old)
        pages.git("push", "--quiet", pages.origin.as_uri(), "HEAD:refs/heads/gh-pages", cwd=old)
        pages.demo({name: text for name, text in DEMO.items() if name != ".nojekyll"})

        pages.publish("demo", "--version", VERSION)
        after_the_demo = pages.online()
        pages.publish("guide")

        assert ".nojekyll" in after_the_demo
        assert ".nojekyll" in pages.online()

    @pytest.mark.parametrize("command", [("guide",), ("demo", "--version", VERSION), ("demo", "--links-only", "--no-cloud")], ids=["guide", "demo", "links"])
    def test_a_branch_with_a_past_becomes_one_commit(self, pages, command):
        """What `mkdocs gh-deploy` left: a commit for each version."""
        pages.publish_both()
        now = pages.with_a_past(4)
        assert pages.commits() == 5

        pages.publish(*command)

        assert pages.commits() == 1
        assert pages.online() == now

    def test_the_first_guide_after_the_heavy_ones_goes_out(self, pages):
        """The guides of before count for nothing: only what is about to be online is weighed."""
        pages.guide(GUIDE | {"old.png": "x" * 5_000_000})
        pages.publish("guide")
        pages.with_a_past(4)
        pages.allow(most=6_000_000, warned=5_500_000)
        pages.guide(GUIDE | {"new.webp": "y" * 3_000_000})

        said = pages.publish("guide")

        assert "⚠️" not in said
        assert set(pages.online()) == {*GUIDE, "new.webp", ".nojekyll"}
        assert pages.commits() == 1

    def test_a_first_download_says_what_it_is(self, pages):
        """The whole site, with its past: minutes in which nothing else would say why."""
        pages.publish("guide")
        here = pages.publish("demo", "--version", VERSION)
        pages.git("update-ref", "-d", "refs/remotes/origin/gh-pages")
        pages.git("reflog", "expire", "--expire=now", "--all")
        pages.git("prune", "--expire=now")

        first = pages.publish("demo", "--version", VERSION)

        assert "Downloading" not in here
        assert "Downloading" in first

    def test_only_gh_pages_is_pushed_and_the_checkout_is_left_as_it_was(self, pages):
        pages.git("branch", "work-in-progress")
        pages.git("config", "push.followTags", "true")
        (pages.checkout / "open-work.txt").write_text("not committed", encoding="utf-8")
        pages.git("add", "open-work.txt")
        before, remote = pages.local_state(), pages.refs().splitlines()

        for command in (("guide",), ("demo", "--version", VERSION), ("guide",), ("demo", "--links-only", "--cloud", CLOUD)):
            pages.publish(*command)

            assert pages.local_state() == before, command
            assert [line for line in pages.refs().splitlines() if "refs/heads/gh-pages" not in line] == remote, command
        assert not list(pages.tmp.glob("lf-pages-*")), "a temporary folder is left"

    def test_the_demo_never_goes_through_the_guides_folder(self, pages):
        """What is there also goes into the Docker images."""
        pages.publish_both()
        pages.publish("guide")

        assert not (pages.checkout / "mkdocs_src/site/demo").exists()

    def test_the_files_go_out_byte_for_byte(self, pages):
        """A setting that converts the ends of the lines would change recorded answers."""
        pages.git("config", "core.autocrlf", "true")
        (pages.checkout / "mkdocs_src/site/lines.txt").write_bytes(b"one\r\ntwo\r\n")

        pages.publish("guide")

        assert pages.git("cat-file", "-s", "gh-pages:lines.txt", cwd=pages.origin) == "10"


class TestTheCloudLink:
    def test_the_whole_demo_goes_out_with_the_link_it_is_given(self, pages):
        pages.publish("guide")
        pages.publish("demo", "--version", VERSION, "--cloud", CLOUD)
        given = pages.online()["demo/demo/links.json"]
        pages.publish("demo", "--version", VERSION, "--no-cloud")

        assert given == '{"cloud":"https://cloud.example.com/"}'
        assert pages.online()["demo/demo/links.json"] == "{}"
        assert (pages.checkout / "frontend/demo-site/demo/links.json").read_text(encoding="utf-8") == "{}", "the built site was changed"

    def test_a_new_demo_keeps_the_address_online_and_says_which(self, pages):
        pages.publish_both()
        pages.publish("demo", "--links-only", "--cloud", CLOUD)
        address = pages.online()["demo/demo/links.json"]
        pages.demo(DEMO | {"index.html": "a new demo"})

        said = pages.publish("demo", "--version", VERSION)

        assert pages.online()["demo/index.html"] == "a new demo"
        assert pages.online()["demo/demo/links.json"] == address
        assert CLOUD in said
        assert "⚠️" not in said

    def test_a_new_demo_keeps_having_no_address(self, pages):
        pages.publish_both()

        said = pages.publish("demo", "--version", VERSION)

        assert pages.online()["demo/demo/links.json"] == "{}"
        assert "no «Cloud» link, as before" in said
        assert "⚠️" not in said

    def test_the_first_demo_has_no_address_to_keep_and_says_so(self, pages):
        pages.publish("guide")

        said = pages.publish("demo", "--version", VERSION, GITHUB_ACTIONS="true")

        assert pages.online() == GUIDE | DEMO_ONLINE | {".nojekyll": ""}
        assert "⚠️  The demo has no «Cloud» link" in said
        assert "::warning title=Public demo::" in said

    @pytest.mark.parametrize("text", ["", "{", "[]", "null", '{"cloud":5}', '{"cloud":""}', '{"cloud":"http://cloud.example.com"}', '{"cloud":"https://a\\n::error::b"}'])
    def test_an_address_online_that_cannot_be_read_is_none_and_never_stops_a_demo(self, pages, text):
        """Not a word of it goes out again, nor in what is printed."""
        pages.publish_both()
        pages.links_by_hand(text)
        assert pages.online()["demo/demo/links.json"] == text

        said = pages.publish("demo", "--version", VERSION)

        assert pages.online()["demo/demo/links.json"] == "{}"
        assert "⚠️  The demo has no «Cloud» link" in said
        assert "::" not in said

    def test_the_link_alone_changes_one_file(self, pages):
        """From a computer that built neither the guide nor the demo."""
        pages.publish_both()
        before = pages.objects()
        shutil.rmtree(pages.checkout / "frontend")
        shutil.rmtree(pages.checkout / "mkdocs_src")

        pages.publish("demo", "--links-only", "--cloud", CLOUD)

        after = pages.objects()
        assert [name for name in before | after if before.get(name) != after.get(name)] == ["demo/demo/links.json"]
        assert pages.online()["demo/demo/links.json"] == json.dumps({"cloud": CLOUD}, separators=(",", ":"))
        pages.publish("demo", "--links-only", "--no-cloud")
        assert pages.objects() == before

    def test_the_link_alone_has_to_be_told_which(self, pages):
        pages.publish_both()
        pages.publish("demo", "--links-only", "--cloud", CLOUD)

        reason = pages.refused("demo", "--links-only")

        assert "--cloud https://example.com" in reason
        assert "--no-cloud" in reason

    def test_the_link_needs_a_demo_online(self, pages):
        assert "gh-pages is not there" in pages.refused("demo", "--links-only", "--no-cloud")

        pages.publish("guide")

        assert "dashboard.html" in pages.refused("demo", "--links-only", "--no-cloud")

    @pytest.mark.parametrize("address", ["http://cloud.example.com", "javascript:alert(1)", "cloud.example.com", "", "https://", "https://a b.example.com", "https://[x"])
    def test_an_address_that_is_not_https_is_refused(self, pages, address):
        """Before a file is stored, even here."""
        pages.publish_both()
        pages.demo(DEMO | {"index.html": "a new demo"})
        stored = pages.git("count-objects")

        assert "https" in pages.refused("demo", "--links-only", "--cloud", address)
        assert "https" in pages.refused("demo", "--version", VERSION, "--cloud", address)
        assert pages.git("count-objects") == stored


class TestWhatIsRefused:
    @pytest.mark.parametrize("missing", ["index.html", "dashboard.html", "demo/manifest.js", "demo/recording.json", "demo/links.json"])
    def test_a_demo_without_a_file_no_visitor_can_do_without(self, pages, missing):
        pages.publish_both()
        pages.demo({name: text for name, text in DEMO.items() if name != missing})

        assert missing in pages.refused("demo", "--version", VERSION)

    @pytest.mark.parametrize(
        ("recording", "named"),
        [({"versions": [VERSION], "missing": ["dashboard USD"]}, "dashboard USD"), ({"versions": ["v1.4.9"], "missing": []}, "v1.4.9"), ({"versions": [VERSION, "v1.4.9"], "missing": []}, "v1.4.9")],
        ids=["parts-missing", "another-version", "two-versions"],
    )
    def test_a_demo_that_is_not_whole_or_of_another_version(self, pages, recording, named):
        pages.publish_both()
        pages.demo(DEMO | {"demo/recording.json": json.dumps(recording)})

        assert named in pages.refused("demo", "--version", VERSION)

    def test_a_demo_before_any_guide(self, pages):
        assert "publish the guide first" in pages.refused("demo", "--version", VERSION)

    @pytest.mark.parametrize("files", [{"it/index.html": "la guida"}, None], ids=["no-index", "not-built"])
    def test_a_guide_without_its_first_page(self, pages, files):
        pages.publish_both()
        if files is None:
            shutil.rmtree(pages.checkout / "mkdocs_src")
        else:
            pages.guide(files)

        assert "index.html" in pages.refused("guide")

    @pytest.mark.parametrize("name", ["demo/index.html", "demo"], ids=["a-folder", "a-file"])
    def test_a_guide_with_a_page_where_the_demo_lives(self, pages, name):
        pages.publish_both()
        pages.guide(GUIDE | {name: "a page"})

        assert "demo" in pages.refused("guide")

    def test_a_repository_that_does_not_answer_is_not_a_branch_that_is_not_there(self, pages):
        """Taken for a first time, the guide would go out without the demo."""
        pages.publish_both()
        away = pages.origin.rename(pages.tmp / "away.git")

        done = pages.run("guide")

        assert done.returncode == 1
        assert "could not be read" in done.stderr
        away.rename(pages.origin)
        assert "demo/index.html" in pages.online()


def screenshots(viewport: str, name: str = "dashboard/main") -> dict[str, str]:
    """What the gallery makes of one screen: four languages, two themes."""
    return {f"gallery/{viewport}/{language}/{theme}/{name}.webp": "a picture" for language in ("en", "it", "fr", "es") for theme in ("light", "dark")}


class TestTheGuidesPictures:
    """On 29/12/2026 a guide built without its gallery went online: its pages asked for 4 088 screenshots, and none was there."""

    IMAGE = '<img class="gallery-img" data-category="dashboard" data-name="main" alt="A > B">'

    def test_a_guide_without_its_gallery(self, pages):
        pages.publish_both()
        pages.guide(GUIDE | {"user/index.html": self.IMAGE})

        reason = pages.refused("guide")

        assert "8 of the 9 pictures" in reason
        assert "gallery/desktop/en/dark/dashboard/main.webp" in reason
        assert "mkdocs gallery" in reason

    def test_one_screenshot_is_enough_to_stop_it(self, pages):
        """The page would show the English one in its place: nobody would notice for months."""
        there = screenshots("desktop")
        there.pop("gallery/desktop/fr/dark/dashboard/main.webp")
        pages.guide(GUIDE | {"user/index.html": self.IMAGE} | there)

        reason = pages.refused("guide")

        assert "1 of the 9 pictures" in reason
        assert "gallery/desktop/fr/dark/dashboard/main.webp" in reason

    @pytest.mark.parametrize(
        ("page", "image", "viewport"),
        [
            ("user/index.html", IMAGE, "desktop"),
            ("user/index.html", IMAGE.replace("alt", 'data-gallery="mobile" alt'), "mobile"),
            ("it/gallery/mobile/index.html", IMAGE, "mobile"),
            ("gallery/desktop/index.html", IMAGE.replace("alt", 'data-gallery="mobile" alt'), "desktop"),
            ("user/index.html", "<IMG alt='a \"b\"' data-name=main data-category=dashboard class='wide gallery-img'>", "desktop"),
        ],
        ids=["plain", "asks-for-mobile", "page-of-mobile", "page-of-desktop", "minified"],
    )
    def test_a_whole_guide_goes_out(self, pages, page, image, viewport):
        """The same screen that the page's own script asks for (gallery-img-loader.js)."""
        pages.guide(GUIDE | {page: image} | screenshots(viewport))
        pages.publish("guide")

        other = "mobile" if viewport == "desktop" else "desktop"
        pages.guide(GUIDE | {page: image} | screenshots(other))
        assert "8 of the 9 pictures" in pages.refused("guide")

    @pytest.mark.parametrize("address", ["../../static/a%20b.png", "/LibreFolio/static/a%20b.png", "../../static/a%20b.png?v=2"], ids=["beside", "from-the-root", "with-a-query"])
    def test_a_picture_written_in_the_page(self, pages, address):
        page = {"it/user/index.html": f'<img src="{address}">'}
        pages.guide(GUIDE | page | {"static/a b.png": "a picture"})
        pages.publish("guide")

        pages.guide(GUIDE | page)
        assert "static/a b.png" in pages.refused("guide")

    @pytest.mark.parametrize(
        "address",
        ["https://bank.example.com/logo.png", "//bank.example.com/logo.png", "data:image/png;base64,AAAA", f"{SITE}static/logos/refused.ico", '" class="gallery-img" data-name="main'],
        ids=["elsewhere", "no-scheme", "inside-the-page", "a-logo-nobody-may-copy", "a-screenshot-without-its-category"],
    )
    def test_a_picture_with_an_address_of_its_own_is_not_counted(self, pages, address):
        """A logo its bank does not let us copy is asked to the public guide first and to the bank after: guide_logos.py."""
        pages.guide(GUIDE | {"user/index.html": f'<img src="{address}">'})

        pages.publish("guide")

    @pytest.mark.parametrize("tag", ['<img src="small.png" srcset="small.png 1x, large.png 2x">', '<picture><source srcset="large.png"><img src="small.png"></picture>'], ids=["img", "source"])
    def test_a_picture_offered_in_more_sizes(self, pages, tag):
        pages.guide(GUIDE | {"index.html": tag, "small.png": "small", "large.png": "large"})
        pages.publish("guide")

        pages.guide(GUIDE | {"index.html": tag, "small.png": "small"})
        assert "large.png" in pages.refused("guide")

    def test_the_pictures_of_the_readme(self, pages):
        """GitHub shows them from the guide online: no page of the guide asks for them."""
        pages.guide({name: text for name, text in GUIDE.items() if name != "logo.png"})

        reason = pages.refused("guide")

        assert "logo.png" in reason
        assert "user/" not in reason

    def test_it_reads_the_screens_as_the_pages_do(self):
        """The languages, the themes and the address are written twice, once for the browser."""
        loader = (PROJECT_ROOT / "mkdocs_src/docs/javascripts/gallery-img-loader.js").read_text(encoding="utf-8")
        chosen = (PROJECT_ROOT / "mkdocs_src/docs/javascripts/site-lang-selector.js").read_text(encoding="utf-8")

        assert "base + '/gallery/' + viewport + '/' + lang + '/' + theme + '/' + category + '/' + name + '.webp'" in loader
        assert "scheme === 'slate' ? 'dark' : 'light'" in loader
        assert f"'{pages_site.SITE.rstrip('/')}'" in loader
        assert all(re.search(rf"""['"]{language}['"]""", chosen) for language in pages_site.LANGUAGES)


class TestTheWeight:
    def test_over_the_limit_nothing_goes_out_and_each_part_is_weighed(self, pages):
        """The limit is of the two together: each of them is under it."""
        pages.publish_both()
        pages.allow(most=6_000_000, warned=5_000_000)
        pages.guide(GUIDE | {"big.bin": "x" * 3_500_000})
        pages.publish("guide")
        pages.demo(DEMO | {"big.bin": "y" * 3_000_000})

        reason = pages.refused("demo", "--version", VERSION)

        assert "6.5 MB" in reason
        assert "3.5 MB" in reason
        assert "3.0 MB" in reason

    def test_near_the_limit_it_goes_out_with_a_warning(self, pages):
        pages.allow(most=6_000_000, warned=3_000_000)
        pages.guide(GUIDE | {"big.bin": "x" * 3_500_000})

        said = pages.publish("guide")
        on_github = pages.publish("guide", GITHUB_ACTIONS="true")

        assert "⚠️" in said
        assert "::warning" not in said
        assert "::warning title=" in on_github

    def test_equal_files_weigh_each_on_its_own(self, pages):
        """Git keeps them once, the site serves them twice."""
        pages.allow(most=6_000_000, warned=5_000_000)
        pages.guide(GUIDE | {"a.bin": "x" * 3_500_000, "b.bin": "x" * 3_500_000})

        assert "7.0 MB" in pages.refused("guide")

    def test_the_limits_are_githubs(self):
        assert (pages_site.MOST_BYTES, pages_site.WARNED_BYTES) == (1_000_000_000, 900_000_000)


class TestTwoAtOnce:
    @pytest.mark.parametrize("command", [("demo", "--version", VERSION), ("demo", "--links-only", "--cloud", CLOUD)], ids=["demo", "links"])
    def test_what_someone_else_published_meanwhile_is_kept(self, pages, command):
        pages.publish_both()
        pages.demo(DEMO | {"index.html": "a new demo"})

        said = pages.publish(*command, **pages.others_publish(times=1))

        online = pages.online()
        assert online["other.html"] == "another run"
        assert online["demo/index.html"] == ("a new demo" if "--version" in command else "the demo")
        assert (online["demo/demo/links.json"] == "{}") is ("--version" in command)
        assert pages.commits() == 1
        assert "again" in said

    def test_the_address_kept_is_the_one_of_the_last_moment(self, pages):
        """Someone gives the demo online an address while a new one is on its way."""
        pages.publish_both()
        env = pages.others_publish(times=1)
        script = Path(env["OTHER_PUBLISHES"])
        text = script.read_text(encoding="utf-8")
        assert text.endswith(f"{PROGRAM} guide\n")
        script.write_text(text.replace(f"{PROGRAM} guide\n", f"{PROGRAM} demo --links-only --cloud {CLOUD}\n"), encoding="utf-8")

        said = pages.publish("demo", "--version", VERSION, **env)

        assert "again" in said
        assert json.loads(pages.online()["demo/demo/links.json"]) == {"cloud": CLOUD}
        assert CLOUD in said

    def test_a_branch_born_meanwhile_is_kept_too(self, pages):
        pages.publish("guide", **pages.others_publish(times=1))

        assert (pages.tmp / "others").read_text(encoding="utf-8") == ""
        assert pages.online() == GUIDE | {".nojekyll": ""}

    def test_the_third_time_it_stops(self, pages):
        pages.publish_both()

        done = pages.run("demo", "--version", VERSION, **pages.others_publish(times=9))

        assert done.returncode == 1
        assert "3 times" in done.stderr
        assert (pages.tmp / "others").read_text(encoding="utf-8").strip() == "6"
        assert pages.online()["other.html"] == "another run"

    def test_a_publication_that_overtakes_the_push_itself_is_kept_too(self, pages):
        """The remote refuses it by itself: git read the branch, and then it changed."""
        pages.publish_both()
        env = pages.others_publish(times=1)
        hook = pages.checkout / ".git/hooks/pre-push"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(f"#!/bin/bash\nif [ -s '{env['OTHERS']}' ]; then : > '{env['OTHERS']}'; env -i PATH='{env['REAL_PATH']}' HOME='{pages.tmp}' GIT_ALLOW_PROTOCOL=file bash '{env['OTHER_PUBLISHES']}' >/dev/null 2>&1; fi\n", encoding="utf-8")
        hook.chmod(0o755)
        pages.demo(DEMO | {"index.html": "a new demo"})

        pages.publish("demo", "--version", VERSION)

        assert (pages.tmp / "others").read_text(encoding="utf-8") == ""
        assert pages.online()["other.html"] == "another run"
        assert pages.online()["demo/index.html"] == "a new demo"

    def test_a_push_refused_for_another_reason_is_not_tried_again(self, pages):
        pages.publish_both()
        hook = pages.origin / "hooks/pre-receive"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(f"#!/bin/sh\necho once >> '{pages.tmp}/asked'\necho 'no space left' >&2\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)

        reason = pages.refused("guide")

        assert (pages.tmp / "asked").read_text(encoding="utf-8") == "once\n"
        assert "no space left" in reason


class TestTheCommand:
    @pytest.mark.parametrize(
        "args", [(), ("demo",), ("demo", "--version", VERSION, "--links-only"), ("demo", "--version", VERSION, "--cloud", CLOUD, "--no-cloud"), ("guide", "--cloud", CLOUD), ("site",)], ids=["nothing", "demo-of-no-version", "both", "a-link-and-none", "guide-with-a-link", "unknown"]
    )
    def test_a_command_that_says_too_little_or_too_much_touches_nothing(self, pages, args):
        before = pages.refs()

        done = pages.run(*args)

        assert done.returncode == 2
        assert pages.refs() == before

    def test_a_hooks_own_settings_do_not_mislead_it(self, pages):
        """Git tells its hooks which repository and index they are in: from one, the program would write in those."""
        pages.publish("guide", GIT_INDEX_FILE=str(pages.tmp / "someone-elses"), GIT_DIR=str(pages.tmp / "nowhere"), GIT_WORK_TREE=str(pages.tmp))

        assert not (pages.tmp / "someone-elses").exists()
        assert "index.html" in pages.online()

    def test_the_address_the_demo_believes_in_is_the_folder_it_is_published_in(self):
        """One name in two languages: the demo's build writes the address, this program the folder."""
        build = (PROJECT_ROOT / "frontend/scripts/demo/build.mjs").read_text(encoding="utf-8")
        if "DEMO_PREFIX" not in build:
            pytest.skip("the demo's build has no DEMO_PREFIX yet: the demo still lives at the root of its site (lot SD-20)")
        written = re.findall(r"""^export const DEMO_PREFIX = ['"]([^'"]+)['"]""", build, flags=re.MULTILINE)
        site_url = re.search(r"^site_url: *(\S+)$", (PROJECT_ROOT / "mkdocs_src/mkdocs.yml").read_text(encoding="utf-8"), flags=re.MULTILINE)[1]

        assert written == [f"{urlsplit(site_url).path.rstrip('/')}/{pages_site.DEMO_FOLDER}"]
