---
title: "A large modal split into state modules: one factory per job, dependencies passed as functions"
category: concept
date: 2026-12-21
tags: [frontend, svelte5, runes, refactoring, import, bulk, modal, release-1.5]
related:
  - concepts/svelte5-runes
  - concepts/page-logic-in-state-factories
  - entities/import-wizard-modal
  - features/F-048
  - problems/import-undo-restored-row-of-previous-merge
  - sources/release15-imports-and-transactions
---

# Concept: splitting a large modal by state, not by markup

## Definition

The import wizard, the bulk editor and the transaction form had grown to thousands of lines each. Their markup had
already been cut into step components; what remained was one script in which every function could read and write every
variable. In 1.5 the **state** was split: each job (the upload, the parse, the duplicates, the fixes…) keeps its own
runes state in a `.svelte.ts` module.

```typescript
export function createFixStep({mergedTransactions, setMergedTransactions, isBeforeHistory}: FixStepDeps) {
    let decisions = $state<Record<number, 'corrected' | 'kept'>>({});
    return {
        get decisions() { return decisions; },
        reset() { decisions = {}; },
    };
}
```

## The rules that made it safe

1. **Dependencies arrive as functions**, `rows: () => mergedTransactions`, never as values: a value is read once and
   freezes. The translator too: `$t` passed as a value keeps the language of the opening.
2. **State leaves through getters.** The functions of the returned object may be destructured; a state value may not,
   because it would be read once.
3. **The module never imports the modal.** What it needs is in its `Deps` type, so the coupling can be counted.
4. **The modal keeps the old names as `$derived` aliases.** A write that was forgotten in the modal then becomes a
   compile error, instead of a second copy of the state.
5. **Each module has its own `reset()`.** The one big «reset everything» at closing had hidden two bugs: a state nobody
   reset (the space refusal of an upload was still there at the next opening) and one reset at the wrong moment
   ([[problems/import-undo-restored-row-of-previous-merge]]).
6. **First move, then improve.** A move changes no line of the bodies; what a person can observe (test ids,
   translation keys, notifications) is compared before and after.

## How far to go

Count what a block **reads and writes outside itself**. A block with three dependencies is a module. One with twenty
is not ready: in the bulk editor the validation, the suggestions and the charges were judged too tangled at first, and
could be moved only after the row model, the drafts and the column factories had taken most of the shared variables
away. The order of the cuts matters more than their number.

Pure decisions (which rows are selectable, how a pair is formed) go to plain `.ts` files with their own unit tests:
they need no component to be tested.

## Where it applies

| Modal | State modules | Its developer guide |
|---|---|---|
| Import wizard | one per step or job (16) | [[entities/import-wizard-modal]], «Where the wizard's state lives» |
| Bulk editor | opening, form bridge, charges, validation, suggestions, guide, row menu, row actions | [[features/F-048]] |
| Transaction form | links, trade entry, validation | [[features/F-048]] |
| Transactions page | list, highlight, promote and split | [[features/F-047]] |

## Source files

| Role | Path |
|------|------|
| Import wizard modules | `frontend/src/lib/features/transactions/import/` |
| Example of a factory | `frontend/src/lib/features/transactions/import/fixStep.svelte.ts` |
| Bulk editor modules | `frontend/src/lib/features/transactions/bulk/` |
| Form modules | `frontend/src/lib/features/transactions/form/` |
| Page modules | `frontend/src/lib/features/transactions/page/` |
| Developer guide | `mkdocs_src/docs/developer/frontend/components/features/import-wizard/modules.md` |
