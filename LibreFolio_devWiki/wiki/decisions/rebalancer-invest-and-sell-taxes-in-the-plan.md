---
title: "Rebalancer «Invest and sell»: sales inside the same model, and a tax that belongs to the plan — foreign withholding, offset by scope and basket, then the domestic rate"
category: decision
status: resolved
date: 2026-12-22
tags: [backend, frontend, rebalancer, planner, scip, sales, tax, cost-basis, release-1.5]
related:
  - features/F-108
  - decisions/planner-one-score-objective
  - decisions/rebalancer-cash-rule-one-balance-per-cell
  - decisions/planner-continuous-money-reserve-and-wide-model
  - decisions/broker-operating-profile-json-document
  - decisions/financial-math-one-home
  - problems/planner-limit-cut-plan-kept-useless-moves
  - problems/scip-false-proof-three-causes
  - sources/release-1.5-planner-2026-12
---

# Decision: the plan can sell, and it estimates its own taxes

## Context

Release 1.4 delivered the Rebalancer as «Invest only»: a position above its target stayed there. Release 1.5 opens the
second policy, `invest_and_sell`. A sale brings money to spend, but also a fee and, on a gain, a tax. The tax is the
difficult part: a loss on one sale can cancel the tax of another, so the tax of a single sale is not known until all the
sales are. The search must know it while it chooses, because it is money the plan loses. The app calls the result a prudent
estimate, not a tax calculation.

## Options Considered

- **How to write the tax of a basket in the model.** The 1.4 design used only «at least» rows, since the tax is a maximum of
  linear terms. The delivered model bounds it from both sides (below).
- **Who holds the tax rules.** The formulas know scopes, baskets, rates and losses, and no country: which sale goes in which
  basket is the user's choice.

## Decision

**What the plan may sell.** At most what the Broker holds, never short (`SELL_WITHIN_INVENTORY`). One Asset is bought or
sold, never both, on all the Brokers at once (`NO_ASSET_BUY_AND_SELL`). A plan can start with no money to invest, since the
sales bring it.

**Three layers of tax**, in this order (`financial_math/taxes.py`, used by the replay and written as rows in the model):

1. **Foreign withholding**: a part of each gain, taken from the money of that sale, whatever the Broker's regime.
2. **Offset**, by *scope* and *basket*. Each Broker that withholds the tax (`administered`) is a scope of its own; all the
   others (`declarative`) form one scope, the income the user declares. In a basket the losses of earlier years are used
   first, then those of the plan. A gain in no basket is taxed whole, which is the default for every Asset.
3. **Domestic rate** on what is left.

Example with invented figures: a gain of 300 €, 100 € of losses carried from earlier years, a rate of 26 %: 200 € are
taxable, the tax is 52 €.

**Who pays, and from where.**

| Regime of the Broker | Posting | Effect on the cash |
|---|---|---|
| `administered` | `broker_withheld_tax` | the money leaves the account |
| `declarative` | `self_reserved_tax` | the money stays on the account, but the plan cannot spend it |

**The tax has one value in the model, bound from below and from above.** A lower bound alone is not enough: a tax higher
than its formula would help a plan that wants less cash, and the exact replay would then refuse the plan. This is why the
offset needs a yes/no variable, only where a loss can reach the basket.

**The gain is computed on exact amounts**, not on the rounded postings; each tax is then rounded up once, in the currency of
the cell that pays it.

**A gain before the calculation.** The `preview` operation returns the unrealized gain of every position, before fees and
taxes (`unrealized_gain` in `financial_math/returns.py`), also when the scenario is not complete yet. The «Value» column
next to it is computed in the page, because it follows the user's typing: a declared frontend exception
(`positionValue.ts`).

## Consequences

- **The order of the steps gains the sales**: deposits, sales, conversions, transfers, purchases, as far as the balances
  can pay (`plan_sequence.py`). A sale whose fee is higher than its proceeds is a step that spends money.
- **A step never blocks on a condition that depends on a later choice.** «No money to invest» used to stop the Cash step.
  It is now a problem of «Invest only», reported at the Strategy step, where the user can choose «Invest and sell».
- The result has four tax lists: per basket, per scope, the money to set aside, and gains and losses per Asset type (split
  by the type composition of each Asset).
- The reserve for rounding covers the postings of a sale and its taxes
  ([[decisions/planner-continuous-money-reserve-and-wide-model]]).
- A tax to set aside that could stay in more than one account needed a tie-break of its own
  ([[problems/planner-limit-cut-plan-kept-useless-moves]]).
- **Measured on invented portfolios** (22/12/2026, before the finishing pass and before the cures of
  [[problems/scip-false-proof-three-causes]]; one run for each large shape): with one or two currencies the
  plans with taxes are proven within 30 s, up to 12 Assets on two Brokers. With three currencies, from 5 Assets on two
  Brokers up, they are published as «Local optimum», at most 0.36 € from the best.
- The model of the PAC did not change: 144 models compared before and after the sales are the same, text included.
- **A defect only real data could show**: the row per Asset type first accepted only lower-case codes, while the catalogue
  writes `ETF` or `STOCK`. A plan with sales failed; every fixture used an invented lower-case type (`273708f0d`). A fixture
  for a field that carries a catalogue value takes the value from the catalogue.

## Source files

| Role | Path |
|------|------|
| Tax formulas | `backend/app/services/financial_math/taxes.py` |
| Realized and unrealized gain | `backend/app/services/financial_math/returns.py` |
| Who meets whom, which cells pay | `backend/app/services/pac_allocator/evaluation/tax_lines.py` |
| Taxes of a plan, exact | `backend/app/services/pac_allocator/evaluation/taxes.py` |
| Rows in the model | `backend/app/services/pac_allocator/constraints/taxes.py`, `backend/app/services/pac_allocator/constraints/inventory.py` |
| Tax lists of the result | `backend/app/services/pac_allocator/tax_report.py` |
| Order of the steps | `backend/app/services/pac_allocator/plan_sequence.py` |
| Tax step, tax summary | `frontend/src/lib/features/tools/pac-allocator/planner/steps/TaxStep.svelte`, `frontend/src/lib/features/tools/pac-allocator/planner/result/TaxSummary.svelte` |
| Value of a position (declared exception) | `frontend/src/lib/features/tools/pac-allocator/planner/positionValue.ts` |
| Tests | `backend/test_scripts/test_services/test_pac_planner_sales.py`, `backend/test_scripts/test_services/test_pac_planner_taxes.py`, `backend/test_scripts/test_services/test_pac_planner_taxes_model.py`, `backend/test_scripts/test_services/test_pac_planner_tax_rows.py` |
| Measurement probe | `backend/test_scripts/diagnostics/rebalancer_sales_probe.py` |
| Developer page | `mkdocs_src/docs/developer/backend/pac_allocator/pipeline.md` |
| User page | `mkdocs_src/docs/user/tools/portfolio-rebalancer/strategy.en.md` |
| Plan, measurement | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/plan-phase1.5Planner.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/notes/misura-C3.md` |
