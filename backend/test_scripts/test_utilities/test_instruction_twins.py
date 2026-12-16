"""The instructions for Claude Code and their twins for GitHub Copilot say the same thing.

The project keeps two copies of its agent instructions: one under ``.claude/`` (read by Claude Code) and one under
``.github/`` (read by GitHub Copilot). Each twin must say what its source says, so a rule fixed on one side is not left
stale on the other. The pairs:

* ``.claude/rules/<x>.md`` ↔ ``.github/instructions/<x>.instructions.md`` (the text after the frontmatter: ``paths:``
  and ``applyTo:`` are written differently);
* ``.claude/agents/<x>.md`` ↔ ``.github/agents/<x>.agent.md``;
* every ``.md`` file of ``.claude/skills/<name>/`` ↔ the same file in ``.github/skills/[<group>/]<name>/``;
* ``CLAUDE.md`` ↔ ``.github/copilot-instructions.md``.

Before comparing, both sides are brought to one form: a path written the Copilot way (``.github/instructions/…``,
``.github/agents/…``, ``.github/skills/<group>/<name>``) is read as its ``.claude`` path, and a relative link is resolved
against its own file and mapped the same way. An intended difference is declared in the file itself, between
``<!-- twin:claude-only -->`` … ``<!-- /twin:claude-only -->`` or ``<!-- twin:copilot-only -->`` …
``<!-- /twin:copilot-only -->``: that block is left out of the comparison.

Declared exceptions, each with its reason, are ``EXCEPTIONS`` and ``SKILLS_WITHOUT_TWIN`` below.

PURE: reads the instruction files only (synthetic strings for the comparison's own checks). No DB, no server, no
network, no writes.
"""

from __future__ import annotations

import difflib
import posixpath
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]

#: A pair that is allowed to differ, and why.
EXCEPTIONS = {
    ".claude/rules/mkdocs.md": "Copilot keeps its own older copy of the docs rules; Claude points to the docs-style skill",
}

#: Skills that have no Copilot twin on purpose (the developer, 16/12/2026).
SKILLS_WITHOUT_TWIN = frozenset({"changelog", "coordinator-autonomous-mode", "docs-style", "theme-designer", "user-replies"})

_BLOCKS = {
    "claude": re.compile(r"<!-- twin:claude-only -->.*?<!-- /twin:claude-only -->\n?", re.S),
    "copilot": re.compile(r"<!-- twin:copilot-only -->.*?<!-- /twin:copilot-only -->\n?", re.S),
}
_MARKER_LINE = re.compile(r"^<!-- /?twin:(?:claude|copilot)-only -->\n", re.M)
_LINK = re.compile(r"\]\(([^)\s]+)\)")


def copilot_skill_dirs(root: Path = ROOT) -> dict[str, str]:
    """Skill name → its folder under ``.github/skills/`` (some sit in a group folder, some at the top)."""
    return {p.parent.name: p.parent.relative_to(root).as_posix() for p in sorted((root / ".github" / "skills").rglob("SKILL.md"))}


class Normalizer:
    """Brings a Claude or a Copilot instruction text to one form, so that the two can be compared line by line."""

    def __init__(self, skill_dirs: dict[str, str]):
        # Longest folder first, so that a group folder never swallows the skill folder it holds.
        self._skill_dirs = sorted(((folder, name) for name, folder in skill_dirs.items()), key=lambda fn: -len(fn[0]))

    def path(self, path: str) -> str:
        path = re.sub(r"^\.github/instructions/([a-z0-9*-]+)\.instructions\.md", r".claude/rules/\1.md", path)
        path = re.sub(r"^\.github/agents/([a-z0-9-]+)\.agent\.md", r".claude/agents/\1.md", path)
        if path == ".github/copilot-instructions.md":
            return "CLAUDE.md"
        for folder, name in self._skill_dirs:
            if path == folder or path.startswith(folder + "/"):
                return ".claude/skills/" + name + path[len(folder) :]
        return path

    def text(self, text: str) -> str:
        text = re.sub(r"\.github/instructions/([a-z0-9*-]+)\.instructions\.md", r".claude/rules/\1.md", text)
        text = re.sub(r"\.github/agents/([a-z0-9-]+)\.agent\.md", r".claude/agents/\1.md", text)
        text = text.replace(".github/copilot-instructions.md", "CLAUDE.md")
        for folder, name in self._skill_dirs:
            text = re.sub(re.escape(folder) + r"(?![a-z0-9-])", ".claude/skills/" + name, text)
        return text

    def links(self, text: str, file_dir: str) -> str:
        """Every relative link becomes the repository path it points to, in its ``.claude`` form."""

        def absolute(match: re.Match) -> str:
            target = match.group(1)
            if not target.startswith(("../", "./")):
                return match.group(0)
            path, _, fragment = target.partition("#")
            resolved = self.path(posixpath.normpath(posixpath.join(file_dir, path)))
            return "](/" + resolved + ("#" + fragment if fragment else "") + ")"

        return _LINK.sub(absolute, text)

    def lines(self, text: str, *, side: str, file_path: str, body_only: bool = False) -> list[str]:
        if body_only and text.startswith("---\n"):
            text = text[text.index("\n---\n", 4) + 5 :]
        text = _BLOCKS[side].sub("", text)
        text = _MARKER_LINE.sub("", text)
        text = self.text(self.links(text, posixpath.dirname(file_path)))
        text = re.sub(r"\n{3,}", "\n\n", "\n".join(line.rstrip() for line in text.split("\n")))
        return text.strip("\n").split("\n")


def twin_pairs(root: Path = ROOT) -> list[tuple[str, str, bool]]:
    """``(claude file, copilot file, compare the body only)`` for every instruction file that has a twin."""
    skill_dirs = copilot_skill_dirs(root)
    pairs = [(r.relative_to(root).as_posix(), f".github/instructions/{r.stem}.instructions.md", True) for r in sorted((root / ".claude" / "rules").glob("*.md"))]
    pairs += [(a.relative_to(root).as_posix(), f".github/agents/{a.stem}.agent.md", False) for a in sorted((root / ".claude" / "agents").glob("*.md"))]
    for skill in sorted(p for p in (root / ".claude" / "skills").iterdir() if p.is_dir()):
        if skill.name in SKILLS_WITHOUT_TWIN:
            continue
        for page in sorted(skill.rglob("*.md")):
            pairs.append((page.relative_to(root).as_posix(), f"{skill_dirs.get(skill.name, '.github/skills/' + skill.name)}/{page.relative_to(skill).as_posix()}", False))
    pairs.append(("CLAUDE.md", ".github/copilot-instructions.md", False))
    return pairs


def twin_diff(claude: str, copilot: str, body_only: bool, root: Path = ROOT) -> list[str]:
    """The unified diff between the two files once normalized; empty when they say the same thing."""
    norm = Normalizer(copilot_skill_dirs(root))
    left = norm.lines((root / claude).read_text(encoding="utf-8"), side="claude", file_path=claude, body_only=body_only)
    right = norm.lines((root / copilot).read_text(encoding="utf-8"), side="copilot", file_path=copilot, body_only=body_only)
    return list(difflib.unified_diff(left, right, claude, copilot, n=1, lineterm=""))


# ---------------------------------------------------------------------------------------------------------------------
# The real files
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("claude", "copilot", "body_only"), twin_pairs(), ids=lambda value: value if isinstance(value, str) else None)
def test_twin_says_what_its_source_says(claude: str, copilot: str, body_only: bool):
    """Each twin exists and, normalized, matches its ``.claude`` source line by line."""
    if claude in EXCEPTIONS:
        pytest.skip(EXCEPTIONS[claude])
    assert (ROOT / copilot).is_file(), f"{claude} has no twin: write {copilot}"
    diff = twin_diff(claude, copilot, body_only)
    assert not diff, f"{copilot} differs from {claude} (fix both, or declare the difference with twin markers):\n" + "\n".join(diff[:60])


def test_every_copilot_file_has_its_claude_source():
    """A Copilot file with no ``.claude`` source is a rule only one side keeps."""
    norm = Normalizer(copilot_skill_dirs())
    sources = {claude for claude, _, _ in twin_pairs()} | set(EXCEPTIONS)
    copilot_files = list((ROOT / ".github" / "instructions").glob("*.instructions.md"))
    copilot_files += list((ROOT / ".github" / "agents").glob("*.agent.md"))
    copilot_files += list((ROOT / ".github" / "skills").rglob("*.md"))
    orphans = sorted(p.relative_to(ROOT).as_posix() for p in copilot_files if norm.path(p.relative_to(ROOT).as_posix()) not in sources)
    assert not orphans, f"Copilot files without a .claude source: {orphans}"


def test_skills_without_twin_are_the_declared_ones():
    """A new skill gets its twin, or is added to ``SKILLS_WITHOUT_TWIN`` with the developer's OK."""
    claude_skills = {p.name for p in (ROOT / ".claude" / "skills").iterdir() if (p / "SKILL.md").is_file()}
    without = claude_skills - set(copilot_skill_dirs())
    assert without == SKILLS_WITHOUT_TWIN, f"undeclared: {sorted(without - SKILLS_WITHOUT_TWIN)}; declared but twinned or gone: {sorted(SKILLS_WITHOUT_TWIN - without)}"


def test_twin_markers_are_balanced_and_on_the_right_side():
    """Every marker opens and closes, and a file only holds the blocks of its own side."""
    problems = []
    for claude, copilot, _ in twin_pairs():
        for path, own, other in ((claude, "claude", "copilot"), (copilot, "copilot", "claude")):
            if not (ROOT / path).is_file():
                continue
            text = (ROOT / path).read_text(encoding="utf-8")
            if text.count(f"<!-- twin:{own}-only -->") != text.count(f"<!-- /twin:{own}-only -->"):
                problems.append(f"{path}: unbalanced {own}-only markers")
            if f"twin:{other}-only" in text:
                problems.append(f"{path}: holds a {other}-only block")
    assert not problems, "\n".join(problems)


# ---------------------------------------------------------------------------------------------------------------------
# The comparison's own rules, on synthetic text
# ---------------------------------------------------------------------------------------------------------------------

_DIRS = {"design-system": ".github/skills/design-tools/design-system", "wiki-file": ".github/skills/wiki-tools/wiki-file"}


def test_copilot_paths_read_as_their_claude_paths():
    norm = Normalizer(_DIRS)
    copilot = "See `.github/instructions/backend.instructions.md`, `.github/agents/test-author.agent.md` and `.github/skills/design-tools/design-system/palette.md`."
    claude = "See `.claude/rules/backend.md`, `.claude/agents/test-author.md` and `.claude/skills/design-system/palette.md`."
    assert norm.text(copilot) == claude
    assert norm.path(".github/skills/design-tools/design-system/SKILL.md") == ".claude/skills/design-system/SKILL.md"
    assert norm.path(".github/copilot-instructions.md") == "CLAUDE.md"


def test_relative_links_compare_by_their_target():
    norm = Normalizer(_DIRS)
    claude = norm.links("[x](../wiki-file/SKILL.md#shared)", ".claude/skills/design-system")
    copilot = norm.links("[x](../../wiki-tools/wiki-file/SKILL.md#shared)", ".github/skills/design-tools/design-system")
    assert claude == copilot == "[x](/.claude/skills/wiki-file/SKILL.md#shared)"
    assert norm.links("[site](https://example.org/a)", ".claude/skills/design-system") == "[site](https://example.org/a)"


def test_declared_blocks_are_left_out_and_real_differences_are_not():
    norm = Normalizer(_DIRS)
    claude = "# Title\n<!-- twin:claude-only -->\nOnly for Claude.\n<!-- /twin:claude-only -->\n\nShared rule.\n"
    copilot = "# Title\n\nShared rule.\n<!-- twin:copilot-only -->\nOnly for Copilot.\n<!-- /twin:copilot-only -->\n"
    assert norm.lines(claude, side="claude", file_path="CLAUDE.md") == norm.lines(copilot, side="copilot", file_path=".github/copilot-instructions.md")
    stale = "# Title\n\nAn older rule.\n"
    assert norm.lines(claude, side="claude", file_path="CLAUDE.md") != norm.lines(stale, side="copilot", file_path=".github/copilot-instructions.md")


def test_rules_compare_after_their_frontmatter():
    norm = Normalizer(_DIRS)
    claude = '---\npaths:\n  - "backend/**"\n---\n\n# Backend\n'
    copilot = '---\napplyTo: "backend/**"\n---\n\n# Backend\n'
    assert norm.lines(claude, side="claude", file_path=".claude/rules/backend.md", body_only=True) == ["# Backend"]
    assert norm.lines(copilot, side="copilot", file_path=".github/instructions/backend.instructions.md", body_only=True) == ["# Backend"]
