---
title: "Projects 78 and 71 — AI Export prompts for 1.4, and the open decisions of October (email change, login reuse, asset header)"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/78_aiExportPrompts/ and .../71_openDecisions/
tags: [ai-export, prompts, risk, broker-scope, lots, email, e2e, release-1.4, project-78, project-71]
related:
  - decisions/ai-export-prompts-answer-first
  - decisions/ai-export-owned-brokers-scope
  - decisions/ai-export-protection-and-market-regime
  - concepts/ai-export-prompt-trials-with-agents
  - decisions/lots-at-the-owners-share
  - problems/ai-export-two-volatility-definitions
  - decisions/email-change-waits-for-confirmation
  - decisions/e2e-login-reuse-per-worker
  - entities/ai-export-snapshot-service
  - domains/email
  - concepts/run-cache-and-campaign-semantics
  - concepts/coverage-rate-vs-volume
---

# Source: projects 78 (AI Export prompts) and 71 (open decisions)

## Summary

**Project 78** (`78_aiExportPrompts/`, 21/11–04/12/2026) rewrote how AI Export asks for an analysis. A consultant
session wrote the texts (`bozze-AIX.md`, the only copy), the analyses and the trials; lane 78 implemented the lots;
the 1.4 coordinator ordered them. Delivered and checked on the code of `dev_release2` at `bda70ec88` (two closures of
04/12, the lane's and the consultant's, «no real discrepancy»): L1–L4b, L5a, L6 (S1, S2, S2b, S7), L7, L8a–c, L9 + R5
(the user guide), L10, L10b, Q, R1–R4, the testlist lots TL-A…E. Left for 1.5: L5b–d and L5z (the five old-shape
analyses and the removal of the old shape), L6 S3/S4, the fiscal-lots baseline scenario (D6 (c)), the two «today it
only buys» sentences when «Invest and sell» ships.

**Project 71** (`71_openDecisions/`, 10–20/11/2026) turned four October notes into decisions D1–D11 and three blocks:
the asset header (block 1), the verified email change (block 2, plus the UX lot E of 13/11), and coverage (block 3,
already filed on 13/11 in [[concepts/run-cache-and-campaign-semantics]] and [[concepts/coverage-rate-vs-volume]]),
whose steps 3.14–3.15 brought the E2E login reuse. D2 (PAC progress) went to project 67; D8 and D9 (D-UTC, FB-24) were
lane 58's and already merged. Closed 20/11; «never two backups made while blocked» left to the 1.4 idea list.

## Key Takeaways

- **Prompts answer first.** A second template shape (task, rules, «How to Answer», «Ground Rules») replaced the
  section contract on 8 of 13 analyses; the user's question is the last section; the legal notice is fixed English;
  PAC and rebalancing hand the arithmetic to the planners through «Calculate it in LibreFolio» —
  [[decisions/ai-export-prompts-answer-first]].
- **Owned brokers only.** No broker list means the owned brokers at the user's share; an empty scope never widens to
  «every accessible»; `no_owned_brokers` refuses the selections that read positions —
  [[decisions/ai-export-owned-brokers-scope]].
- **Two risk analyses** that read Risk's own measures (risk share, bad month, correlated pairs; 60-day vs 12-month
  volatility), and a notice the user must accept before Market Regime is copied —
  [[decisions/ai-export-protection-and-market-regime]].
- **Compact keeps only the main indicators** (L7, D5 of 23/11: only Compact reduces; Standard and Full publish all):
  10 of 20 asset signals, 7 of 12 FX; the reduction is a publication rule, every instance is still computed, so the
  summaries read the same results at every detail (`*_COMPACT_HISTORY_INSTANCE_IDS` in `technical_shared/bundles.py`,
  `e9f56bc86`). The asset set keeps MACD (its events sit there), the FX set PPO.
- **Lots at the owner's share**, each piece at its broker's share after a whole replay —
  [[decisions/lots-at-the-owners-share]].
- **One volatility definition**, the sample deviation, guarded by a static test —
  [[problems/ai-export-two-volatility-definitions]].
- **A refused copy is kept** (TL, 25/11, `f35279a69`): when the browser refuses the clipboard (window not focused), the
  prepared text and its context stay ready and «Copy the ready text» copies them without a new request.
- **Versioning in this cycle** follows the once-per-release rule: `asset.identity` v2 without the classification and a
  new `asset.profile` component (plan 68 D5, `6105fd423`), `asset.position_scope` v2, `broker.concentration_comparison`
  v3, the three FIFO components, `fx.timing_context` and `fx.returns_volatility` v2.
- **How to try a prompt on a model**: calibrate, fix the grid first, one change per arm, real figures out —
  [[concepts/ai-export-prompt-trials-with-agents]].
- **Email change waits for a signed-in confirmation** when email works — [[decisions/email-change-waits-for-confirmation]].
- **E2E `login()` reuses the worker's real cookie**, with an identity check — [[decisions/e2e-login-reuse-per-worker]].
- **Asset header (block 1, D3, 12/11)**: desktop unchanged; the Transactions badge reads as clickable (green border,
  ⇄, bold count); the source badge itself is the provider link (L1); on phones four rows (←/‹ n/N ›, name, «what it
  is» badges, «where to go» badges), on tablets the badges on their own row (`22d6388fb`…`bae85e737`). Lesson recorded
  by the consultant: a mockup starts from screenshots and the code, and changes as little as possible.

## Not verified on the code

- The trial figures (word counts, answers) come from the journal; the saved prompts and answers were deleted at the
  lane's close, so they cannot be re-read.
- D8 (why `broker.cost_efficiency` and `fx.conversion_planning` left the catalogue) is still a question for the
  developer.

## Wiki Pages Created

- [[decisions/ai-export-prompts-answer-first]]
- [[decisions/ai-export-owned-brokers-scope]]
- [[decisions/ai-export-protection-and-market-regime]]
- [[concepts/ai-export-prompt-trials-with-agents]]
- [[decisions/lots-at-the-owners-share]]
- [[problems/ai-export-two-volatility-definitions]]
- [[decisions/email-change-waits-for-confirmation]]
- [[decisions/e2e-login-reuse-per-worker]]

## Source files

| Role | Path |
|------|------|
| AI Export prompt templates and renderer | `frontend/src/lib/features/ai-export/templates/sharedInstructions.ts`, `frontend/src/lib/features/ai-export/templates/promptRenderer.ts` |
| Copy refused, kept ready; acceptance notice | `frontend/src/lib/features/ai-export/AiExportMenu.svelte`, `frontend/src/lib/features/ai-export/__tests__/AiExportMenu.clipboard.test.ts` |
| Compact signal set | `backend/app/services/ai_export/components/technical_shared/bundles.py` |
| Component versions on the renderer side | `frontend/src/lib/features/ai-export/templates/snapshot/componentVersions.ts` (`COMPACT_COMPONENT_VERSIONS`) |
| Asset identity v2 and profile | `backend/app/services/ai_export/components/asset_core.py` |
| Catalogue counts (13 analyses, 42 datasets, 72 components) | `backend/test_scripts/test_services/test_ai_export_dataset_analysis_catalogs.py` |
| Email change | `backend/app/services/accounts/email_change.py` |
| E2E login | `frontend/e2e/fixtures/auth-helpers.ts` |
| Plan 78 with both closures | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/78_aiExportPrompts/plan-phase02AiExportPrompts.prompt.md` |
| Plan 71 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/71_openDecisions/plan-phase02OpenDecisions.prompt.md` |
