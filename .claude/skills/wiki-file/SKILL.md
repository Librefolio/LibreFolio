---
name: wiki-file
description: "Use this skill when the main dev agent needs to preserve a discovery, decision, or solved problem into the devWiki during or after a coding session. Prevents valuable knowledge from disappearing into chat history. Use after any session where something non-obvious was learned. Runs graphify --update after filing to keep the graph current."
---

# Wiki File Skill

> Files a discovery, decision, or solved problem into `LibreFolio_devWiki/`.
> Use at the END of a coding session or whenever something worth remembering is learned.
> **Always triggers a graphify `--update` pass** so the new page becomes queryable immediately.

## When to Use

- A bug was solved that had a non-obvious root cause
- An architectural decision was made (even informally)
- A pattern was established that others (or future-you) should follow
- A gotcha was discovered in a library, API, or framework
- A plan was completed and its insights should survive as wiki pages
- The user says "remember this" / "file this" / "we should document this"

## Filing Workflow

### Step 1 — Classify the Knowledge

| What happened | Category | Target dir |
|--------------|----------|-----------|
| Architectural or tech choice | Decision | `wiki/decisions/` |
| Bug fixed / issue resolved | Problem | `wiki/problems/` |
| Pattern / convention established | Concept | `wiki/concepts/` |
| Component / service described | Entity | `wiki/entities/` |
| External source processed | Source | `wiki/sources/` |
| A feature of the product, with its layers and status | Feature | `wiki/features/` (`F-NNN.md`, listed in `features/registry.md`) |
| How features depend on each other in one area | Connection | `wiki/connections/` |
| A flow across several components (an import, an onboarding) | Workflow | `wiki/workflows/` |
| The overview of one domain (assets, brokers, calculations…) | Domain | `wiki/domains/` |

When in doubt: if it's about *why*, it's a decision. If it's about *what went wrong*, it's a problem. If it's about *how we do things*, it's a concept.

### Step 2 — Check for an Existing Page
Search `index.md` for the topic. If a page already exists:
- Add to the relevant section rather than creating a duplicate
- Update the `related` frontmatter if new connections are discovered
- Update the index row if the summary changed significantly

### Step 3 — Create or Update the Page
Use the appropriate template from `SCHEMA.md`.

**Minimum viable page** (when in a hurry):
```markdown
---
title: "Short title"
category: problem | decision | concept | entity
date: YYYY-MM-DD
tags: [relevant, tags]
---

# [Title]

## Summary
2-4 sentences explaining what this is and why it matters.

## Details
The actual content — code snippet, root cause, decision rationale, etc.

## Source files
| Role | Path |
|------|------|
| Implementation | `backend/app/...` or `frontend/src/...` |
```

**Cross-referencing**: add `[[links]]` to related pages. Every page must have a `## Source files` section.

### Step 4 — Update index.md
Add a row in the correct section. Format:
```markdown
| [[category/slug]] | One-line summary | YYYY-MM-DD | tag1, tag2 |
```

### Step 5 — Append to log.md
```markdown
## [YYYY-MM-DD] file | {page title}
{One sentence describing what was filed and why.}
Filed: [[category/slug]].
```

### Step 6 — Check, then update the graph

Run the checks and the graph update of «Shared rules for every wiki writer» below.

## Fast-File Mode

When the insight is simple and you're in the middle of a task, use fast-file:
1. Create the minimum viable page (frontmatter + 2-4 sentences + source files table)
2. Add one index row
3. Add one log entry
4. Queue a graphify `--update` for the end of the session

Don't let filing interrupt coding flow. A rough page is better than no page.

## Filing After a Session

At the end of a dev session, review what was learned:
1. Ask: "What did we figure out today that wasn't known before?"
2. For each item: quick classify → fast-file → done
3. Consider: should any completed plan be ingested via `wiki-ingest`?
4. Run the checks and the graph update once (Step 6) to incorporate all new pages

## Shared rules for every wiki writer

This section is the one home of these rules: `wiki-ingest`, `wiki-lint`, `wiki-query`, `wiki-search` and the agent
`project-historian` point here.

### Writing

- **Paths exist.** Before writing a page, and again before handing it over, run
  `python3 LibreFolio_devWiki/check_source_paths.py`: every path in a `## Source files` table must exist (0 missing;
  paths ignored by Git are listed apart and not counted).
- **A plan is not a chronicle.** A path or a feature read in a proposal is not a path that was delivered: cite what the
  code has, verified.
- **No machine.** Never the computer the project is developed on: no OS named as «the developer's machine», no host,
  user, home folder, session or worktree name. Paths only relative and only when needed: repository paths from the
  repository root, the journal as `../LibreFolio_developer_journal/...`; never `/home/...`, `/Users/...`, `/tmp/...`.
  A platform fact of the code (`spawn` on macOS) is a code fact and stays.
- **The developer is «they/them»** in every page, never he/his.

### Reading the graph

The graph (`LibreFolio_devWiki/graphify-out/`) is not versioned: run these from the main checkout, where it lives.

```bash
./dev.py graph query "FIFO cost calculation"            # BFS: what X connects to (raise --budget for more nodes)
./dev.py graph query "FX provider fallback" --dfs        # DFS: follow one chain
./dev.py graph path "FX Rate Sync" "FIFO Cost Calculation"   # shortest path between two concepts
./dev.py graph report                                    # GRAPH_REPORT.md: god nodes, surprising connections
```

Each node prints its `source_file`, relative to the repository root (`LibreFolio_devWiki/wiki/...`,
`mkdocs_src/docs/...`, `backend/app/...`): the graph holds wiki pages, English MkDocs pages and code. Journal plans
are outside the repository, so they are not in it. Read its size from `GRAPH_REPORT.md`, never from prose.

### Updating the graph

- **Code only changed:** `./dev.py graph update` (AST, no LLM).
- **Pages added or changed:** the `--update` flow of the graphify skill, `references/update.md`, run from the
  repository root with scan path `.`, `GRAPHIFY_OUT=LibreFolio_devWiki/graphify-out` and `PYTHONHASHSEED=0`. Follow
  that file as it is today rather than a copy of its code.
- **Semantic extraction:** the sub-agents run on the default model (Opus), never Sonnet (on the same 22 wiki files
  Sonnet gave 33 nodes and 38 edges, Opus 81 and 312). Run 1–2 pilot chunks first and compare nodes and edges per
  source file with the old `graph.json`; only then the rest, one wave at a time. A chunk in the semantic cache is
  never re-extracted by a later `--update`: a thin chunk stays thin until its cache entries are removed.
- AST, merge, clustering and viz run under `~/.cache/librefolio-test-tmp/heavy.sh`.
- Batching: 1–2 new pages wait for the end of the session; a batch of ingests or a lint that created pages updates
  at once; a read-only query needs nothing.

### Drift of an ingested source

`raw/ingest-registry.md` records each source with the hash it had when ingested. A path that starts with
`LibreFolio_developer_journal/` lives in the journal, a separate repository; any other path lives in this one:

```bash
J="$(git rev-parse --path-format=absolute --git-common-dir)/../../LibreFolio_developer_journal"
git -C "$J" --no-pager diff {hash} HEAD -- {path without LibreFolio_developer_journal/}   # a journal source
git --no-pager diff {hash} HEAD -- {path}                                                # a repository source
```

The registry's own header explains the `(blob)` and `untracked` rows and the hashes lost to the history rewrite.

## Examples

```
Discovered: SQLite stores a decimal column as a REAL double, so exact values need RealDecimal (C-97).
→ File as: wiki/problems/sqlite-decimal-stored-as-double.md
→ Tags: [db, sqlmodel, decimal]

Decided: All provider calls go through _run_provider_in_thread(), no exceptions.
→ File as: wiki/decisions/provider-thread-isolation.md
→ Tags: [backend, providers, async]

Pattern established: TimeSeriesStore<T> for any client-side cache of a time series.
→ File as: wiki/concepts/timeseries-store-pattern.md
→ Tags: [frontend, svelte, pattern]
```
