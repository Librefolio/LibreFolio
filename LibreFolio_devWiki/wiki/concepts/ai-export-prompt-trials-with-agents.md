---
title: "Trying an AI Export prompt on real models: calibrate first, fix the grid before reading, one change per arm"
category: concept
date: 2026-12-04
tags: [ai-export, prompts, testing, trials, agy, sub-agents, privacy, method, project-78]
related:
  - decisions/ai-export-prompts-answer-first
  - decisions/ai-export-protection-and-market-regime
  - decisions/ai-export-versioned-snapshot-boundary
  - entities/ai-export-snapshot-service
  - sources/project78-71-ai-export-prompts-and-open-decisions
---

# Concept: trials of the answer, beside the probe of the prompt

## Two different checks

LibreFolio checks AI Export in two places that must not be confused:

| | The probe (skill `ai-export-probe-tuning`) | The trial (project 78) |
|---|---|---|
| Looks at | the **prompt** LibreFolio copies | the **answer** a model writes to it |
| Runs | the real renderer on a copied DB (`ai_export_real_prompt_probe.py`) | the copied prompt, pasted to a model |
| Measures | size, sections, coverage, Task Adequacy | where the answer starts, length, structure, correct figures, what a shorter text loses |
| In the test runner | helper code only (`utils ai-export-probe-helpers`) | never |

Neither freezes wording in a test ([[decisions/ai-export-versioned-snapshot-boundary]]). The trial method below is
what project 78 used to rewrite the prompts ([[decisions/ai-export-prompts-answer-first]]); the skill does not
describe it yet.

## Who answers

- **21/11/2026, sub-agents** (developer: «we can afford it»): a sub-agent simulates a chat assistant. It is told to
  ignore the project rules (CLAUDE.md, compressed style), to read one file — the user's message — and to write only
  the reply. Web search on public names only, never amounts.
- **From 23/11, only Antigravity (`agy`)**, «few and targeted» (developer): `gemini-3.8-flash-medium` (the strictest:
  it follows a contract to the letter) and `gemini-4-neon-medium`; GPT-OSS was the weakest (keeps the form, not the
  reasoning). Run from an empty folder, never with `--dangerously-skip-permissions`. `agy` is a CLI agent, not the
  Gemini app: results hold for the model. Calibration: the same prompt on Claude Sonnet through `agy` gave 1 480 words
  against 1 837–2 651 from the sub-agent, so the wrapper does not distort.
- The bench (`run_agy.py`, `metrics.py`, two preambles) lives in the journal, `78_aiExportPrompts/banco-agy/`; a copy
  is run **outside every repository**, because the messages hold portfolio data.

## The rules

1. **Calibrate first.** Run today's prompt. If it does not reproduce the defect (the item-by-item report), the bench
   is not measuring the problem.
2. **One change per arm**, then the full rewrite. A reference arm: Export Data plus the same question, the style the
   developer liked.
3. **The grid is written before reading the answers** — and since L5a also the **unit of each line**: two ambiguous
   units left two lines without a verdict. Typical lines: the answer in the first 70 words; words; headings, bold
   paragraph openers and tables; how many holdings open a heading or a row; causality labels; the final follow-up
   list; the «I am an AI» line where a decision is asked.
4. **Know the limits.** One run per arm gives no variance: a 100-word difference means nothing, 1 800 → 650 does.
   Three Sonnet repetitions per arm showed the distance between arms far larger than within one.
5. **Check the figures.** A verifier receives the exact message and the answer, lists every claim about the user's
   data, classifies it (read, computed, from the web, without basis) and recomputes the computed ones in Python; it
   was validated first on two known errors. **Check what a short text loses:** one reader extracts the key points of
   the long answer without seeing the short one; a second says, for each, whether the short answer of the same model
   has it (present, weakened, absent, contradicted).
6. **Two preambles, two questions.** `preamble.txt` forbids amounts in web searches — the only one allowed with real
   data. To learn what the **prompt alone** sends to the web, use `preamble-product.txt`, **fake data only**, then
   compare every logged query with the export's figures (none appeared in 17 searches over four trials, 23/11) and
   count the searches: a rule that makes them vanish is not good either.
7. **Count structure honestly.** `metrics.py` counts list lines starting in bold as headings; compare `#` headings
   plus bold-opened paragraphs, or a model that swaps one for the other looks restructured.
8. **Length depends on the branch.** A «no» answer and a plan differ by 200+ words on the same data; judge a length
   target per branch.
9. **A gate is tested on two versions of the same text.** «Do not judge the verdict on fake prices» holds for its
   sign, not for a flip between two versions on the same data.

## In release 1.5

Three analyses new to the answer-first shape were tried on invented data, each against a grid written before the launch
([[sources/release-1-5-ai-export]]). Two things to remember: an answer that searches the web runs long whatever the
prompt asks (812–1,015 words against 700), and with invented prices a news analysis cannot be judged, because the
real news does not fit them: mark that row «not exercised», not «passed».

## Privacy

Real figures stay out: the developer's real export is used only with the developer's explicit OK and the skill `real-data-copy`,
never written to the journal or the shared notes, and pages like this one quote no figure of it. At the lane's close
(04/12) the saved prompts and answers were deleted; only the outcomes, written in `prove-AIX.md`, remain. The scripts
that copied the prompt from the panel must be rewritten, the prompts regenerated on the fake DB.

## Source files

| Role | Path |
|------|------|
| The prompt probe (real renderer, copied DB) | `backend/test_scripts/diagnostics/ai_export_real_prompt_probe.py` |
| Probe skill | `.claude/skills/ai-export-probe-tuning/SKILL.md` |
| Probe workflow (developer docs) | `mkdocs_src/docs/developer/architecture/patterns/ai_export_probe_workflow.md` |
| Trials: method, grid, results | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/78_aiExportPrompts/prove-AIX.md` |
| The `agy` bench | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/78_aiExportPrompts/banco-agy/LEGGIMI.md` |
| How the plan tests | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/78_aiExportPrompts/plan-phase02AiExportPrompts.prompt.md` (§5) |
