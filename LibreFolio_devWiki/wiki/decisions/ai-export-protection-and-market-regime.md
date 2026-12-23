---
title: "AI Export «Protection Strategies» and «Market Regime»: the gate first, Risk's own measures, a notice before the copy"
category: decision
status: resolved
date: 2026-12-04
tags: [ai-export, risk, analyses, protection, market-regime, volatility, legal, release-1.4, project-78]
related:
  - decisions/ai-export-prompts-answer-first
  - decisions/ai-export-owned-brokers-scope
  - features/F-111
  - decisions/risk-answers-four-questions
  - problems/ai-export-two-volatility-definitions
  - concepts/ai-export-prompt-trials-with-agents
  - entities/ai-export-snapshot-service
  - sources/project78-71-ai-export-prompts-and-open-decisions
  - sources/release-1-5-ai-export
---

# Decision: two risk analyses that read LibreFolio's measures and decide only what they must

## Context

1.4 added two Dashboard analyses, bringing the catalogue to 13 (counts of today:
[[entities/ai-export-snapshot-service]]). Both ask an AI
for a judgement on risk, so both raise the same three questions: **what may it decide**, **what facts does it read**
instead of guessing which holdings fall together, and **who answers for the suggestion**.

## Decision

### 1. Protection Strategies: whether first, then how (78 L3 `bddefd598`, L8 `061ab156e`, `997fac14f`, `7bb8f7116`)

- **The gate** (developer, 21/11): the answer first says **whether** protecting the portfolio makes sense now, given
  the market; **only if yes**, which protection. D11 (02/12, (a)): even a user who has already decided to hedge gets
  the opinion first and the instruments only with a yes.
- **What it reads**: `portfolio.overview_and_history` plus the internal dataset `portfolio.risk_evidence`, three
  components that compute nothing — one `RiskService.execute` on today's holdings runs `risk_contribution`,
  `historical_var` (95 %, 30 days) and `correlation` on one joint calendar, and the payloads copy the results:
  - `portfolio.risk_concentration` — each holding's share of portfolio risk next to its weight;
  - `portfolio.tail_risk` — the loss of a bad month;
  - `portfolio.correlated_pairs` — pairs, **not the matrix**: models ignore an N×N matrix, and grouping holdings would
    be new math. Holdings enter by **risk share** (absolute value ≥ 2 %; a negative share is a hedge already held),
    not by weight — a correlation says something only between holdings that carry risk (consultant, 24/11). Pairs at
    ≥ 0.8, at most 8, plus the 3 least correlated; thresholds printed beside them, so an empty list reads «no pair
    reaches the threshold».
- **Rules of the facts** (agreed 23/11, docstring of `risk_evidence.py`): **today's holdings** (the question of who
  protects; what the portfolio lived through is the drawdown), a **fixed 12-month window** up to the end of the export
  period whatever the period chosen, **percentages only** with their base written beside (`WEIGHT_BASIS`), and
  **never a failure**: a Risk refusal becomes a status with a `reason_code`, because a required component that raises
  fails the whole snapshot (503).
- **Since 1.5 the bad month and the volatility come twice** (`554e2efa8`, `94b174fa0`, `806182ae9`): on **today's
  holdings**, as if they had been held all along, and on the **portfolio's own history**, with what it really held each
  day. After a large purchase, sale or deposit the two are far apart, and the second is the figure the Dashboard shows,
  so an export with only the first seemed to contradict the app. The prompt says which one decides: today's holdings,
  for a decision about now and for reading the market's phase (a rise on the history can mean only that more money was
  invested). The history says what the user has lived through. Risk shares and pairs stay on today's holdings only.
- **L8c, the cash share is the true cash.** It was Risk's residual `cash_weight` (1 − Σ weights with a series), which
  also held excluded holdings and value in transit; now it is `share_of(cash_total, net_worth)` from the same report
  the summary prints. Component version stayed 1 (never released).

### 2. Market Regime and Risk Management (78 R1–R4, developer 01/12; `c50ddf80f`, `955a7019b`, `fbbc885ad`)

- **The question**: which phase the most exposed part of the portfolio is in, and which of four courses fits now —
  A no tactical action (the default: another course needs named facts), B rebalance or weight bands, C staged cash,
  D hedge — with the plan for that course and the levels that would change it. Protection stays about hedging; the
  bands are fine «since they are suggestions» (developer).
- **What it reads**: the protection's data plus `portfolio.volatility_evidence` → `portfolio.recent_volatility`
  (R4): for the portfolio and each holding, Risk's volatility over the **last 60 days** beside the **12-month** one.
  The developer chose 60 over 30 days on 02/12. The noise threshold travels with the window in one map
  (`{30: 1/3, 60: 0.25}`): below a 25 % relative difference the two figures read as the same. A pair is comparable
  only when the long window spans at least 3× the recent one; each holding carries Risk's own eligibility verdict.
- **Short pointers** (R2b): the PAC allocator, the Portfolio rebalancer and the Protection Strategies analysis, named
  with the way to them but without steps.
- **The notice before the copy** (R1, D14–D16). Because this prompt explicitly asks an AI for financial suggestions,
  the backend flags it `requires_acceptance=True` (only `market_regime` in `analyses/catalog.py`) and
  `AiExportMenu.svelte` opens a warning before anything is prepared: the AI's suggestions are its own, LibreFolio only
  supplies the data and cannot check them. Nothing is computed until «I accept, copy the AI Export». The text is the
  developer's own, in four languages. It asks **at every press** and is never remembered (the consultant's choice).
  Only on prompts «that expressly ask the AI to do things we do not want responsibility for» (developer).
- **No Beta** (D16): «I would not make it Beta, I would just do it.» It is under «Added» in the CHANGELOG.

## Consequences

- Trials (`agy`): the protection's yes/no turned from «no» to «yes» four out of four between two text versions on the
  same fake data — a gate is tested on **two versions of the same text**, not on one. The «Sizing» rule could only be
  exercised with low free cash (the fake portfolios held a lot).
- **Open at 1.4, by choice:** Market Regime answers about 1 030 words on Gemini Neon against a target of 900 (Hydrogen
  843); the protection's proposed measures have no anchor. Both reopen only with new trials.
- The 60-day window is written in the data (requested and measured range, observations, annualization factor), never
  in the prompt text, so changing it needs no text change.

## Source files

| Role | Path |
|------|------|
| Risk evidence (L8a–c) | `backend/app/services/ai_export/components/risk_evidence.py` |
| Recent volatility (R4) | `backend/app/services/ai_export/components/recent_volatility.py` |
| Catalogue: datasets, tools, pointers, `requires_acceptance` | `backend/app/services/ai_export/analyses/catalog.py`, `backend/app/services/ai_export/analyses/spec.py` |
| Task and rules texts | `frontend/src/lib/features/ai-export/templates/sharedInstructions.ts` |
| The notice | `frontend/src/lib/features/ai-export/AiExportMenu.svelte`, `frontend/src/lib/features/ai-export/__tests__/AiExportMenu.acceptance.test.ts` |
| Tests | `backend/test_scripts/test_services/test_ai_export_components_risk_evidence.py`, `backend/test_scripts/test_services/test_ai_export_risk_evidence_cash_share.py`, `backend/test_scripts/test_services/test_ai_export_components_recent_volatility.py`, `backend/test_scripts/test_services/test_ai_export_requires_acceptance.py` |
| Developer docs | `mkdocs_src/docs/developer/architecture/patterns/ai_export_composition/risk_evidence.md` |
| Plan, regime project | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/78_aiExportPrompts/regime-AIX.md`, `.../L8-analisi-implementazione.md`, `.../L8c-cash-weight.md`, `.../R4-analisi-implementazione.md` |
