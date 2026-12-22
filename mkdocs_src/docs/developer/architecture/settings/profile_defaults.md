# 🏷️ Profile Defaults

`LIBREFOLIO_PROFILE` says who runs the instance: `selfhosted`, an install run by its owner, or `managed`, an instance a
hosting provider runs for its customers. The profile changes some defaults. A self-hosted install keeps every code
default; a value the operator sets always wins, in every profile.

Two tables in `backend/app/config/__init__.py` hold what a profile changes:

| Table | For | Applied by |
|---|---|---|
| `PROFILE_DEFAULTS` | `Settings` fields | `Settings._apply_profile_defaults` |
| `ENVIRONMENT_PROFILE_DEFAULTS` | Variables a section module reads from `os.environ` | `profile_default(name, fallback)` |

`selfhosted` lists nothing in either table. `./dev.py test services profile-defaults`
(`backend/test_scripts/test_services/test_profile_defaults.py`) guards both.

---

## ⚙️ `Settings` fields: `PROFILE_DEFAULTS`

For each profile `LIBREFOLIO_PROFILE` accepts, the values it gives the `Settings` fields that the environment and `.env`
leave unset. `managed` sets:

| Field | Code default | `managed` |
|---|---|---|
| `RISK_SIMULATION_IDLE_TIMEOUT_SECONDS` | `600.0` | `60.0` |
| `RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS` | `600.0` | `60.0` |
| `LIBREFOLIO_FRAME_PROTECTION` | `True` | `True` |
| `LIBREFOLIO_FRAME_ANCESTORS` | `""` | `""` |
| `LIBREFOLIO_CSP_REPORT_ONLY` | `False` | `True` |

The two frame protection entries equal the code default: every security setting states its managed value. The
switches are described in
[The Content-Security-Policy and Frame Protection](../security/response-headers.md#managed-headers).

### 🔧 How it is applied

`Settings._apply_profile_defaults`, a `model_validator(mode="after")`, gives the active profile's value to every listed
field that is not in `model_fields_set`. `LIBREFOLIO_PROFILE` is already normalised by its field validator.

pydantic-settings passes every value a source found, so a value the operator set wins even when it equals the code
default: `RISK_SIMULATION_IDLE_TIMEOUT_SECONDS=600` or `LIBREFOLIO_FRAME_PROTECTION=false` stay on a managed instance.

The value is written with `object.__setattr__`, not by assignment. An assignment would add the field to
`model_fields_set`, and later code could not tell an operator's value from the profile's. Either way the value
is not validated (`Settings` has no `validate_assignment`): the test guards the table instead.

### 🧪 What the guard checks

- one entry per profile `LIBREFOLIO_PROFILE` accepts;
- every key a `Settings` field with a code default;
- every value valid for its field in strict mode and, for `managed`, different from the code default;
- a value the operator set is kept;
- parametrised over every field any profile lists, the code default kept by a self-hosted install.

`PROFILE_DEFAULTS["managed"]` must equal `MANAGED_DEFAULTS`, the decided table of the test file.

### ➕ Give a field a new managed default

1. Add one entry to `PROFILE_DEFAULTS["managed"]`: a field with a code default, and a value of the field's own type,
   written as its code default is (`60.0`, `True`; never `"60"`, nor `1` for a flag), that differs from the code
   default.
2. Add the same entry to `MANAGED_DEFAULTS` in the test file. The parametrised cases then cover the new field.

A new security `Settings` field states its managed value there in the same change, or says why `managed` keeps the code
default: a review rule, row «Config & Data Paths» of `.claude/rules/backend.md`.

??? info "Nothing refuses a lost entry at run time"

    At run time nothing refuses a managed entry lost from the table, nor a value an operator sets. For the two security
    switches, the configuration checks `platform.frame_protection` (a `warning`) and `platform.csp_report_only` (an
    `info`) show a managed instance where either is off: see
    [Configuration Checks](../security/configuration-checks.md#configuration-checks).

---

## 🌐 Section-module variables: `ENVIRONMENT_PROFILE_DEFAULTS` {: #section-module-variables }

For each profile, the values it gives the variables a section module of `backend/app/config/` reads from `os.environ`,
outside `Settings`. A section module calls `profile_default(name, fallback)`, and only while its variable is unset.

```mermaid
flowchart TD
    A["profile_default(name, fallback)"] --> B{"profile = selfhosted?"}
    B -->|yes| R1["return fallback (unchecked)"]
    B -->|no| C{"profile lists name?"}
    C -->|no| E["raise ProfileDefaultError"]
    C -->|yes| D{"type(value) is type(fallback)?"}
    D -->|no| E
    D -->|yes| R2["return the profile's value"]
```

- **The profile** is `get_settings().LIBREFOLIO_PROFILE`, read at each call.
- **Under `selfhosted`** the function returns `fallback` itself, the code's own default.
- **Any other profile** (today `managed`) must list `name`. A name it does not list raises `ProfileDefaultError`,
  naming the variable, the profile and the table, and the reader stops. A missing entry fails closed instead of quietly
  giving a managed instance the self-hosted behaviour.
- **The type** of the entry must be exactly the type of `fallback`: `500` for the fallback `0`; never `None`, `"500"`,
  `500.0` nor `True`. `True` does not pass for an `int` fallback, nor `60` for a `float` one.

`ProfileDefaultError` is a `TypeError` defined in `__init__.py`. Its message names the variable, the profile, both
types and the table. `profile_default()` converts nothing. A blank or an invalid value stays under the module's own
rules: a module can treat a blank value as unset, and answer an invalid one with a coded error when the value is used.

!!! example "Why a wrong entry must stop the reader"

    Unchecked, a `None` under `managed` would mean no upload limit at all for a restore, and so would the self-hosted
    fallback `0` of a managed profile that lost its entry.

### ⏱️ Checked at the call, not at the start

Both checks, for a missing entry and for an entry's type, run at the reader's call, never as a startup check of their
own:

- only the reader knows the variables it reads and the type it expects;
- the table is code, guarded before release by the tests below;
- a startup refused for one missing entry would take every managed instance down, where a reader that stops closes
  only the feature that reads it.

The backup's startup checks call the upload limit's reader, and only log its error
([Configuration Checks of the Backup](../security/secure-backups-leftovers.md#backup-config-checks)).

### 💾 The entry today: the restore limits

| Variable | Reader (`config/backup.py`) | Unset, `selfhosted` | Unset, `managed` |
|---|---|---|---|
| `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` | `backup_max_upload_mb()`, with `profile_default(MAX_UPLOAD_VARIABLE, 0)` | `0`, no limit | `500` MB |
| `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` | `backup_max_restore_mb()` | `0`, no limit | `RESTORE_TO_UPLOAD_RATIO` (8) × the upload limit: `4000` MB |

`LIBREFOLIO_BACKUP_MAX_RESTORE_MB` is the most an archive may unpack to in a restore's check. It has no entry of its
own: in any profile but `selfhosted` it derives from the upload limit, and is `0` when the upload limit is none. An
explicit value always wins, `0` meaning no limit.

### 🧪 What the guard checks

- one entry per profile; `selfhosted` empty;
- `managed` equal, value and type, to `ENVIRONMENT_MANAGED_DEFAULTS`, the decided table of the test file;
- no key that is a `Settings` field or sits in both tables;
- every key read, as a string constant, by a section module, and documented in `.env.example`;
- for every listed name, `profile_default()` returning the fallback under `selfhosted` and the table's value under
  `managed`;
- under `managed`, a name the table does not list raising `ProfileDefaultError`, as an entry of another type does,
  while `selfhosted` still gets the fallback;
- the real `backup_max_upload_mb()` raising on a `None` managed entry, and on a managed entry removed, instead of
  lifting the limit;
- read in the sources, every `profile_default(NAME, …)` call of a section module written with a literal fallback,
  checked both ways: every entry read by such a call, of exactly the type of its fallback, and every call's `NAME`
  listed by every profile but `selfhosted`.

Two self-tests check that the guard reports a broken table: `None` for the managed entry of the upload limit (the
type), and that entry removed (the listing).

### ➕ Read a new variable through `profile_default`

1. Add its entry to `ENVIRONMENT_PROFILE_DEFAULTS["managed"]`. It is mandatory, even at the fallback's own value when
   `managed` keeps the self-hosted behaviour, since a name `managed` does not list raises.
2. Add the same entry to `ENVIRONMENT_MANAGED_DEFAULTS` in the test file.
3. Say the managed value in the variable's commented line of `.env.example`.
4. In the section module, call `profile_default(NAME, fallback)` while the variable is unset, with a literal fallback
   of the variable's own type, as the upload limit's `0`.
