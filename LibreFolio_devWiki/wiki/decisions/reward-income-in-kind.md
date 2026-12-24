---
title: "Reward: income in kind, a dividend reinvested the same day with no cash"
category: decision
status: resolved
date: 2026-11-23
tags: [transactions, reward, staking, income, lots, fifo, financial-math, brim, issue-90, project-79, release-1.4]
related:
  - decisions/rewards-apart-or-in-lots
  - problems/same-day-income-counted-as-new-capital
  - decisions/lots-fifo-and-lifo-one-request
  - decisions/fifo-v4-income-eligibility-d1
  - concepts/d1-income-eligibility-window
  - concepts/3-pool-cash-model
  - decisions/yield-on-cost-definition
  - decisions/linked-charges-child-to-parent
  - decisions/financial-math-one-home
  - concepts/import-todo-signals
  - entities/fifo-lot-engine
  - entities/native-cash
  - sources/release14-rewards-lifo-global-view-2026-11
---

# Decision: a Reward is income in kind

## Context

Issue #90 (22/11/2026): a user staking a crypto token receives a few units every epoch. Before 1.4 DIVIDEND and
INTEREST took only cash, so a reward was a positive ADJUSTMENT: a lot at cost zero, no income, «missing cost» flagged.
The user asked for a «staking reward» type spread over the existing lots.

The tax study of project 79 (`analisi-fiscale-STK.md`, 23/11/2026) split the request in two questions: **what cost**
the units carry (value on receipt or zero) and **what identity** they have (a dated lot of their own, or merged into
the old lots). Almost every system sampled (Italy, Germany, the US, the UK, the majority French reading) taxes a reward
as **income at its market value on receipt**, and that value becomes the cost of the units (read from the primary
text for Germany; from secondary sources for Italy, where the circular is silent on the cost; unverified for the UK).
The study is a reading of texts, not tax advice. The decisive point was
information: from a dated lot at its value every other view can be derived (cost zero, the average-cost pool, the
merged view); from merged lots the date and the value are lost for good.

## Options considered

| Option | Dated lot at value | Right return | Migration | Verdict |
|---|---|---|---|---|
| ADJUSTMENT at cost zero (the old way) | date yes, cost no | total yes, but «missing cost» and no income | no | rejected |
| ADJUSTMENT with `cost_basis_override` = value | yes | **no**: a positive ADJUSTMENT with a cost is a **capital contribution** in the engine; the reward would vanish from the gain | no | rejected |
| ADJUSTMENT + an «income in kind» flag | yes | yes | yes, a new column | a type hidden inside another |
| **A new type `REWARD`** | yes | yes | **none**: `transactions.type` is a string column with no CHECK | **chosen** |

The name `REWARD` (developer, 23/11/2026) is wider than `STAKING_REWARD` on purpose: staking, platform «rewards»,
learning rewards and airdrops follow one rule.

## Decision

**A `REWARD` of q units worth V on receipt is exactly a DIVIDEND of V reinvested the same day in a BUY of q units at
V/q, with no cash moving.** That equivalence is the specification; each part of the system behaves as for the pair:

| Part | Behaviour |
|---|---|
| Lots (FIFO and LIFO) | opens a lot dated on the day of receipt at unit cost V/q (`_apply_reward` = `_apply_buy` at the value, in `cost_basis_currency`) |
| Average cost | enters the pool at V |
| Income | V is income of the day, per position and per broker |
| Capital | no contribution: not a deposit |
| Cash | no movement; K and R of the [[concepts/3-pool-cash-model]] stay as they are |
| Returns (TWR, MWR, ROI) | no external flow: the reward is return |

**The golden test** (`test_reward_equivalence.py`, `1fc999b3f`): a ledger with a REWARD gives the same NAV, P&L,
income, positions, realized sales and period identity as the same ledger with DIVIDEND + BUY on that day. Since the
STK1-1 fix it also compares the K/R split; only `acquisition_funding` differs by construction (the pair buys with
cash, the reward does not) — see [[problems/same-day-income-counted-as-new-capital]].

### The rules of the type

- **Signs** (`TX_TYPE_METADATA`): asset required, cash forbidden, quantity positive, `amount` 0. The value lives in
  `cost_basis_override` (**per unit**) and `cost_basis_currency`, the same fields as an incoming ADJUSTMENT or
  TRANSFER. `cost_basis_mode = required_qty_pos`, `event_compatible = False`, no `charge_role` (no linked FEE: the
  platforms already net the pool fee; [[decisions/linked-charges-child-to-parent]] also forbids a type change of a
  saved Reward).
- **No Auto cost.** `cost_basis_auto: False` in the type table; rule 12c refuses `auto` / `auto-detail` with
  `costBasisAutoNotAllowed`. The pool's average cost is not the value on receipt.
- **A missing value is refused at save** (`costBasisRequired` on `cost_basis_override`, pinned by `TestRewardSaving`
  in `test_transactions_api.py`), like an incoming ADJUSTMENT. An explicit **0 is valid**
  (the user's choice, the French zero-cost reading): income 0, no warning. The engine stays defensive: a row without a
  value opens a lot at cost 0, is reported as `MISSING_COST_BASIS` (no new code), and its income is **unknown, never
  zero**.
- **One rule for income.** `financial_math/income.py` (`91534811d`) is the only place that says what a transaction
  earns: DIVIDEND and INTEREST their `amount`; REWARD `cost_basis_override × quantity` in `cost_basis_currency`, or
  `None` when unknown. Summary, positions, income history (`IncomeHistoryPoint.reward`), Yield on Cost, lots analysis,
  native cash (`in_kind` channel, never in balances) and the AI Export income timeline all read it
  ([[decisions/financial-math-one-home]]).
- **Where the income goes in the lots** (Q-D): to the lots the broker held at the close of D-1, like a dividend
  ([[concepts/d1-income-eligibility-window]]); when there are none (an airdrop, a learning reward) to **the lot the
  reward opens itself** (rule `REWARD_OWN_LOT`), never orphan income.
- **Yield on Cost** (Q-H): a reward with nothing held the day before is the purchase of the position, not a return: it
  stays out of the numerator and its value stays in the average cost. A position made only of an airdrop shows 0 %.
- **Slashing** (units lost as a penalty) stays a negative ADJUSTMENT with no value. Rewards already saved as
  ADJUSTMENT stay as they are (Q3): to convert, clone or reimport.

### The value on receipt

In this order: the value the imported file states; the value the user writes; otherwise a **suggestion from the
price history**. One reader serves the form and the bulk «Fill from price history» button:
`POST /assets/prices/reward-values` (`backend/app/services/assets/reward_values.py`, STK-4b, `c5bea1778`). It reads the
asset's **close of that very day** — never the day before or after — per unit (close ÷ quote base quantity), in the
price's own currency, never converted. A day without a close returns `NO_PRICE_THAT_DAY`, an asset without history
`NO_HISTORY`: nothing is ever invented. The form's first suggestion (STK-2a) read the previous day; `efc79ca86`
aligned it.

### Imports

Every plugin that recorded a reward in kind maps it to `REWARD`, with the file's value when it has one
(Subtotal or native amount ÷ quantity, rounded with `round_computed_value`):

| Plugin | Rows | Value |
|---|---|---|
| Coinbase | staking income, rewards income, learning reward | from the file |
| Crypto.com | crypto rewards, earn interest, card cashback | from the file; a reward with no crypto amount is **not imported** and a warning names it (no more fake cash INTEREST) |
| Freetrade | free share (`FREESHARE_ORDER`) | price per share; no cash taken from the account any more |
| Bitvavo, CoinTracking | staking | none in the file: `reward_value` todo, filled by the user or the bulk button |
| Generic CSV | `REWARD`, `staking`, `airdrop`… | the `reward_value` todo when missing ([[concepts/import-todo-signals]]) |
| Revolut (Revolut X, 01/12/2026, `ff8736a82`) | staking reward | none: the todo |

Bitvavo and CoinTracking moved to `REWARD` only together with the fill button (S4-Q4), so no import got worse in
between. Bitvavo's «Distributed» staking rows had never been imported: fixed in passing. A CoinTracking fee on a
reward row stays a free FEE.

**Duplicates.** The duplicate key compares the type, so a file imported before 1.4 would have doubled every reward.
`brim/duplicates.py` holds `_EQUIVALENT_TYPES`: REWARD ↔ ADJUSTMENT and REWARD ↔ BUY. The old row is flagged as a
**likely** duplicate (unselected) when its description contains the new one (the old rows end with « (Value: …)»,
stripped by `_REWARD_VALUE_NOTE_RE`), otherwise **possible** (selected). The user decides.

## Consequences

- No migration; the type became selectable as soon as `api sync` carried the value, so STK-1 (engines) and STK-2a
  (form) were merged together (`11b18946a`, 23/11/2026).
- The Growth chart's income view has a rewards series of its own (magenta `--lf-cat-index`, contrast checked in both
  themes); the lots charts mark rewards with their own `LotTimelineEventKind.REWARD`.
- The Lots table gathers the lots opened by rewards at one broker into one collapsible row, «N rewards», with column
  sums of the backend's lots (frontend exception D-MF6(b), declared in `rewardLotGroups.ts`); a lone reward lot stays a
  normal row and carries a **Reward** tag (lane 86, `76276b73b`). In the merged view a lot lists the rewards it took
  in (`5a09a2826`). The two lots views: [[decisions/rewards-apart-or-in-lots]].
- The AI Export counts rewards in the income timeline at their value on receipt, with `units` on REWARD rows only and a
  `reward_count`; its total must equal `period_income` — a release gate of 1.4 (STK-5, `fc5597334`).
- Linked to the reward work, a defect of the cash split was found and fixed:
  [[problems/same-day-income-counted-as-new-capital]].

> *2026-12-24:* since 1.5 a Reward can also be the **parent** of a fee or a tax
> ([[decisions/linked-charges-child-to-parent]]), and the Trade Republic importer books the crypto staking deliveries as
> rewards, at the price in the file.

## Source files

| Role | Path |
|------|------|
| The one income rule | `backend/app/services/financial_math/income.py` |
| Type table | `backend/app/schemas/transactions/type_metadata.py` |
| Rule 12c (no Auto) | `backend/app/schemas/transactions/transactions.py` |
| Lot engine (`_apply_reward`, `REWARD_OWN_LOT`) | `backend/app/services/financial_math/fifo/engine.py` |
| Yield on Cost (Q-H) | `backend/app/services/financial_math/yield_on_cost.py` |
| Value on receipt reader | `backend/app/services/assets/reward_values.py`, `backend/app/api/v1/assets/prices.py` |
| Form suggestion | `frontend/src/lib/features/transactions/form/rewardValue.ts` |
| Duplicates | `backend/app/services/brim/duplicates.py` |
| Import todo | `backend/app/services/brim_providers/_brim_io.py` |
| Reward lots group | `frontend/src/lib/features/brokers/lots/rewardLotGroups.ts` |
| AI Export income | `backend/app/services/ai_export/components/portfolio_income.py` |
| Golden test | `backend/test_scripts/test_services/test_financial_math/test_reward_equivalence.py` |
| Other tests | `backend/test_scripts/test_services/test_financial_math/test_income_value.py`, `backend/test_scripts/test_services/test_financial_math/test_native_cash_in_kind.py`, `backend/test_scripts/test_services/test_financial_math/test_lots_reward_income.py`, `backend/test_scripts/test_services/test_financial/test_fifo_reward.py` |
| Theory page | `mkdocs_src/docs/financial-theory/instruments/transaction-types/reward.en.md` |
| Plan and tax study | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/79_stakingRewards/plan-phase02StakingRewards.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/79_stakingRewards/analisi-fiscale-STK.md` |
