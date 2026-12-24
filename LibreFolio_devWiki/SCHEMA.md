# LibreFolio devWiki — Schema & Conventions

> This document is the authoritative configuration for the LLM wiki layer.
> The main coding agent and the historian agent both read it to understand how to operate.

## Purpose

This wiki is the **persistent knowledge layer** for the LibreFolio development process.
It is NOT the source of truth (the code is) and NOT the user documentation (mkdocs is).
It is the **accumulated understanding** that compounds across sessions:
decisions, patterns, problems solved, architectural rationale.

## Relationship to Other Layers

```
Source code          → immutable truth
developer_journal/   → working plans during active sessions (short-lived, operational); a separate local repository beside this one, with no remote, NOT part of the public repository
devWiki/             → persistent accumulated knowledge (this layer, long-lived)
mkdocs_src/          → formal human documentation (final, polished)
```

A plan in `developer_journal/` becomes a wiki page once the work is done and the insight is worth keeping.
A wiki page eventually feeds mkdocs when the topic matures into stable documentation.

## Directory Structure

```
LibreFolio_devWiki/
├── SCHEMA.md              # This file — conventions and workflows
├── index.md               # Master catalog — updated on every ingest
├── log.md                 # Chronological append-only log
├── raw/                   # Source tracking layer (NOT the raw sources themselves)
│   ├── ingest-registry.md # Git-hash snapshot index for all ingested sources
│   └── (optional: clipped external articles not tracked by git)
└── wiki/                  # LLM-generated pages (LLM writes and maintains)
    ├── features/          # One page per feature (F-NNN.md) + registry.md
    ├── connections/       # Cross-feature dependency and relationship maps
    ├── workflows/         # End-to-end user/system workflows
    ├── domains/           # One hub per product area: what it does, its features, decisions and problems
    ├── entities/          # Services, components, modules and routes, one page each
    ├── decisions/         # Architectural and technical decisions
    ├── concepts/          # Patterns, approaches, principles, techniques
    ├── problems/          # Problems encountered and solved
    └── sources/           # Summaries of ingested sources (plans, articles, etc.)
```

### The raw/ Layer — Source Tracking with Git Hashes

The `raw/` directory serves a specific purpose: **tracking which version of each source was ingested**.

The actual sources (plans, code, knowledge base files) live in their natural locations:
- `LibreFolio_developer_journal/librefolio/` — development plans (a separate local repository next to the checkout, outside this public repo: paths into it are read from the main checkout, never committed here)
- `backend/`, `frontend/` — the codebase itself
- `LibreFolio_developer_journal/librefolio/knowledge_base/` — accumulated notes

**Session isolation reality**: the historian agent runs while the rest of the project is frozen.
But between sessions, source files can change significantly (plans get completed, code evolves, notes get updated).

`raw/ingest-registry.md` records the git hash of each source file **at the moment it was ingested**.
This enables drift detection in future sessions:

```bash
# Check if a source has changed since it was ingested
git diff {hash_at_ingest} HEAD -- path/to/source.md
```

If the diff is significant → the wiki page derived from that source may be stale → consider re-ingesting.

External files not tracked by git (PDFs, clipped articles) can live in `raw/` directly,
with hash recorded as `untracked` in the registry.

## Page Formats

### Decision page (`wiki/decisions/`)

```markdown
---
title: "Short decision title"
category: decision
status: resolved | open | superseded
date: YYYY-MM-DD
tags: [backend, frontend, db, auth, ...]
related: [other-page, another-page]
---

# Decision: [Title]

## Context
What problem or need triggered this decision.

## Options Considered
1. **Option A** — description, pros/cons
2. **Option B** — description, pros/cons

## Decision
What was chosen and why.

## Consequences
What changed, what was gained, what was traded off.

## Links
- [[related-page]]
- Source: `developer_journal/RoadmapVX/plan-name.md`
```

### Entity page (`wiki/entities/`)

```markdown
---
title: "Entity name"
category: entity
type: service | component | module | api | provider | store
tags: [...]
related: [...]
---

# [Entity Name]

## Role
One-paragraph description of what this entity does.

## Location
`backend/app/services/foo.py` or `frontend/src/lib/components/Foo.svelte`

## Key Interfaces
(methods, props, events, API endpoints)

## Design Notes
Patterns used, important constraints, known gotchas.

## History
Notable changes or decisions that shaped this entity.
```

### Problem page (`wiki/problems/`)

```markdown
---
title: "Problem short title"
category: problem
status: resolved | workaround | accepted | recurs
date: YYYY-MM-DD
tags: [build, async, db, frontend, ...]
related: [...]
---

# Problem: [Title]

## Symptom
What went wrong / what was observed.

## Root Cause
Why it happened.

## Solution
What fixed it (or workaround if permanent fix wasn't possible).

## Prevention
How to avoid this in the future.

## Impact
Dev time lost, user-facing consequences.
```

### Source summary page (`wiki/sources/`)

```markdown
---
title: "Source title"
category: source
source_type: plan | article | external_doc | meeting | journal_entry
date_ingested: YYYY-MM-DD
original_path: developer_journal/RoadmapVX/plan-name.md
tags: [...]
related: [...]
---

# Source: [Title]

## Summary
3-5 sentence summary of the key content.

## Key Takeaways
- Bullet 1
- Bullet 2

## Wiki Pages Updated
- [[decision/foo]] — reason
- [[entity/bar]] — reason
```

### Concept page (`wiki/concepts/`)

```markdown
---
title: "Concept name"
category: concept
tags: [...]
related: [...]
---

# Concept: [Title]

## Definition
What this concept means in the LibreFolio context.

## Where It Applies
Which parts of the codebase embody this concept.

## Examples
Code snippets or references.
```

## index.md Conventions

`index.md` is the LLM's navigation map. Format:

```markdown
## Decisions
| Page | Summary | Date | Tags |
|------|---------|------|------|
| [[decisions/foo]] | Why we chose X | 2025-01-10 | backend, db |

## Entities
...

## Concepts
...

## Problems
...

## Sources
...
```

Updated on every ingest and every time a new page is created.

## log.md Conventions

Append-only. Every entry starts with:
```
## [YYYY-MM-DD] {operation} | {title}
```

Operations: `ingest`, `query`, `lint`, `file`, `update`

Example:
```markdown
## [2026-04-24] ingest | plan-phase07-transaction-Part1
Ingested from developer_journal/RoadmapV4_UI/. Created source summary page.
Updated: [[decisions/transaction-model]], [[entities/transaction-service]].

## [2026-04-24] query | What drives the FIFO cost calculation?
Synthesized answer from 3 pages. Filed as [[concepts/fifo-runtime]].
```

Parseable: `grep "^## \[" log.md | tail -10` gives last 10 entries.

## Graphify Layer

The `graphify-out/` directory contains a persistent knowledge graph built from **docs and code**. graphify scans
the **repository root**, filtered by the allow-list in `/.graphifyignore` (devWiki pages, English MkDocs pages,
`backend/app`, `backend/alembic/versions`, `frontend/src/lib`, `frontend/src/routes`), and writes its output here
through `GRAPHIFY_OUT=LibreFolio_devWiki/graphify-out` (set by `./dev.py graph ...`). graphify refuses files whose
real path is outside the scan root, so the journal plans are not in the graph.

```
LibreFolio/                # Scan root (repository root)
├── .graphifyignore        # Allow-list: what graphify reads
└── LibreFolio_devWiki/
    └── graphify-out/      # GRAPHIFY_OUT
        ├── graph.json     # Persistent graph (its size: see GRAPH_REPORT.md)
        ├── graph.html     # Interactive visualization (open in browser)
        ├── GRAPH_REPORT.md  # Audit report: god nodes, surprises, suggested questions
        ├── cost.json      # Cumulative token cost tracker
        ├── manifest.json  # File manifest for --update incremental runs
        └── cache/         # Semantic extraction cache (per-file, reused on --update)
```

### What the graph adds

The graph layer complements the wiki pages by discovering:
- **Cross-document connections** between wiki pages, docs and code that were never explicitly linked
- **God nodes** — the concepts with highest betweenness centrality (system-wide hubs)
- **Community clusters** — natural groupings: FX Provider Registry, Transaction Types & FIFO, Auth & User Management, etc.
- **330x token compression** — a BFS query costs ~2,800 tokens vs 935K for the raw sources (first-build figure)

### Key commands (run from `LibreFolio_devWiki/`)

```bash
# Query the graph (BFS — broad context)
$(cat graphify-out/.graphify_python) -m graphify query "how does FX rate sync work" graphify-out/graph.json

# Query the graph (DFS — trace a path)
$(cat graphify-out/.graphify_python) -m graphify query "how does FX rate sync work" graphify-out/graph.json --dfs

# Shortest path between two concepts
$(cat graphify-out/.graphify_python) -m graphify path "FX Provider Registry" "FIFO Runtime" graphify-out/graph.json

# Explain a specific node
$(cat graphify-out/.graphify_python) -m graphify explain "TimeSeriesStore" graphify-out/graph.json

# Incremental update after adding new wiki pages or ingesting new plans:
# from the repository root, scan path ".", output through GRAPHIFY_OUT
cd "$(git rev-parse --show-toplevel)"
GRAPHIFY_OUT=LibreFolio_devWiki/graphify-out "$(cat LibreFolio_devWiki/graphify-out/.graphify_python)" -c "
from graphify.detect import detect_incremental
from pathlib import Path
result = detect_incremental(Path('.'))
print(f'{result.get(\"new_total\", 0)} files changed')
"
# then, if files changed, the graphify --update pipeline (see the wiki-file skill, Step 6)
```

### When to run `--update`

Run the graphify `--update` pipeline (from the repository root, `GRAPHIFY_OUT=LibreFolio_devWiki/graphify-out`,
see the `wiki-file` skill, Step 6) after:
- The historian agent ingests a new plan or creates new wiki pages
- A batch of wiki pages has been updated
- New English MkDocs pages are added under `mkdocs_src/docs/`

Code changes alone need only `./dev.py graph update` (AST, no LLM).

The `--update` only re-extracts changed files and merges into the existing graph, costing a fraction of the initial build.

### Graph structure

> The counts below are those of the first build (2026-04/05: 526 files, 71 communities). Read the current size —
> nodes, edges, communities, files — from `graphify-out/GRAPH_REPORT.md`: a number written in prose ages, the report
> does not (2026-11-07 lint).

The first build came from **526 files** (246 wiki pages, 185 roadmap plans, 95 English MkDocs docs); the roadmap
plans have since left the graph (they live outside the repository root), and the code has joined it.
71 communities were detected then, including:
- `FX & Asset Overview` (C0, n=52) — FX pair management, asset overview
- `Financial Instruments` (C1, n=49) — ETF, bonds, commodities, stocks
- `Phase 6 Provider Forms` (C2, n=48) — dynamic params_schema, provider registry UI
- `Asset Detail & Providers` (C3, n=43) — data editor, scheduled investment, charts
- `Roadmap Plans 07-10` (C4, n=42) — transactions, scheduler, dashboard, polish
- `FX Provider Registry` (C5, n=36) — F-015/016/017, provider autodiscovery
- `Bugs & Problem Solutions` (C6, n=36) — all wiki/problems/ pages
- `Auth & User Management` (C17, n=19) — JWT, admin CRUD, multi-user roles
- `Transaction Types & FIFO` (C15, n=22) — buy/sell, FIFO at runtime, dividends

### Integration with wiki skills

| Graphify command | Wiki skill that uses it |
|-----------------|------------------------|
| `query "..."` | `wiki-search` (primary lookup), `wiki-query` (deep traversal) |
| `path "A" "B"` | `wiki-query` (tracing relationships) |
| `explain "X"` | `wiki-search` (quick concept lookup) |
| `--update` | `wiki-ingest`, `wiki-file` (after adding pages) |
| `GRAPH_REPORT.md` | `wiki-lint` (orphan detection, community analysis) |

---

## Workflows

### Ingest Workflow (historian agent)

1. Get git hash of source: `git log -1 --format="%H" -- path/to/source.md`
2. Read the source
3. Discuss key takeaways with user (optional)
4. Record in `raw/ingest-registry.md` (path + hash + date + wiki page link)
5. Write source summary in `wiki/sources/`
6. Update/create entity, concept, decision, problem pages as needed
7. Update `index.md`
8. Append entry to `log.md`

### Query Workflow (historian agent)

1. Read `index.md` to find relevant pages
2. Optionally check `raw/ingest-registry.md` for drift on cited sources
3. Read the relevant pages
4. Synthesize answer with citations
5. Optionally file the answer back as a new wiki page

### Lint Workflow (historian agent)

Check for: orphan pages, contradictions, drift (via `raw/ingest-registry.md` + `git diff`), stale claims, missing cross-refs, concept debt.

### Search Workflow (main agent, before coding)
See skill: `wiki-search`

1. Read `index.md`
2. Identify pages relevant to the current task
3. Read them and return a context summary

### File Workflow (main agent, during/after coding)
See skill: `wiki-file`

1. Determine category (decision, entity, concept, problem)
2. Create or update the appropriate page
3. Update cross-references
4. Update `index.md` and `log.md`
