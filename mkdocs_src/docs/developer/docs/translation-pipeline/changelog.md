# 📜 The CHANGELOG {: #changelog }

The pipeline also translates the repository's `CHANGELOG.md`, the file the app's changelog modal renders. The English
file, at the repository root, is written by the release coordinator only; the pipeline writes `CHANGELOG.it.md`,
`CHANGELOG.fr.md` and `CHANGELOG.es.md` beside it.

The rules are pure functions (no LLM, no cache writes) in `mkdocs_src/aphra-pipeline/changelog.py`, shared by
`translate_docs.py` and `validate_translations.py`. Both read the file's path from `DOCS_DIR` at call time
(`_changelog_source()`), so a test that points `DOCS_DIR` at a temporary tree never sees the repository's CHANGELOG.

---

## 📐 The shape of a translation

- **Chapter lines are copied.** A translation holds the translated preamble, then the chapters in the English order,
  each opened by its English `## [x.y.z] - date` line, byte for byte (`assemble()`).
- **Why.** The app splits a changelog at these lines and reads each chapter by the version between the brackets
  (`parseChangelog()` in `frontend/src/lib/features/changelog/changelog.ts`; its foldable sections are the `###` and
  `####` headings).
- **A chapter not translated yet is absent**, never an English copy: for that version, the app shows the English
  chapter.
- **Structure never reaches the model.** The chapter line and the `---` rule that closes a unit are copied from the
  English.
- **French spacing** is applied when the app loads `CHANGELOG.fr.md` ([French typography](french-typography.md#the-changelog-in-the-app)).

---

## ✂️ Units, pieces and keys {: #changelog-pieces }

The preamble (the text before the first chapter line) and each chapter are **units**. A unit of up to
`PIECE_THRESHOLD` (30,000) characters is one **piece**, keyed `CHANGELOG.md#<version>` (`CHANGELOG.md#preamble` for the
preamble). A longer unit is cut at its `###` and `####` lines, outside fenced code (`cut_parts()`):

- the intro, before the first heading, is a piece of its own;
- a part that is only its heading joins the part that follows: `### 🐛 Fixed`, directly followed by
  `#### 🔒 Security`, opens the `fixed/security` piece;
- each piece is keyed by its headings' words (`part_ids()`), the `###` in force and then its `####`, as in
  `CHANGELOG.md#1.2.0/fixed/documentation`;
- the intro is keyed `intro`, and a repeated key gets `-2`, `-3`.

An added `####` therefore shifts no other key, and a line added under a heading changes only the piece that holds it. A
chapter whose length crosses the threshold, either way, gets new keys and is translated again as a whole, once.

!!! example "A long chapter cut into pieces"

    Chapter `[2.0.0]` has 60,000 characters, over the threshold. It opens with two intro paragraphs, then
    `### ✨ Added`, then `### 🐛 Fixed` directly followed by `#### 🔒 Security` and `#### 📝 Documentation`. It becomes
    four pieces: `2.0.0/intro`, `2.0.0/added`, `2.0.0/fixed/security` and `2.0.0/fixed/documentation`. A line added
    under Documentation sends only the last one to the model.

---

## 🔑 Cache entries {: #changelog-cache }

- Each piece has its own entry in `.translate-hashes.json`, keyed by the piece key, with the fields and the four
  transitions of a page ([Translation cache](cache.md)). Its `md5` is the MD5 of the piece's English text.
- One field is added, `langs.<lang>.index`: the piece's position (from 0) in the translated chapter when that chapter
  was last written or stamped.
- A run cuts the translated chapter by the same rule and pairs its parts with the keys through these indexes
  (`locate()`), or by position before any index exists. So it finds each piece's translated part even after pieces were
  added, removed or moved in the English.
- When the number of parts does not match, the whole chapter is translated again.
- A `translate` run drops the entry of a piece gone from the English (`_changelog_prune()`) once no language records an
  `index` for it any more.

---

## ⌨️ Commands {: #changelog-commands }

- `./dev.py mkdocs translate` with no `--file` translates the nav pages, then the CHANGELOG (`run_translate()`);
  `--file CHANGELOG.md` alone translates only the CHANGELOG.
- A piece goes to the model when it is not done for its current text (`_needs_translation()`: new, changed, or not
  done in that language), or when its translated part cannot be found in the file. `--force`, `--lang` and `--dry-run`
  work as for a page.
- Each piece goes through the page steps (one Analyze, then Translate, Critique and Refine per language) from a
  temporary `piece-NNN.en.md`. `--workers N` translates N pieces at a time.
- The files are written at the end of the run, once every piece has been tried: an interrupted run writes none, and the
  next one translates the same pieces again.
- A chapter is rewritten only when every piece of it has a translation, new or found in the file. Otherwise it stays as
  it was (absent, if it was), and its pieces translated in that run are not recorded as done: the next run offers them
  again.
- `./dev.py mkdocs translate-stamp --file CHANGELOG.md` stamps the CHANGELOG. Without `--file` the command stamps the
  pages only, never the CHANGELOG.
- In each language, the stamp takes every chapter present whose translated parts, cut by the same rule, match the
  English pieces in number: each piece is stamped at its current MD5, with its `index`.
- A chapter whose parts differ in number is named (`N translated parts for M pieces, not stamped`) and left as it is,
  and the command exits 1.
- `./dev.py mkdocs translate-diff` and `./dev.py mkdocs translate-validate` check the CHANGELOG with no `--file`, as the
  release workflow runs them, or when `--file` names `CHANGELOG.md` ([The open chapter](#changelog-open-chapter)).
- `./dev.py mkdocs translate-inspect --file CHANGELOG.md` shows the pieces' analyses and critiques.

---

## 🚦 The open chapter {: #changelog-open-chapter }

`released()` names the units whose translation must be complete:

- the preamble and every chapter but the newest (the first in the file);
- the newest once its tag exists in the repository or is the ref of the CI run. The tag is `v<version>` or `<version>`,
  the two forms the release workflow's tag guard accepts; `GITHUB_REF` is `refs/tags/v1.2.0` on the release run of
  1.2.0.

Until then the newest chapter is the **open** one, still being written. A release candidate's tag (`v1.2.0-rc.1`)
leaves it open.

!!! example "An empty newest chapter"

    The coordinator opens `## [1.3.0]` with nothing under it yet (its closing `---` aside). It still counts as the
    newest, so `[1.2.0]` below it is released, for `translate-validate` and `translate-diff` alike. The empty chapter has
    no piece to translate or check.

| Finding | Released chapter | Open chapter |
|---------|------------------|--------------|
| `changelog-missing`: the file, or the chapter, is not translated yet | ❌ ERROR | ℹ️ INFO |
| `changelog-stale`: pieces changed since their translation (from the cache), named | ❌ ERROR | ℹ️ INFO |
| `changelog-chapter`: the chapter line differs from the English one | ❌ ERROR | ℹ️ INFO |
| The page checks ([Validation checks](validation.md#validation-checks)) on each chapter present, through `validate_text()` | As for a page | ERROR and WARN become ℹ️ INFO |
| `translate-diff`: a chapter's structural anomalies, a missing chapter | Counted (exit 1) | Printed as `ℹ️`, not counted |
| `changelog-chapter`: a line that is no English chapter, a chapter written twice, chapters out of the English order | ❌ ERROR | ❌ ERROR |

The open chapter's findings carry `(open chapter)` (`_open()`). Both commands run in the release workflow
(`.github/workflows/release.yml`), `continue-on-error` only on `dev`
([Release gate and nightly tolerance](../release-pipeline/docs-and-gallery.md#release-gate-and-nightly-tolerance)). So a translation of
the open chapter that is incomplete or behind the English fails no check before the release. The release run, on its
tag, fails on a missing, stale or wrong chapter, the newest included.

---

## ➕ Adding a line to a chapter {: #changelog-append }

When the release coordinator adds a line to `CHANGELOG.md`, only the piece that holds it changes:
`./dev.py mkdocs translate --dry-run --file CHANGELOG.md` lists it, once per language. Then either:

1. **Translate it**: `./dev.py mkdocs translate --file CHANGELOG.md` sends only that piece to the model and rewrites the
   three files, the other pieces as they were; or
2. **Port it by hand** into `CHANGELOG.it.md`, `CHANGELOG.fr.md` and `CHANGELOG.es.md`, at the same place and with the
   same `###` and `####` lines as the English, then run `./dev.py mkdocs translate-stamp --file CHANGELOG.md`.

`./dev.py mkdocs translate-validate --file CHANGELOG.md` then reports no `changelog-stale`. A fix inside a translated
chapter that keeps its `###` and `####` lines needs no stamp: as for a page, only the English is hashed.

!!! warning "The stamp covers every chapter present"

    `translate-stamp --file CHANGELOG.md` stamps each piece not yet done of every chapter present in each
    `CHANGELOG.<lang>.md`, in every language unless `--lang` narrows it, not only the piece you ported. Port the line
    into the three files, or stamp only the languages ported, and preview with `--dry-run`: it must name only the
    pieces you ported. A wrong stamp records a stale translation as done, and `changelog-stale` stays silent about it
    until its English piece changes again.

---

## 🔗 Related

- 🗃️ **[Translation cache](cache.md)** — the entry fields and transitions a piece shares with a page.
- 🇫🇷 **[French typography](french-typography.md#the-changelog-in-the-app)** — French spacing in the changelog modal.
