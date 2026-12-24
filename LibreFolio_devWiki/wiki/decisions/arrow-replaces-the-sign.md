---
title: "An arrow or a sign, never both — and the figure shown decides the direction"
category: decision
status: resolved
date: 2026-12-22
tags: [frontend, design-system, figures, accessibility, release-1.5]
related: [decisions/figures-in-the-interface-language, concepts/tweened-figures-keyed-and-bounded, sources/release15-frontend-2026-12]
---

# Decision: an arrow replaces the sign

## Context

Cards and summaries wrote a change as «▲ +1.23%»: the direction twice. And a change of −0.001 % read «▼ 0.00%» in red, a
fall the figure itself denied.

## Decision

The developer, 2026-12-22: where an arrow already says the direction, the sign goes.

- Beside an arrow or a trend icon the figure has no `+` or `−`. Tables, and amounts in brackets beside a price, have no
  arrow and keep the sign.
- **The rounded figure decides.** The change is rounded once to the digits shown (`roundPercent`, `roundPrice`), and that
  number gives the text, the arrow and the colour. At zero there is no arrow and the colour is neutral.
- Two figures of the same change may differ: «▼ 0.0012 EUR» can stand beside a neutral «0.00%».
- `TrendFigure` draws it. The arrow is hidden from screen readers, which get «rising» or «falling» after the figure.

## Consequences

- Tests read `data-direction`, not the glyph.
- The rule is in the `design-system` skill, «Gain and loss».

## Links

- [[decisions/figures-in-the-interface-language]] — how the figure itself is written
- [[decisions/privacy-mask-at-the-formatter]] — a masked amount keeps its sign (D8)

## Source files

| Role | Path |
|------|------|
| The component | `frontend/src/lib/components/ui/display/TrendFigure.svelte` |
| The rule | `.claude/skills/design-system/SKILL.md` |
| FX card, asset card | `frontend/src/lib/features/fx/FxCard.svelte`, `frontend/src/lib/features/assets/AssetCard.svelte` |
