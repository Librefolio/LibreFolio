# 🧾 The Quotable Run {: #the-quotable-run }

A coverage number is worth quoting only when it comes from one whole run of everything, on a known commit. This page
covers the flag that makes such a run, the check every coverage run makes of its own pieces, and the two files it
leaves behind: the numbers and the durations.

---

## ▶️ Run it

Run this from the checkout root:

```bash
./dev.py test --quotable all
```

- **What it stands for.** `--fresh-run --coverage all --cov-clean-backend --cov-clean-backend-e2e --cov-clean-js`.
- **The category `all` must be written.** Any other scope is not the whole run.
- **What it refuses**, with exit code 2 before anything starts: `--resume`, test names, `--fail-fast`, `--providers`
  and `--exclude-providers`, a `--coverage` other than `all`, `--list` and `--run-status`. Each would make the run
  partial (`_refused_quotable()` in `scripts/test_runner/_cli.py`).
- **Before it runs.** The previous summary is deleted, and the commit and the state of the tree are read before the
  run writes anything.

---

## 🧩 Every coverage run checks its pieces

The runner records what it launches under coverage — each Vitest directory, each pytest run and its database, each
Playwright run, the shared backend — and at the end compares that ledger with what is on disk
(`check_coverage_pieces()` in `scripts/test_runner/_coverage.py`):

| Piece | Expected |
|-------|----------|
| `.coverage_data/backend`, `.coverage_data/frontend` | At least one measured file, and this run's server parts saved or folded into them |
| `.coverage.*` in the project root and in `.coverage_data/parts/server/` | None left after the combine |
| Each shared backend started under coverage | A part of its own in `.coverage_data/parts/server/` |
| Each Vitest directory | A non-empty `coverage-final.json` |
| `e2e-raw/worker-*.json` | At least one, every one readable whole, and no `*.tmp` |
| The JS reports of what ran | `unit-combined` for Vitest, `e2e` for Playwright, `combined` for both |

Only what was launched is a row. The runner prints the table *piece · where · expected · found*.

- **One missing piece makes the run red**, whatever its tests said: a measure with a piece missing is not the run's
  measure.
- **A run that measured nothing is red too.** A Playwright run under `--coverage js` that read no page leaves no worker
  file.

---

## 🔢 The numbers {: #the-numbers }

Every coverage run then writes `.coverage_data/coverage-summary.json` (schema `lf-coverage-summary/1`) and prints it:

| Field | What it holds |
|---|---|
| `quotable`, `reasons` | `true` only for a `--quotable all` run whose tests passed, whose pieces are all there, and whose tree was clean when it began and on the same commit at the end; otherwise each reason |
| `sha`, `dirty`, `workers`, `argv`, `categories` | What was measured, and how |
| `backend.pytest` / `server` / `combined` / `financial_math` | `.coverage_data/backend`, `.coverage_data/frontend`, their union, and the union restricted to `backend/app/services/financial_math/` (sub-folders included) |
| `frontend.unit` / `e2e` / `combined` | The three JS reports |
| `pieces` | The table above |

Each base has `lines` and `branches` apart, as `{covered, total, pct}`. The percentage is the runner's own, covered /
total.

!!! warning "Never quote coverage.py's `TOTAL`"

    coverage.py's `TOTAL` and its `percent_covered` count lines and branches together — a number that is neither. The
    runner never quotes them, and labels the `TOTAL` that `coverage report` still prints.

!!! example "Lines and branches apart"

    A run covers 8,000 of 10,000 lines (80 %) and 1,000 of 2,000 branches (50 %). coverage.py's `TOTAL` would mix them
    into 9,000 of 12,000 (75 %), a figure that describes neither. The summary keeps 80 % and 50 %.

!!! note "A note, not a gate"

    The numbers are information: no threshold turns a run red for a low number. Only an **incomplete** run is red,
    because then the number is wrong, not low.

---

## ⏲️ The durations

The reports the grouped runs read for their verdicts also carry times. Each run keeps them in
`.coverage_data/durations.json` (schema `lf-durations/1`):

- per category, its total;
- per Playwright spec, its seconds and its tests (every attempt counted);
- per Vitest file and per pytest unit, their seconds;
- for a run under JS coverage, the summary of its stopwatches.

The campaign record of the invocation (`scripts/test_runner/.campaign.json`) names the file.

---

## 🔗 Related

- 📖 **[Reading the Reports](reading.md)** — what the numbers mean
- 🚦 **[Run Options](../running.md)** — the run cache and the timing campaign
- 📊 **[Coverage Model](index.md)** — the two axes and the six reports
