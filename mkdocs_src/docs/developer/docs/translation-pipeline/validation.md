# 🔎 Validation Checks {: #validation-checks }

`./dev.py mkdocs translate-validate` (`validate_translations.py`) compares each translation with its English page, for
every target language, and exits non-zero on any ❌ ERROR.

```bash
# From the repository root: every page, hiding intentional localizations (as the release workflow runs it)
./dev.py mkdocs translate-validate --hide-localized

# One page, one language
./dev.py mkdocs translate-validate --file user/fx/index.en.md --lang fr
```

In the release workflow (`.github/workflows/release.yml`, step *Validate broken MkDocs translation links*) the command
runs with `--hide-localized`. The step is `continue-on-error` only on `dev`, where the nightly run lists it as a soft
failure in the job summary. On any other run, a published release included, an ERROR fails the pipeline.

---

## 🧩 What a translation can break

Besides `code-block-indent` ([Code block indentation](aphra-customisations.md#code-block-indentation)) and
`admonition-empty-line` ([Prettier compatibility](prettier.md)), four checks catch what a translation can break while
the structure stays intact.

**`text-untranslated`** (⚠️ WARN) — an attribute value left in English:

- an `alt`, `title`, `aria-label` or `data-title` value (in double quotes), or the alt text of a Markdown image;
- of at least three words of two letters or more, identical to one of the English page's values;
- code is ignored, and the name "Buy Me a Coffee" is allowed.

The `html-attrs` check skips these attributes, whose translation is expected; this one checks that it happened.

**`anchor-missing`** (❌ ERROR) — a Markdown link to `page.md#anchor` or `#anchor` in a translation (code ignored) must
land on an anchor of the page it opens: the translated target `page.<lang>.md`, or the English page when no
translation exists.

- A page's anchors are the ids of its own MkDocs render with the site configuration (`page_anchors.py`): exactly the ids
  `mkdocs build --strict` checks a link against.
- They are heading ids (an explicit `{: #id }` replaces the text slug), raw-HTML `id`s and `<a name>`; the front matter
  is not rendered.
- The strict build stops at the first language with a warning, so it surfaces these links one language at a time; this
  check reports every language in one pass.

**`inline-code-missing`** (⚠️ WARN) — every inline code span of the English must appear verbatim in the translation, as
many times. Identifiers, enum values and parameters are never translated. Digit grouping is ignored, so `1,000.50`
matches `1.000,50`, but the message names a missing span as the English writes it.

**`html-asset-depth`** (❌ ERROR) — a relative file path in raw HTML (`src`, `srcset`, `poster`, an `href` to a file
rather than a page) that the translation copied unchanged from the English page; code is ignored.

- A translated page is built one folder deeper, under `site/<lang>/`, which holds only HTML pages and no other file.
- MkDocs rewrites the paths of Markdown images and links, not those of raw HTML, so the English path is one `../` short.
- The message gives the translation's line and the path to write: `../` followed by the English path.
- Whether the corrected path resolves is left to `./dev.py mkdocs build`, which resolves every relative file URL of the
  built site (images, video and audio, links to files) and exits 1 on a broken one.

**The HTML checks** (`html-tag-mismatch`, `html-attr-missing`, `html-attr-mismatch`) read only rendered HTML. Fenced
code (any fence, found by `code_line_mask()` in `code_blocks.py`) and inline code are removed first, so inline code
such as `EUR<USD` is not taken for a tag.

---

## 🧬 Equivalence checks {: #equivalence-checks }

A page can keep its headings, links and fences and still say something else in another language. These checks
(`page_equivalence.py`, standard library only, wired into `ALL_CHECKS` and into the structural diff) compare what a
reader needs to find. All are ❌ ERRORs.

Each language is compared with the English page. So when a page is translated by hand from another language (an
Italian page that becomes the source of the English one), the same tools prove the four languages equivalent: English
equal to Italian, then French and Spanish equal to English.

| Check | What must be the same |
|-------|----------------------|
| `mermaid-count`, `mermaid-structure` | Number of diagrams; per diagram the *skeleton*: front matter, node ids and shapes, arrows, `subgraph` ids, `style` / `classDef` / `class` lines, sequence participants and message directions. Labels, messages, notes and titles are blanked before comparing, so they may be translated |
| `tab-count`, `tab-marker`, `tab-nesting`, `tab-title`, `tab-indent` | Content tabs (`=== "…"`): count, marker (`===+`), nesting depth; a product name of the English title (Caddy, Fly.io, Nginx… the `PROPER_NAMES` set, or any word like `macOS` / `Node.js`) stays in the translated title; a body indented by less than 4 spaces |
| `table-count`, `table-shape` | Tables outside code: count, rows, and cells per row (a pipe inside a code span or escaped does not split a cell) |
| `variable-*`, `command-*`, `path-*` | The set of `UPPER_SNAKE` variables, `dev.py <subcommand…>` commands and paths cited in inline code and code blocks (comments and Mermaid labels aside; bare prose is not read: a theory page localizes lifecycle states on purpose) |
| `code-block-content` | A fenced block is the same code once comments, `<placeholders>` and spacing are put aside. `code-block-modified` files every difference as «comments translated» (🌐 LOCALIZED, hidden by `-L`); this one is the error for a changed command, setting or log line |
| `admonition-nested-count`, `admonition-sequence` | Admonitions at any depth (inside list items and tabs too): same order, marker (`!!!`, `???`, `???+`), type and depth. `admonition-count` reads column 0 only |
| `anchor-id`, `anchor-order` | Every explicit `{: #id }` of the English stays, in order; the translation adds none except the id MkDocs builds from an English heading (a translated heading keeps the English id that way) |

---

## 📐 The structural diff {: #structural-diff }

`_structural_diff()` in `translate_docs.py` runs in three places:

- on each draft, before the Critique step: its report goes to Critique and Refine;
- on every file a run writes;
- in `./dev.py mkdocs translate-diff`, which exits non-zero on any issue or missing translation.

Its `LINE_COUNT` check compares blank-line-separated blocks, not lines, and flags a difference of more than
max(3, 15% of the English blocks). The English wraps at about 80 columns while a translation often keeps a paragraph on
one line, but a dropped or truncated section still removes blocks.

!!! example "When `LINE_COUNT` fires"

    An English page has 40 blocks: the threshold is max(3, 6) = 6. A translation with 36 blocks passes; one with 33, a
    section dropped, is flagged.

---

## 🧪 Tests

| Command | File | Covers |
|---------|------|--------|
| `./dev.py test utils translation-validator` | `backend/test_scripts/test_utilities/test_translation_validator.py` | The four checks above, `page_anchors.py` included, the code stripping of the HTML checks and the block-based `LINE_COUNT`, on pages in memory and on a docs tree in a temporary directory |
| `./dev.py test utils translation-equivalence` | `backend/test_scripts/test_utilities/test_translation_equivalence.py` | The equivalence checks, with a corpus guard that runs every check on every page of every language of `mkdocs_src/docs` |
| `./dev.py test utils gate-docs-links` | `backend/test_scripts/test_utilities/test_docs_links_gate.py` | The build's check of the relative file URLs |

---

## 🔗 Related

- 📜 **[The CHANGELOG](changelog.md#changelog-open-chapter)** — how these checks apply to the open chapter.
- 🚀 **[Release pipeline](../release-pipeline/docs-and-gallery.md#release-gate-and-nightly-tolerance)** — where the checks gate a release.
