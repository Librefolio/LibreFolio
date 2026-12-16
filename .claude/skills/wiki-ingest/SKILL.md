---
name: wiki-ingest
description: "Use this skill (historian agent) when a new source needs to be processed and integrated into the LibreFolio devWiki. Sources can be: completed plans from ../LibreFolio_developer_journal/librefolio/, external articles, journal entries, architecture notes. Produces: source summary page, updated entity/decision/concept/problem pages, updated index.md and log.md. Triggers graphify --update at the end to keep the knowledge graph current."
---

# Wiki Ingest Skill

> Integrates a new source into the `LibreFolio_devWiki/` persistent knowledge layer.
> **Always read `LibreFolio_devWiki/SCHEMA.md` before first use in a session.**
> **Runs graphify `--update` at end** so new pages are immediately queryable from the graph.

## Preconditions

- Wiki root: `LibreFolio_devWiki/`
- Schema: `LibreFolio_devWiki/SCHEMA.md`
- Index: `LibreFolio_devWiki/index.md`
- Log: `LibreFolio_devWiki/log.md`
- Registry: `LibreFolio_devWiki/raw/ingest-registry.md`
- Graph: `LibreFolio_devWiki/graphify-out/graph.json`

## Input

The source to ingest. Can be:
| Type | Typical Path |
|------|-------------|
| Completed plan | `../LibreFolio_developer_journal/librefolio/Release_N/Phase_K/<theme>/plan-*.md` (older: `RoadmapVX/plan-*.md`) |
| Archived phase | `../LibreFolio_developer_journal/librefolio/Release_N/phases/` (older: `RoadmapV4_UI/phases/`) |
| Knowledge base file | `../LibreFolio_developer_journal/librefolio/knowledge_base/*.md` |
| External article | `LibreFolio_devWiki/raw/` (already clipped) |
| Inline text | Provided directly in conversation |

## Ingest Workflow

### Step 1 — Graph Check (Pre-Ingest Context)

Before reading the source, query the graph to see what's already known about the topic (`wiki-file`, «Shared rules for every wiki writer»):

```bash
./dev.py graph query "TOPIC KEYWORDS"
```

This shows existing graph coverage — helps identify which wiki pages to update vs create.

### Step 2 — Read and Discuss

Read the source document completely.
Identify: decisions, entities, problems, patterns, concepts it contains.
Briefly discuss key takeaways with the user if the source is complex.

### Step 3 — Record Git Hash in Registry

Before writing any wiki page, record the source in `raw/ingest-registry.md`.

```bash
git log -1 --format="%H" -- path/to/source.md                     # a repository source
git -C "$J" log -1 --format="%H" -- librefolio/path/to/plan.md     # a journal source ($J: `wiki-file`, «Shared rules for every wiki writer», «Drift»)
```

A journal source is recorded with its `LibreFolio_developer_journal/` prefix. If not git-tracked (external file in `raw/`), record `untracked`.

Append a row to `raw/ingest-registry.md`:
```markdown
| `path/to/source.md` | `abc1234` | YYYY-MM-DD | [[sources/slug]] |
```

### Step 4 — Write Source Summary

Create `wiki/sources/{slug}.md` using the source page format from `SCHEMA.md`:
- 3-5 sentence summary
- Bullet list of key takeaways
- List of wiki pages created/updated

### Step 5 — Create or Update Domain Pages

For each significant piece of knowledge extracted:

| Content type | Target dir | Action |
|-------------|-----------|--------|
| Architectural choice | `wiki/decisions/` | Create or update |
| Component / service / module | `wiki/entities/` | Create or update History section |
| Pattern / approach / principle | `wiki/concepts/` | Create or update |
| Bug / issue / gotcha | `wiki/problems/` | Create problem page |

Cross-referencing rule: every new page links to related pages via `[[category/slug]]`.
Every page MUST have a `## Source files` table.

### Step 6 — Update index.md

Add a row to the appropriate section for each new page.
Update rows for pages that changed substantially.

### Step 7 — Append to log.md

```markdown
## [YYYY-MM-DD] ingest | {source title}
Source: `path/to/source.md` @ git:`abc1234`.
{1-2 sentence summary of what was extracted.}
Created: [[sources/slug]], [[decisions/foo]].
Updated: [[entities/bar]], [[concepts/baz]].
```

### Step 8 — Check, then update the graph

Run the checks and the graph update of `wiki-file`, «Shared rules for every wiki writer»: `check_source_paths.py`, then the graphify `--update` flow, with its
rules on the extraction model and the pilot chunks. This makes the newly ingested pages part of the graph.

## Naming Conventions
- Slugs: lowercase-kebab-case, `.md` extension
- Decision pages: `{topic}-decision.md`
- Entity pages: `{entity-name}.md`
- Problem pages: `{symptom-keyword}.md`
- Source pages: match the source filename when possible

## Quality Checks
- [ ] Registry row added to `raw/ingest-registry.md` with git hash
- [ ] Source summary page created in `wiki/sources/`
- [ ] Decisions, entities, concepts, problems captured
- [ ] All new pages have YAML frontmatter (title, category, tags, related)
- [ ] All new pages have a `## Source files` table, and the writing rules of `wiki-file`, «Shared rules for every wiki writer» hold (paths checked, no machine,
      «they/them»)
- [ ] `index.md` updated
- [ ] `log.md` entry appended
- [ ] No orphan pages (every new page linked from at least one other)
- [ ] `graphify --update` run (or queued for end of session)
