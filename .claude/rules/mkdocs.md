---
paths:
  - "mkdocs_src/**"
---

# Documentation Guide (MkDocs)

Before writing or changing any page under `mkdocs_src/docs/`, load the skill **`docs-style`**
(`.claude/skills/docs-style/SKILL.md`): how a page reads, when it is split, what never goes in the guide, and the
MkDocs mechanics (admonitions, tabs, diagrams, tables, gallery images, translations).

Commands (build, serve, gallery, translations, links): skill `devpy-mkdocs`. The writer agent: `docs-writer`.

`.github/instructions/mkdocs.instructions.md` is GitHub Copilot's copy of the old rules; it follows its own flow and is
not kept in step with the skill.
