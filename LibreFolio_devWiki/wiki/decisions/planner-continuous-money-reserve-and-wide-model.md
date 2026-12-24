---
title: "Planner: money is continuous in SCIP, each rounded posting keeps one minor unit back, and a wide model answers when the prudent one says «impossible» — the reserve stays, in both Tools"
category: decision
status: resolved
date: 2026-12-02
tags: [backend, pac-allocator, rebalancer, planner, scip, rounding, reserve, limits, proof, exact-arithmetic, release-1.4, project-67]
related:
  - features/F-108
  - features/F-107
  - decisions/pac-rounding-against-the-plan
  - decisions/rebalancer-cash-rule-one-balance-per-cell
  - decisions/planner-limits-on-target-entries
  - decisions/planner-proof-labels-local-optimum-margin
  - decisions/pac-scip-searches-exact-replay-certifies
  - sources/project67-rebalancer-ingest-2026-12
---

# Decision: continuous money, a reserve per posting, a prudent and a wide model

## Context

Until 1.3 the PAC wrote every rounded posting into SCIP as an integer number of minor units, rounded against the plan
([[decisions/pac-rounding-against-the-plan]], «the same direction inside SCIP»). On the Rebalancer's G5 fixture
(16/11/2026) 32 of 128 variables and 100 of 238 rows existed only to round postings, and with the new cash rule
([[decisions/rebalancer-cash-rule-one-balance-per-cell]]) the rare runs that closed closed on false values. The
developer asked (16/11): «possiamo trattare il problema come continuo e poi arrotondare il risultato al centesimo […]?»

## Options Considered

Measured on G5, 20 solver seeds, 30 s, first stage (`specifica-REB.md` §16.6):

| | Cents inside SCIP | Continuous, rounded at the end | Continuous, one minor unit kept per posting |
|---|---|---|---|
| Proof closed | 2 of 20, both on false values | 20 of 20 | 20 of 20 |
| A cell short after rounding | never | 16 plans of 20, by 1–3 cents | never (0 of 124) |

The third column was chosen. Shares stay whole: only **money** is continuous — a buy's cost, its fee, a conversion's credit.

## Decision

**1. Continuous money with a reserve** (row 6 of lot CR, `a1cb381c8`, 16/11/2026; both Tools since SLIP). A buy's debit,
its fee and a conversion's credit enter their cells as exact amounts, each less a **reserve of one minor unit** where the
posting can round (`posting_reserve.py`; families `buy_debit`, `buy_fee`, `fx_credit`; since 1.5
also the postings of a sale and of its taxes). A posting whose every possible
amount is a whole number of minor units keeps nothing back (an amount order in steps of one euro, a fixed 5 € fee). The
exact replay still rounds each posting once, against the plan. «Proven» now means **optimal for the continuous problem**
(developer, 16/11: «per me è già sufficiente», §16.7).

**2. Compare like with like.** SCIP's value and the published value of the same plan differ by a few cents by
construction. The replay therefore gives a second value, «as the solver sees it» (`evaluation/solver_view.py`): each
posting at its exact amount less its reserve, in exact arithmetic. Stage pins, D4's «no worse before a tie-break» and the
bound check read it; the result publishes the rounded one.

**3. A prudent and a wide model** (lot ZB, `70b4da1ba`, developer's decision of 17/11, §16.16). The prudent model asks a
cash limit to hold in the worst rounding case, so a band of zero width (minimum = maximum on a cash cell) could read
«impossible, proven» while a plan exists. The developer, between «no plan, widen the band» and «accept the gap with a
note»: «entrambe vanno bene, e parliamo di pochi centesimi quindi direi la 2». So, per run (`planner._single_run`):

```mermaid
flowchart TD
    P["Prudent model<br/>(reserves; limit rows with a tolerance margin)"] -->|plan| A["Published: limits hold to the cent"]
    P -->|infeasible| W["Wide model (outer=True):<br/>every plan the replay could accept"]
    W -->|plan the replay accepts| B["Published, never proven;<br/>top-ups first, then a note per cash limit missed"]
    W -->|plan the replay refuses| N["«No plan found»"]
    W -->|infeasible| I["«Infeasible», proven"]
```

The wide model reads a minimum with the reserves and a maximum without them. A cash cell its plan ends outside a limit by
at most one minor unit per rounded posting gets the note `allocation.cash_limit_exceeded_by_rounding` with the amount;
since ZB-c the limit is read after the rounding top-ups are added, so a cell the top-up brings back carries the top-up
alone. The CHANGELOG's «found counting the rounding in its favour» is this model.

**4. The reserve stays, in both Tools** (02/12/2026). During SLIP, removing the reserve «del tutto» was put to the
lane and the consultant (relayed by the coordinator; the consultant's note records two different wordings of the
request, PAC only or both Tools). The consultant measured it on the 24 tight requests of §16.16 (one Broker, two shares at 9.995 € with a
5 € fee, cash 29.98–30.03 €, minimum = maximum bands): reserve on, 11 plans; **reserve off, 0** — 20 «impossible,
proven» and 4 «no plan». Four were clean drafts payable to the cent (30.00 € of cash under a 0–0 band, wrongly proven
impossible). The developer then reversed it: «se serve per non rompere i plan, allora rimettila a entrambi: devono essere
uniformi. Il PAC è un sotto-problema del Ribilanciatore, che è un sotto-problema del Ribilanciatore con vendita».
`RESERVE_ENABLED = True`; the switch exists only for tests that measure the model without it.

## Consequences

- The proof closes far more often, and the published plan is still exact to the cent: no cell left short by rounding,
  no value created ([[decisions/pac-rounding-against-the-plan]] keeps its table of directions; only its in-SCIP integer
  rows are gone — `FX_CREDIT_POSITIVE` remains, as a row on the continuous credit).
- **The price of the reserve**: a plan may keep up to one minor unit per rounded posting unspent. With the reserve on,
  two small control cases publish «proven optimal» without buying everything the cash pays to the cent; the developer
  confirmed on 02/12 that this is fine.
- A plan of the wide model is never «proven»; its margin is not computed
  ([[decisions/planner-proof-labels-local-optimum-margin]]).
- The prudent model also carries a tolerance margin on large cells (`constraints/limits._tolerance_margin`) that the wide
  model does not.
- Residual seen after SLIP (REB-MEASURE, 05/12/2026): three «Balanced» requests of 198 stay not proven because the plan
  SCIP held spends a few thousandths of the reserve (class A) or SCIP's point sits 6.6e-5 below the model (class B). Not
  fixed in 1.4.

## Source files

| Role | Path |
|------|------|
| Reserve per posting, `RESERVE_ENABLED` | `backend/app/services/pac_allocator/posting_reserve.py` |
| Cash cells with continuous money | `backend/app/services/pac_allocator/constraints/cells.py` |
| Value «as the solver sees it» | `backend/app/services/pac_allocator/evaluation/solver_view.py` |
| Prudent and wide limit rows | `backend/app/services/pac_allocator/constraints/limits.py` |
| Wide model run, notes, top-ups first | `backend/app/services/pac_allocator/planner.py` |
| Overshoots and top-ups | `backend/app/services/pac_allocator/evaluation/evaluator.py` |
| Issue `allocation.cash_limit_exceeded_by_rounding` | `backend/app/services/pac_allocator/issues.py` |
| Tests | `backend/test_scripts/test_services/test_pac_planner_cents_outside.py`, `backend/test_scripts/test_services/test_pac_planner_planner.py` |
| Specification §16.6, §16.7, §16.16 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/specifica-REB.md` |
| SLIP plan, «Decisione del developer sulla riserva» | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step8Slip.prompt.md` |
