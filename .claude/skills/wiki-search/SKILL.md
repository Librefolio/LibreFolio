---
name: wiki-search
description: "Use this skill to quickly search the devWiki for relevant accumulated knowledge — decisions, patterns, known problems, feature documentation — so you don't rediscover what's already been learned. Uses graphify graph query as primary lookup. Useful both before a coding task (context enrichment) and during a historical query (fast lookup without a full wiki-query pass)."
---

# Wiki Search Skill

> Quick context lookup from `LibreFolio_devWiki/` via graphify graph query.
> Use when you need targeted knowledge retrieval — not a full audit.

## When to Use

- Before starting work on a feature/module that has prior history
- When approaching code that has known gotchas or past problems
- When a task touches architectural decisions (FIFO, provider pattern, async I/O, etc.)
- When the user says "remember when we..." or "as we discussed..."
- Whenever you want to check if a decision has already been made
- When the historian needs a fast answer and a full `wiki-query` pass would be overkill

## Search Workflow (graphify-first)

### Step 1 — Query the Graph (Primary)

From the main checkout, where the graph lives (`wiki-file`, «Shared rules for every wiki writer», «Reading the graph»):

```bash
./dev.py graph query "FIFO cost calculation"
```

Use the topic keywords (`"async io blocking"`, `"FX provider fallback"`). The answer lists the matching nodes and
their neighbours — the relationships already extracted from wiki pages, English MkDocs pages and code.

### Step 2 — Narrow on One Node (Optional)

If Step 1 points at one key node, ask about it alone (`./dev.py graph query "<node label>" --budget 800`) to see its
whole neighbourhood.

### Step 3 — Read Source Files (Targeted)

The graph returns `source_file` paths. Read only the 1-3 most relevant files directly.
`source_file` is relative to the **repository root** (e.g. `LibreFolio_devWiki/wiki/...`, `backend/app/...`): the graph holds docs and code.
Every wiki page has a `## Source files` section linking to actual codebase paths — use those for navigation.

### Step 4 — Summarize Context

Provide a brief "wiki context" block:

```markdown
**Wiki context for this task:**
- [[problems/event-loop-blocking]]: sync I/O in a route goes through `asyncio.to_thread()`; inside a provider plugin it is called directly
- [[decisions/fifo-runtime-decision]]: FIFO is computed on-demand, never persisted
- [[entities/asset-service]]: providers run in isolated threads via `_run_provider_in_thread()`
```

### Step 5 — Note Gaps (Optional)
If the graph returns no relevant nodes, fall back to `index.md`:
```
Note: No graph nodes found for [topic]. Checked index.md: no pages found either.
Consider filing a wiki page after this task (use wiki-file skill).
```

## What NOT to Do

- Don't scan index.md manually if graphify returns useful results — the graph is faster
- Don't read more than 3 source files — if you need more, use `wiki-query`
- Don't block the coding task waiting for perfect wiki coverage

## Output Format

Keep it short. The goal is 3-6 bullet points of context that directly affect the current task.
If nothing relevant is found: "Wiki check: no graph nodes found for [topic]" and proceed.
