"""Publish the guide, or the public demo inside it, on the branch GitHub Pages serves: `gh-pages`.

The two live on one branch and are published at different times by different jobs. Each command replaces its own part and
keeps the other as it is online:

    python3 scripts/pages_site.py guide                          mkdocs_src/site, at the root of the site
    python3 scripts/pages_site.py demo --version <version>       frontend/demo-site, in demo/, with the «Cloud» address online now
    python3 scripts/pages_site.py demo --links-only --no-cloud   the «Cloud» address of the demo online, and nothing else

`--cloud https://…` gives the demo another address, `--no-cloud` takes it away: both commands of the demo accept them.

Every publication leaves the branch as one commit without a past: screenshots and recordings of old versions would weigh on every clone. The two
parts meet only in git's own storage: no file and no local branch of the checkout is touched.

Standard library and git alone: the job that publishes the demo installs nothing. `./dev.py mkdocs deploy` and
`./dev.py mkdocs demo-publish` run it from a computer.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GUIDE_SITE = PROJECT_ROOT / "mkdocs_src" / "site"
DEMO_SITE = PROJECT_ROOT / "frontend" / "demo-site"

SITE = "https://librefolio.github.io/LibreFolio/"
"""Where the branch is served."""

LANGUAGES = ("en", "it", "fr", "es")
THEMES = ("light", "dark")
"""The reader's choices: a page shows each screenshot in all of them (mkdocs_src/docs/javascripts/gallery-img-loader.js)."""

IMAGE = re.compile(r"""<(?:img|source)\b((?:[^>"']|"[^"]*"|'[^']*')*)>""", re.IGNORECASE)
ATTRIBUTE = re.compile(r"""([\w-]+)=(?:"([^"]*)"|'([^']*)'|([^\s>]+))""")
README_PICTURE = re.compile(re.escape(SITE) + r"""([^\s"')]+\.(?:png|webp|jpg|svg|gif))""")

DEMO_FOLDER = "demo"
"""Where the demo lives in the site. Its build writes the same folder in its addresses: DEMO_PREFIX of frontend/scripts/demo/build.mjs."""

LINKS = "demo/links.json"
"""Inside the demo: the file its bar, and the guide's installation page, read at every visit."""

NO_LINK = b"{}"
"""That file when it gives no address."""

DEMO_NEEDS = ("index.html", "dashboard.html", "demo/manifest.js", "demo/recording.json", LINKS)
"""The files no visitor of the demo can do without."""

NOJEKYLL = ".nojekyll"
"""Without this file at the root, GitHub Pages drops every folder that begins with «_»: all of the demo's code."""

REMOTE = "origin"
BRANCH = "refs/heads/gh-pages"
TRACKING = f"refs/remotes/{REMOTE}/gh-pages"

ATTEMPTS = 3
"""How many times to start over when somebody else publishes at the same moment."""

MOST_BYTES = 1_000_000_000
"""The most a published site may weigh on GitHub Pages, guide and demo together."""

WARNED_BYTES = 900_000_000
"""From here on there is a warning: the next screenshots or recordings may not fit."""

HOOK_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX")
"""What git tells its hooks about their repository: run from one, this program would write there."""


TEST_MARKS = ("PYTEST_CURRENT_TEST", "LIBREFOLIO_TEST_MODE")
"""What pytest and a test lane leave in the environment of whatever they run."""


class NotPublished(Exception):
    """Why nothing was published, as a sentence for the person who asked."""


class Repository:
    """Git's storage: where a commit is put together, and what it is pushed from."""

    def __init__(self, git_dir: str, environment: dict[str, str] | None = None):
        self.git_dir = git_dir
        self.environment = {name: value for name, value in os.environ.items() if name not in HOOK_VARIABLES} | (environment or {})

    def run(self, *args: str, given: bytes | None = None, loud: bool = False, folder: Path = PROJECT_ROOT, **environment: str) -> subprocess.CompletedProcess[bytes]:
        """One git command. `loud`: what it says of its progress, or of a failure, goes to the terminal."""
        return subprocess.run(["git", f"--git-dir={self.git_dir}", *args], input=given, stdout=subprocess.PIPE, stderr=None if loud else subprocess.PIPE, cwd=folder, env=self.environment | environment, check=False)

    def ask(self, *args: str, **options) -> bytes:
        """The answer of a command that has no reason to fail."""
        done = self.run(*args, **options)
        if done.returncode != 0:
            raise NotPublished(f"The command git {args[0]} failed: {(done.stderr or b'').decode(errors='replace').strip() or 'its reason is above'}")
        return done.stdout.strip()

    def object(self, *args: str, **options) -> str:
        """The identifier a command answers with."""
        return self.ask(*args, **options).decode()

    def entries(self, tree: str) -> dict[bytes, bytes]:
        """What is in one folder of a commit: name → mode, type and identifier."""
        lines = self.ask("ls-tree", "-z", tree).split(b"\0")
        return {name: what for what, _, name in (line.partition(b"\t") for line in lines if line)}

    def tree(self, entries: dict[bytes, bytes]) -> str:
        """The opposite of `entries`. --missing: when only the link changes, the files themselves were not downloaded."""
        return self.object("mktree", "-z", "--missing", given=b"".join(what + b"\t" + name + b"\0" for name, what in entries.items()))

    def tree_of(self, folder: Path) -> str:
        """The files of a folder, exactly as they are, put in git's storage through an index of its own."""
        with tempfile.TemporaryDirectory(prefix="lf-pages-") as work:
            index = {"GIT_INDEX_FILE": str(Path(work) / "index")}
            # --force: the .gitignore files are for the sources. A site is published whole.
            self.ask(f"--work-tree={folder}", "-c", "core.autocrlf=false", "add", "--all", "--force", ".", folder=folder, **index)
            return self.object("write-tree", **index)

    def file(self, content: bytes) -> bytes:
        """An entry for a file with this content."""
        return f"100644 blob {self.object('hash-object', '-w', '--stdin', given=content)}".encode()

    def with_file(self, tree: str, path: str, entry: bytes) -> str:
        """`tree` with another file at `path`, whose folder is there already."""
        name, _, rest = path.partition("/")
        entries = self.entries(tree)
        if rest:
            entry = _folder(self.with_file(entries[name.encode()].split()[-1].decode(), rest, entry))
        return self.tree(entries | {name.encode(): entry})

    def lacks(self, tree: str, paths: Iterable[str]) -> list[str]:
        """The files of `paths` that are not in `tree`."""
        paths = list(paths)
        there = self.ask("ls-tree", "-z", "--name-only", tree, "--", *paths).decode().split("\0")
        return [path for path in paths if path not in there]

    def weights(self, tree: str) -> tuple[int, int]:
        """The bytes of the guide's files and of the demo's, each file as often as it is served."""
        guide = demo = 0
        for line in self.ask("ls-tree", "-r", "-l", "-z", tree).split(b"\0"):
            if line:
                what, _, name = line.partition(b"\t")
                size = int(what.split()[-1])
                if name.startswith(f"{DEMO_FOLDER}/".encode()):
                    demo += size
                else:
                    guide += size
        return guide, demo

    def refuse_a_remote_in_a_test(self) -> None:
        """A test may publish in a repository on this disk alone: a developer's checkout has the key of the real site."""
        if not runs_in_a_test():
            return
        for which in ([], ["--push"]):
            for address in self.object("remote", "get-url", "--all", *which, REMOTE).splitlines():
                if not is_on_this_disk(address):
                    raise NotPublished(f"This is a test, and {REMOTE} is not a repository on this disk")

    def reach(self, *args: str) -> subprocess.CompletedProcess[bytes]:
        """The one door to the repository online: every command that speaks to it passes here."""
        self.refuse_a_remote_in_a_test()
        return self.run(*args, loud=True)

    def tip(self) -> str | None:
        """The commit of the branch online, None when there is no such branch. Only git says so: no answer is not a no."""
        done = self.reach("ls-remote", "--exit-code", REMOTE, BRANCH)
        if done.returncode == 2:
            return None
        if done.returncode != 0:
            raise NotPublished("The branch gh-pages could not be read, its reason is above")
        return done.stdout.split()[0].decode()

    def fetch(self, *options: str) -> str | None:
        """The branch online, downloaded."""
        online = self.tip()
        if online is None:
            return None
        if not options and self.run("cat-file", "-e", f"{online}^{{commit}}").returncode != 0:
            print("⏳ Downloading the site online, with the past its branch may have: it can be GBs", flush=True)
        if self.reach("fetch", "--no-tags", *options, REMOTE, f"+{BRANCH}:{TRACKING}").returncode != 0:
            raise NotPublished("The branch gh-pages could not be downloaded, its reason is above")
        return self.object("rev-parse", "--verify", f"{TRACKING}^{{commit}}")

    def push(self, commit: str, online: str | None) -> bool:
        """`commit` in the place of `online`, and of nothing else. False: the branch is no longer the one that was read."""
        if self.reach("push", "--no-follow-tags", f"--force-with-lease={BRANCH}:{online or ''}", REMOTE, f"{commit}:{BRANCH}").returncode == 0:
            return True
        now = self.tip()
        if now == online:
            raise NotPublished("The push was refused, its reason is above")
        # The answer can be lost after the push went through.
        return now == commit


def runs_in_a_test() -> bool:
    return any(os.environ.get(mark, "").lower() not in ("", "0", "false", "off", "no") for mark in TEST_MARKS)


def is_on_this_disk(address: str) -> bool:
    """A path or a file:// address. Git takes `host:path` for ssh, unless a slash comes before the colon."""
    return address.startswith("file://") or ":" not in address.partition("/")[0]


def _folder(tree: str) -> bytes:
    return f"040000 tree {tree}".encode()


def _megabytes(size: int) -> str:
    return f"{size / 1e6:.1f} MB"


def is_https(cloud: str) -> bool:
    try:
        address = urlsplit(cloud)
        return address.scheme == "https" and bool(address.hostname) and not any(character.isspace() for character in cloud)
    except ValueError:
        return False


def links_text(cloud: str) -> bytes:
    """The file the demo's bar reads, with the address «Cloud» opens."""
    if not is_https(cloud):
        raise NotPublished(f"«{cloud}» is not an https:// address")
    return json.dumps({"cloud": cloud}, ensure_ascii=False, separators=(",", ":")).encode()


def cloud_online(repository: Repository, online: str) -> tuple[str | None, str]:
    """The address the demo online gives, if any, and what kept it from being read, if anything."""
    path = f"{DEMO_FOLDER}/{LINKS}"
    if repository.lacks(online, [path]):
        return None, f"the site online had no {path}"
    try:
        cloud = json.loads(repository.ask("cat-file", "blob", f"{online}:{path}")).get("cloud")
    except (ValueError, AttributeError):
        return None, f"the {path} online could not be read"
    if cloud is None:
        return None, ""
    if not isinstance(cloud, str) or not is_https(cloud):
        return None, f"the {path} online gave no https:// address"
    return cloud, ""


def warn_of_no_link(why: str) -> None:
    print(f"\n⚠️  The demo has no «Cloud» link\n   There was no address to keep: {why}\n\n👉 To give it one:\n      ./dev.py mkdocs demo-publish --links-only --cloud https://example.com", flush=True)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::warning title=Public demo::The demo has no «Cloud» link, there was no address to keep: {why}", flush=True)


def pictures(page: str, text: str) -> Iterator[str]:
    """The files of the site that a page shows as pictures.

    A full address is not one of them, not even the site's own: a bank's logo that may not be copied is asked there first,
    then to the bank (mkdocs_src/hooks/guide_logos.py).
    """
    for image in IMAGE.finditer(text):
        written = {name.lower(): html.unescape(double or single or bare) for name, double, single, bare in ATTRIBUTE.findall(image[1])}
        if "gallery-img" in written.get("class", "").split():
            if not (written.get("data-category") and written.get("data-name")):
                continue  # as the page's script does
            by_page = re.search("/gallery/(mobile|desktop)", f"/{page}")
            viewport = by_page[1] if by_page else written.get("data-gallery", "desktop")
            yield from (f"gallery/{viewport}/{language}/{theme}/{written['data-category']}/{written['data-name']}.webp" for language in LANGUAGES for theme in THEMES)
            continue
        # srcset: «address size, address size».
        for source in (written.get("src", ""), *(size.strip().split(" ")[0] for size in written.get("srcset", "").split(", "))):
            address = urlsplit(source)
            if address.path and not address.scheme and not address.netloc:
                root = urlsplit(SITE).path
                yield unquote(urljoin(root + page, address.path)).removeprefix(root)


def check_guide(folder: Path) -> None:
    if not (folder / "index.html").is_file():
        raise NotPublished(f"{folder} is not a whole guide, it lacks index.html: make it with ./dev.py mkdocs build")
    if os.path.lexists(folder / DEMO_FOLDER):
        raise NotPublished(f"The guide has a page named {DEMO_FOLDER}, where the public demo lives: give it another name")
    shown = {picture for page in folder.rglob("*.html") for picture in pictures(page.relative_to(folder).as_posix(), page.read_text(encoding="utf-8"))}
    # GitHub shows these from the guide online.
    shown.update(README_PICTURE.findall((PROJECT_ROOT / "README.md").read_text(encoding="utf-8")))
    missing = sorted(picture for picture in shown if not (folder / picture).is_file())
    if missing:
        first = "".join(f"\n     • {picture}" for picture in missing[:5])
        raise NotPublished(f"{folder} lacks {len(missing)} of the {len(shown)} pictures its pages and the README show. The first ones:{first}\n\n👉 Make the screenshots, then the guide again:\n      ./dev.py mkdocs gallery\n      ./dev.py mkdocs build")


def check_demo(folder: Path, version: str) -> None:
    missing = [name for name in DEMO_NEEDS if not (folder / name).is_file()]
    if missing:
        raise NotPublished(f"{folder} is not a whole demo, it lacks {', '.join(missing)}: make it with ./dev.py mkdocs demo all")
    recording = json.loads((folder / "demo/recording.json").read_text(encoding="utf-8"))
    if recording["missing"]:
        raise NotPublished(f"Parts of the demo are missing, a visitor would find them: {', '.join(recording['missing'])}")
    if recording["versions"] != [version]:
        raise NotPublished(f"The demo was recorded by {' and '.join(recording['versions'])}, not by {version}: record it again")


def check_weight(guide: int, demo: int) -> None:
    whole = guide + demo
    parts = f"{_megabytes(guide)} of guide and {_megabytes(demo)} of demo"
    if whole > MOST_BYTES:
        raise NotPublished(f"The site would weigh {_megabytes(whole)}, and GitHub Pages takes {_megabytes(MOST_BYTES)}: {parts}")
    if whole > WARNED_BYTES:
        print(f"⚠️  The site weighs {_megabytes(whole)}, near the {_megabytes(MOST_BYTES)} GitHub Pages takes\n   {parts}", flush=True)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print(f"::warning title=GitHub Pages::The site weighs {_megabytes(whole)} of {_megabytes(MOST_BYTES)}: {parts}", flush=True)


def publish(repository: Repository, message: str, change: Callable[[str | None], str], alone: bool = False) -> None:
    """The branch online as `change` turns it, in one commit; started over when somebody else published meanwhile.

    `alone`: `repository` holds only the lists of the files, and cannot weigh them.
    """
    for _ in range(ATTEMPTS):
        online = repository.fetch(*(("--depth=1", "--filter=blob:none") if alone else ()))
        tree = repository.tree(repository.entries(change(online)) | {NOJEKYLL.encode(): repository.file(b"")})
        if not alone:
            check_weight(*repository.weights(tree))
        if repository.push(repository.object("commit-tree", tree, "-m", message), online):
            return
        print("ℹ️  Somebody else published meanwhile: starting again from what is online now", flush=True)
    raise NotPublished(f"Somebody else published {ATTEMPTS} times while this was starting over: try again later")


def publish_guide(repository: Repository) -> None:
    check_guide(GUIDE_SITE)
    guide = repository.entries(repository.tree_of(GUIDE_SITE))

    def change(online: str | None) -> str:
        there = repository.entries(online) if online else {}
        kept = {name: what for name, what in there.items() if name == DEMO_FOLDER.encode()}
        return repository.tree(guide | kept)

    publish(repository, "The guide", change)


def publish_demo(repository: Repository, version: str, links: bytes | None) -> tuple[str | None, str]:
    """`links` None: the address online stays, whatever it is when the demo goes out. Answers with it, as `cloud_online` does."""
    check_demo(DEMO_SITE, version)
    built = repository.tree_of(DEMO_SITE)
    kept: tuple[str | None, str] = (None, "")

    def change(online: str | None) -> str:
        nonlocal kept
        if online is None or repository.lacks(online, ["index.html"]):
            raise NotPublished("The branch gh-pages has no guide, and the demo lives inside it: publish the guide first")
        given = links
        if given is None:
            kept = cloud_online(repository, online)
            given = links_text(kept[0]) if kept[0] else NO_LINK
        demo = repository.with_file(built, LINKS, repository.file(given))
        return repository.tree(repository.entries(online) | {DEMO_FOLDER.encode(): _folder(demo)})

    publish(repository, f"The demo {version}", change)
    return kept


def publish_link(repository: Repository, links: bytes) -> None:
    """In a repository of its own, that downloads the lists of the files and none of them: hundreds of MB for one line."""
    settings = repository.object("rev-parse", "--path-format=absolute", "--git-path", "config")

    def change(online: str | None) -> str:
        if online is None:
            raise NotPublished("The branch gh-pages is not there: publish the guide and the demo first")
        missing = alone.lacks(online, [f"{DEMO_FOLDER}/{name}" for name in DEMO_NEEDS])
        if missing:
            raise NotPublished(f"There is no whole demo online, the branch gh-pages lacks {', '.join(missing)}: publish the demo first")
        return alone.with_file(online, f"{DEMO_FOLDER}/{LINKS}", alone.file(links))

    with tempfile.TemporaryDirectory(prefix="lf-pages-") as work:
        # GIT_NO_LAZY_FETCH: a file that is not there is an error, never a reason to download it.
        alone = Repository(str(Path(work) / "pages.git"), {"GIT_NO_LAZY_FETCH": "1"})
        alone.ask("init", "--quiet", "--bare")
        # Read from the checkout's own settings, never copied: its address, its author, the way it signs in.
        alone.ask("config", "include.path", settings)
        # The new file goes out whole: as a difference from the old one, it would need the old one.
        alone.ask("config", "pack.window", "0")
        publish(alone, "The links of the demo", change, alone=True)


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="pages_site.py", description="Publish the guide or the public demo on gh-pages, each beside the other")
    parts = parser.add_subparsers(dest="part", required=True)
    parts.add_parser("guide", help="The guide built in mkdocs_src/site/; the demo online stays")
    demo = parts.add_parser("demo", help="The demo made in frontend/demo-site/; the guide online stays")
    what = demo.add_mutually_exclusive_group(required=True)
    what.add_argument("--version", help="The version of the app: a demo recorded by another one is refused")
    what.add_argument("--links-only", action="store_true", help="Change only the «Cloud» address of the demo online: with --cloud or --no-cloud")
    link = demo.add_mutually_exclusive_group()
    link.add_argument("--cloud", metavar="URL", help="The https:// address «Cloud» opens (default: the one online stays)")
    link.add_argument("--no-cloud", action="store_true", help="Take the «Cloud» address away")
    chosen = parser.parse_args(arguments)

    why = ""
    try:
        repository = Repository(_git_dir())
        repository.refuse_a_remote_in_a_test()
        if chosen.part == "guide":
            publish_guide(repository)
            done = "The guide is published"
        else:
            links = NO_LINK if chosen.no_cloud else None if chosen.cloud is None else links_text(chosen.cloud)
            if chosen.links_only:
                if links is None:
                    raise NotPublished("--links-only changes the «Cloud» address alone, and was not told how\n\n👉 To give another one, or to take it away:\n      ./dev.py mkdocs demo-publish --links-only --cloud https://example.com\n      ./dev.py mkdocs demo-publish --links-only --no-cloud")
                publish_link(repository, links)
                done = f"«Cloud» now opens {chosen.cloud}" if chosen.cloud else "The demo has no «Cloud» link any more"
            else:
                kept, why = publish_demo(repository, chosen.version, links)
                done = f"The demo {chosen.version} is published"
                if links is None and not why:
                    done += f"\n   «Cloud» still opens {kept}, the address online was kept" if kept else "\n   It has no «Cloud» link, as before"
    except NotPublished as reason:
        print(f"❌ Nothing was published\n   {reason}", file=sys.stderr)
        return 1
    print(f"✅ {done}\n   GitHub Pages shows it in a few minutes", flush=True)
    if why:
        warn_of_no_link(why)
    return 0


def _git_dir() -> str:
    """The storage of the checkout this program is in: a linked worktree has it elsewhere."""
    environment = {name: value for name, value in os.environ.items() if name not in HOOK_VARIABLES}
    found = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], capture_output=True, encoding="utf-8", cwd=PROJECT_ROOT, env=environment, check=False)
    if found.returncode != 0:
        raise NotPublished(f"{PROJECT_ROOT} is not a git repository")
    return found.stdout.strip()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
