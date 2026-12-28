---
title: "Docs Mermaid: the ELK layout self-hosted again, and a diagram writes no colour"
category: decision
status: resolved
date: 2026-11-07
updated: 2026-12-28
tags: [docs, mkdocs, mermaid, dark-mode, vendoring, release-1.3]
related:
  - problems/mathjax-fonts-missing-from-local-copy
  - problems/derived-css-properties-resolve-where-declared
---

# Decision: ELK self-hosted, no colour written in a diagram

> **28/12/2026 (GR-10).** The ELK layout is served from its pinned copy. The second choice of 07/11 — a node with a
> `fill` also declares its text `color` — is **superseded**: a page now writes no colour at all.

## Colours since GR-10

- Colour depends on what the diagram shows. A box is neutral unless the reader would understand less with it grey;
  then the page says what it means: `class X lf-ok` (where the reader wants to arrive), `lf-no` (the road ends badly),
  `lf-warn` (somebody must look) or `lf-main` (what the page is about: a thick edge, no colour).
- Never a colour per component, owner or phase, never on an arrow or a subgraph, and the words say it too. The
  catalogue by kind of diagram, with a good and a bad example each, is «Colour in a diagram» in the `docs-style` skill
  (developer, 28/12: a catalogue rather than a flat rule).
- The values are given once: Material's `--md-mermaid-*` variables in `static/extra.css`, the four names and the parts
  Mermaid leaves in its factory colours in `mermaid-early.js`, all pointing at the roles of `lf-tokens.css`. Both
  themes follow, and the palette toggle recolours a drawn diagram.
- Outside the diagrams, the home page's «Stay updated?» box stays green (developer, 28/12) through the app's accent
  roles (`--lf-selected`, `--lf-focus`, `--lf-link`): an invitation, not a success, so never the `success` roles.
- Gates: `utils docs-mermaid-colours` (sources: no colour in a diagram, stylesheet, script or page style, but the icon
  boxes and the picture shadows; no «;» in a sequence diagram's text) and the spec `front-utility
  docs-diagram-colours` (what the browser paints).

## Gotchas

- Mermaid reads «;» as the end of a statement in a sequence diagram: the diagram is not drawn, its source stays on
  the page, and the strict build does not notice.
- A name such as `lf-ok` works by redefining Material's variables on its own box (`.node.lf-ok`): the shape, the border
  and the label read them, so no rule per shape is needed.

## Context

Since 30/10/2026 the documentation serves Mermaid from its own pinned copy (`./dev.py cache js`), no CDN at page load.
That copy had no ELK layout, so a diagram whose frontmatter said `layout: elk` was drawn with Dagre, and the rule told
writers not to use the key. Separately, Material draws a diagram's text in the theme's colour, which is light in the dark
theme: a node that sets its own pale `fill` and no `color` showed white text on a white box. The documentation had 127
such `style`/`classDef` lines in 24 pages and four languages.

## Decision of 07/11/2026

- **ELK served from a pinned copy too**, beside Mermaid (`@mermaid-js/layout-elk`, checked against a pinned hash by
  `./dev.py cache js`); `mermaid-early.js` registers the layout before Material draws. A diagram may say `layout: elk`
  when it reads better than Dagre (many nodes, nested subgraphs); diagrams stay small either way.
- **A node that sets `fill` also sets `color:`** — superseded on 28/12/2026 (above). It kept text readable in the dark
  theme, but each page still chose its own colours, which followed neither theme.

## Links

- [[problems/mathjax-fonts-missing-from-local-copy]] — the earlier vendoring of MathJax and Mermaid.
- Source: the coordinator's brief of 07/11/2026. Summary: [[sources/wave8-9-release-1.3-closing-2026-11]]

## Source files

| Role | Path |
|------|------|
| Mermaid registration before Material draws | `mkdocs_src/docs/javascripts/mermaid-early.js` |
| Pinned copies of the docs' scripts | `scripts/update_js_cache.py` |
| Diagram rules for writers | `.claude/skills/docs-style/SKILL.md` |
| Material's Mermaid variables | `mkdocs_src/docs/static/extra.css` |
| Source gate | `backend/test_scripts/test_utilities/test_docs_mermaid_colours.py` |
| Browser spec | `frontend/e2e/layout/docs-diagram-colours.spec.ts` |
| Vendored Mermaid | `mkdocs_src/docs/javascripts/vendor/mermaid/mermaid.min.js` |
