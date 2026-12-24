# 🗃️ Registry and Adding a Test Action

`TEST_REGISTRY` is the one list of every test action. The runner, the CLI, the inventory and the `all` suites all
read it, so a new action is one function plus one registration line.

---

## 🧱 How the registry is built

1. **Central store.** `scripts/test_runner/_registry.py` defines the `TEST_REGISTRY` dictionary.
2. **Registration hooks.** Each category module (`_backend_utils.py`, `_frontend_fx.py`…) has a
   `populate_registry(registry: dict)` function.
3. **Assembly.** `_registry.py` calls the hooks in a fixed order, which is the order of the CLI help and of the `all`
   suites. Each category registers its actions:

```python
# scripts/test_runner/_backend_utils.py (shortened)
def populate_registry(registry: dict) -> None:
    cat = make_category(
        help_text="Utility module tests (decimal, datetime, geo, currency, cache)",
        description="Utility Module Tests...",
        default_isolation="write-scoped",
    )
    add_test(cat, "decimal-precision", utils_decimal_precision, name="Decimal Precision", desc="...")
    add_test(cat, "all", utils_all, test_names=False, name="All Utils Tests", desc="...")

    registry["utils"] = cat
```

---

## 📐 Registry entry shape {: #registry-entry-shape }

A category in `TEST_REGISTRY` maps to a dictionary with a `_meta` entry and one entry per action.

**`_meta`** (built by `make_category()`) holds the `--help` texts and, when the category declares them:

| Key | Meaning |
|---|---|
| `setup` | What the category does to its environment before its units run: `services` recreates the test database empty, `api` reseeds it. `run_category_setup()` runs it once per invocation, whichever caller reaches it first. |
| `setup_exclusive` | The setup needs the database file to itself (`services`), so it runs before the shared backend starts. |
| `setup_needed` | For one action run on its own: a no-argument callable that returns why the setup must run first, or `None`. |
| `default_isolation` | The class of every unit that declares neither `isolation` nor `exclusive_because`: see [Declaring a class](inventory.md#declaring-a-class-and-earning-it). |

**Each action** (built by `add_test()`) holds:

| Key | Meaning |
|---|---|
| `func` | The Python callable that runs the test. |
| `name`, `desc` | A human-readable title and a short description. |
| `test_names` | `True` (the default) when the action accepts test names; `False` refuses them. |
| `prereq`, `tests`, `note` | Optional metadata: dependencies, the files it runs, a note. |
| `isolation` | The isolation class the action declares, when the static scan is not enough. |
| `exclusive_because` | Why the action must stay WRITE-GLOBAL; it is the WRITE-GLOBAL declaration. |
| `in_all` | `True` unless the action is registered `in_all=False` or `named_only=True`. |
| `named_only` | Present, and `True`, only for an action registered `named_only=True`. |

### ⚙️ `setup_exclusive` and a pure action

For one action run on its own that the catalogue declares `pure`, the exclusive setup is skipped: such a unit opens
no database, and one line says the lane's database is left as it is. "Declares" means `declared_isolation()`: an
`exclusive_because` means `write-global`, else the action's own `isolation`, else the category's
`default_isolation`. A whole category, `all` and any action not declared `pure` (one with no declared class
included) still run the setup.

### 🩺 `setup_needed`

A check that raises counts as a reason. With a reason, `ensure_category_setup()` prints it in one line and runs the
setup. `api` returns one when the lane's test database is missing, unreadable or lacks one of its fixture users.

### 🚫 `in_all` and `named_only`

- **`in_all=False`** leaves the action out of its category's serial `all`: another action already runs its files,
  such as an aggregate alias, or the per-spec actions of `front-ai-export` that `cutover` runs in one invocation.
  Such an action is still a claimant in the frontend consolidated pass and gets its verdict from the run that covers
  its files.
- **`named_only=True`** runs only when named on the command line, on any lane. It implies `in_all=False`, and
  `group_frontend_units()` leaves it out of the frontend consolidated pass too, whatever it launches.

`named_only` exists for an action that needs a lane of its own. `front-utility auth-oidc-round` needs one with a
sign-in provider: no other action runs its spec, so `check-orphans` lists it as run only when named, without failing.
`front-utility cloud-smoke` is refused unless the lane is managed, and other actions already run its files. On a managed lane its profile check passes while
the inventory collects launches, so with `in_all=False` alone `all-frontend` would run its specs twice. The backend
passes do not read it: no backend action needs it.

---

## ➕ Add a test action

1. Open the category module (for example `_backend_utils.py` for utility tests).
2. Write a function that runs your test with the shared helpers. It accepts `verbose` and `test_names`:

    ```python
    def utils_my_new_utility(verbose: bool = False, test_names: list = None) -> bool:
        """Run tests for the new utility helper."""
        print_section("Utils: My New Utility")
        # pipenv run python -m pytest <path> -v (no "pipenv run" in Docker), plus -k "<a> or <b>" for the names given
        cmd = _build_pytest_cmd("backend/test_scripts/test_utilities/test_my_new_utility.py", test_names)
        # True when the command exits with code 0
        return run_command(cmd, "My new utility tests", verbose=verbose)
    ```

    `run_command` requires a description: the label it prints, also used to name the unit's log file.

3. Register it in `populate_registry`, at the bottom of the file:

    ```python
    add_test(cat, "my-new-utility", utils_my_new_utility, name="My New Utility", desc="Tests my new utility module")
    ```

4. Run it; it is already in the CLI:

    ```bash
    ./dev.py test utils my-new-utility
    ```

Nothing else is needed. The category's `all` is **derived** from the registry by `_get_category_tests_for_all()`,
so a registered action is reachable by construction.

**Test names.** With the default `test_names=True`, the action receives the names the user passes, and
`./dev.py test <category> --help` marks it `[TEST_NAME]`. With `test_names=False` the runner refuses names: it exits
with code 2 before anything runs, rather than running the whole action as if no name had been given.

**Opt-outs.** Pass `in_all=False` only when another action already runs the same files. Pass `named_only=True` for
an action that must run only when named (see [the entry shape](#registry-entry-shape)). Declare the isolation class
when the default is wrong: [Declaring a class](inventory.md#declaring-a-class-and-earning-it).

!!! danger "Never hand-write an `all` list"

    `_get_category_tests_for_all()` does two jobs: it derives the list *and* it drops the actions an earlier pass
    already ran (`_SKIP_ACTIONS`). An `all` that builds its own list re-runs in the serial pass everything the
    workers just ran: nothing turns red, the only symptom is a test count higher than the serial run's.

!!! tip "Verify with the orphan check"

    ```bash
    ./dev.py test check-orphans
    ```

    It reports both test files that no action mentions **and** actions that no `all` reaches, reasoning about
    launched paths rather than about strings in the source.

---

## 🔗 Related

- 🏗️ **[Test Runner Architecture](index.md)** — the overview
- 🧭 **[Inventory and isolation classes](inventory.md)** — how the registry becomes units
- 🧪 **[Test Walkthrough Overview](../index.md)** — test commands and categories
