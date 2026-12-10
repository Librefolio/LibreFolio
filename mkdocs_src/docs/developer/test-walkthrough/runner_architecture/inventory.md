# 🧭 Inventory and Isolation Classes

The inventory (`scripts/test_runner/_inventory.py`) answers one question: **which test units exist?** Each unit is
one Playwright spec, one pytest path or one Vitest file, with the isolation class that says what it may share.

---

## 🔍 How units are collected

The inventory derives the units from the registry, never from a hand-written list. A hand-written list drifts in
silence: an action reachable by name but run by no `all` is invisible to a check that greps for file names.

Collection works because the action functions only compose commands. `_collecting()` replaces `run_command`,
`_run_playwright` and `subprocess.run` with collectors, so every action reports what it **would** launch without
launching anything. The whole registry is inspected in well under a second.

`build_inventory()` returns the units; `reachable_paths()` and `on_disk()` feed `./dev.py test check-orphans`, which
reasons about launched paths, not strings in the source.

!!! danger "Two actions do real work during collection"

    `db create` deletes the test database file and `db populate` fills it: they do not merely compose a command.
    They are listed in `SIDE_EFFECTING` and neutralised **both in the registry dictionary and in the module that
    defines them**, because the `all` suites hold direct references to the function object. During collection
    `Path.unlink` raises, so a future action with the same habit is caught at once.

---

## 🏷️ The four classes {: #the-four-classes }

Every unit carries the class that says what it needs in order not to disturb anything else.

| Class | Meaning | Can share with… | How the runner runs it |
|---|---|---|---|
| **PURE** | touches neither the database nor a server | anything | parallel pass, its own `COVERAGE_FILE` |
| **READ** | reads shared data, never writes | other READs, on one backend | parallel pass of a backend category, on the shared backend |
| **WRITE-SCOPED** | writes only rows owned by its own user or broker | other WRITE-SCOPED with a *different* user | parallel pass of a backend category, on the shared backend |
| **WRITE-GLOBAL** | writes shared surfaces (assets, FX, prices, settings) | nothing | serial: consolidated pass or one invocation per action |

READ and WRITE-SCOPED units join the parallel pass only on a backend category with the shared backend up
(`_parallel_classes()` in `_cli.py`). With `--no-shared-server`, only PURE units run in parallel.

The classes follow the data model. Most tables are shared: the per-user ones are `UserSettings`,
`UserOnboardingProgress`, `UserOnboardingStepProgress`, `AccountToken`, `PluginUserSetting` and `BrokerUserAccess`.
`Transaction` has **no `user_id`**: isolation happens at service level through broker access.

### 🛡️ Classification is strict

When the catalogue declares nothing, `classify()` decides:

- a Vitest unit is PURE by construction (in-process, no database, no server);
- a pytest unit is PURE only when neither the file **nor the helpers it imports** contain a marker of shared state
  (`_IMPURE_MARKERS`: `TEST_PORT`, `httpx`, `AsyncSession`, `sqlmodel`, `app.db`…);
- everything else is WRITE-GLOBAL.

The asymmetry is the point: a wrong PURE produces an intermittent red, a wrong WRITE-GLOBAL only costs time. READ and
WRITE-SCOPED are never guessed: a textual heuristic misclassified real cases, so these classes must be declared.

!!! warning "Impurity travels through imports"

    A test file can look spotless and still import `test_db_config`, which points at the shared test database.
    `_local_helpers()` follows `test_utils`, `test_db_config` and `test_server_helper` one level deep. One level is
    enough because those helpers do not import each other.

---

## ✍️ Declaring a class {: #declaring-a-class-and-earning-it }

Left alone, the strict default serialises almost every `api` and `services` unit for no reason. The fix lives in
the catalogue: declare on the category when the property holds for all of it, per unit for the exceptions.

```python
api = make_category(
    help_text="API endpoint tests",
    description="...",
    setup=_api_setup,
    # every unit creates its own user and addresses its own rows by id
    default_isolation="write-scoped",
)

add_test(
    api, "auth", api_auth, name="Auth API", desc="Register, login, logout, me",
    exclusive_because="rewrites global_settings.registration_mode, one row shared by every user: "
                      "a concurrent unit would register against whatever value this one left behind",
)
```

`declared_isolation()` resolves the class in this order: an `exclusive_because` means WRITE-GLOBAL; otherwise the
action's own `isolation`; otherwise the category's `default_isolation`; otherwise the static scan above. Today
`api`, `services`, `utils` and `schemas` declare `write-scoped` as their default.

`exclusive_because` **is** the WRITE-GLOBAL declaration, not a comment next to a flag. Class and justification are
one statement, so a category default cannot promote a unit somebody already explained must not be promoted.

!!! tip "A class claim is earned by a passing parallel run"

    `--assume-scoped` ignores the catalogue's defaults and runs every server-backed unit concurrently, except those
    with an `exclusive_because`. Use it **once per category** to find out what the catalogue gets wrong, read the
    reds with the `test-triage` skill, then write down what you learnt. It is an experiment, never a default.

---

## 🔒 What justifies an exclusive

Every exclusive is a surface that exists once per instance. The backend units that hold one:

| Unit | Why it cannot be scoped |
|---|---|
| `api auth` | rewrites `global_settings.registration_mode`, **one row shared by every user**. A concurrent unit would register against the value this one left behind. |
| `api backup-cleanup-settings`, `api storage-limit` | rewrite instance-wide `global_settings` rows (the backup cleanup limits, `storage_limit_mb`); a concurrent upload or backup meets the value they hold. |
| `api backup-secure` | starts real backups on the lane's server, which hold its one backup run lock; `api backup` beside it would meet `409 backup_busy`. |
| `api plugin-settings`, `api cache-admin` | write the instance-wide mockprov plugin settings, or clear the process-wide cache registry, under other units' cache entries. |
| `services fx-conversion`, `global-settings`, `fx-core`, `fx-sync-service` | assert on the whole `fx_rates` table, or truncate `global_settings` / `fx_rates` / `fx_conversion_routes` before every test. |
| `services tools-lifecycle`, `tool-settings-lifecycle` | own native process groups and the executor's process-wide pool. |

The frontend catalogue has the same declaration on `front-utility registration-mode`.

There is often another way out. `api registration`, `api users-admin` and `api admin-setup` run every case that
needs another registration mode, an accounts variable, a user limit or an instance with no account **in-process, on
a private database**. On the lane's server they touch only their own accounts and tokens, so they stay WRITE-SCOPED.

Two claims look like reasons and are not:

- *"It reaches a third party over the network."* That is a reason to stop reaching it, not to take the database.
  `api fx` points its syncs at the `MOCKFX` provider and runs with everyone else.
- *"It failed when I ran it in parallel."* Say **what** it mutates. If you cannot name the shared surface, the
  cause is elsewhere: read the reds with the `test-triage` skill first.

The test is simple: name the surface, and say why it has no per-user equivalent. If the sentence works, it goes in
`exclusive_because`. If it does not, the unit is not exclusive: it is unfinished.

---

## 🔗 Related

- 🏗️ **[Test Runner Architecture](index.md)** — the overview
- 🧹 **[Shared state: whoever commits, cleans up](shared-state.md)** — what a writing test must restore
- 🧮 **[Scheduler, executor and `--workers`](scheduler-executor.md)** — how the classes become a plan
