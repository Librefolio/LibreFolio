# 🧪 Registration

What a new plugin registers besides its code: a sample export for the tests, its name and description in four
languages, a favicon, and the user-facing documentation page.

---

## 🧪 Register a sample (required for tests) {: #register-sample }

The parametrized suite in `backend/test_scripts/test_external/test_brim_providers.py` covers your plugin
automatically, **but only if a sample is present**. Copy one real (anonymized) export into
`backend/app/services/brim_providers/broker_mybroker/sample_reports/`, with a filename that contains your
`test_file_pattern`/`test_file_patterns` substring. In a terminal at the repository root:

```bash
mkdir -p backend/app/services/brim_providers/broker_mybroker/sample_reports
cp mybroker-export.csv backend/app/services/brim_providers/broker_mybroker/sample_reports/mybroker-export.csv
```

Then run just the BRIM suite:

```bash
./dev.py test external brim-providers                       # all plugins
./dev.py test external brim-providers --providers broker_mybroker   # one plugin
```

- `SAMPLE_PLUGINS` in `test_services/test_brim_detection.py` names the exact plugins that accept each sample: add the line
  of yours. If the line of another sample changes, your `can_parse` accepts a file that is not its own.
- `test_all_plugins_used_at_least_once` and `test_specific_broker_detection_via_plugin_pattern` fail if the sample is
  missing or if `can_parse` collides with another plugin: keep the header check specific.
- A report-set plugin's members are never parsed alone: declare its samples as sets in `test_sample_sets`
  ([Testing a report-set plugin](report_sets.md#report-set-tests)).

---

## 🌐 Register the name and description (required) {: #plugin-name-i18n }

`provider_name` and `description` are written in English, and the UI shows them in the user's language: every plugin
ships two keys, in English, Italian, French and Spanish, in its own fragment
`brim_providers/<code>/i18n/{en,it,fr,es}.json`. The frontend build merges the fragments into the catalogue it loads
([A Plugin's Translations](../registry_pattern.md#plugin-translations)). Each file holds the plugin's keys with
their full path:

```json
{"brimPlugins": {"broker_mybroker": {"name": "My Broker (CSV)", "description": "Import transactions from My Broker CSV exports"}}}
```

| Key | In `en` | In `it`, `fr`, `es` |
|-----|---------|---------------------|
| `brimPlugins.<code>.name` | `provider_name`, character for character | A brand name stays as it is (`DEGIRO`, `Interactive Brokers`); only generic words are translated (`Generic CSV` → `CSV generico`; `Scalable Capital overnight account` → `Scalable Capital conto deposito`) |
| `brimPlugins.<code>.description` | `description`, character for character | Translated |

Add them with the i18n tool, which writes the four languages in one go, here for the plugin of the
[Implementation Example](contract.md#implementation-example). `--into` names the plugin's folder: a new code under
`brimPlugins` belongs to no plugin yet, so without it `add` refuses the key and asks for the target.

```bash
./dev.py i18n add "brimPlugins.broker_mybroker.name" --en "My Broker (CSV)" --it "My Broker (CSV)" --fr "My Broker (CSV)" --es "My Broker (CSV)" --into brim_providers/broker_mybroker
./dev.py i18n add "brimPlugins.broker_mybroker.description" --en "Import transactions from My Broker CSV exports" --it "…" --fr "…" --es "…" --into brim_providers/broker_mybroker
./dev.py i18n where "brimPlugins.broker_mybroker.name"   # backend/app/services/brim_providers/broker_mybroker/i18n/en.json (exists)
```

The first key creates the fragment; from then on `add` finds it by itself for another key of the plugin. Never edit
`frontend/src/lib/i18n/<lang>.json`: it is generated, and a hand edit stops the build until the change is moved to
its source.

- **Who reads them.** `brimPluginName` and `brimPluginDescription` (`frontend/src/lib/utils/brim/pluginText.ts`):
  the plugin select, the import wizard and **Settings → About** (the name).
- **The plugin select** (`ImportPluginSelect`) is in the broker form's **Default Import Plugin** and the wizard's
  **Plugin** column: the name is the label; the description is under each option, under the select and in its search.
- **In the import wizard**: the **Parse** table, the report-set card, the missing-export warning and the
  [wrong-broker prompt](../../../frontend/components/features/import-wizard/broker-mismatch.md#broker-mismatch).
- **Without keys** (a plugin the catalogues do not know yet) both helpers fall back to the plugin's own English text:
  the plugin still shows, in English.
- **In a refusal.** A `BRIMRefusal` whose `context` names a plugin by `plugin_code` gets that plugin's name in the UI
  language as `plugin_name`, before `importWizard.parseRefusal.<code>` is filled in
  ([Saying why with a code](refusals.md#cannot-parse-detail)).

### 🧪 The tests

- `TestPluginTextCatalogues`, in `test_brim_providers.py` (`./dev.py test external brim-providers`), reads the merged
  sources without a frontend build (`load_catalog(language, fallback=False)` from `scripts/i18n_catalog.py`) and
  holds them to the registry.
- It checks that the English keys equal each plugin's `provider_name` and `description`, that the Italian, French and
  Spanish ones are filled in for every plugin, and that no catalogue keeps a code no registered plugin has.
- Change a property and its English key together (`./dev.py i18n update`), and remove the keys with the plugin
  (`./dev.py i18n remove`, which deletes the fragment once it is empty).
- `./dev.py test utils gate-plugin-i18n-ownership` keeps the two keys in the plugin's own fragment and its code equal
  to its folder's name ([The Ownership Gate](../registry_pattern.md#plugin-i18n-gate)).
- The two lookups and their fallbacks are pinned by `pluginText.test.ts` (`./dev.py test front-transaction tx-unit`).

---

## 🖼️ Favicons {: #favicons }

Set `icon_url` to the broker's favicon (`https://<domain>/favicon.ico`). The app's **Settings → Import** UI loads it
from the broker's site, so it must be embeddable **cross-origin**. The guide's import page shows it too.

**Which icon a broker shows.** It is also the icon of every broker that uses the plugin as its default import plugin
and has no custom icon: it comes before the favicon of the broker's **Portal URL**. A generic fallback plugin
(`detection_priority` below 50, like the Generic CSV) comes after that favicon instead, because its icon is the same
for every broker (`FALLBACK_PLUGIN_PRIORITY_LIMIT` in `frontend/src/lib/utils/brim/pluginKind.ts`, used by
`brokerIconChain.svelte.ts` and `getBrokerIconCandidates`).

Two failure modes to check for:

- **Cloudflare / bot block**: the domain returns `403`/`404` to non-browser requests but the icon still loads in a
  real browser. `curl -sI` is *not* conclusive here; if it renders in the UI, keep it.
- **`cross-origin-resource-policy: same-origin`**: the icon downloads fine with `curl`, but the browser refuses to
  embed it from another origin, so it renders **nowhere** in-app (Delta's favicon is such a case). Check for it in a
  terminal:

    ```bash
    curl -sI -L https://<domain>/favicon.ico | grep -i cross-origin-resource-policy
    ```

    If it reports `same-origin`, such an icon does not render in the app: the fallback takes its place.

Always write the real address of the site, **never a third-party proxy** such as Google's favicon service: a proxy
learns which broker a person looks at.

**The guide shows its own copy** of every logo, kept in `mkdocs_src/docs/static/logos/`. After a page gets an `<img>`
with a new address, run `./dev.py mkdocs logos` and commit the files it writes. A site that refuses the download is
listed under `refused` in `logos.json`: leave it there.

If no working icon exists, ship `icon_url = None` and mark the broker in
[Providers List](../../../backend/brim/providers_list.md) for a maintainer to fill in.

---

## 📚 Register the user-facing docs {: #user-docs }

Expose the plugin to users by wiring up its documentation: point `docs_url` at the page. It accepts **either** an
internal MkDocs slug **or** an external absolute URL:

| Form | When | Localized |
|---|---|---|
| <span class="lf-recommended"></span>**Internal wiki slug** (recommended, the convention of every current plugin): an absolute `/mkdocs/...` path | Whenever you ship a page under `user/transactions/import/` | Yes: the frontend rewrites `/mkdocs/` → `/mkdocs/<lang>/` |
| **External URL**: a full `https://...` link to a broker help page | Only when no internal page exists | No (opens in a new tab) |

```python
@property
def docs_url(self) -> Optional[str]:
    return "/mkdocs/user/transactions/import/<slug>/"   # internal slug (localized)
    # or: return "https://broker.example/help/exports"   # external URL (not localized)
```

Then, reusing `<slug>` everywhere:

1. **Page (×4 languages)**: create `<slug>.en.md`, `.it.md`, `.fr.md`, `.es.md` in
   `mkdocs_src/docs/user/transactions/import/`. A short beta placeholder is fine (favicon in the H1, a "how to export"
   line, a note that it was built from sample exports). Use `directa.it.md` as a fuller reference once real export
   steps are known.

    In each language, call the importer what its `brimPlugins.<code>.name` says
    ([above](#plugin-name-i18n)): that is the name the user reads in the app.
2. **Index card**: add an `<a href="<slug>/">` card in each `mkdocs_src/docs/user/transactions/import/index.<lang>.md`
   (in the matching broker group, before the final `Request New Plugin` / `generic-csv` card). Copy an existing card
   and swap the slug, favicon, name and description:

    ```html
    <a href="<slug>/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
    <div style="display: flex; align-items: center; gap: 0.75rem;">
    <img src="<favicon-url>" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon <Display>">
    <span class="card-title" style="margin: 0;"><Display></span>
    </div>
    <span class="card-desc">Import the <…> export from <Display>.</span>
    </a>
    ```

3. **Nav**: add `- <Display>: user/transactions/import/<slug>.md` in `mkdocs_src/mkdocs.yml` under the right
   `📥 Import from Broker` subgroup, and add any new group/leaf title to the `nav_translations` of each non-English
   locale.
4. **Validate**: `./dev.py mkdocs build` must report **no** `unrecognized relative link` / `no such anchor`. Internal
   links use the `.md` form (`how-to/index.md`, `../../../community/contribute.md`), never trailing-slash paths.
5. **Developer providers overview**: add one row for the broker to
   [Providers List](../../../backend/brim/providers_list.md) (favicon, code, formats, status, notes), so the
   developer-side catalogue stays in sync.
