---
title: "AI Export component versions: bump only when the implementation changes, and at most once (+1) per release"
category: decision
status: resolved
date: 2026-10-12
updated: 2026-10-12
tags: [ai-export, contracts, versioning, components, renderer, compact-tables, release, release-1.2]
related:
  - decisions/ai-export-versioned-snapshot-boundary
  - entities/ai-export-snapshot-service
  - problems/ai-export-reconciled-false-on-rounding-dust
  - decisions/native-cash-daily-revaluation
  - decisions/financial-math-single-average-cost
  - sources/phase00-financial-math-home-2026-10
---

# Decision: when and by how much an AI Export component's version moves

## Context

Every AI Export component carries a stable `component_id` and an implementation `version`
([[decisions/ai-export-versioned-snapshot-boundary]]; `ai_export_composition.md`, «ComponentSpec»). The version is
written in two places — the component's spec and the frozen catalogue placeholder in `components/catalog.py` — and
their parity is checked at import, when `catalog.py` builds the central tuple. On the frontend, `snapshotDataRenderer.ts` prints a section as a compact table only when
its component version is listed in `COMPACT_COMPONENT_VERSIONS` (`templates/snapshot/componentVersions.ts`) (version 1 alone for a component without an entry);
any other version falls back to `PAYLOAD YAML FALLBACK`.

During the 1.2 cycle several components changed, and three questions came up: does a change of values need a bump,
how many bumps can accumulate before the release, and what else must move with a bump.

## Decision

1. **The version is the implementation's.** A bump is due when the builder or the payload changes — a field added or
   made nullable, a flag computed differently. A change of the *values* that reach an unchanged builder is not one:
   - lot 41 step F-W added an «FX on cash» row to the broker effects and lowered the residual, through the same
     builder and the same payload shape — no bump of `broker.flows_income_costs` (coordinator, 2026-10-12);
   - C-50 renamed a field only in the renderer's output, the payload staying canonical — no bump (2026-10-11).
   - C-55 changed only the diagnostic probe, which had rejected an empty broker's `null` HHI; the prompts stayed
     byte-identical — no bump (2026-10-12, [[problems/ai-export-probe-rejected-unavailable-hhi]]).
2. **At most one +1 over the last released version, until the release ships** (the developer's rule, 2026-10-12): a
   component already moved in the cycle does not move again. The released reference is `v1.1.0`.
   *2026-11-07 lint:* the rule is per cycle — for 1.3 the reference is the last release tag, `v1.2.1`
   (`.github/instructions/ai-development.instructions.md`, «Versions»: «the last released version»).
3. **A bump updates `COMPACT_COMPONENT_VERSIONS` in the same change**, or the section silently becomes YAML. This is the
   lesson of `asset.lot_detail`: beta fix F6 (`d1ae2fb49`, 2026-09-01) took it to v2 without the map, so from
   `v1.1.0` on its lots came out as a longer YAML block — a silent regression, found by workstream T and fixed on
   2026-10-11 (`97aeb8140`) with v3, compact, in the map.

## State at `4bc7be91b`

Nine components moved in the cycle, each exactly +1 over `v1.1.0`, each listed in the compact map:

| Component | `v1.1.0` | Now | Commit |
|---|---|---|---|
| `portfolio.provenance`, `broker.provenance` | 1 | 2 | `ad6af7184` (issue #32, 2026-10-07) |
| `portfolio.fifo_summary`, `broker.fifo_summary`, `portfolio.fifo_lots`, `broker.fifo_lots` | 1 | 2 | `97aeb8140` (2026-10-11) |
| `asset.lot_detail` | 2 | 3 | `97aeb8140` (2026-10-11) |
| `portfolio.reconciliation`, `broker.reconciliation` | 1 | 2 | `9bc377cf5` (C-53, 2026-10-12) |

The rule had a concrete effect on a pending item: lot 41's cost estimate for F-AI (b) counted an optional sentence in
the two provenances' `valuation_semantics` as a bump «to v3» with a map `{1,2,3}`. Under the rule it would stay at v2,
the version they already have in this cycle.

## The 1.4 cycle (state at `b807ad21c`)

Every component that moved is +1 over `v1.3.0` (component, catalogue placeholder and `COMPACT_COMPONENT_VERSIONS`
together): 25 components, among them `asset.identity` v2 (no classification; the profile is the new `asset.profile`,
plan 68 D5, `6105fd423`), `asset.position_scope` v2 and `broker.concentration_comparison` v3 (owned-broker scope, 78
L10b), `portfolio.fifo_summary` / `portfolio.fifo_lots` 4 and `asset.lot_detail` 5 (lots at the owner's share, 78 Q),
`fx.timing_context` and `fx.returns_volatility` v2 (sample volatility, 78 L6 S2b), the eight history components v2
(Compact signal set, 78 L7). A component never released keeps v1 when it changes (L8c, `portfolio.risk_concentration`).

## Consequences

- Several fixes in one cycle cost one version per component, and a reader of a 1.2 prompt sees at most one version
  step from 1.1.
- Before bumping, check the component's version in the last release tag (`git show v1.1.0:…/catalog.py`).
- **Written down on 2026-10-12** (`ad0de6a29`, train 53), after this page noted that the rule lived only in the
  journal: a «Versions» section in `.github/instructions/ai-development.instructions.md` and a paragraph in
  «ComponentSpec» of `ai_export_composition.md`, both citing this page. Writing the paragraph, docs-writer checked the
  code and corrected the wording this page had taken from the journal: the parity between a spec and its placeholder
  is checked at import by `catalog.py`, not by the registry.

## Links

- [[problems/ai-export-reconciled-false-on-rounding-dust]] — C-53, the first change made under the rule
- [[decisions/native-cash-daily-revaluation]] — F-W and F-AI, the values-only case
- [[entities/ai-export-snapshot-service]]
- Source: [[sources/phase00-financial-math-home-2026-10]]

## Source files

| Role | Path |
|------|------|
| Component catalogue (frozen versions, parity checked at import) | `backend/app/services/ai_export/components/catalog.py` |
| Compact renderer and `COMPACT_COMPONENT_VERSIONS` | `frontend/src/lib/features/ai-export/templates/snapshot/componentVersions.ts` |
| The rule for agents («Versions», since 2026-10-12) | `.github/instructions/ai-development.instructions.md` |
| Composition doc («ComponentSpec» with the rule since 2026-10-12, «Snapshot Data Tables») | `mkdocs_src/docs/developer/architecture/patterns/ai_export_composition/index.md` |
| C-53 analysis and the version rule | `LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/43_financialMathHome/plan-phase00FinancialMathHome.prompt.md` |
| Backlog C-53 | `LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/38_postReleaseBacklog/README.md` |
| F-AI cost and the no-bump decision | `LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/41_brokerPnlFlows/plan-phase00BrokerPnlFlows.prompt.md` |
