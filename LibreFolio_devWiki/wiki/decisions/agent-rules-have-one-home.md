---
title: "Rules for coding agents live only in .claude; the Copilot copies are gone"
category: decision
status: resolved
date: 2026-12-21
tags: [agents, skills, rules, method, single-source, release-1.5]
related:
  - decisions/docs-style-photo-of-today-short-pages
  - concepts/heavy-tests-batched-into-trains
  - sources/release-1-5-demo-tools-method
---

# Decision: one copy of every rule, skill and agent

## Context

The project kept its instructions for coding assistants twice: under `.claude/` and, as twins, under `.github/` for
GitHub Copilot. A check compared the twins. An audit of the skills on 16/12/2026 found that they had drifted all the
same: some pairs gave opposite rules, and the check compared only part of the text.

## Decision (developer)

- `.claude/` is the only home: `rules/` (what holds for a kind of file), `skills/` (how to do a job), `agents/` (roles).
  The Copilot instructions, agents, skills and prompts were removed, with the check of the twins.
- `.github/git-commit-instructions.md` stays, as the one source for commit messages.

**Rejected:** a stricter check of the twins. Two texts meant to be equal are one text written twice.

## What the audit taught about writing a skill

- A skill holds **rules**, not a list of open points: a pending item goes stale and is then read as a rule.
- A rule common to a family (every plugin, whatever it does) belongs in one file the others name
  (`backend-plugins.md`), not in a paragraph copied into each skill.
- The pages of this wiki cite the `.claude/` files since 24/12/2026, and `check_source_paths.py` checks those paths too. The
  log and the ingest registry keep the old `.github/skills/…` and `.github/instructions/…` paths, as they were written: the
  text is in the skill or rule of the same name under `.claude/`.

## Source files

| Role | Path |
|------|------|
| Rules | `.claude/rules/backend.md`, `.claude/rules/backend-plugins.md`, `.claude/rules/frontend.md` |
| Skills | `.claude/skills/docs-style/SKILL.md`, `.claude/skills/modern-web-guidance/SKILL.md` |
| Agents | `.claude/agents/release-coordinator.md`, `.claude/agents/coordinated-workstream.md` |
| Commit messages | `.github/git-commit-instructions.md` |
