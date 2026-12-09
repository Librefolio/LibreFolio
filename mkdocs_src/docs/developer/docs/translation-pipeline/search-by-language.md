# 🔍 Search by Language {: #search-by-language }

MkDocs builds one search index, `search/search_index.json`, for every language of the site. Without help, a visitor
reading Italian would download the English, French and Spanish pages too, and find the four versions of a page
together in the results. Two pieces make the search follow the language of the page being read.

---

## 🧩 The two pieces

```mermaid
flowchart LR
    build["mkdocs build"] --> hook["search_language_split.py<br/>on_post_build"]
    hook --> files["search_index.en/it/fr/es.json"]
    page["Page in Italian"] --> script["search-language.js"]
    script -->|"asks for"| files
```

**The hook** `mkdocs_src/hooks/search_language_split.py`, listed under `hooks:` in `mkdocs_src/mkdocs.yml`:

- its `on_post_build` (`event_priority(-100)`) runs after the search plugin and the merge of `mkdocs-static-i18n`;
- it reads the full index and writes one file per language next to it: `search/search_index.en.json`, `.it.json`,
  `.fr.json` and `.es.json`;
- each has the same `config` as the full index and only the entries written in that language. The full
  `search_index.json` is left as it is.

**The script** `mkdocs_src/docs/javascripts/search-language.js`:

- it is loaded from `<head>` by `mkdocs_src/overrides/main.html` (block `extrahead`), not through `extra_javascript`. It
  must run **before** Material's bundle, which starts loading the index as soon as it loads.
- Material loads the index with `XMLHttpRequest` (the browser lists the request as `xmlhttprequest`, not `fetch`), so
  the script wraps `XMLHttpRequest.prototype.open`, and `fetch` too in case a later Material changes.
- The wrapped call sends the request for `search/search_index.json` to `search/search_index.<lang>.json`, where
  `<lang>` is the primary subtag of `<html lang>` (English when the site has no such language). Any other request is
  untouched.

---

## 🌍 Which language a page belongs to

A page belongs to the language its address starts with (`it/`, `fr/`, `es/`); every other address is English, the
default language having no prefix. A page that exists only in English, such as the whole Developer Manual, has
therefore **no copy in the other languages' index**: a reader of Italian finds it only with the checkbox below.

??? info "Builds the hook skips, and a missing index"

    The hook skips the intermediate builds that `mkdocs-static-i18n` runs for each non-default language: their index is
    merged into the main one afterwards, and the main one is what is split. If the full index is missing or unreadable,
    it logs a warning and writes nothing.

---

## ☑️ The checkbox

The script adds a checkbox as the first child of the result area of the search dialog
(`data-testid="docs-search-all-languages"`), labelled «Search the other languages too» in the language of the page
(`LABELS`: English, Italian, French and Spanish).

1. Checking or unchecking it stores the choice in `localStorage` (key `lf-docs-search-all-languages`, value `1`,
   removed when off).
2. It keeps the typed query in `sessionStorage` (key `lf-docs-search-query`) and reloads the page, because Material
   prepares its search once per page.
3. After the reload the search opens again with the query in the field.

With the choice on, the script leaves the request for the full index alone, so the results come from all four
languages, on every page. Every access to a storage is in a `try`: where there is none (a private window, a blocked
storage) the page searches its own language only. The style is the `.lf-search-language` rule in
`mkdocs_src/docs/static/extra.css`.

---

## 📦 Sizes

| Index | Entries | Size |
|-------|--------:|-----:|
| English (`search_index.en.json`) | 4710 | 7.3 MB |
| Italian | 2160 | 2.2 MB |
| French | 2158 | 2.4 MB |
| Spanish | 2162 | 2.3 MB |
| Full (`search_index.json`) | 11190 | 14.9 MB |

The sizes grow with the docs; the table is one build. A reader of Italian, French or Spanish downloads about a sixth of
the full index, a reader of English about half.

---

## ➕ Adding a language

Add it to the `LANGUAGES` tuple of the hook and to the `LANGUAGES` array and the `LABELS` table of the script (the label
in the new language), keeping the default language first in the tuple. The site's own language list in `mkdocs.yml` is
the other place that must already know it.

---

## 🧪 Tests

- `./dev.py test utils docs-search-split` (`backend/test_scripts/test_utilities/test_docs_search_split.py`): the
  language of an entry, the split (every entry in exactly one file, the input untouched), the files `on_post_build`
  writes, the real built index.
- The same suite checks the hook and the script in the configuration and in `main.html`, and the built site: four
  files, the script in the head before Material's bundle.
- `./dev.py test front-utility core-unit`: the Vitest files `searchLanguage.test.ts` and `searchLanguage.dom.test.ts` in
  `frontend/src/lib/utils/docs/` (the rewriting of the request, the storage failures, the checkbox and the reopening of
  the search).
- `./dev.py test front-utility docs-search-language`: the Playwright spec `frontend/e2e/docs/search-language.spec.ts`,
  which searches the built documentation in the four languages, with the checkbox on and off. It needs a current
  `./dev.py mkdocs build` first: a site without the per-language files answers 404 for `search_index.<lang>.json`.

---

## 🔗 Related

- 🇬🇧 **[The developer manual is built once](developer-english-only.md)** — why developer pages are English only.
