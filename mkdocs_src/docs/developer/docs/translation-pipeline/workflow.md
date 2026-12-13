# 🧠 Workflow and Model Roles

Aphra translates a page in five steps. The pipeline runs the first one once per page and shares its result with every
language; the others run once per language.

---

## 🔄 The steps {: #workflow-shared-analysis }

```mermaid
flowchart TB
    subgraph per_file["📄 Per Source File"]
        source["source.en.md"]
        analyze["🧠 Step 1: Analyze<br/><i>Analyzer model</i><br/>Key terms, structure"]
        source --> analyze
    end

    subgraph per_lang["🌐 Per Target Language"]
        direction TB
        translate["✍️ Step 3: Translate<br/><i>Writer model</i><br/>Initial full translation"]
        critique["🔎 Step 4: Critique<br/><i>Critiquer model</i><br/>Compare original vs translation"]
        refine["✨ Step 5: Refine<br/><i>Writer model</i><br/>Final translation with fixes"]
        translate --> critique --> refine
    end

    analyze -->|"shared analysis"| per_lang

    refine --> clean["🧹 Post-process<br/>Strip [N] glossary, tags<br/>Restore code indentation"]
    clean --> output["source.it.md"]

    style per_file fill:#e8f4fd,color:#1b1b1b,stroke:#2196f3
    style per_lang fill:#fff3e0,color:#1b1b1b,stroke:#ff9800
    style analyze fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style critique fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style translate fill:#fff8e1,color:#1b1b1b,stroke:#f57f17
    style refine fill:#fff8e1,color:#1b1b1b,stroke:#f57f17
```

1. **Analyze** reads the English page and notes its key terms and structure. It runs **once per page**: every language
   reuses its result.
2. **Search** is Aphra's optional web search for those terms. It is skipped by default (`APHRA_WEB_SEARCH=false`): it
   costs $4 per 1000 results through OpenRouter's `:online` plugin and adds latency, while the terms of technical docs
   are well known.
3. **Translate** writes a first full translation.
4. **Critique** compares the translation with the English page. It also receives the language's glossary
   (`glossaries/glossary.json`) and the structural diff of the draft ([Validation checks](validation.md#structural-diff)).
5. **Refine** writes the final translation from the draft, the critique and the same glossary.

The output is then cleaned and its code blocks get the English indentation back
([Post-processing](aphra-customisations.md#6-post-processing-cleanup)).

!!! example "Calls for one page in three languages"

    One Analyze, then Translate, Critique and Refine for each language: 1 + 3 × 3 = **10 LLM calls**. Running Aphra
    once per language would analyse three times: 12 calls. Sharing the analysis saves two Analyze calls of three (−67%)
    and one call in six overall.

---

## ⚡ Parallel runs (`--workers`) {: #multi-language-flow }

`--workers N` (default 1, sequential) puts the tasks of a run in one pool of N threads:

- each page's analysis is a task; when it succeeds, it adds one task per language (Translate, Critique, Refine), and a
  failed analysis adds none;
- a language moves to its next step as soon as it finishes the previous one, without waiting for the other languages;
- for the CHANGELOG, a worker takes one piece at a time ([Commands](changelog.md#changelog-commands)).

Each step is a new, independent request. Aphra's prompts carry everything the step needs (source text, analysis,
previous translation), so no backend has to keep context between steps. Free-tier models may hit their rate limits
with several workers ([Timeouts and rate limits](configuration.md#timeouts-and-rate-limits)).

---

## 🎭 Model roles {: #model-roles }

The steps split into reasoning (Analyze, Critique) and generation (Translate, Refine), so each kind can use its own
model:

| Role | Steps | Variable | Unset → |
|------|-------|----------|---------|
| Analyzer | Analyze | `APHRA_ANALYZER` | `APHRA_WRITER` |
| Critiquer | Critique | `APHRA_CRITIQUER` | `APHRA_ANALYZER` |
| Writer | Translate, Refine | `APHRA_WRITER` | `APHRA_MODEL` |
| Searcher | Search | `APHRA_SEARCHER` | `APHRA_MODEL` |

### 🔢 Fallback order {: #priority-hierarchy }

```text
APHRA_ANALYZER  → defaults to APHRA_WRITER → APHRA_MODEL → hardcoded default
APHRA_WRITER    → defaults to APHRA_MODEL → hardcoded default
APHRA_CRITIQUER → defaults to APHRA_ANALYZER (reasoning task)
APHRA_SEARCHER  → defaults to APHRA_MODEL → hardcoded default
```

The hardcoded default is `google/gemini-2.5-flash` (`DEFAULT_APHRA_MODEL` in `translate_docs.py`).

!!! example "Two models on Ollama"

    A 27B model as `APHRA_ANALYZER` and a 9B one as `APHRA_MODEL`: Analyze and Critique run on the 27B, Translate and
    Refine on the faster 9B ([Local mode](configuration.md#local-mode-ollama)). On a cloud backend one model for every
    role is usually enough.

---

## 🔗 Related

- 🔧 **[Aphra customisations](aphra-customisations.md)** — how the pipeline swaps the model before each step.
- ⚙️ **[Configuration and usage](configuration.md)** — the `.env` of each backend.
