# 🇬🇧 The Developer Manual Is Built Once {: #developer-english-only }

`mkdocs-static-i18n` copies a page that has no translation into every language: its fallback to the default language is
one switch for the whole site. Left alone, each page of the Developer Manual, English only by design, would exist four
times: three more copies of its HTML and three more canonical addresses for the same text.

---

## 🔁 What the hook does

After the build, the hook `mkdocs_src/hooks/developer_english_only.py` (listed under `hooks:`, `event_priority(-150)`,
for `build` and `gh-deploy`) does three things for `it`, `fr` and `es`:

- **A copy becomes a redirect page** of about half a kilobyte: `<meta http-equiv="refresh">`, a script that keeps the
  query and the `#anchor`, `noindex` and the English page as `canonical`. An old address (`/it/developer/…`, a bookmark,
  an external link) ends on the English page. A page is a copy when no `<name>.<language>.md` translates it: the day
  one is translated (`index.<language>.md` for the section's home), it stays a real page.
- **Every link of the other pages leads straight to the English page**: the menu and the text of the Italian, French and
  Spanish pages link `/developer/…`, so nobody goes through the redirect.
- **The sitemap (and its `.gz`) and the `hreflang` alternates** in the head of the English pages stop naming the
  copies.

It runs once, on the final site: after the search split (`-100`), before the minifier (`minify_html.py`, `-200`), and
not under `mkdocs serve`.

---

## 🌐 The language selector

The language selector (`javascripts/site-lang-selector.js`) shows a page under `/developer/` as English, disabled, with
a note in the visitor's language («The developer manual is English only»). It leaves the stored language alone: from
such a page there is nothing to switch to, and the next page in the visitor's language opens in that language.

---

## 🧪 Tests

`./dev.py test utils docs-developer-english-only`
(`backend/test_scripts/test_utilities/test_docs_developer_english_only.py`).

---

## 🔗 Related

- 🔍 **[Search by language](search-by-language.md)** — the developer pages appear only in the English search index.
