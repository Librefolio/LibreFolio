# 🔧 Aphra Customisations {: #how-we-customized-aphra }

The pipeline uses Aphra as a library, not through its CLI. It skips `aphra.translate()` and drives the workflow itself
(`_create_model_client()` and `_translate_one_lang()` in `mkdocs_src/aphra-pipeline/translate_docs.py`), to control the
points below.

---

## ⚙️ 1. Config path {: #1-config-path-injection }

`aphra.translate()` passes `config.toml` to `LLMModelClient` (for the API key) but not to `workflow.load_config()`,
which then loads Aphra's own `default.toml` with costly defaults (`anthropic/claude-sonnet-4`, `perplexity/sonar`).

**Fix**: the pipeline writes `config.toml` (`_generate_config_toml()`: one model per role and `prompts_dir`) and calls
`workflow.load_config(global_config_path=config_path)` itself. Doubleword mode writes it too, so the Critique step gets
the configured critiquer.

## 🔌 2. Base URL {: #2-base-url-override-ollama-support }

`LLMModelClient.__init__` hardcodes `base_url="https://openrouter.ai/api/v1"`. When `APHRA_BASE_URL` is set, the
pipeline replaces `model_client.client.base_url` after construction, for Ollama or any OpenAI-compatible endpoint. A
Doubleword URL gets its own client instead ([Doubleword](configuration.md#cloud-mode-doublewordai-autobatcher-flex-queue)).

## 🧠 3. Shared analysis {: #3-shared-analysis-across-languages }

Aphra analyses the source text once per translation call. The pipeline runs the Analyze step once per page and reuses
its result for every language ([Workflow](workflow.md)).

## 🔀 4. A model per step {: #4-per-step-model-swapping }

Aphra reads the model of a step from `workflow_config`; the pipeline changes `workflow_config['writer']` between steps:

- before **Analyze**: `models['analyzer']`;
- before **Translate** and **Refine**: `models['writer']`;
- **Critique** uses `models['critiquer']` (the analyzer unless set).

## 🚫 5. No web search {: #5-web-search-bypass }

Step 2 (Search) runs only when `APHRA_WEB_SEARCH` is `true`. It uses OpenRouter's `:online` plugin, at $4 per 1000
results, and technical docs rarely need it.

## 💭 Reasoning blocks

Every call goes through a wrapper that strips the `<think>` blocks a reasoning model writes before its answer
(`_strip_think_blocks()`), on every backend.

---

## 🧹 6. Post-processing {: #6-post-processing-cleanup }

The file `_translate_one_lang()` writes is the output of `_finalize_translation()`: `_clean_translation()`, then
`restore_code_indent()` ([Code block indentation](#code-block-indentation)). `_clean_translation()` fixes, in order:

1. the `<translation>` / `</translation>` wrapper tags;
2. a trailing translator's-notes section the model adds on its own, in any language, as a heading, a bold line or an
   HTML heading;
3. the glossary definition block at the end of the file;
4. the inline glossary markers `[N]`, keeping Markdown links;
5. `[^N]` footnote definitions and references (the English pages have none);
6. runs of two or more spaces left by the removed markers, collapsed to one;
7. three or more blank lines in a row, collapsed to two;
8. internal links to `page.xx.md`, rewritten to `page.md`: the i18n plugin picks the language;
9. `!!!` admonition bodies indented by one space, padded to four (a safety net that rarely fires).

Step 6 collapses only **between non-space characters** and only **outside fenced code blocks**. Leading indentation
(nested lists, admonition and content-tab bodies), Markdown hard breaks (two trailing spaces) and every line of a code
block stay as they are. Collapsing every run would flatten code indentation, push nested fences out of their list items
and tabs, and drop hard breaks.

---

## 📐 Code block indentation {: #code-block-indentation }

Translation never has a reason to move code, so the English indentation of every fenced block is the reference. The
helpers live in `mkdocs_src/aphra-pipeline/code_blocks.py` (standard library only), shared by the pipeline and the
validator. They see backtick and tilde fences at any indentation (list items, content tabs, admonitions).

- `pair_blocks()` pairs each translated block with its English block **by content**: the same code pairs even when its
  `#`/`//` comments or `<placeholders>` are translated, so a block added or missing on one side does not shift the
  others.
- Blocks left over in a stretch that differs (Mermaid with translated labels, for example) pair in order when their
  language and line count match.
- `restore_code_indent()` gives each paired block the English leading whitespace back, line by line, fences included.
  A line whose tokens equal the English line becomes the English line.
- Any other line keeps its translated text (comments, labels) behind the English indentation. When its code part is
  identical, it also gets the English gap before an inline comment back.
- Left alone: blank lines, prose, unpaired blocks, blocks with a different line count, unclosed fences.
- `code_indent_issues()` lists the translated lines whose indentation still differs from the English block.

When something was restored, the run log shows `🧹 Restored the source indentation on N code line(s)`.

### ✅ The check

`./dev.py mkdocs translate-validate` re-checks every translation with `code-block-indent` (❌ ERROR, non-zero exit). It
pairs blocks the same way and reports each drifted block once: first drifted line, line range of the translated block,
how many of its lines are off, and the relative indentation levels of the English block against the translation.

The positional `code-block-modified` notice (🌐 LOCALIZED) attributes a changed code line to translated comments only:
indentation drift is never treated as an intentional localization.

The release workflow runs the command with `--hide-localized`
([Validation checks](validation.md#validation-checks)).

Tests: `./dev.py test utils translation-code-blocks`
(`backend/test_scripts/test_utilities/test_translation_code_blocks.py`). Besides the unit cases, a corpus guard checks
that every up-to-date translation keeps the English code indentation. Up to date means the rule `translate` uses to skip
a page: English MD5 equal to the cached one and language in `langs_done` ([Translation cache](cache.md)).

---

## 💬 7. Prompt overrides {: #7-prompt-overrides }

The generated `config.toml` points Aphra's `prompts_dir` at `mkdocs_src/aphra-pipeline/prompts/short_article/`.

- A file there named like an Aphra prompt replaces it: `step1_system.txt` and the system and user prompts of steps 3, 4
  and 5 (`step3_user.txt`, `step4_system.txt`…).
- `step1_user_append.txt` is added after Aphra's own Step 1 user prompt.

For HTML, the three prompts that write or judge the translation share one rule:

- tags, attribute names and technical attribute values (`src`, `href`, `class`, `id`, `style`, and `data-*` other than
  `data-title`, such as `data-category` or `data-name`) are copied character for character;
- the human-readable values of `alt`, `title`, `aria-label` and `data-title` (the carousel caption) are prose. Translate
  (`step3_user.txt`) and Refine (`step5_user.txt`) translate them, keeping any HTML inside a `data-title` unchanged.
- Critique (`step4_user.txt`) checks that those values were not left in English.

Copying every attribute would leave image descriptions in English. The `text-untranslated` check
([Validation checks](validation.md#validation-checks)) reports the values of three words or more still in English.

---

## 🔗 Related

- 🧠 **[Workflow and model roles](workflow.md)** — the steps these changes act on.
- 🔎 **[Validation checks](validation.md)** — what is checked after a run.
