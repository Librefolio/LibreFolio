# 🚦 Lint Gates & Code Policy

LibreFolio's hygiene rules are **enforced by gates**, not by convention documents: a cleanup holds only when a check
fails as soon as the level drops. On the backend the gates are ruff rules; on the frontend they are Vitest tests that
read the sources.

---

## 🐍 Run the backend lint

The rules live in `[tool.ruff.lint]` of the repo-root `pyproject.toml`. Run them from the repository root:

```bash
./dev.py lint                 # ruff check backend/ (report only)
./dev.py lint --fix           # ruff check --fix: applies the safe fixes
./dev.py lint --fix --unsafe  # also the unsafe fixes
./dev.py lint --statistics    # ruff error statistics
./dev.py format               # black on backend/ (line-length 300)
./dev.py lint --dead-code     # dead-code scan instead of ruff: vulture (backend/app, scripts, dev.py) + knip (frontend)
                              # with --all (low-signal findings), --scope {both,backend,frontend}, --exclude GLOB
```

`./dev.py lint --dead-code` runs no ruff at all.

---

## 🧱 The ruff gate list

| Gate | Rule family | Why it is on |
|------|-------------|--------------|
| `E` / `W` | pycodestyle errors / warnings | Baseline style |
| `F` | pyflakes | Unused imports, undefined names |
| `I` | isort | Import ordering |
| `B` | flake8-bugbear | Real-bug patterns |
| `C4` | flake8-comprehensions | Unnecessary comprehension/list/dict calls |
| `UP` | pyupgrade | Modern syntax |
| `PLC0415` | import-outside-toplevel | Imports belong at module top; the few legitimate function-local imports carry a justified `# noqa: PLC0415` |
| `S110` | try-except-pass | No silent `except: pass` |
| `C901` | cyclomatic complexity | Gated at **10** (`[tool.ruff.lint.mccabe] max-complexity = 10`); see the policy below |
| `RUF022` | sorted `__all__` | Barrel modules keep `__all__` sorted, with 3 deliberate exceptions |

Rules switched off on purpose (`ignore`):

| Rule | Why it is off |
|------|---------------|
| `E501` | Line length: black owns it |
| `E402` | Module-level import not at top: intentional where `sys.path` or `warnings.filterwarnings` must come first |
| `B008` | FastAPI `Depends()` needs function calls in argument defaults |
| `UP006`, `UP007`, `UP035`, `UP045` | `List[X]`, `Union[X, Y]`, `Optional[X]` and `typing` imports are kept: they read more explicitly next to Pydantic |

`ruff check backend/` is green under these gates; a regression is a lint failure, not a discussion.

---

## 📏 The C901 policy: flat packers vs real complexity

McCabe counts **every** decision point, ternaries and boolean operators included. A flat "unpack-and-repack" mapper
with 12 ternaries scores 13 while being linear code. Ruff has no cognitive-complexity metric, so the threshold is low
(10) and an over-threshold function falls in one of two kinds:

1. **Flat data shuffling** (packers, CSV parsers, per-rule validators, bulk loops with early returns) keeps a
   **per-function justified noqa** that says *why* it is flat:

    ```python
    def validate_chain_steps(  # noqa: C901 — flat numbered rule-chain validation
    ```

2. **Genuinely nested logic** (orchestrators, state machines, nested closures) is marked `TODO(P2-refactor)` in the
   same comment, for a real decomposition:

    ```python
    async def _derive(  # noqa: C901 — TODO(P2-refactor): long orchestrator; extract per-analysis stage helpers
    ```

The preferred outcome is no exemption at all. `TransactionService.execute_batch()` is the model: an orchestrator of
about 50 lines over `TransactionBatchContext` and ordered stage functions in `transaction_batch_stages.py`,
`batch_edits.py`, `batch_creates.py` and `batch_costs.py`, with no `noqa`.

Count the sites live; never copy a number into a page:

```bash
grep -rn "noqa: C901" backend/ scripts/ --include="*.py" | wc -l
grep -rn "TODO(P2-refactor)" backend/ scripts/ --include="*.py" | wc -l
```

!!! warning "Writing a new `# noqa: C901`"

    Read the whole function first. If its branches are flat format/error handling, write the noqa with the flat-shape
    justification. If you found real nesting, mark it `TODO(P2-refactor)`, or better, extract a helper and drop the
    noqa entirely.

---

## 🛢️ The 3 RUF022 exceptions

`__all__` is kept sorted everywhere **except** in three barrel modules that group their exports by domain with section
comments: sorting would scatter related names away from their group.

- `backend/app/db/__init__.py`
- `backend/app/db/base.py`
- `backend/app/schemas/__init__.py`

Each carries `# noqa: RUF022 — grouped by domain with section comments; sorting would scatter related names`.

---

## 🪵 Logging inside `except` (TRY400 convention)

For an **unexpected** error inside an exception handler, use `logger.exception(...)`: it attaches the active
traceback, which `logger.error(...)` drops.

`TRY400` is not in the select list, so ruff does not enforce it. `ruff check backend/ --select TRY400` lists the
`logger.error` calls inside handlers; most log an **expected** error, its text in a field (`error=str(exc)`), where a
traceback adds nothing.

??? info "A traceback that must not be logged"

    `backend/app/api/response_validation.py` logs a response that breaks its model with `logger.error` on purpose:
    the traceback's message is `str(exc)`, which writes every error with its input, that is the response itself.

---

## 🧪 Beyond the linter: JSON validator vs sanitizer

Two JSON-safety helpers have **opposite** error policies, and they must not be merged:

- **`ensure_json_safe`** (`backend/app/utils/json_utils.py`) is the **validator**: it checks recursively that a value
  is natively JSON-serializable and raises `ValueError` otherwise. Pydantic `field_validator`s use it on contract
  boundaries (signals, AI Export payloads), where a non-JSON value means the *producer* is broken.
- **`_json_safe_details`** (`backend/app/services/assets/core.py`) is the **sanitizer**: it stringifies anything
  non-primitive and never raises. It serves one field, `AssetSourceError.details` in provider diagnostics, keeps
  `None` or empty as "omit the field", and sanitizes one list level deep.

If a boundary needs validation, call the validator; if a diagnostic field must survive arbitrary provider data, call
the sanitizer. Never let one grow the other's behavior.

---

## 🎨 Frontend source gates

A frontend gate is a Vitest test named `*.gate.test.ts` that reads source files and fails on a forbidden pattern. Each
is registered in a frontend test category of the runner. Run them all from `frontend/`:

```bash
npm run test:unit -- gate.test   # every *.gate.test.ts (Vitest filters by file name)
```

| Gate (under `frontend/src/`) | What it holds |
|---|---|
| `button.gate.test.ts` | Hand-written `<button>`s per file only go down (ratchet over `button.baseline.tsv`) |
| `caseOnlyNames.gate.test.ts` | No two paths under `src/` or `e2e/` differ only in letter case |
| `changelogImports.gate.test.ts` | `changelog.ts` is imported statically only by the two changelog windows, which are themselves loaded on demand |
| `clipboardSink.gate.test.ts` | Every clipboard write goes through `$lib/utils/clipboard.ts` |
| `consoleErrors.gate.test.ts` | No caught error handed to the console by hand: it goes through `logLocalError`, which writes nothing for a failed API call |
| `cspEarlyListener.gate.test.ts` | The early CSP-violation collector in `app.html`, and the anti-flash block beside it |
| `currencyField.gate.test.ts` | A currency field is `CurrencySearchSelect`, a country field `CountrySearchSelect` |
| `financialMathExceptions.gate.test.ts` | The frontend computes no financial quantity, except the measures it declares |
| `flagFont.gate.test.ts` | One font rule for flags, one for the other emoji, no emoji font ahead of the text font |
| `htmlInterpolation.gate.test.ts` | No user- or provider-supplied text in hand-built HTML without escaping |
| `htmlSink.gate.test.ts` | Every `{@html}` renders sanitised or reviewed HTML |
| `instanceProfile.gate.test.ts` | The instance profile is compared in one place, `$lib/features/instance/profile` |
| `lib/api/apiClientRuneFree.gate.test.ts` | The API client and the AI Export probe load no Svelte-runes module |
| `lib/components/table/rowMenuCoverage.gate.test.ts` | A row with the ⋮ menu opens the same menu on a right click |
| `lib/components/ui/docsLinkCoverage.gate.test.ts` | Every panel has its docs icon (`DocsLink`) |
| `lib/components/ui/input/passwordFields.gate.test.ts` | Only an account's password is a real password field; any other secret is `PasswordInput neverSaved` |
| `lib/dev/designer-lab/designerLabImports.gate.test.ts` | The Designer Lab stays out of the app's bundles |
| `lib/features/tools/pac-allocator/planner/plannerSurface.gate.test.ts` | The PAC keeps its test ids, storage keys, DOM ids and event names in the shared planner |
| `lib/features/tools/pac-allocator/planner/plannerProfileUse.gate.test.ts` | The planner reads its Tool from the profile, never a PAC literal |
| `lib/utils/core/shortYearDates.gate.test.ts` | Date modules reach the calendar through `utcMs`, never a year 0..99 read as 19xx |
| `nativeDateInput.gate.test.ts` | No `<input type="date">` (drawn in the browser's language): dates go through `DateRangePicker` |
| `noInlineEventHandlers.gate.test.ts` | No inline `on…="…"` handler in a string or raw HTML (blocked by the CSP) |
| `routes/(app)/layout.gate.test.ts` | The `(app)` layout's onboarding gate follows the bootstrap when it settles |
| `routes/rootLayoutAwaitingRestore.gate.test.ts` | The root layout wraps every page in `AwaitingRestoreGate` |
| `signalRendering.gate.test.ts` | A chart's saved signals are drawn through one renderer |
| `themeColorMeta.gate.test.ts` | One light/dark colour pair for the PWA title bar, and static copies of the roles agree with `tokens.css` |
| `themeComponentTokens.gate.test.ts` | No component has colour tokens of its own: a `<style>` reads the colour roles |
| `themeModeReads.gate.test.ts` | The page theme is read and watched in one place, `$lib/theme/themeMode` |
| `themeRoles.gate.test.ts` | The colour ratchet and the grammar of the colour roles |
| `themeTokens.gate.test.ts` | The contract of the colour roles in `tokens.css`, in both themes |

---

## 🔗 Related

- 🔄 **[Developer Workflow](dev_workflow.md)**: every `dev.py` command
- 🎨 **[Styling](frontend/styling.md)**: the colour roles the theme gates protect
