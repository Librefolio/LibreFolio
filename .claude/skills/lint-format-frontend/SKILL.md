---
name: lint-format-frontend
description: "Use this skill when running lint, format, or type-check on the frontend SvelteKit code, fixing Prettier formatting, understanding svelte-check errors, or applying format to new/modified files."
---

# Frontend Lint & Format Reference

## Tools & Config

| Tool | Purpose | Config file |
|------|---------|-------------|
| **Prettier** | Formatting (TS, Svelte, CSS, HTML, JSON) | `frontend/.prettierrc` |
| **prettier-plugin-svelte** | Svelte file formatting | loaded via `.prettierrc` plugins |
| **svelte-check** | Type checking (TS + Svelte) | `frontend/tsconfig.json` |
| **knip** | Dead code (unused files, exports, dependencies) | `frontend/knip.json` |

Ignored files listed in `frontend/.prettierignore`.

## Commands

```bash
# Format check (dry-run)
./dev.py front format --check

# Format apply
./dev.py front format

# Type check (svelte-check) (outside a lane; in a lane the coordinator's train runs it: agent `coordinated-workstream`, «Your checkpoint is light»)
./dev.py front check

# === Direct commands (for single file or advanced use) ===
# Always call the locked local binary, never `npx`: without a local binary, npx
# installs a missing tool into the user cache, or (even with `--no-install`) runs
# a cached copy of another version. If `./node_modules/.bin/<tool>` is missing,
# run the approved `npm ci` first.

# Format single file
cd frontend && ./node_modules/.bin/prettier --write src/lib/stores/auth.ts

# Check single file
cd frontend && ./node_modules/.bin/prettier --check src/lib/stores/auth.ts

# Format all e2e tests
cd frontend && ./node_modules/.bin/prettier --write 'e2e/**/*.ts'
```

### Output to file (for large codebases)

```bash
cd frontend && ./node_modules/.bin/prettier --check 'src/**/*.{ts,svelte,js,css,html,json}' 'e2e/**/*.ts' > ~/.cache/librefolio-test-tmp/<lane>/prettier_out.txt 2>&1; cat ~/.cache/librefolio-test-tmp/<lane>/prettier_out.txt
```

## Scope

| Glob | Description |
|------|-------------|
| `src/**/*.{ts,svelte,js,css,html,json}` | All frontend source files (the globs of `npm run format`) |
| `e2e/**/*.ts` | All E2E test files |

## svelte-check

`svelte-check` is a **type checker** (not a formatter). It:

- Verifies TypeScript types inside `<script lang="ts">`
- Checks Svelte component props (missing, wrong type)
- Reports unused variables, bad imports
- Validates a11y attributes

It never modifies code — only produces diagnostics.

```bash
# Run via dev.py
./dev.py front check

# Watch mode (during development)
cd frontend && npm run check:watch
```

## Dead Code Detection (knip)

`svelte-check` reports unused *locals*; it says nothing about exports nobody imports,
components nobody renders, or npm packages nobody uses. That is **knip**'s job.

```bash
# Frontend only
./dev.py lint --dead-code --scope frontend

# Skip a subtree (repeatable)
./dev.py lint --dead-code --scope frontend --exclude "*ai-export*"

# Direct, with knip's own reporters
cd frontend && npm run lint:dead
cd frontend && ./node_modules/.bin/knip --reporter json
```

### What it reports

| Bucket | Meaning |
|--------|---------|
| **Unused files** | Not reachable from any entry point |
| **Unused exports / types** | Exported but never imported anywhere |
| **Unused dependencies** | Declared in `package.json`, never imported |
| **Unlisted dependencies** | Imported but missing from `package.json` |

### Configuration

`frontend/knip.json`:

- `entry`: SvelteKit routes and hooks (`src/routes/**/+{page,layout,error,server}*`, `src/hooks.{server,client}.ts`), unit
  and E2E specs, and `scripts/*.{js,mjs,ts}`. knip's own plugins find the tools' config files.
- `project`: `src/**/*.{ts,js,svelte,css}` and `e2e/**/*.ts`.
- `ignoreBinaries`: `pipenv` (`e2e/global-setup.ts` shells out to the Python backend).
- `tags: ["-readByTests"]` and `ignoreExportsUsedInFile`.
- No `ignore`, `ignoreDependencies` or `ignoreIssues`.

### Exports only the tests read

knip follows a test's ordinary import, so an export a spec imports by name is not reported. When the tests read an export
in a way knip does not follow (for example through a typed module namespace), mark **that one name** with the JSDoc tag:

```ts
/** @readByTests Only the tests read it, in a way knip does not follow. */
export function apiConsoleLevel(): ApiConsoleLevel {
```

It works inside `export {…} from` too, with the comment right above the name. Never `ignoreIssues` on a whole file: it
would hide the next dead export. The tag is only for exports the tests read.

### ⚠️ Known false positives

1. **Barrel files** (`index.ts` re-export hubs) show up as *unused files* when every
   consumer imports the concrete module directly. That is real debt — either delete the
   barrel or route imports through it — but it is not a broken feature.
2. **Deleting an unused export is not free**: check first whether it belongs to a public
   contract (e.g. re-exported for consumers) before removing it.

## Workflow: Single File

1. **Format the file**: `cd frontend && ./node_modules/.bin/prettier --write path/to/file.ts`
2. **Verify**: `cd frontend && ./node_modules/.bin/prettier --check path/to/file.ts`
3. **Type check** (if `.svelte`): `./dev.py front check` (outside a lane; in a lane the coordinator's train runs it: agent `coordinated-workstream`, «Your checkpoint is light»)

## Workflow: Full Codebase Format

```bash
# Step 1: Format all files
./dev.py front format

# Step 2: Verify (should report 0 issues)
./dev.py front format --check

# Step 3: Type check (outside a lane)
./dev.py front check
```

## ⚠️ Known Pitfalls

1. **Prettier wins over PyCharm**: never reformat with PyCharm after Prettier; set PyCharm to use Prettier on save (Settings → Languages & Frameworks → JavaScript → Prettier).

2. **Generated files**: `generated.ts` and `openapi.json` are excluded via `.prettierignore` — they're auto-generated by `./dev.py api sync`.

3. **Svelte block order**: prettier-plugin-svelte reorders a component's top-level blocks (`svelteSortOrder`, default `options-scripts-markup-styles`); it never reorders attributes.
