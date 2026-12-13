# ⚙️ Configuration and Usage {: #configuration }

The pipeline reads its settings from `mkdocs_src/aphra-pipeline/.env` (gitignored; start from `.env.example`). The
backend follows `APHRA_BASE_URL`:

| `APHRA_BASE_URL` | Backend | Key |
|------------------|---------|-----|
| not set | OpenRouter (cloud) | `OPENROUTER_API_KEY` |
| contains `doubleword.ai` | Doubleword flex queue (cloud) | `DOUBLEWORD_API_KEY` |
| any other URL | Ollama or any OpenAI-compatible endpoint (local) | none |

The models of each step are set as in [Model roles](workflow.md#model-roles).

---

## ▶️ Usage {: #usage }

Run from the repository root, in the host terminal:

```bash
# First time: create the .env
cp mkdocs_src/aphra-pipeline/.env.example mkdocs_src/aphra-pipeline/.env

# Check setup
./dev.py mkdocs translate-check

# Dry run (shows plan + estimated tokens)
./dev.py mkdocs translate --dry-run

# Translate specific files
./dev.py mkdocs translate --file faq.en.md --lang it

# Translate entire folder (glob)
./dev.py mkdocs translate --file 'user/**/*.en.md' --lang it fr es

# Translate only the repository CHANGELOG
./dev.py mkdocs translate --file CHANGELOG.md

# Translate all (skips cached)
./dev.py mkdocs translate
```

| Option | Effect |
|--------|--------|
| `--file` | Pages or glob patterns, relative to `mkdocs_src/docs/`, or `CHANGELOG.md` ([The CHANGELOG](changelog.md#changelog-commands)) |
| `--lang` | Target languages (default: every detected one) |
| `--force` | Ignores the cache and translates every page and language in scope ([Translation cache](cache.md)) |
| `--dry-run` | Prints the plan and the estimated tokens, translates nothing |
| `--workers N` | Runs N tasks at a time ([Parallel runs](workflow.md#multi-language-flow)) |
| `--rate-limit-retries` | Retries on a rate limit (429), default 5 |

---

## 💻 Local mode (Ollama) {: #local-mode-ollama }

```env
APHRA_BASE_URL=http://localhost:11434/v1
APHRA_ANALYZER=kwangsuklee/Qwen3.5-27B-Claude-4.6-Opus-Reasoning-Distilled-GGUF
APHRA_MODEL=kwangsuklee/Qwen3.5-9B-Claude-4.6-Opus-Reasoning-Distilled-GGUF
APHRA_WEB_SEARCH=false
```

Install Ollama and pull the models, in the host terminal:

```bash
brew install ollama   # macOS
ollama pull kwangsuklee/Qwen3.5-27B-Claude-4.6-Opus-Reasoning-Distilled-GGUF
ollama pull kwangsuklee/Qwen3.5-9B-Claude-4.6-Opus-Reasoning-Distilled-GGUF
```

With `APHRA_BASE_URL` set, no API key is needed: the pipeline uses `OPENROUTER_API_KEY` when present and a dummy key otherwise.

---

## ☁️ Cloud mode (OpenRouter) {: #cloud-mode-openrouter }

```env
# APHRA_BASE_URL=        ← commented out = cloud mode
OPENROUTER_API_KEY=sk-or-v1-your-key-here
APHRA_MODEL=google/gemini-2.5-flash
```

---

## 🦋 Cloud mode — Doubleword.ai (flex queue) {: #cloud-mode-doublewordai-autobatcher-flex-queue }

[Doubleword.ai](https://app.doubleword.ai) offers an OpenAI-compatible API with a **flex queue**: requests are batched
and processed at reduced rates during off-peak periods, much cheaper than synchronous cloud inference. It needs the
`autobatcher` package (a dev dependency in the `Pipfile`).

```env
APHRA_BASE_URL=https://api.doubleword.ai/v1
DOUBLEWORD_API_KEY=dw-your-key-here
APHRA_MODEL=google/gemma-4-31B-it

# Optional: lower from 4h default if you prefer faster failure + retry
# DOUBLEWORD_QUEUE_TIMEOUT=14400
```

Run with parallel language branches for maximum throughput:

```bash
./dev.py mkdocs translate --workers 3
```

!!! info "Model recommendation"

    `google/gemma-4-31B-it` balances translation quality and cost. With flex pricing, one model for all four roles is
    enough: there is no per-step cost difference to optimise.

!!! tip "Check the model id first"

    Model ids differ between providers: check the exact id in Doubleword's `GET /v1/models` before a long run. On the
    flex queue a wrong name shows up only after the wait.

### 📨 Requests on the queue {: #how-queue-scheduling-works-with-the-4-step-pipeline }

Each step is one request on the queue: a page in three languages submits 10 requests
([Calls for one page](workflow.md#workflow-shared-analysis)).

### 🔧 The synchronous client {: #technical-sync-shim-over-async-autobatcher-thread-safe }

Aphra's `call_model()` is synchronous; `autobatcher.AsyncOpenAI` is async. `_create_doubleword_client()` returns a
`DoublewordClient` that bridges the two and stays thread-safe with `--workers`:

- each call opens its own `AsyncOpenAI` client in an `async with` and runs it with `asyncio.run()`, a fresh event loop
  per call. An `httpx.AsyncClient` cannot be shared across loops, and with `--workers` every thread has its own;
- the request carries the step's system and user prompts and the model Aphra names for that step;
- `asyncio.wait_for` enforces `DOUBLEWORD_QUEUE_TIMEOUT` around the whole call, queue wait included;
- `autobatcher` submits the request to the queue and polls until it is done.

Two patches of `autobatcher` are installed in this mode only:

- `_install_doubleword_role_compat()` accepts batch answers whose message has no assistant `role`;
- `_install_doubleword_fetch_retry()` re-reads the output file of a completed batch after a transient network error,
  instead of marking its requests «No result». It never resubmits a request.

---

## ⏱️ Timeouts and rate limits {: #timeouts-and-rate-limits }

| Setting | Default | Effect |
|---------|---------|--------|
| `APHRA_STEP_TIMEOUT` | 900 s | Per-step timeout on OpenRouter and Ollama, set on the HTTP client so a local model really stops |
| `DOUBLEWORD_QUEUE_TIMEOUT` | 14400 s (4 h) | Per-step wait on the Doubleword queue, which can hold a request for hours |
| `DOUBLEWORD_FETCH_RETRIES`, `DOUBLEWORD_FETCH_RETRY_DELAY` | 4, 2 s | Re-reads of a completed batch's output file |
| `APHRA_RATE_LIMIT_PAUSE` | 90 s | Pause before retrying a rate-limited (429) call |
| `--rate-limit-retries` | 5 | Retries on 429; when they run out, the language fails |

- A timeout fails the language; its cache record says why ([Transitions](cache.md#transitions)).
- A Critique that times out is skipped: Refine runs without its feedback.
- An invalid API key (401) stops the whole run.

---

## 🔗 Related

- 🧠 **[Workflow and model roles](workflow.md)** — what each model does.
- 🗃️ **[Translation cache](cache.md)** — what a run skips.
