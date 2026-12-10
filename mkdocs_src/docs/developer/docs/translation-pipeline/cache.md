# 🗃️ Translation Cache {: #caching }

`mkdocs_src/aphra-pipeline/.translate-hashes.json`, tracked in git, records which languages of each English page are up
to date, and for which version of the English. Another machine that pulls it translates only what changed.

Only the English side is hashed. Translated files never enter the decision, so a manual repair of a translation (a
whitespace-only fix, for example) neither triggers a re-translation nor needs a stamp.

---

## 🗃️ Entries and the skip rule {: #entries-and-the-skip-rule }

One entry per English page, keyed by its path under `mkdocs_src/docs/` (for example `user/assets/create-edit.en.md`):

| Field | Content |
|-------|---------|
| `md5` | MD5 of the English version the languages in `langs_done` were translated or stamped from |
| `langs_done` | The languages up to date for that version |
| `langs.<lang>` | The language's record (below) |
| `last_translated` | Time of the last successful translation; a stamp that creates the entry sets it to the stamp time |
| `analysis`, `analysis_model` | The Step 1 (Analyze) output shared by the languages, and the model that wrote it |

The record `langs.<lang>` holds:

- after a translation: `translated_at` with the run's `models`, `critique`, `structural_diff`, `structural_issues` and
  `elapsed_s`, plus `final_structural_diff` and `final_structural_issues` when the written file has structural issues;
- after a stamp: `stamped_at` and `stamped_by`;
- after a failure: `failed`, `failed_at`, `failure_reason` and `failed_models`.

**The skip rule.** `translate` plans each page and language for which `_needs_translation()` holds. A language is
skipped only when the English MD5 equals the entry's `md5` **and** the language is in `langs_done`. The records under
`langs` are history: the rule reads only those two fields.

`--force` ignores the cache and re-translates every page and language in scope (`--file`, `--lang`).

---

## 🔄 Transitions {: #transitions }

Every write to an entry goes through one of four functions of `translate_docs.py`. So a language counts as done only for
the English text it was translated or stamped from.

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Done: translated or stamped
    Done --> Pending: English changed
    Pending --> Pending: failed
```

| Event | Function | Effect on the entry |
|-------|----------|---------------------|
| The analysis of the page succeeds (a failed one writes nothing) | `_cache_mark_analyzed()` | Sets `md5` to the analyzed version, with `analysis` and `analysis_model`. A changed `md5` empties `langs_done`, the same `md5` keeps it. The `langs` records stay: they still describe the files on disk |
| A language succeeds | `_cache_mark_translated()` | Adds the language to `langs_done`, sets `last_translated` and replaces the language's record with a fresh one (`translated_at`, `models`, …), which drops any failure or stamp fields |
| A language fails | `_cache_mark_failed()` | Never marks the language done. Adds `failed`, `failed_at`, `failure_reason` and `failed_models` to its record and keeps its last `translated_at`: a translation file is written only on success, so the old file is left as it was |
| `./dev.py mkdocs translate-stamp` | `_cache_stamp()` | Moves `md5` to the current English and adds the stamped languages to `langs_done`. The other languages stay done only if `md5` did not change; otherwise the command lists them as `pending again`. Records `stamped_at` and `stamped_by` and clears the failure fields of the stamped languages |

So after a failure, an interruption or a `--lang` subset, the next run offers exactly the page and language pairs not
yet done for the current English. `translate --dry-run` prints the same plan.

??? info "A failed `--force` retry of an up-to-date page"

    The language stays done, since its file still translates that version. `translate-stamp` skips an entry already
    current for the stamped languages (`Already stamped, skipping`), so it does not clear that failure record; the next
    successful translation does.

??? info "An English edit saved during a run"

    `_read_source()` reads the English page once and returns its text with the MD5 of the same bytes; the analysis
    records that MD5. An edit saved while the analysis or the translation steps run (on the Doubleword queue a step can
    wait hours) is therefore translated by the next run, not recorded as done.

---

## 🧪 Tests

`./dev.py test utils translation-cache` (`backend/test_scripts/test_utilities/test_translation_cache.py`). It drives the
real `run_translate` and `run_stamp`, on the parallel (`--workers 3`) and the sequential path, over a docs tree and a
cache in a temporary directory with the LLM calls faked. It also checks `_needs_translation()` and the four transitions
directly.

---

## 🔗 Related

- 📜 **[The CHANGELOG](changelog.md#changelog-cache)** — one entry per piece, with an extra `index` field.
- 📐 **[Code block indentation](aphra-customisations.md#code-block-indentation)** — its corpus guard uses the skip rule.
