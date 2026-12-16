---
name: caveman-commit
description: >
  Commit message writer for LibreFolio. Use when the user says "write a commit", "commit message", "generate commit",
  "/commit", or invokes /caveman-commit, and whenever you write a commit message. In LibreFolio it points to the one
  source of the format, `.github/git-commit-instructions.md`.
---

# Commit messages in LibreFolio

> **Modified locally — never refresh it with `skills update`.** `skills-lock.json` still names its upstream (`JuliusBrussee/caveman`), but this copy carries LibreFolio's own rules; an update would overwrite them.

The one source of the format is **`.github/git-commit-instructions.md`** (developer decision, 16/12/2026). Read it and
follow it; this skill holds no rule of its own, so the two can never disagree.

In short, and only as a reminder of that file:

- Conventional Commits, in English, plain words (no caveman compression in a commit);
- `<type>(<scope>)!: <subject>`, the first line at most 72 characters, imperative, lowercase, no period;
- types `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `perf`; `!` plus a `BREAKING CHANGE:` body for a breaking
  change;
- a body only when the *why* is not obvious;
- the session's `Co-Authored-By` trailer stays.

Only writes the message: it does not stage, commit or amend. Output it as a code block ready to paste.
