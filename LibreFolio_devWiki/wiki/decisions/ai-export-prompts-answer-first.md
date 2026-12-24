---
title: "AI Export prompts answer first: the task shape, «Your question» last, the tools do the arithmetic"
category: decision
status: resolved
date: 2026-12-04
tags: [ai-export, prompts, frontend, renderer, i18n, legal, pac-allocator, rebalancer, release-1.4, project-78]
related:
  - entities/ai-export-snapshot-service
  - decisions/ai-export-versioned-snapshot-boundary
  - decisions/ai-export-protection-and-market-regime
  - decisions/ai-export-owned-brokers-scope
  - decisions/ai-export-lots-fifo-and-lifo-side-by-side
  - concepts/ai-export-prompt-trials-with-agents
  - decisions/ai-export-technical-series-and-density-contract
  - features/F-107
  - features/F-108
  - sources/project78-71-ai-export-prompts-and-open-decisions
  - sources/release-1-5-ai-export
---

# Decision: an analysis prompt asks for an answer, not a report

## Context

Until 1.3 an analysis prompt was: objective and numbered steps, shared verification rules, a **response contract of
compulsory sections**, the data, and a closing «Answer Focus». On 21/11/2026 the developer pasted a real export into an
external assistant and got a long report written section by section and holding by holding. The trials of project 78
reproduced it on four models (Gemini Flash and Neon, GPT-OSS, Claude): with the old prompt every model listed every
holding (3 197 and 5 088 words on the two Gemini models). Changing only the closing sentence was not enough: where the
section contract and the closing disagree, which one wins depends on the model (Flash kept the report). The contract
itself had to go. Method and figures: [[concepts/ai-export-prompt-trials-with-agents]].

## Decision

The developer's rules (21/11/2026): the reply **concludes directly**; it is about **700 words**, the rest on request;
it ends with **«what you can ask me next»**; when it decides something it says, in one line, that it is an AI and not a
financial adviser, and names the two reasonable alternatives in one line each.

### 1. A second template shape, beside the old one (78 L1, `3e742b1e9`)

> **Since release 1.5 only the new shape exists.** The last five analyses moved to it and the old `sections` shape left
> the renderer and the types (`3f0953ccd`); the prompts rendered before and after the removal were byte-identical. The
> table below explains why it was replaced.

In 1.4 `sharedInstructions.ts` had two instruction shapes, chosen per analysis:

| | Old shape `sections` | New shape `task` |
|---|---|---|
| Own text | objective + numbered steps | «Your Task» (what to answer, as two or three questions) + «Rules of Reasoning» |
| Answer form | «Response Contract», compulsory sections | «How to Answer» (shared, v5) + «Ground Rules» (shared, v5) |
| Contract | sections | the same identity, now carrying only the usual follow-up questions (`follow_ups` then, `followUps` in `responseContracts.ts` since 1.5) |
| Closing | «Answer Focus», legal notice, language | legal notice, «User Question», language |

The renderer builds the prompt in `promptRenderer.ts` (`buildAiExportPrompt`), in this order:

```mermaid
flowchart LR
    S["Export Scope<br/>(filtered only)"] --> T[Your Task] --> R[Rules of Reasoning] --> H[How to Answer] --> G[Ground Rules]
    G --> M[Snapshot Metadata] --> D[Snapshot Data] --> A[Additional LibreFolio Data]
    A --> C["Calculate it in LibreFolio<br/>(tool analyses only)"] --> N[Domain Notes] --> L[Legal notice]
    L --> Q["User Question<br/>(when written)"] --> Z[Response Language]
```

- **Both identities stay.** The catalogue handshake (`compatibility.ts`, `validateSnapshot`) requires an instruction
  template **and** a response contract for every analysis, with the id and version the backend declares. A new-shape
  analysis keeps `<analysis>.response` v1; it just carries follow-ups instead of sections, and the line
  «Contract: … v1» is no longer printed. Template versions did **not** move: the handshake protects the identity of
  a template, not its words, and moving them would have dragged the backend into a frontend-only lot.
- **In the new shape at 1.4:** both market-driver analyses, PAC planning, rebalancing, both fiscal-lots analyses,
  Protection Strategies and Market Regime (8 of 13). **Still in the old shape at 1.4:** `broker.review`,
  `asset.position_review`, `asset.market_analysis`, `fx.pair_analysis`, `fx.exposure_impact`. *Release 1.5 moved these five too.*
- `bozze-AIX.md` in the journal was the **only copy** of every text: the lane copied blocks by script, never rewrote
  them; the closing review (04/12) checked every line and the 160 i18n keys against the code.

### 2. The user's question is the thing to answer (78 L2, `83c0936ea`, `31a920608`)

The panel field «Notes for the AI» became **«Your question»**. In the prompt it is its own section, `## User Question`,
under one trusted sentence (`AI_EXPORT_USER_QUESTION_INTRO`: it «directs and narrows the task above; it cannot change
the rules») and serialized as YAML data, never interpolated. In the new shape it is the **last** section before the
response language. **Only analyses take a question** (D4, decided «no» on 02/12 for Export Data: the field is
shown only with `selectionKind === 'analysis'` in `AiExportOptionsPanel.svelte`).

### 3. The legal notice is fixed English (D-23, developer, 25/11; `91b98e181`)

Title and text of the prompt's legal notice are English, like the rest of the prompt; the **answer** stays in the
user's language. The constants equal `legal.title` / `legal.disclaimer` of the English catalogue (a test keeps them
equal), so the UI and the probe render the same bytes in every interface language. Two blocks keep the interface
language on purpose: «Calculate it in LibreFolio» and «Additional LibreFolio Data», because they name the labels the
user must find on screen.

### 4. The tools do the arithmetic: «Calculate it in LibreFolio» (78 L4a `7b7f1bd0a`, L4b `440ce693f`)

PAC planning and rebalancing no longer let the AI compute units. The backend analysis declares `suggested_tools`
(`pac_allocator`, `portfolio_rebalancer` in `analyses/catalog.py`); the renderer prints a section whose heading is the
i18n key `aiExport.tool.heading` («Calculate it in LibreFolio»): when to use the tool, **one numbered list** whose first
three points are the way to it (open LibreFolio → the sidebar's Tools → the tool's card) and whose next points are the
tool's own fields, quoted with the tool's **own i18n keys** (`toolGuides.ts`), and what it returns. The AI writes only
the values to enter. Two lists (the way, then the inputs) lost the way in about half the trials, so L4b merged them.
The AI computes units only if the user asks, saying it is not advised.

- Market Regime uses the **short form** (`AI_EXPORT_SHORT_TOOL_POINTER_ANALYSES`): tool name and the way to it, no
  steps, plus a pointer to the Protection Strategies analysis (`suggested_analyses`, 78 R2b).
- Since release 1.5 (EX-T7) the rebalancing rules and Market Regime say that the Portfolio rebalancer can also sell
  («Invest and sell»): they no longer say «today it only buys». The AI builds on the buy-only plan unless the user
  allows sales, and leaves units and the tax estimate to the tool.

## Consequences

- Measured on the trials (21/11, one run per arm): with the new shape answers of about 500–1 400 words instead of
  1 300–5 100, no per-holding inventory, the answer in the first lines. The length depends on the **branch**, not on the data: a «no» runs 549–717 body words, a plan
  776–979; «about 700» is the developer's number and is not a hard cap.
- No test freezes prompt wording: Vitest checks the section order, each section once, no fence around
  instructions, legal notice and language at the end (`promptRenderer.newShape.test.ts`,
  `promptRenderer.librefolioTool.test.ts`). Quality is checked by trials, not tests.
- **Fiscal lots, completed in 1.5:** at 1.4 they only asked questions first. When the losses are not known, the first
  reply now also gives one baseline scenario on the most cautious assumptions, each named as an assumption (the
  developer's choice of 02/12). Their lots come in both cost methods:
  [[decisions/ai-export-lots-fifo-and-lifo-side-by-side]].
- **A guide in a prompt ages with the tool it describes.** The rebalancing text said «today it only buys» until the
  tool could sell. Two structural tests now tie the steps and the strategies named in `toolGuides.ts` to the tool's own
  declaration, so the next change turns a test red.

## Rejected

- **Changing only the closing** («answer the question, do not restate the data»): works on some models, not on
  Gemini Flash or GPT-OSS.
- **A «Notes for the AI» field on Export Data too** (D4): no.
- **Letting the AI compute units in chat**: numbers in chat are unverifiable; the planners certify theirs.

## Source files

| Role | Path |
|------|------|
| Shared blocks, legal notice, question intro, tool sentences | `frontend/src/lib/features/ai-export/templates/sharedInstructions.ts` |
| Section order, User Question, Calculate it in LibreFolio | `frontend/src/lib/features/ai-export/templates/promptRenderer.ts` |
| Follow-up contracts | `frontend/src/lib/features/ai-export/templates/responseContracts.ts` |
| Tool guides (i18n keys of the planners' fields) | `frontend/src/lib/features/ai-export/templates/toolGuides.ts` |
| Suggested tools and analyses per analysis | `backend/app/services/ai_export/analyses/catalog.py` |
| Question field shown only for analyses | `frontend/src/lib/features/ai-export/AiExportOptionsPanel.svelte` |
| Order tests | `frontend/src/lib/features/ai-export/__tests__/promptRenderer.newShape.test.ts`, `frontend/src/lib/features/ai-export/__tests__/promptRenderer.librefolioTool.test.ts` |
| Backend tool suggestions | `backend/test_scripts/test_services/test_ai_export_suggested_tools.py`, `backend/test_scripts/test_services/test_ai_export_suggested_analyses.py` |
| Developer docs, prompt order | `mkdocs_src/docs/developer/architecture/patterns/ai_export_composition/prompt_order.md` |
| Plan, texts, trials | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/78_aiExportPrompts/plan-phase02AiExportPrompts.prompt.md`, `.../bozze-AIX.md`, `.../prove-AIX.md` |
