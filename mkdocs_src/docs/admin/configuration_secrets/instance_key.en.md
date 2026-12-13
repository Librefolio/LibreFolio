# 🗝️ The Instance Key {: #instance-key }

One secret per installation: LibreFolio derives its own encryption keys from it. There is nothing to set up. LibreFolio uses the first key it finds:

1. `LIBREFOLIO_INSTANCE_KEY`, the key itself;
2. `LIBREFOLIO_INSTANCE_KEY_FILE`, a file that holds it, such as a Docker secret;
3. `secrets/instance.key` in the data directory, which LibreFolio creates the first time it needs it: 43 random characters, in a folder and a file that only the user running LibreFolio can open (`0700` and `0600`).

**To provide a key of your own**, for example in the cloud, from the environment or from a Docker secret instead of the data directory. Every instance has its own key: never share one key between several instances.

1. **From a terminal**, generate the key:

    ```bash
    python3 -c "import secrets; print(secrets.token_urlsafe(32))"
    ```

    You get a random key of at least 32 characters, the minimum. Never use a passphrase: the keys LibreFolio derives from it are only as strong as the passphrase. If LibreFolio has already created `secrets/instance.key`, generate nothing: use its content as the value, because setting `LIBREFOLIO_INSTANCE_KEY` where `secrets/instance.key` already exists changes the key.

2. **In `.env` or in the container's environment**, set the key, or save it in a file and give the path, as in the [Docker example](secrets.md#secret-files):

    ```env
    LIBREFOLIO_INSTANCE_KEY=<key>
    # or
    LIBREFOLIO_INSTANCE_KEY_FILE=/run/secrets/instance_key
    ```

3. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.

!!! warning "🔑 Never change or delete the key once in use"

    Only the same key can read again what was encrypted with it.

    - Back up `secrets/` with the rest of the data directory, and keep the copies as private as the database: [Backup](../filesystem.md#backup).
    - Once the key exists, LibreFolio cannot tell a lost `instance.key` from a first use: it creates a new key, and what the old one encrypted can no longer be read. When you restore the data, put `secrets/` back with it before you start LibreFolio again. Never start LibreFolio on restored data without its `secrets/`.
    - If LibreFolio has already created a new key: stop it, put your copy of `instance.key` in place of the new one and start it again, before anyone enters a [plugin secret](plugin_settings.md#plugin-secrets) again: a secret entered under the new key would become unreadable once the old one is back.
    - `instance.key` present but damaged or out of reach: LibreFolio logs an error and never replaces it. What to do: [Startup Checks](../configuration_security/startup_checks.md#startup-checks).

---

## 🔏 The Key Check {: #instance-key-check }

Next to the key, LibreFolio keeps a **check value**: `secrets/instance.key.check` in the data directory (folder `0700`, file `0600`), a short fingerprint of the key from which the key cannot be worked out.

At each start it compares the fingerprint of the key it has now with the stored one: they differ when it starts with **a key other than the one the data was written with** (a machine that got the wrong key, a key file replaced by a new one).

```mermaid
flowchart TD
    S([LibreFolio starts]) --> A{LIBREFOLIO_INSTANCE_KEY_ACCEPT set?}
    A -- yes --> R[Check value replaced,<br>warning in the log]
    A -- no --> F{Check value stored?}
    F -- yes --> M{Same fingerprint?}
    M -- yes --> OK[ok]
    M -- no --> E[Error in the log,<br>the Security tab says so]
    F -- no --> P{Saved plugin secrets,<br>and the key reads none?}
    P -- yes --> E
    P -- no --> W[Check value written]
```

Once a check value is stored, only `LIBREFOLIO_INSTANCE_KEY_ACCEPT` replaces it: without it, a different key is only reported.

- **The first start** writes the file. It does not write it if saved plugin secrets already exist and the current key reads none of them: it would take the wrong key for the right one. The check then says that the key does not match until you put the right one back.
- **With a key that does not match**: an error in the log at start, and the **Security** tab of Settings › Administration says so (the check is `platform.instance_key_check`). **The instance keeps serving**: your data does not depend on this key, only the saved plugin secrets do.

**The fix is the right key.**

1. **In `.env` or in the container's environment** (`LIBREFOLIO_INSTANCE_KEY` or its `_FILE`), or **in the data directory** (`secrets/instance.key`), put back the key the data was written with.
2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`. The next answer is `ok`, with nothing else to do.

**To really change the key**, for example when you decide that the old secrets are lost and the plugin secrets are entered again:

1. **In `.env` or in the container's environment**, add, for **one start only**:

    ```env
    LIBREFOLIO_INSTANCE_KEY_ACCEPT=1
    ```

    Values: `1` or `0`, `true` or `false`, `yes` or `no`, `on` or `off`; any other value stops the start, naming the variable.

2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`. That start replaces the stored check value with the one of the key it has, and logs a warning.

3. **Remove the variable and restart again.** While it is set, every start accepts whatever key it has and the protection does nothing; the warning is logged at every start, as a reminder.

!!! note "📏 What the check cannot see"

    - Without a stored check value and without any saved plugin secret there is nothing to compare: the answer is `ok`. The first start of an instance whose key was already wrong cannot be told; from then on, the stored value protects it.
    - If the data comes back without its `secrets/` folder, the value is written again at the next start; while it is missing, the plugin secrets decide.
    - A check value that cannot be read (a permission, a damaged file) never stops a backup: the answer is `ok` and the log has a warning, once.
