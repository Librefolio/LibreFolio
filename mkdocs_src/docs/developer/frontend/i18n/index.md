# 🌍 Internationalization (i18n)

The frontend uses **[svelte-i18n](https://github.com/kaisermann/svelte-i18n)** for translations and locale switching.
It supports four languages:

- 🇬🇧 **English** (`en`) - *Default*
- 🇮🇹 **Italian** (`it`)
- 🇫🇷 **French** (`fr`)
- 🇪🇸 **Spanish** (`es`)

## 🏗️ Architecture

The app loads one catalogue per language, `frontend/src/lib/i18n/{en,it,fr,es}.json`: `index.ts` registers each with
svelte-i18n (`register('en', () => import('./en.json'))`). These four files are **generated** from sources, so never
edit them.

```mermaid
flowchart LR
    B["base/"] --> G["scripts/i18n_catalog.py"]
    S["subsystems<br/>(prefixes.txt)"] --> G
    P["plugin fragments"] --> G
    G --> C["generated<br/>en, it, fr, es .json"]
    C --> A["svelte-i18n"]
```

```text
frontend/src/lib/i18n/
├── base/{en,it,fr,es}.json        # Source: the generic vocabulary
├── <subsystem>/                   # Source: a global subsystem (app, charts, dataQuality)
│   ├── prefixes.txt               #   the key prefixes it owns
│   └── {en,it,fr,es}.json
├── {en,it,fr,es}.json             # Generated: the catalogue the app loads (ignored by git, read-only)
├── .generated                     # Generated: the sha256 stamp of the four files
├── index.ts                       # Configuration and initialization
└── catalogIcuLocale.test.ts       # Unit test: no locale-sensitive ICU message shared by two catalogues

frontend/src/lib/features/<feature>/i18n/{en,it,fr,es}.json       # Source: a feature's own keys, with prefixes.txt
backend/app/services/<family>/<plugin>/i18n/{en,it,fr,es}.json   # Source: a plugin's own keys
```

## 📑 Pages

- 📚 **[The Catalogue and Its Sources](catalogue.md)** — generated files, sources, key ownership, fallback.
- 💻 **[Using Translations in Components](usage.md)** — `$t`, ICU values, the rule for locale-sensitive messages.
- 🔢 **[Numbers, Amounts and Dates](numbers-and-dates.md)** — the interface locale and its formatters.
- 🛠️ **[Managing Translations](cli.md)** — the `./dev.py i18n` commands and their known limits.
- 🔍 **[Audit and Gates](audit.md)** — coverage, key-usage verdicts, the test gates.
