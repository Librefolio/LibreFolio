# 🛣️ Runtime Lanes

A test run owns one **runtime lane**: the port of the backend it starts and talks to, and the data directory that
backend uses (`sqlite/app.db`, uploads, broker reports, logs). This page says how to give each run its own lane, and
how a lane sets the few settings of its instance it may change.

---

## 🛣️ Isolated Runtime Lanes {: #isolated-runtime-lanes }

Runs that are active at the same time — one per worktree — must each have their own lane: never point two active
runs at the same port or the same data directory.

| Flag | Environment variable | Default | Lane resource |
|------|----------------------|---------|---------------|
| `--test-port PORT` / `--port PORT` | `TEST_PORT` | `6041` | Port of the test backend |
| `--data-dir PATH` | `LIBREFOLIO_TEST_DATA_DIR` | `backend/data/test` | Root of the test data |

Run this in the second worktree's terminal, while another worktree uses the default lane (6041):

```bash
./dev.py test --test-port 6141 api all
```

- **Which value wins.** A flag wins over the shell environment, which wins over the checkout's `.env`.
- **The data directory.** A relative path resolves against the root of the checkout that runs the command, so each
  worktree's default data directory is already its own. An absolute `LIBREFOLIO_TEST_DATA_DIR` must differ per
  worktree.
- **The port.** It is machine-wide: every worktree that runs tests at the same time needs a different one, on the
  command line or as `TEST_PORT` in that worktree's `.env`.
- **Temporary files.** Without an explicit `TMPDIR`, a lane's temporary files go to
  `~/.cache/librefolio-test-tmp/<port>` (`_default_lane_tmpdir()` in `scripts/cli_base.py`), so two lanes never
  share one folder.

### 🧹 The lane runs on the instance's defaults

Of the checkout's `.env` and of the shell, a lane keeps only the ports, the production data directory, `HOST`, the
log level, the version a release job froze, the server workers of Playwright's `webServer`, and every
`LIBREFOLIO_TEST_*` name (`kept_in_a_test_lane()` in `scripts/cli_base.py`).

Every other setting of the instance (secrets, profile, block, mail, accounts, plugins) is removed from its
environment, and in test mode `Settings` does not read `.env` either. A test that needs a setting sets it itself —
see [Security → Test lanes and the instance's configuration](../architecture/security/secrets.md#test-lanes-and-the-instances-configuration).

Git in a test reaches only repositories on this disk: the runner, and `backend/test_scripts/conftest.py` for a `pytest`
started by hand, set `GIT_ALLOW_PROTOCOL=file`.

### 🛡️ Checks before anything starts

The runner applies the lane before any setup, server start or child process (`configure_test_runtime()` in
`scripts/cli_base.py`), and stops with an error when:

- the port is outside 1–65535 or equals the production port (`PORT`, default `6040`);
- the data directory overlaps the production data directory (`backend/data/prod`, or `LIBREFOLIO_DATA_DIR`) in
  either direction;
- the data directory sits inside — or holds in its managed subdirectories — a directory marked as production data;
- a managed path of the data directory escapes it or aliases production data.

### 🪪 The lane identity

The resolved `TEST_PORT` and `LIBREFOLIO_TEST_DATA_DIR` are exported to every child process, together with a random
lane identity (`LIBREFOLIO_TEST_LANE_ID`).

- A backend counts as ready only when `/api/v1/system/test-lane-health` echoes that identity in the
  `X-LibreFolio-Test-Lane` header.
- The shared test server refuses to start on a port another process already holds: it never reuses or terminates
  another lane's server.

`./dev.py test utils runtime-isolation` covers this contract.

---

## ⚙️ Lane Settings {: #lane-settings }

A lane may set a few settings of its own instance with `--lane-setting NAME=VALUE` (`TEST_LANE_SETTABLE` in
`scripts/cli_base.py`):

| Settings | What the suite meets for real |
|---|---|
| `LIBREFOLIO_PROFILE`, `LIBREFOLIO_FRAME_PROTECTION`, `LIBREFOLIO_FRAME_ANCESTORS`, `LIBREFOLIO_CSP_REPORT_ONLY` | The managed profile, frame protection, a dashboard that frames the app, the report-only content security policy |
| `LIBREFOLIO_PUBLIC_URL`, `LIBREFOLIO_OIDC_ISSUER`, `LIBREFOLIO_OIDC_CLIENT_ID` | A [sign-in through a provider](front-utility.md#auth-oidc-round): the lane's own fake one |

Nothing else can be set this way: never a secret, a port, a data directory or one of the runner's own names. The
issuer and the client id are no secrets, both travel in the address of every sign-in; the client secret is one, and is
refused.

Run these from the checkout root:

```bash
# The cloud smoke on a lane of its own, in the managed profile (on any lane, it runs only when named)
./dev.py test --test-port 6181 --data-dir /tmp/lane-h --lane-setting LIBREFOLIO_PROFILE=managed front-utility cloud-smoke

# A page of another port that frames the app (page-policy): refused on a plain lane, framed and signed in once listed.
# The host name of the listed origin is the one the suite uses, localhost
./dev.py test --lane-setting LIBREFOLIO_FRAME_ANCESTORS=http://localhost:8123 front-utility page-policy

# Repeatable: the managed profile with its frame protection off
./dev.py test --lane-setting LIBREFOLIO_PROFILE=managed --lane-setting LIBREFOLIO_FRAME_PROTECTION=false front-utility auth
```

### 🔎 How the settings travel

- **Checked first.** One option per setting, before the category like every flag of `./dev.py test`.
  `parse_lane_settings()` checks them before the environment is touched: each item `NAME=VALUE`, a name of the
  list, given once, with a value that is not empty and holds no `;` and no line break. Anything else stops the run
  with an error that names the item.
- **The value.** `selfhosted` or `managed`, a boolean for the two switches, an address, a client id: the instance checks it when it reads its
  settings.
- **Set after the cleanup, then handed down.** `configure_test_runtime()` sets them once it has removed the
  developer's settings, and exports `LIBREFOLIO_TEST_LANE_SETTINGS`: the `NAME=VALUE` pairs sorted by name and joined
  by `;`.
- **Down the process tree.** That name is under the kept `LIBREFOLIO_TEST_*` prefix, so it reaches the runner,
  Playwright, `dev.py server --test` and uvicorn's workers. Each nested `configure_test_runtime()` sets the settings
  again after its own cleanup. Playwright's `webServer` (`WEB_SERVER_ENV` in `frontend/playwright.config.ts`) passes
  the variable on only when it is set.
- **Shown.** The runner prints them in one info line: `Test lane settings: LIBREFOLIO_PROFILE=managed`.

```mermaid
flowchart LR
    CLI["--lane-setting<br/>NAME=VALUE"] --> P["parse_lane_settings()"]
    P --> C["configure_test_runtime()<br/>drop, then set"]
    C --> V["LIBREFOLIO_TEST_LANE_SETTINGS"]
    V --> PW["Playwright webServer"]
    V --> SRV["dev.py server --test"]
    SRV --> UV["uvicorn workers"]
```

### 🚫 From the command line only

A `LIBREFOLIO_TEST_LANE_SETTINGS` line in the checkout's `.env` stops the run, with or without `--lane-setting` and
under `pipenv run` too, with an error that names `--lane-setting` and `.env`: a forgotten line would silently change
every lane of the checkout.

A run's children never read `.env` (`PIPENV_DONT_LOAD_ENV=1`, set by `configure_test_runtime()` and by Playwright's
`webServer`), so they keep applying the settings they inherited.

### 🖥️ A manual test server

`./dev.py server --test --lane-setting LIBREFOLIO_PROFILE=managed` starts one with the same settings. Without
`--test`, `--lane-setting` stops the command with exit code 1, before any build.

??? info "A managed lane is still a test lane"

    Test mode is on, with its test-only providers and the test users, whose passwords are in
    `frontend/e2e/fixtures/test-users.ts`. The managed profile refuses test mode only outside a test lane, and the lane
    identity makes every process of the run one: see
    [Security → Configuration Checks](../architecture/security/configuration-checks.md#configuration-checks).
    `./dev.py test utils runtime-isolation` covers the lane settings too.

---

## 🔗 Related

- 🧪 **[Test Walkthrough](index.md)** — categories and the main commands
- 🚦 **[Run Options](running.md)** — every flag of `./dev.py test`
- 🏗️ **[Test Runner Architecture](runner_architecture/index.md)** — how the runner is built
