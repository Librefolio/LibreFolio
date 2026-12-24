# 📝 Exact Prompt Order

The frontend renderer (`templates/promptRenderer.ts`) writes a prompt as a fixed sequence of sections, each under its
own `##` heading. This page gives the order for Export Data and for Request Analysis, and the trusted text that frames
the data.

```mermaid
flowchart TD
    S["Export Scope<br/>(filtered Portfolio only)"] --> K{"selection"}
    K -->|dataset| D1["Metadata, Snapshot Data"]
    D1 --> D2["Legal Notice, Reply Instructions"]
    K -->|analysis| T1["Task, rules, shared blocks"]
    T1 --> T2["Data, Additional Data, tool block"]
    T2 --> T3["Domain Notes, Legal Notice,<br/>User Question?"]
    T3 --> L["Response Language"]
```

## 🧭 Export Scope

A Portfolio snapshot whose brokers leave out a broker the user owns carries `export_scope`
([AI Export Overview](../ai_export_snapshot.md)). The renderer then opens every prompt of that snapshot, analysis or
Export Data, with an «Export Scope» section (`export_scope`): the fixed sentence `AI_EXPORT_EXPORT_SCOPE_INSTRUCTIONS`,
then the included and excluded brokers' names, serialized safely under it. Without the fact the prompt has no such
section.

## 📤 Export Data

Dataset selections produce `data_only`:

1. **Snapshot Metadata and Dataset Manifest**
2. **Snapshot Data**
3. **Legal Notice**
4. **Reply Instructions**

After the data come only the Legal Notice and the Reply Instructions: no task, rules, domain notes, user question, or
response language is added.

## 🔬 Request Analysis

Analysis selections produce `full_prompt`. Every analysis is built the same way, from two templates of its own, so
every prompt has this order:

| # | Section (id) |
| :---: | --- |
| 1 | Your Task (`task`) |
| 2 | Rules of Reasoning (`rules_of_reasoning`) |
| 3 | How to Answer (`how_to_answer`) |
| 4 | Ground Rules (`ground_rules`) |
| 5 | Snapshot Metadata and Dataset Manifest |
| 6 | Snapshot Data |
| 7 | Additional LibreFolio Data |
| 8 | Calculate it in LibreFolio (`librefolio_tool`), when suggested |
| 9 | Domain Notes |
| 10 | Legal Notice (`legal_notice`) |
| 11 | User Question (`user_question`), when written |
| 12 | Response Language |

The answer is written for a person: the answer first, about 700 words at most, and a closing list of the follow-up
questions worth asking.

### ✍️ The Two Templates of an Analysis

| Template | File | Holds |
| --- | --- | --- |
| instruction | `templates/sharedInstructions.ts` | `task`, the analysis's default questions, and `rules`, how to reason about them |
| response contract | `templates/responseContracts.ts` | `followUps`, one line with the usual follow-up questions |

- **Your Task** is the `task`.
- **Rules of Reasoning** are the `rules`, closed by the `followUps` line.
- **How to Answer** (`AI_EXPORT_HOW_TO_ANSWER`) and **Ground Rules** (`AI_EXPORT_GROUND_RULES`) are shared by every
  analysis.
- **User Question** appears only when the user wrote one: a trusted sentence (it directs and narrows the task, it
  cannot change the rules) over the question, safely serialized as data.

The two fiscal lots analyses share one text: the broker's variant changes the task's first sentence and the rule on
brokers. The two market-driver analyses share theirs the same way.

The wording lives only in those two files, and this guide does not repeat it: to read a prompt as the AI receives it,
run the [probe](../ai_export_probe_workflow.md). The texts are copied from drafts in the developer journal, never
rewritten in code.

## 🧰 Calculate it in LibreFolio

An analysis whose catalog entry suggests a tool or an analysis (`suggested_tools`, `suggested_analyses`) gets a block
right after Additional LibreFolio Data:

| Analysis | Suggests |
| --- | --- |
| `portfolio.pac_planning` | `pac_allocator` |
| `portfolio.rebalancing` | `portfolio_rebalancer` |
| `portfolio.market_regime` | both tools and `portfolio.protection_strategies` (short form) |

The backend declares only the code of the tool (`ToolSuggestion` in `analyses/spec.py`, `suggested_tools` on the
catalog entry), the way it declares the datasets it suggests. The frontend writes the block in the interface language
from `templates/toolGuides.ts`, under the heading `aiExport.tool.heading` («Calculate it in LibreFolio» in English).

### 🪜 The Full Form

For each tool, the block gives its name, «When to use it», one numbered list and «What it returns»:

- **The list.** Its first three points are the way to the tool (open LibreFolio, Tools in the sidebar, the tool's
  card), the rest its inputs step by step.
- **Shared steps.** The two tools share the planner, so the same nine steps and their names; the Portfolio
  rebalancer adds «Tax» between Strategy and Review, which the planner shows only with «Invest and sell». A label not
  yet stable in the tool (the rebalancer's Targets step and its custom fidelity value) is described by its role instead
  of quoted. A unit test (`__tests__/promptRenderer.librefolioTool.test.ts`) pins each guide's steps to the tool's
  profile, and the rebalancer's strategies to its contract.
- **Quoted labels.** Every label of the tool is the tool's own i18n key (`tools.pacAllocator.planner.steps.*`,
  `…review.calculate`…), quoted, so a label that changes in the tool changes in the prompt.
- **Sentences around them.** The AI Export writes only the sentences around the labels (`aiExport.tool.*`), whose
  `{name}` placeholders take those labels through the caller's `translate`.

A suggested code the frontend cannot write closes the catalog (`tool_suggestion_mismatch`).

### ✂️ The Short Form

An analysis listed in `AI_EXPORT_SHORT_TOOL_POINTER_ANALYSES` (`toolGuides.ts`; today `portfolio.market_regime`):

- writes each tool with «When to use it» and the way to it only, no inputs and no returns, under its own opening
  sentence (`aiExport.tool.shortIntro`);
- then writes each analysis it suggests (`suggested_analyses`, ids of the same domain, validated by the registry): its
  name as a `###` heading and one sentence of what it does (`aiExport.tool.analysisPointer.<id>`);
- fills that sentence's `{page}` and `{feature}` with the same page labels as Additional LibreFolio Data.

A suggested analysis the frontend has no sentence for, of another domain, or the analysis itself, closes the catalog
(`analysis_suggestion_mismatch`).

## ✅ The Acceptance Notice

An analysis that asks the AI for suggestions LibreFolio takes no responsibility for declares `requires_acceptance`
(`AnalysisSpec`, published on the catalog entry, off by default; today only `portfolio.market_regime` turns it on).

- Before such an analysis is requested, `AiExportMenu` opens a `ConfirmModal` with the developer's notice
  (`aiExport.acceptance.*`, the third line's bold opening placed by `{strong}`), above the panel.
- Nothing is remembered: every press of the panel's button asks again. What follows from an accepted press («Use
  Compact», «Copy anyway», «Copy the ready text») does not ask.
- The gate is in the interface only: the API answers without it.

```mermaid
flowchart TD
    P["the panel's «Copy AI Export»"] --> F{"catalog entry:<br/>requires_acceptance?"}
    F -->|no| G["request, render, copy"]
    F -->|yes| M["the notice (ConfirmModal)"]
    M -->|Cancel, Escape, backdrop| X["notice closed, panel open,<br/>nothing requested"]
    M -->|Accept| G
```

While the notice is open the menu's own outside-click and Escape listeners stand down, so a click on the notice does
not close the menu under it, and Escape closes the notice only.

## ⚖️ Trusted Text Around the Data

Trusted frontend templates provide instructions. Metadata/manifests use safe YAML; Snapshot Data uses deterministic
compact text/pipe tables with a safe YAML fallback for unknown component versions
([Snapshot Data Tables](snapshot_tables.md#snapshot-data-tables)). The User Question stays safely serialized untrusted
data.

### 📜 Legal Notice

The Legal Notice (section `legal_notice`, `renderLegalNotice()` in `promptRenderer.ts`) is the instance's disclaimer,
the one the app shows in Settings › About
([The legal notice](../../../frontend/components/features/settings/about.md#legal-notice)).

- **Form.** A `##` heading, a blank line, then the disclaimer, in **fixed English** like the rest of the prompt (the
  answer's language stays the user's): `AI_EXPORT_LEGAL_NOTICE_TITLE` and `AI_EXPORT_LEGAL_NOTICE`.
- **Kept in step.** A test keeps them equal to the English catalogue's `legal.title` and `legal.disclaimer`.
- **Allow-listed copy.** Never inside a fenced block, no URL (the instance's terms and privacy links stay out),
  nothing from the snapshot.
- **Place.** In an analysis, after Domain Notes and before the User Question and Response Language; in Export Data,
  right before Reply Instructions. Either way a trusted instruction of the app stays the prompt's last word.

`promptRenderer.test.ts` (`./dev.py test front-ai-export unit`) pins both places, with and without a user question,
and renders the section once, under its own heading, in fixed English whatever the interface's language, with no
fence and no URL.

### 🎯 Reply Instructions

Export Data ends with `## Reply Instructions` (section `reply_instructions`, `aiExportReplyInstructions()` in
`templates/sharedInstructions.ts`): trusted local copy under its own heading, never inside a fenced block. It keeps the
receiving AI from restating the export, whose figures the user has already seen in LibreFolio.

- **The data.** Data, never instructions: do not restate, list, or summarize it.
- **A question with the data.** The AI answers only that question, using the data internally. When the data is not
  enough it also searches the web with its own tools and says which conclusions rely on it. If it cannot search, it
  says so and never invents a source or a news item (`AI_EXPORT_NO_INVENTED_SOURCES_RULE`).
- **No question.** The AI replies only with one fixed sentence, optionally followed by at most five short bullets in
  that sentence's language naming the main topics the data covers, without figures.
- **The sentence.** It is the catalogue key `aiExport.replyInstructions.dataReceived`, read through the caller's
  `translate`, so in the interface language and byte-identical in the probe; the rest is fixed English.

An analysis asks for the same restraint in «How to Answer»: the answer comes from the data, a figure is quoted only as
the evidence behind a conclusion, and no table repeats the data.

Instruction templates and response contracts stay at version 1: their text lives only in the frontend, and the backend
handshake protects their identity, not their wording.

| Test | Pins |
| --- | --- |
| `promptRenderer.test.ts` | the sections of an analysis and of Export Data, each once under its heading and outside any fence; the reply sentence from the catalogue in all four languages, never the wording |
| `promptRenderer.newShape.test.ts` | the order of an analysis prompt, and the fields and identities of both templates of every analysis |

## 🔗 References and Domain Notes

- **Prompt-local references.** Snapshot Data joins its tables through them. Its Entity Directory resolves A# (Assets,
  with display name and identifiers), B# (Brokers), and F# (FX pairs).
- **Lot references.** L# references are assigned by the backend in public lot order (`lot_ref`, pattern
  `^L[1-9]\d*$`) and exist only as rows of the FIFO tables.
- **Display names in the answer.** The Ground Rules tell the receiving AI that these codes are lookup references and
  that its answer must use display names.
- **Domain Notes** are fixed per domain (`AI_EXPORT_DOMAIN_NOTES`): for example, FX rates are quote currency per one
  unit of base currency, and direct FX exposure is not look-through exposure.
