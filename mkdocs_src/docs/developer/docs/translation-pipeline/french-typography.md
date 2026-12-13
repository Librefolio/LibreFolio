# 🇫🇷 French Typography {: #french-typography }

French keeps a sign or a unit with the word before it: a non-breaking space stands before `:` `;` `?` `!` `%` and a
currency symbol, inside « », and between the groups of a number. The French translations, as the pipeline writes them,
use plain spaces, so a line could break before a colon or inside an amount like `28 398 €`.

Fixing the `*.fr.md` sources would not last: the next run writes plain spaces again. So the hook
`mkdocs_src/hooks/fr_typography.py`, listed under `hooks:` in `mkdocs_src/mkdocs.yml`, applies the French spacing at
build time, to the rendered HTML of the French pages. The sources are never changed.

---

## 📏 The rules

`typeset()` only replaces whitespace that is already there and never inserts a space, so `16:9`, `https://`,
`Next: Select Files` (an English UI label) and `«sans»` stay as written:

| Plain whitespace | Becomes |
|------------------|---------|
| Before `:` | U+00A0 (no-break space) |
| Before `;` `?` `!` | U+202F (narrow no-break space) |
| Before `%`, and before `€` `$` `£` `¥` after a digit | U+202F |
| After `«` and before `»` | U+00A0 |
| Between the groups of a number (`28 398`) | U+202F |

`:` `;` `?` `!` count only when they close a phrase: followed by a space, the end of the text, closing punctuation or
an entity.

!!! example "One French sentence"

    `Total : 1 250 € (soit 12 %) ?` becomes `Total` U+00A0 `: 1` U+202F `250` U+202F `€ (soit 12` U+202F `%)` U+202F `?`.
    `16:9` and `https://` have no space before the colon, so they stay as written.

---

## 🧱 What the hook leaves alone

`typeset_html()` reads text only. These pass through byte for byte:

- tags and their attributes (URLs, `alt`, `title` and `data-title` texts) and comments;
- the content of `code`, `pre`, `kbd`, `samp`, `var`, `svg` and `math`;
- the raw-text elements (`script`, `style`, `textarea`, `iframe`, `noembed`, `noframes`, `xmp`), skipped up to their
  end tag, so a `<!--` inside them opens no comment;
- any element of class `arithmatex` (formulas).

---

## 🗂️ Which pages and titles

- **Pages.** `on_page_content` typesets a page only when `page.file.locale` is `fr`. mkdocs-static-i18n sets it to the
  language of the source file, so an English page shown in the French build (the Developer Manual, English only) keeps
  its English text. The page's table-of-contents titles (`page.toc`) get the same treatment.
- **Navigation.** `on_nav` runs at `event_priority(-110)`, after the `on_nav` of mkdocs-static-i18n (`-100`) has
  applied `nav_translations`. In the French build only, it typesets the navigation titles that are French labels
  (values of the French `nav_translations`).
- **Where those titles show.** The sidebar, the tabs, the header and the browser tab title. A front-matter `title:`,
  which the hook leaves as written, replaces them in the header and the browser tab.

??? info "What a build with the hook changes"

    Compared with a build without it, every English, Italian and Spanish file is byte-identical; only the search indexes
    differ, as they hold the French text. The French pages differ only in whitespace, with identical start tags and
    identical code and formula content. Plain whitespace before `: ; ? ! %` disappears from their French text, sidebar
    included; the English text of the English fallback pages keeps it, by design.

---

## 📜 The changelog in the app {: #the-changelog-in-the-app }

The hook does not reach the app's changelog modal, which renders `CHANGELOG.fr.md` with `marked`, outside MkDocs. So
`frontend/src/lib/features/changelog/changelog.ts` exports:

- `typesetFrench()`, the hook's `typeset()` ported with the same rules and the same characters (the table above);
- `typesetFrenchMarkdown()`, which applies it to the prose of a Markdown text.

In `createLocalizedChangelog()`, `load()` typesets the French file before `parseChangelog()` cuts it into chapters,
through `TYPESETTERS`, a per-language table in which only `fr` has an entry. The English chapters the French UI shows
for versions not translated yet, and the Italian, Spanish and English changelogs, stay as written. `CHANGELOG.fr.md`
itself keeps the plain spaces the pipeline writes.

- **What stays byte for byte**: fenced code, backtick or tilde, at any indentation (a fence inside a list item
  included); inline code spans, which never cross into another block; link destinations with their titles.
- **Also untouched**: inline images whole (`![alt](src "title")`), since in HTML the alt is an attribute; reference
  definitions and autolinks; HTML comments, tags with their attributes, and the content of `code`, `pre`, `kbd`, `samp`,
  `var`, `svg`, `math`, `script`, `style` and `textarea`; bare URLs.
- **A marker ends a run of text**, as a tag does in the hook's HTML: `:` `;` `?` `!` also count before an emphasis,
  code, link or tag marker (`*` `_` `~` `` ` `` `[` `<`). So `*Mot de passe oublié ?*` gets the narrow no-break space
  the hook gives `<em>Mot de passe oublié ?</em>`.

??? info "How the port was checked against the hook"

    A Node probe ran both on the real `CHANGELOG.fr.md`. `typesetFrench()` equals `typeset()` on every prose run, and for
    each chapter the HTML `marked` renders from the typeset Markdown is byte-identical to `typeset_html()` applied to the
    HTML of the plain chapter. The same holds on a synthetic document covering every construct above.

---

## 🧪 Tests

| Command | File | Covers |
|---------|------|--------|
| `./dev.py test utils docs-fr-typography` | `backend/test_scripts/test_utilities/test_docs_fr_typography.py` | The hook |
| `./dev.py test front-utility core-unit` | `frontend/src/lib/features/changelog/changelog.test.ts` | The changelog port, with the hook's `typeset()` cases ported as tables |

---

## 🔗 Related

- 📜 **[The CHANGELOG](changelog.md)** — how `CHANGELOG.fr.md` is written.
