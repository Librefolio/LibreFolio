# 🧩 Plugin Tables

Three tables hold what the plugins need at run time: the stored values of their settings, for the instance and for
each user, and how many calls each one made to its external service. What the plugins declare, and how the values are
resolved, encrypted and delivered to a call, is in [Plugin Settings](../patterns/plugin_settings/index.md).

## 📐 ER Diagram

```mermaid
erDiagram
    USER ||--o{ PLUGIN_USER_SETTING : "has plugin settings"
    USER |o--o{ PLUGIN_SYSTEM_SETTING : "last wrote (updated_by_user_id)"

    PLUGIN_SYSTEM_SETTING {
        int id PK
        string family "asset, fx, brim, tool, enricher, group"
        string plugin_code
        string field_key
        text value_json "nullable, a plain value as JSON"
        blob secret_ciphertext "nullable, an encrypted secret"
        string key_id "nullable, 32 hex characters"
        datetime updated_at
        int updated_by_user_id FK "nullable, ON DELETE SET NULL"
    }

    PLUGIN_USER_SETTING {
        int id PK
        int user_id FK "ON DELETE CASCADE"
        string family "asset, brim, tool: the families with user fields"
        string plugin_code
        string field_key
        text value_json "nullable, a plain value as JSON"
        blob secret_ciphertext "nullable, an encrypted secret"
        string key_id "nullable, 32 hex characters"
        datetime updated_at
    }

    PLUGIN_CALL_COUNTER {
        string family PK "a plugin family, or group"
        string plugin_code PK "a plugin's code, or a group's name"
        int minute_since "epoch seconds of the window's start"
        int minute_count
        int hour_since
        int hour_count
        int day_since
        int day_count
        int week_since "Monday 00:00 UTC"
        int week_count
        int month_since "day 1, 00:00 UTC"
        int month_count
        datetime updated_at
    }
```

## 🏢 `PLUGIN_SYSTEM_SETTING` {: #plugin-system-setting }

Table `plugin_system_settings`: one row per plugin setting of the whole instance (a `system` field), written by an
administrator.

- 🏷️ **`family`** (`VARCHAR(16)`), **`plugin_code`** and **`field_key`** (`VARCHAR(64)`): the field, `UNIQUE (family,
  plugin_code, field_key)` (`uq_plugin_system_settings_field`). `family` is a family whose plugins may declare
  settings (`FAMILY_RULES` in `services/plugin_settings/fields.py`: `asset`, `brim`, `fx`, `tool`, `enricher`), or
  `group` for a shared settings group.
- 📝 **`value_json`** (`TEXT`, nullable): a plain value, as JSON.
- 🔐 **`secret_ciphertext`** (`BLOB`, nullable): a secret, encrypted with AES-256-GCM under a key derived from the
  [instance key](../security/secrets.md#instance-key) and bound to its row.
- 🗝️ **`key_id`** (`VARCHAR(32)`, nullable): the id of the key that encrypted the secret, 32 hex characters. A changed
  instance key shows as another id, without decrypting anything.
- ⏱️ **`updated_at`** (`DATETIME NOT NULL`): when the value last changed.
- 🧾 **`updated_by_user_id`** (nullable): the administrator who wrote it.

Two `CHECK` constraints keep each row consistent:

| Constraint | Expression | Meaning |
|------------|------------|---------|
| `ck_plugin_system_settings_one_value` | `(value_json IS NULL) <> (secret_ciphertext IS NULL)` | Exactly one of the plain value and the ciphertext |
| `ck_plugin_system_settings_key_id` | `(secret_ciphertext IS NULL) = (key_id IS NULL)` | A `key_id` if and only if there is a ciphertext |

- `updated_by_user_id` references `users.id` with `ON DELETE SET NULL`: deleting that administrator keeps the value and
  forgets who wrote it.
- A value given by an environment variable is never stored here: a variable that is set wins over the row.
- Clearing a field deletes its row. Rows of fields that no plugin declares any more stay, ignored.

## 🙋 `PLUGIN_USER_SETTING` {: #plugin-user-setting }

Table `plugin_user_settings`: one row per user and plugin setting of that user (a `user` field), written by that user
only. No endpoint shows these rows to anyone else, an administrator included. Only the families whose calls run on
behalf of a user have such fields: `asset`, `brim` and `tool` (`FamilyRules.user_scope`).

The same columns as `plugin_system_settings`, without `updated_by_user_id`, plus:

- 👤 **`user_id`** (`NOT NULL`): the owner. It references `users.id` with `ON DELETE CASCADE`: the rows go with the
  account. It is part of the row the encryption binds a secret to, so a ciphertext copied to another user's row does
  not decrypt.

`UNIQUE (user_id, family, plugin_code, field_key)` (`uq_plugin_user_settings_field`), and the same two checks:
`ck_plugin_user_settings_one_value` and `ck_plugin_user_settings_key_id`.

### 🧱 Why two tables

- **One table would need two partial unique indexes.** In SQLite NULLs never collide in a `UNIQUE` constraint, so a
  single table with a nullable `user_id` could not keep one system row per field.
- **The unique constraints are the only indexes.** Their leading columns serve the reads of one plugin's rows and, in
  `plugin_user_settings`, of one user's rows and the cascade.
- **Plain ids.** The ids are `INTEGER PRIMARY KEY`, without `AUTOINCREMENT`: no row id leaves the backend.

Step 4 of [`005_release_1_3_0_schema`](migrations.md#migration-005) creates both tables empty. The downgrade drops them,
and the values and secrets in them are lost.

## 🔢 `PLUGIN_CALL_COUNTER` {: #plugin-call-counter }

Table `plugin_call_counters`: how many calls each plugin that reaches an external service made, for the whole instance.
One row per `family` and `plugin_code`, the pair its primary key. A shared settings group counts under `family`
`group` and its name, when its plugins share the account's credits.

- 🗓️ **Five windows aligned in UTC**: minute (`hh:mm:00`), hour, day (00:00), ISO week (Monday 00:00) and month
  (day 1, 00:00). Each has `<window>_since`, the epoch seconds of the start of the window its count belongs to, and
  `<window>_count`; all `INTEGER NOT NULL`.
- 🕒 **`updated_at`** (`NOT NULL`): the last call counted.
- **No other index, no foreign key, no `AUTOINCREMENT`.** Every statement reaches the row by its primary key, and a
  plugin is code, not a row.

The step `plugin_call_counters` of [`006_release_1_4_0_schema`](migrations.md#migration-006) creates it empty; the
downgrade drops it.

### ✍️ How a call is counted

`services/platform/call_counter.py` writes it with one statement per call:
`INSERT … ON CONFLICT (family, plugin_code) DO UPDATE … WHERE … RETURNING`.

- A window older than now restarts at 1, and a start never moves back.
- When a limit is full, the `WHERE` fails and nothing is written: the call is refused, not counted.
- One statement is atomic in SQLite and takes the file's write lock, so the counts stay exact across workers and
  processes.
- `read_counts()` reads without writing; a stale window reads 0.

!!! example "A day window rolling over"

    A plugin's row holds `day_since` = the start of 3 March and `day_count` = 40. The first call on 4 March finds the
    window older than now: `day_since` moves to the start of 4 March and `day_count` restarts at 1.

### ⏳ Waiting for the lock

The counter waits at most 2 s for another writer's lock (`COUNTER_BUSY_TIMEOUT_MS`, on its own connection; the app
waits 30 s). Then it lets the call go uncounted, with a warning at most once a minute per plugin.

In a test process it counts on a file of the process's own (`backend/test_scripts/conftest.py`), never on the shared
test database. Tests:

- `./dev.py test services call-counter`: the statement, the windows, two processes, the waits;
- `./dev.py test services call-limits-assets`: the asset boundary;
- `./dev.py test db migration-006-call-counters`: the migration step.
