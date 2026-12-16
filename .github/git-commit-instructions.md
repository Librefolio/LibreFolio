# Git Commit Message Format

The one source for LibreFolio commit messages (developer decision, 16/12/2026): `CLAUDE.md`, its Copilot twin and the
skill `caveman-commit` point here.

## Language

- **Always write commit messages in English**, including subject and body.
  This applies to every commit regardless of the language used in the
  conversation, the plan files, or the codebase comments.
- Plain words, not caveman compression: a commit is read by people, months later.

## Structure

```
<type>(<scope>)!: <subject>

<body, optional>

<trailers>
```

- **type**: required — what kind of change
- **scope**: optional — area of the codebase affected
- **`!`**: optional — the change breaks an API, a contract or a stored format (see «Breaking changes»)
- **subject**: required — imperative mood, lowercase start, no period at end

## Types

| Type | When to use |
|------|-------------|
| `feat` | New feature, new functionality, new endpoint |
| `fix` | Bug fix, correction |
| `refactor` | Code restructuring without behavior change |
| `test` | Tests only: new tests, fixed tests, test tooling |
| `docs` | Documentation only (mkdocs, skills, rules, agents, README, CHANGELOG) |
| `chore` | Maintenance, config, CI, dependencies, fixtures |
| `perf` | A measurable speed or memory gain, same behavior |

## Scope (optional)

The feature or area the change belongs to, one word, lowercase: `transactions`, `portfolio`, `risk`, `fx`, `signals`,
`brim`, `import`, `assets`, `lots`, `charts`, `dashboard`, `ai-export`, `e2e`, `frontend`, `backend`, `docker`,
`agents`, `skills`, `rules`, `changelog`, `wiki`…
Pick the one a reader would search for. Several areas: `feat(docker,docs): …`. A feature or decision id may appear
in the subject when it is the subject (`docs(wiki): F-081 — …`), never as the scope.

## Subject Line Rules

- **Imperative mood**: "add feature" not "added feature"
- **Lowercase** first word (after type/scope prefix)
- **No period** at end
- **At most 72 characters** for the whole first line; shorter is better
- Say what changes for the user or the code, not which lot did it

## Breaking changes

Mark them with `!` after the type or scope, and say what breaks in the body:

```
refactor(transactions)!: drop unread type and cost-preview fields

BREAKING CHANGE: GET /transactions no longer returns `type_label` and
`cost_preview`; clients read `type` and the lots' cost instead.
```

The matching user-facing line goes in the CHANGELOG under `### ⚠️ Breaking changes`.

## Body (optional)

Add it, after a blank line, only when the *why* is not obvious from the subject: a non-obvious reason, a breaking
change, a data migration, a security fix, a revert. Wrap at 72 characters; bullets with `-`. Do not restate what the
diff shows.

## Trailers

- An AI-assisted commit ends with its attribution trailer, as the session gives it, e.g.
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Keep it: it is the record of who wrote the change.
- Issues: `Closes #42`, `Refs #17`.

## Examples

```
feat(transactions): show the days without an FX rate as ranges
fix(allocation): shorter tab heading
test(portfolio): compare on the whole calculation
docs(agents): heavy lock belongs to the trains
refactor(dashboard): yield on cost types without dropped fields
feat(portfolio)!: drop fields no one reads from the response
chore(fixture): no invariant on the one-day change
```

## What NOT to Do

- ❌ Don't start subject with uppercase: `Fix something` → `fix: something`
- ❌ Don't end with period: `fix: something.` → `fix: something`
- ❌ Don't use past tense: `fixed bug` → `fix bug`
- ❌ Don't write generic messages: `update files` → describe what changed
- ❌ Don't write in Italian or any non-English language: `fix: correggi bug` → `fix: correct bug`
- ❌ Don't name the lot instead of the change: `fix: K7a round 3` → `fix(charts): …` saying what changed
