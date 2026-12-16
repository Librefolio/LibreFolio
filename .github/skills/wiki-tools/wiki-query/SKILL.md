---
name: wiki-query
description: "Use this skill (historian agent) when the user asks a question that should be answered from the accumulated devWiki knowledge base. Uses graphify BFS/DFS graph traversal as primary lookup, supplemented by direct wiki page reads. Synthesizes a cited answer and optionally files it back as a new wiki page."
---

# Wiki Query Skill

> Answers questions by traversing `LibreFolio_devWiki/graphify-out/graph.json` and reading source wiki pages.
> Uses graphify BFS/DFS for efficient retrieval. Good answers are filed back — explorations compound.

## When to Use

- "Why did we choose X?"
- "What's the history of [component]?"
- "Have we had this problem before?"
- "What patterns do we use for [topic]?"
- "Summarize what we know about [topic]"
- "Compare approach A vs B based on what we've learned"
- "What features are related to [concept]?"

## Query Workflow

### Step 1 — Graph Traversal (Primary)

From the main checkout, where the graph lives (`wiki-file`, «Shared rules for every wiki writer», «Reading the graph»):

```bash
./dev.py graph query "why FIFO at runtime"                      # BFS: broad context, the default
./dev.py graph query "FX provider fallback chain" --dfs          # DFS: follow one chain
./dev.py graph path "FX Rate Sync" "FIFO Cost Calculation"       # how X leads to Y
```

When the answer says it is truncated, raise `--budget` or narrow the question.

### Step 2 — Read Source Pages (Targeted)

The graph returns `source_file` paths for each node. Read only the 2-4 most relevant files.
`source_file` is relative to the **repository root** (e.g. `LibreFolio_devWiki/wiki/...`, `backend/app/...`): the graph holds docs and code.
Do NOT read all pages — the graph already pre-filtered the relevant ones.

### Step 3 — Check for Drift (Optional)

For pages citing plans that may have changed: take the hash from `raw/ingest-registry.md` and diff the source in the
repository it lives in (`wiki-file`, «Shared rules for every wiki writer», «Drift of an ingested source»). If significant drift, note: "This may be outdated."

### Step 4 — Synthesize with Citations

```
The FIFO calculation happens at runtime (see [[concepts/fifo-at-runtime]]) because...
This was decided in phase 6 (see [[decisions/fifo-runtime-decision]]).
Graph: FX Rate Sync --enables--> FIFO Cost Calculation [INFERRED, 0.82]
```

Always cite: wiki page slug, source_file from graph, edge relation.

### Step 5 — Choose Output Format

| Question type | Format |
|--------------|--------|
| Factual / historical | Prose with inline citations |
| Comparison | Markdown table |
| Architecture overview | Mermaid diagram + prose |
| How-to | Numbered list |
| Feature relationships | Graph traversal output + prose |

### Step 6 — File Back (if non-trivial)

If the answer required synthesizing 3+ sources or revealed a new connection:
1. Determine category (concept, decision, entity, synthesis)
2. Create `wiki/{category}/{slug}.md` using template from `SCHEMA.md`
3. Update `index.md`
4. Append to `log.md`:
   ```markdown
   ## [YYYY-MM-DD] query | {question summary}
   Answer from graph traversal + [[page1]], [[page2]].
   Filed as: [[concepts/new-page]] (if applicable).
   ```

## When to File Back

**Always file back if**: required synthesizing 3+ sources, revealed a new connection, corrects an existing page.
**Skip if**: single direct fact, purely exploratory.

## Handling "Not Found"

If the graph returns no matching nodes AND index.md has no coverage:
1. Say clearly: "The wiki doesn't have coverage of X yet."
2. Suggest what to ingest: "Consider ingesting `../LibreFolio_developer_journal/librefolio/Release_2/Phase_X.Y/<theme>/...`"
3. Optionally fall back to codebase search, noting the result isn't in the wiki yet.
