# 🔍 Solving and Proof

After the model is compiled ([Pipeline](pipeline.md)), SCIP searches and its status is the proof; exact arithmetic
certifies every number that is published.

---

## 5️⃣ Solve {: #solve }

`solver.solve_policy_program` runs the cascade of one model with SCIP (`ENGINE_NAME = "SCIP"`). A stage is solved, its
optimum is pinned as a hard constraint, and the next stage runs on that face. It re-arms `limits/time` before each stage
from the remaining budget. Behaviours that matter:

- **It decides nothing about proof.** It returns a candidate plus SCIP's floating facts (statuses, bounds, gaps) in
  report vocabulary (`reported_infeasible`, never `infeasibility_proven`).
- **A pin never sits below the exact value** of the best plan so far: a stage is frozen at the larger of SCIP's value
  and the exact value, plus a relative slack `STAGE_PIN_RELATIVE_SLACK = 1e-12`. An integral stage (`route_priority`,
  `operation_count`, `reserve_outside_sales`, every `tie:*`) is pinned exactly.
- **A tie-break never worsens what precedes it.** A plan found at a tie-break stage replaces the best one only if the
  stages before it are no worse in exact arithmetic.
- **A limit does not end the search.** Stage 1 holds back a reserve (10 % of the budget, capped at 3 s). When a stage
  stops on a limit with a plan, the plan is pinned and the later stages run inside the pins, each reported `unfinished`
  on the `incumbent_face`. If stage 1 stops on the clock with no plan, the reserve pays one more attempt.
- **A contradiction is flagged** as `anomaly` when the returned plan's exact value strays from a finished stage's
  reported bound beyond SCIP's tolerance (`BOUND_CHECK_TOLERANCE = 1e-6`); `proof.py` then refuses `optimal_proven`.
- **SCIP failing inside a stage** raises `SolverStageError` before any plan is held. After one, the stage reads
  `solver_error` and the result carries the warning `allocation.solver_numerical_error`.
- **The seed** of a run is set as `randomization/randomseedshift` and published among the settings of the solver
  evidence; with no seed SCIP keeps its own.
- `DEFAULT_SOLVER_TIME_BUDGET_SECONDS = 3.5` holds only for callers with no window to claim (tests, probes); the Tool
  always passes its run limit.

### 🔁 The second proof {: #second-proof }

SCIP can close the distance of the PAC's «Target first» on a plan that is not the best: one of its float relaxations comes
back a hair too high and becomes a false bound. So, when the largest order counts 10 000 steps or more
(`objectives.FINE_DISTANCE_STEPS`: 100 EUR in cents), a search that closed both objectives proves its distance again
(`solver._prove_again`).

```mermaid
flowchart TD
    C["both objectives closed,<br/>exact check passed"] --> N["named tie-breaks:<br/>fewer operations, reserve,<br/>route priority"]
    N --> Q["second model:<br/>is any plan nearer<br/>to the targets?"]
    Q -- "none" --> P["the fixed order,<br/>the plan is proven"]
    Q -- "one is" --> B["the nearer plan is taken:<br/>lost money and tie-breaks again,<br/>not proven"]
    Q -- "time over" --> T["the best plan held,<br/>not proven"]
```

- **A model of its own**, with the same seed. It counts the distance in finer units (`objectives._SECOND_PROOF_UNITS`) and runs
  without SCIP's convex handler. SCIP gets the plan's exact distance as its limit, so «infeasible» means that no plan is
  nearer.
- **Only as a check.** The thousandths alone still closed on a worse plan with ordinary amounts. The second model's settings, on
  the whole search, lose many good proofs, and are not free of errors either.
- **Between the two kinds of tie-break.** The named ones are fast and save the reader orders to place; the fixed order (`tie:*`)
  only gives the same answer every time, and may take many seconds. So a plan whose second proof the time cut has no order
  too many.
- **The time left, all of it.** A nearer plan found as the time ends is published too.
- **The bound follows.** When the second proof does not confirm the first, the stage reports the second one's bound, or none:
  the first one's is the bound in doubt, and the [margin](#seeded-runs) would inherit it.
- **Published.** Its settings stand beside the search's, as `second_proof/…`.
- **Two locks.** A run that owes a second proof and has none is `unconfirmed`, and `proof.py` never calls it proven.

It is a check, not a guarantee: both models are solved in floating point. The Rebalancer, a PAC with a fidelity level or with
small orders, the wide model and the [finishing pass](#finishing) have none.

### 🔎 The question before «proven» {: #wide-question }

The [prudent model](pipeline.md#prudent-and-wide) keeps one minor unit for every posting that could round against the plan. With
exactly the money for 200 shares it holds 199 at most. So, once a search has closed, the run asks the wide model, which holds
every plan the replay could accept: is any plan better (`wide_question.WideQuestion`)?

```mermaid
flowchart TD
    C["the search closed"] --> Q["wide model:<br/>is any plan better?"]
    Q -- "none" --> P["proven"]
    Q -- "one, and it can be paid" --> S["that is the plan now"]
    S --> Q
    Q -- "one the replay refuses,<br/>or worth no more" --> F["asked once more, finer"]
    F -- "none, or worth no more<br/>for SCIP too" --> P
    F -- "still refused,<br/>or valued too well" --> N["the plan stays,<br/>not proven"]
    Q -- "time over" --> T["the plan stays, not proven:<br/>the next round goes on"]
```

- **Better by a thousandth**: at least `WIDE_QUESTION_THRESHOLD = 1/1000` of the first stage, the score or the distance of «Target
  first». Below it the wide model mostly moves a cent from one account to another. The threshold comes first: a plan a hair
  above it is not better, even when the replay refuses it.
- **What the thousandth leaves out.** A share weighs less as the total grows. Left out, it moves both its Asset and the cash
  away from their targets by its price `p`, so it can be missing from a proven plan when `2 × weight × p² / total` is below the
  thousandth. The weight is 1 with «Target first» and the balanced level: a share of about 7 EUR on 100,000 EUR, 22 EUR on
  1,000,000 EUR. It is half that price with the faithful level (weight 4) and double with the cost-aware one (1/4).
- **In the engine's own account**, where percentage fees are not yet rounded to the cent: in the exact score two plans may
  differ by a few cents more.
- **SCIP's word is not enough**: it may stop on a plan it values too well, worth no more than the one held in exact arithmetic,
  with a really better one behind it. Unless the two values differ by a hair, the finer question settles it, and one more answer
  of that kind confirms nothing.
- **Payable as it is**: a plan of the question counts only with no top-up and no cash limit missed (`CompiledProgram.strict`).
  Such a plan may be proven, unlike the other plans of the wide model.
- **After a change of plan** the stages that follow the first run again on the wide model, so the money lost and the tie-breaks
  choose among the best plans. They hold the first stage as closely as a search does, never by the thousandth: «Target first»
  must not trade a step away from the targets for money. If the money lost stays open or ends on a plan the replay refuses,
  the new plan stays, not proven.
- **Not asked when the two models are the same**: no posting can round and no tax is shared by several cells
  (`wide_model_holds_more`).
- **The plan first.** The run answers its plan, not proven, before it asks. If its process dies in the question, that plan and
  its vote stand.
- **The time left, no more.** The closed search frees its model first. A question the time cuts stays open for the next
  [round](#rounds).
- **The bound is the wide model's**, or none, once the question is asked: the prudent one's says nothing about the plans it
  leaves out. A search that never closes is not asked about, and still shows the prudent bound.
- **In the log**, one line for each run: how the question ended, whether it changed the plan, how long it took.

!!! example "One cent"

    30.00 EUR, a share of A at 9.995 and one of B at 19.995: their debits round up to 10.00 and 20.00. The prudent model keeps a
    cent for each rounding and buys one share only; the question finds the plan with both. With 29.99 EUR the wide model still names it, the
    replay refuses it twice, and the plan with one share is published, not proven.

---

## 6️⃣ Seeded runs {: #seeded-runs }

Every request is planned **three times**, each run the whole single-run path with its own seed. The merge publishes one
of them (`plan_exact_scenario`, `seed_runs.run_seeds`, `proof.merge_seeded_runs`).

- **Seeds**: three fresh random ones per request (`seed_runs.fresh_seeds`), unless the caller fixes them. In test mode
  only, `LIBREFOLIO_PLANNER_SEEDS` may fix them, or say `single` for one run with SCIP's own seed
  (`backend/app/config/planner.py`). Fewer than two seeds is one run in the caller's process, whose own proof stands.
- **Processes**: each run is a child process (forked where the platform allows it), never more at once than the usable
  CPUs. The first wave has the whole run limit; a later run starts when one ends, with the smaller of the limit and the
  time left in the window.
- **Runs with no result**: a run past its budget and grace is stopped, and counts as a run with no result, as does a run
  that crashes or has no time left to start.
- **«Impossible» needs two**: after a run answers «infeasible, proven», the next one starts even with no time left, with
  a short budget of its own. So one CPU never turns a lone «impossible» into a failure on every retry.

The merge may only downgrade a run's own verdict, never upgrade it (`merge_seeded_runs`):

1. If any run published a plan of the prudent model, only those count, and the lowest first-stage value wins. If at
   least two **closed** runs agree with it (within `SEED_AGREEMENT_FACTOR` × the engine's band), the published plan is
   proven. Otherwise a plan that had proven itself is published with `allocation.proof_not_confirmed`.
2. Else any plan of the wide model: the lowest, never proven.
3. Else «infeasible, proven» when at least two runs say so; else «no plan» from a run that found none. A single
   «impossible» with nothing else is inconclusive and, like every run failing, raises `SeededRunsFailedError`.

!!! note "A cash with a target makes the proof rarer"

    Counting the [money lost](pipeline.md#lost-money) in the distance needs more squares in the model, and SCIP closes later.
    The hardest case of the tests, a Rebalancer with 7 Assets, 7 Brokers and 2 weighted cash entries (`g5-browser`), was
    measured on 13 seeds with 27 s a run, then read as every group of three runs, which is what a user gets:

    | | Proven, without → with | Median wait |
    |---|---|---|
    | balanced | 89 % → 69 % | 15 → 26 s |
    | «Target first» | 56 % → 31 % | 27 → 27 s |

    The published plan stays as good. One run alone takes 1.98 times as long in the median (balanced), a figure that moves
    much with the seeds.

A plan not proven but bounded by two runs carries a **margin** (`proof.seeded_margin`, `NotProvenProof.margin`): how
far below the published plan the best plan can still be. It is the published value less the second-highest usable
lower bound of the runs, posted up to the currency's minor unit. Beside it, `scale_end` says where the scale the page draws
it on ends: 0.00025 of the plan's base `R`, to the nearest minor unit and never below one (`planner._margin_scale_end`).

!!! example "A margin"

    Three runs, none closed, reach 12.40, 12.40 and 12.55 EUR, with lower bounds 12.10, 12.25 and 12.30. 12.40 is
    published, not proven, with a margin of 12.40 − 12.25 = 0.15 EUR.

### ⏸️ Searching in rounds {: #rounds }

With `between_rounds`, the planner may show a plan and go on searching when asked (`planner._plan_in_rounds`). It asks
only when going on can improve what is shown, that is when all three hold:

- the published plan is the **prudent** model's;
- it is `not_proven`;
- a search is still open: one stopped at its limit, or one that never had its turn.

A proven plan, «impossible», «no plan» and a plan of the wide model are final. So is any plan of the single-run path
(fewer than two seeds).

**What stays in memory.** Each open run waits in its own process with its SCIP model (`seed_runs.SeedRounds`,
`solver.PausableSearch`), and the next round resumes the same search. The rules above hold for each round, on the runs
still open:

- a run that closed repeats its answer, and one that fails while going on keeps its last one;
- a run that had no time left in one round starts in the next;
- a run that can go on has its whole grace, since stopping it would lose its search.

Every way out, an exception included, ends all the processes.

**Tie-breaks on a copy.** A search pauses at the first objective stage its limit cut. The stages after it would free the
model and lose the search, so the plan to show gets them on a second model of the same problem, with the same pins and
the plans found so far. Once the objective stages close, the rest of the cascade runs on the search's own model. A
tie-break cut by a limit does not keep a search open: it does not touch the proof. A [second proof](#second-proof) cut by one
does, and so does a [question to the wide model](#wide-question): the next round goes on with it.

**The shown plan never gets worse.** A paused search keeps the plan it already showed unless the new one is at least as
good, stage by stage, in exact arithmetic. SCIP's lower bound never falls either. The merge publishes the lowest of the
runs, so the plan holds or improves and the margin shrinks. When a round closes every stage, SCIP's own optimum is
published, equal to the earlier plan or better within SCIP's tolerance.

From the second round on, the solver evidence carries the setting `rounds`, the number of rounds searched so far.

### 🧹 Finishing a plan the limit cut {: #finishing }

A search the limit stopped before its last tie-break may hold a plan with transfers and conversions nobody needs. Each
run then finishes its own plan (`planner._finished`, `refinement.refine_plan`): the orders stay as they are, and the
cascade settles only what serves them: deposits, conversions, transfers and the tax set aside.

- **Never worse.** The new plan replaces the found one only if it improves on it stage by stage, in exact arithmetic, and
  its published score is not worse either. Otherwise the found plan stays.
- **The proof does not move.** The stages, their bounds and the margin are the search's own. A score that closed stays
  proven: the proof is about the value, and the finished plan has it too, inside the bounds SCIP closed
  (`solver.score_against_bounds`). A finished plan *below* those bounds refutes them: it is published, not proven.
- **The plan first.** A run sends the plan it found before it starts the pass (`seed_runs.AnsweredRun`). If the pass fails, or
  its process is stopped or dies, that plan stands, with the run's vote.
- **A deadline, not a duration.** SCIP has at most two seconds, or a tenth of a short budget; the whole pass, with its model
  and its replays, ends three seconds after the run's limit (`planner._answered`). A very large request may leave no time
  for it: then the plan stays as found.
- **In the run's own process**, on a model of its own: a cancellation ends it with the run, and a paused search is untouched.
- **Before a round is shown.** The pause shows the finished plan, and the next round must beat it (`PausableSearch.show`).

A search that closed every stage gets no pass. When the first run has answered, `run_seeds` waits for the others through
their pass (`settle_seconds`).

---

## 7️⃣ Replay and rounding {: #replay }

`evaluate_exact_candidate` is **always on the path** and its verdict is final. SCIP's incumbent is a floating proposal,
and nothing is published until exact arithmetic has re-derived it. The replay walks the decision vector and posts the
movements to Broker × currency ledgers (`ledger.py`): funding in/out, transfers in/out, FX debit/credit, buy debit, buy
fee, gross sale credit, sale fee, then the [taxes](pipeline.md#taxes), counted once on all the sales. Per order:

- the measure is `order_step × quanta`; for a whole-quantity capability that is the quantity and the cash is
  `quantity × execution price`; for an amount capability the cash is the amount and the quantity is
  `amount / execution price`;
- the execution price is `mid · (1 + execution_margin_rate)` for a buy and `mid · (1 − execution_margin_rate)` for a sale
  (`evaluation/scenario.order_prices`);
- the fee is `financial_math.fees.calculate_fee(notional=cash, …)`; cash and fee are posted rounded.

<span id="rounding"></span>

!!! note "Rounding against the plan"

    Every posting rounds **once**, on its exact final amount, **against the plan**: a credit posts its floor and a debit
    its ceiling on the currency's minor unit (`_PLAN_ROUNDING` in `ledger.py`). `fx_credit` and `gross_sell_credit`
    floor; `buy_debit`, `buy_fee`, `sell_fee` and the three tax families ceiling.

    `initial_selected`, `funding_in`, `funding_out`, `fx_debit`, `transfer_in` and `transfer_out` are exact flows. Each
    adjustment lies in `[0, q)`, so rounding never creates value. Since a sum of floors is at most the floor of the sum,
    splitting a movement never pays. `ledger._validate_posting` rejects a posting with the wrong rule.

### 🪙 Rounding top-ups

One deficit is tolerated. `evaluator.rounding_top_ups` classifies a non-feasible replay. The plan is published with one
**rounding top-up** per pool ("this Broker/currency needs D more") when both hold:

- the only violations are `SPENDABLE_CASH_NONNEGATIVE` and codes it explains (`FX_SOURCE_CASH`,
  `NO_SHORT_OR_LEVERAGE`, `ROUNDING_BOUND`);
- each negative pool is short by at most *N × minor unit*, N being the pool's postings that carry a quantum.

Anything else raises `ExactReplayRejectedError`, which fails the run (see
[Failures and the log](tool_envelope.md#failures)); messages name rules and pools, never amounts. Two refusals are
answered «no plan» instead (`ready_no_incumbent`): the plan the solver held only for want of another (`_refused_plan`,
logged), and a plan of the wide model the replay refuses. Before either answer, the search is made once more, finer.

### 🔁 Searching again after a refusal {: #search-again }

SCIP lets a row be broken by a millionth. On 60 000 EUR that is 6 cents: its best plan can spend 60 000.03 EUR, and the
replay refuses it, though good plans exist. So `planner._searched_again` runs the same model with the same seed once more,
with `numerics/feastol` at 1e-7 instead of 1e-6, in the time the run has left.

```mermaid
flowchart TD
    A[The search ends on a plan] --> B{Does the replay accept it?}
    B -- yes --> C[Published]
    B -- no --> D[Same model, same seed, finer tolerance, in the time left]
    D --> E{Does the replay accept it?}
    E -- yes --> C
    E -- no --> F[No plan]
```

- **Only after a refusal**: a request whose plan is accepted pays nothing. The finer tolerance is never the default, because
  SCIP meets more numerical errors with it.
- **Once**: with less than 0.2 s left, or when the second search fails or finds nothing, the answer is «no plan», as before.
  With [rounds](#rounds), a round that ended that way for lack of time is followed by one that starts with the finer search.
- **The whole search is as fine**: its second proof and its pause too (`CompiledProgram.fine`). A plan it proves is proven like
  any other, and `numerics/feastol` is among its published settings.
- **The wide model** is searched again too. It gets at most three seconds past the run's limit, build included
  (`planner._LATE_WIDE_MODEL_SECONDS`), when the prudent one closes as the time ends. A run that held a plan, though refused, never answers «impossible, proven»: it
  stays «no plan».
- **In the log**, the second search is a warning. An error is left for a plan refused twice.

!!! example "A top-up"

    A Broker's EUR pool carries three rounded postings (a buy debit, its fee, a conversion credit) and ends at
    −0.02 EUR after rounding. Three postings allow up to 0.03 EUR, so the plan is published with a top-up «EUR on this
    Broker needs 0.02 more».

### 📏 Cash limits missed by rounding

A plan of the wide model may end a cash cell beyond its limit because its postings round against the plan. The limit is
read on the cell's cash once its rounding top-ups are added (`evaluator.cash_limit_overshoots`).

- A miss of at most one minor unit per rounded posting of the cell is published, not proven
  (`allocation.limits_leave_no_rounding_room`).
- That cell carries the warning `allocation.cash_limit_exceeded_by_rounding`
  (`issues.cash_limit_exceeded_by_rounding_issue`), naming the miss in the cell's currency. On
  [all the cash](pipeline.md#all-the-cash) the warning is on `other_cash`, in the valuation currency.
- A larger miss, or an Asset limit missed, is a replay refusal.

---

## 8️⃣ Proof {: #proof }

`proof.conclude_with_solver` is the only place that reads a proof out of one run's SCIP statuses:

| Conclusion | When |
|---|---|
| `optimal_proven` | every stage before the tie-breaks closed `optimal`, no anomaly, the [second proof](#second-proof) confirmed where one is due, the [wide model](#wide-question) has no better plan, and the published candidate is SCIP's own, or that one [finished](#finishing) at the same score; a tie-break left open does not downgrade it, and the witness names the stages that closed |
| `infeasibility_proven` | the first, still-global stage closed `infeasible`, and nothing is published; a prudent model's «infeasible» is never published as such, only the wide model's |
| `not_proven` | everything else: a limit, an anomaly, a second proof that did not confirm, a better plan the replay refuses, a candidate that is not SCIP's, or a plan of the wide model after an «infeasible» |

A `solver_status` proof means what SCIP means by `optimal` and `infeasible`, within the tolerances SCIP
ran with (`numerics/feastol`, `limits/gap`). The merge then applies the rule of two ([Seeded runs](#seeded-runs)).

`not_proven` carries one of three reason codes:

- `allocation.exact_proof_not_established`: a limit or an anomaly;
- `allocation.limits_leave_no_rounding_room`: a plan of the wide model;
- `allocation.proof_not_confirmed`: a run that proved its plan alone, or a better plan of the wide model that the replay refuses.

### 🚫 Doing nothing is a plan too

One check stands between SCIP and `infeasibility_proven`. If the exact replay accepts the do-nothing candidate, SCIP's
verdict is contradicted: `SolverInfeasibilityContradictedError` is raised, which fails the run.

- **The rule** (docstring of `plan_exact_scenario`): without limits, doing nothing is always a valid plan, so whether
  the limits caused an infeasible model is known without searching again.
- **The test** `test_zero_plan_passes_the_replay_without_limits` (`test_pac_planner_planner.py`) pins it for the PAC
  only: it replays the do-nothing plan over every case and grid variant of the PAC reference corpus.
- In the Rebalancer the replay also checks `REBALANCER_NONEMPTY` (holdings worth more than zero,
  `evaluation/facts.py`).

**The limits on infeasible.** When a run proves the scenario infeasible and the request carries limits, the result
names every entry that carries one: one warning `allocation.bounds_unsatisfiable` per entry
(`issues.bounds_unsatisfiable_issue`). The planner keeps the same list as `PlanReport.limited_entries`. No second search
says which limit is the cause, and a search that only ran out of time (`ready_no_incumbent`) names none.

The exhaustive oracle (`backend/test_scripts/test_services/_pac_exhaustive_oracle.py`) is a **test instrument**:
production never reaches it.

---

## 9️⃣ Report {: #report }

The projection computes no economics: every figure already exists, exact, on the evaluation. Both Tools assemble one
common solution form (`planner_composition._solution_parts`):

- **`planner_report.py`** builds the rows both Tools share: deposits, conversions, buy and sale orders, ledger, rounding
  top-ups, accounting, costs, plan accounts, objectives, solver evidence, stop reason.
- **The PAC's own rows**: `rebalancer_report.build_pac_cash_rows` (an item on `R` for a cash with a weight, value and limits for the others) and `build_exposure_rows` (exposures of the
  invested value: the one arithmetic in the projection, aggregating quantities the solve already decided).
- **`rebalancer_report.py`** builds the items on `R` (`build_rebalancer_asset_rows`, `build_uninvested_row`), the
  transfers and the score (`build_score`: `D`, `D/R`, `C`, `J`, the largest deviation before and after, the
  tie-breaks' status). For the Rebalancer it adds its cash items and the exposures of the whole portfolio with its
  cash. Since both Tools share the form, the PAC's solution uses these builders too.
- **`plan_sequence.py`** renumbers the steps in an order the balances can follow (`_executable_steps`). A plan replayed
  in its numbers never takes a balance below zero and ends at the ledger's final balances, or
  `PlanNotExecutableError` is raised. Each number goes to the first step the cash can pay, looking at deposits, sales,
  conversions, transfers and purchases in that order: a conversion paid by a transfer comes after it. A sale moves one
  amount, its `net_credit`, plus the tax the plan sets aside, which stays on the account.
- **`tax_report.py`** builds the four tax lists and lists each Broker's sales at a loss before those at a gain.
- **`wire_numbers.py`** turns an `ExactRatio` into a `finite_decimal` when it terminates in base 10 and keeps an
  `exact_ratio` otherwise: never lossy, one spelling per value.
