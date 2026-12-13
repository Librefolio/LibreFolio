# 🌐 Translation Pipeline

The pipeline translates the English guide into Italian, French and Spanish with [Aphra](https://github.com/DavidLMS/aphra),
an agentic LLM translation workflow. It runs on a cloud model (OpenRouter or Doubleword) or on a local one (Ollama),
through `./dev.py mkdocs translate`.

---

## 📚 What is translated {: #overview }

Each English page `name.en.md` gets `name.it.md`, `name.fr.md` and `name.es.md` beside it. `mkdocs-static-i18n` (suffix
strategy) builds the multilingual site from them.

| Scope | Where | Translated |
|-------|-------|:----------:|
| User Manual | `user/` | ✅ |
| Admin Manual | `admin/` | ✅ |
| Financial Theory (LaTeX) | `financial-theory/` | ✅ |
| Gallery | `gallery/` | ✅ |
| Home and Community (FAQ, Contribute, Credits) | `index.en.md`, `community/` | ✅ |
| Developer Manual | `developer/` | ❌ English only |

- **The pages** are those of the nav in `mkdocs_src/mkdocs.yml` (`get_translatable_files()` in `translate_docs.py`),
  except the `💻 Developer Manual` section (`EN_ONLY_SECTIONS`). `./dev.py mkdocs translate --dry-run` lists what a run
  would translate.
- **The languages** are the frontend's `SUPPORTED_LOCALES` (`frontend/src/lib/i18n/index.ts`) except English; `it`,
  `fr` and `es` when that file cannot be read.
- **The CHANGELOG.** The repository's `CHANGELOG.md`, shown by the app's changelog modal, is translated into
  `CHANGELOG.it.md`, `CHANGELOG.fr.md` and `CHANGELOG.es.md` beside it ([The CHANGELOG](changelog.md)).

---

## ⌨️ Commands

`translate_docs.py` and `validate_translations.py` add these subcommands to `dev.py` through their
`register_subparser()`:

| Command | What it does |
|---------|--------------|
| `./dev.py mkdocs translate` | Translates the pages and CHANGELOG pieces not up to date ([Configuration and usage](configuration.md)) |
| `./dev.py mkdocs translate-check` | Checks the setup: Aphra installed, `.env` and API key, languages, translatable pages, a test call to the backend |
| `./dev.py mkdocs translate-diff` | Structural diff of each translation against its English page |
| `./dev.py mkdocs translate-stamp` | Marks pages as translated in the cache, with no LLM call ([Translation cache](cache.md)) |
| `./dev.py mkdocs translate-inspect` | Shows the saved artifacts of a run: analysis, critique, structural diff |
| `./dev.py mkdocs translate-validate` | Checks every translation against its English page ([Validation checks](validation.md)) |

---

## 🏗️ Files {: #architecture }

```text
mkdocs_src/aphra-pipeline/
├── .env                     # API key + model config (gitignored)
├── .env.example             # Template for contributors
├── .gitignore               # Ignores .env, config.toml, Python caches
├── .translate-hashes.json   # Translation cache, tracked in git
├── README.md                # Quick-start guide
├── changelog.py             # CHANGELOG.md units, pieces and release policy
├── code_blocks.py           # Fenced-block pairing + code indentation restore (shared helper)
├── glossaries/glossary.json # Term mappings per language (Critique + Refine)
├── page_anchors.py          # Anchor ids of a page's MkDocs render (anchor-missing, check-links)
├── page_equivalence.py      # Equivalence checks between a page and its translations
├── prompts/short_article/   # Aphra prompt overrides
├── translate_docs.py        # Orchestration, the translate* subcommands
└── validate_translations.py # The translate-validate checks
```

A run also writes `config.toml` there, Aphra's configuration with the API key and the models; it is gitignored.

---

## 🗺️ Sub-pages

- 🧠 **[Workflow and model roles](workflow.md)** — the five Aphra steps, the shared analysis, which model runs which step.
- 🔧 **[Aphra customisations](aphra-customisations.md)** — what the pipeline changes in Aphra, the clean-up of the
  output, the code indentation, the prompt overrides.
- ⚙️ **[Configuration and usage](configuration.md)** — the Ollama, OpenRouter and Doubleword backends, a run's
  commands, timeouts.
- 🗃️ **[Translation cache](cache.md)** — `.translate-hashes.json`, the skip rule and its four transitions.
- 📜 **[The CHANGELOG](changelog.md)** — pieces, cache entries, commands and the open chapter.
- 🔎 **[Validation checks](validation.md)** — `translate-validate`, the equivalence checks, the structural diff.
- 🇫🇷 **[French typography](french-typography.md)** — no-break spaces applied at build time.
- 🔍 **[Search by language](search-by-language.md)** — one search index per language.
- 🇬🇧 **[The developer manual is built once](developer-english-only.md)** — English-only pages redirect instead of
  being copied.
- ✨ **[Prettier compatibility](prettier.md)** — the empty line after an admonition.

---

## 🔗 Related

- 🚀 **[Release pipeline](../release-pipeline/index.md)** — the workflow that runs `translate-diff` and `translate-validate`.
