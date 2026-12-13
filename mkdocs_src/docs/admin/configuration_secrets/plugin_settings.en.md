# 🧩 Plugin Settings {: #plugin-settings }

A plugin can ask for settings of its own: the API key of a paid data source, a region, a preference. Several of the plugins shipped with LibreFolio have settings:

- **personal preferences**, such as the search preference of justETF and Borsa Italiana;
- **instance-wide settings** an administrator must set: the exchange-rate providers Banxico (the API token) and BoK (the ECOS API key) cannot work without one, and CoinGecko takes a shared API key and a price refresh interval.

Two kinds:

| Kind | Who saves it | Who reads it | From an environment variable |
| --- | --- | --- | --- |
| **Instance-wide** | only an administrator | every user reads a plain value; of a secret one, such as an API key, they only know whether it is set | yes: [The Variables](#plugin-variables) |
| **Personal** | only that user | only that user; administrators never see it | no |

**Where to change them**: in **Settings › Plugins**, a tab every user has: the personal ones each their own, the instance-wide ones only administrators (the other users see them read-only).

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins" alt="Settings › Plugins for a user: the personal settings of Borsa Italiana, justETF and Generic CSV, each with its Configured badge, Discard and Save"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

In the asset dialog, **Configure**, next to the chosen price provider, opens the same form for that provider alone. What the tab shows, setting by setting: [Plugin Settings](../../user/settings/plugins/index.md) in the user manual.

The plugins that have settings, with the keys of their settings, are listed by `GET /api/v1/settings/plugins` to any signed-in user.

---

## 🏷️ The Variables {: #plugin-variables }

**Where**: in `.env` or in the container's environment, like the other options; only for instance-wide settings. The name of the variable:

```text
LIBREFOLIO_PLUGIN_<KIND>_<PLUGIN CODE>_<SETTING KEY>
```

- `<KIND>` is the plugin's family: `ASSET` for a price provider, `FX` for an exchange-rate provider, `BRIM` for a broker import plugin, `ENRICHER` for an enricher. Only instance-wide settings have a variable, so a family with personal settings only (a tool) has none.
- A *shared group* of settings, read by more than one plugin, uses `GROUP` as the kind and the group name as the code: the CoinGecko key, shared by the price provider and the enricher, is `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY`.
- All uppercase; every character other than a letter or a digit becomes `_`. The `api_key` setting of the price provider `my_provider`:

    ```env
    LIBREFOLIO_PLUGIN_ASSET_MY_PROVIDER_API_KEY=<value>
    ```

- Each variable also has a `_FILE` form: the path of a file that holds the value, such as a Docker secret, read as in [Secrets in Files](secrets.md#secret-files). A file that cannot be read never stops the server: see [below](#plugin-variable-lock).
- For a secret setting, a plugin may also accept another name of its own for the variable. Both set, the name above wins.

Then restart LibreFolio. With Docker Compose, run `docker compose up -d`.

---

## 🔒 A Variable Locks the Setting {: #plugin-variable-lock }

While its variable is set, a setting takes its value from there and nobody can change it from inside LibreFolio: a save is refused (`LOCKED_BY_ENV`), and a value saved earlier is ignored until you remove the variable and restart.

**Settings › Plugins** shows the setting read-only, a secret only as *Set*: *Set by the server variable* and the variable's name for administrators, *Set by the server* for the other users.

**A wrong value**, one the setting does not accept, or a `_FILE` that cannot be read, still locks the setting, and the plugin is then not configured: LibreFolio refuses every request to it, even when the setting is optional, until you fix the variable. It never falls back to the saved value or to the plugin's default.

- In the log, a warning once per server process: `Plugin setting variable invalid: the plugin is not configured until it is fixed`, with the variable and the reason, never the value.
- In **Settings › Plugins**, the plugin's badge reads **To configure** and the setting says that its variable is invalid.

Fix the value **in `.env` or in the container's environment**, then restart LibreFolio. With Docker Compose, run `docker compose up -d`.

---

## 🔐 Saved Secrets and the Instance Key {: #plugin-secrets }

A setting saved inside LibreFolio is kept in the database. A secret one is first encrypted (AES-256-GCM) with a key derived from the [instance key](instance_key.md#instance-key), and is never shown again, not even to whoever saved it: **Settings › Plugins** only says whether it is set, *Set on* and the date it was saved.

A value given by a variable, secret or not, is never saved in the database.

**If the instance key changes**, the saved secrets can no longer be read. LibreFolio keeps them, reports them as unreadable and never uses a wrong value. The tab says so under each one: *Saved, but this instance's key cannot read it. If an administrator can put the old key back, that comes first; otherwise enter it again.*

From the first start after the change, and at every start until they are entered again or the old key is back, the log has an error that counts the instance-wide ones, if there are any: [Startup Checks](../configuration_security/startup_checks.md#startup-checks).

| Situation | What to do |
| --- | --- |
| You still have the old key | Put it back, before anyone enters the secrets again ([The Instance Key](instance_key.md#instance-key) explains why). |
| You no longer have it | Enter every secret again in **Settings › Plugins**. |
| You want to bring them into another installation, which keeps its own key | **From a terminal, on that installation**, restore a backup with the old key: `backup restore` with `--instance-key-file` re-encrypts them with that installation's key ([The Instance Key of Another Installation](../cli_backup/instance_key.md#backup-restore-instance-key)). |

**If `secrets/instance.key` is damaged or out of reach**, LibreFolio starts anyway, with an error from the [startup checks](../configuration_security/startup_checks.md#startup-checks); a key you set yourself that cannot be used stops the start instead. Until you fix it:

- every saved secret is reported as unreadable, and the plugins run without them: a plugin that needs one answers that it is not configured;
- secrets given by variables keep working;
- a new secret cannot be saved: the tab answers *Secrets cannot be saved: this instance's key cannot be used (see the configuration checks).*, and nothing of that save is written;
- the log has one more error, the first time each server process needs a saved secret: `Plugin secrets unreadable: the instance key cannot be used (see the configuration checks)`.

Fix the file **in the data directory**, or restore it from a backup: the saved secrets come back. A new key does not bring them back: they would have to be entered again.

!!! warning "🗄️ The database and the key in the same folder"

    The database (`sqlite/app.db`) and the instance key that LibreFolio generates (`secrets/instance.key`) are in the same [data directory](../filesystem.md): whoever gets both, the folder itself or a copy of it, can read every saved secret.

    - Keep the data directory, and every copy of it, private.
    - Better still, provide the instance key from a secret store, with `LIBREFOLIO_INSTANCE_KEY_FILE` (a Docker secret) or `LIBREFOLIO_INSTANCE_KEY`: LibreFolio then never writes it to the data directory. If `secrets/instance.key` already exists, use its content as the value ([The Instance Key](instance_key.md#instance-key)): another key would make the saved secrets unreadable.
