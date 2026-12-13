# 🧩 Step components

The conditional steps of the [Import Wizard](../import-wizard.md) each have their own component, all under
`lib/features/transactions/import/`. The two components that report sets add there — `ReportSetCard` (in `select`)
and `GapFixStep` — have their own pages: [The report set card](report-set-card.md) and
[Step `gapFix`](gap-fix.md).

---

## 🧬 `AssetGroupStep.svelte` — unify assets

Answers one question: *how many distinct instruments do these files actually describe?* The engine
(`lib/features/assets/assetGrouping.ts` + `assetSimilarity.ts`) proposes a partition, the user adjusts it. See
**[Asset Identity](../asset-identity.md)** for the matching rules.

The visual grammar is three states, and it is the whole interface:

| State | Border | Meaning |
|---|---|---|
| `confirmed` | solid green | Strong evidence (same ISIN, ticker or normalized name), **or** the user decided |
| `proposed` | dashed amber | Weak evidence — the engine will not act on it alone |
| `single` | plain grey | Nothing to decide |

- **Interaction is always available twice.** Drag-and-drop is an accelerator; the `⋮` menu (*Merge with…* /
  *Extract from group*) is the primary path, because it works from the keyboard and E2E tests can drive it.
- **Any user gesture promotes a group to `confirmed`** (`userTouched`), after which no recalculation may overwrite it.
- **Primary election happens here**, by clicking an identifier badge. The elected value is ordered first, and every
  downstream consumer already reads `groupIsins[0]` as "the code to use", so the choice reaches asset creation,
  candidate search and the identifier prompt without any of them learning a new concept.
- **Overrides are stored as a whole partition, not a delta**, keyed by member *content* (`fileId|isin|symbol|name`)
  rather than by `fakeAssetId`, which the wizard reallocates on every re-merge. So an override survives a re-parse of
  the same files, and a **Restore automatic grouping** button is meaningful.
- **Confirming does not reshape.** *Confirm* (`confirmGroupProposal`) and **Confirm all (N)**
  (`asset-group-confirm-all`, `confirmAllGroupProposals`) only add the cluster signatures of `proposed` groups to
  `assetGroupConfirmed`. The automatic partition still applies, and confirmed, split or hand-made groups are left
  alone.
- **Open proposals.** The bulk button renders only from two open proposals (`openProposalCount >= 2`), and the step's
  **Continue** stays disabled while any group is `proposed` (`assetGroupOpenProposals > 0`).
- **Restore.** `resetGrouping()` — **Restore automatic grouping** — clears the override, the confirmations and the
  elected primaries in one go.

## 🔧 `FixFlaggedStep.svelte` — corrections

Renders the rows a plugin booked but could not fully understand: `blocker` (red, blocks Save) and `warning` (amber,
advisory), grouped by the nature of the question so similar cases are settled together. Fee/tax rows have no quantity
field and may legitimately carry **no asset at all**.

Which rows enter the step is decided by the pure module `lib/features/transactions/import/fixRowLifecycle.ts`.
`isFixStepTodo` keeps three kinds of todo:

- a `blocker` on a field the duplicate comparison keys on (`DUP_RELEVANT_FIELDS`: `type`, `date`, `quantity`,
  `asset_id`, `cash`, `cash.amount`, `cash.code`);
- a `warning` on `asset_id` (a charge or income attached to no instrument);
- a `warning` carrying a `split_hint`.

A missing cost basis is left to the bulk editor, which has the per-unit tooling for it; `rowStaysInFixStep` keeps a
settled row listed.

The field list is also why `fix` precedes `duplicates`: a purchase that a plugin could only book as a cash withdrawal
would be compared against withdrawals, missing a real twin or inventing one. Only `broker_credit_agricole` and
`broker_danske_bank` emit such todos; the other plugins (`broker_generic_csv` among them) emit only todos the bulk
editor handles, such as the `cost_basis_override` blocker.

Three invariants are worth knowing before touching it:

- **Settled rows stay visible and revisable.** A decision the user cannot see is a decision they cannot revise.
- **Accepting resets first.** *Keep as read* calls `resetFixRow` before declaring the row kept; otherwise the row
  would carry an already-applied correction under a label that denies having one.
- **Editing reopens.** Editing a settled row makes its decision lapse (`onreopen`), because a badge that contradicts
  the form underneath it is a badge that lies.

## 🔎 `ImportAssetPicker.svelte` — one field to name the instrument

A single `SearchSelect` with **sections instead of modes**: *In this import* (already unified) then *In archive*, with
a sticky **Create «…»** footer carrying the typed query.

- An instrument already bound to an archived asset appears **once**, in the import section, with an *in archive*
  badge. Listing it in both would be a trap: same security, two rows, no way to tell which one behaves.
- Selecting an archive id that is hidden by that dedup resolves **up to the group**, not to itself; otherwise the
  field would look empty immediately after being answered.
- The value is a **discriminated union** (`{kind:'asset',id}` | `{kind:'none'}` | `null`), not `number | null`:
  *"belongs to no instrument"* and *"not answered yet"* are different answers, and conflating them would force the
  caller to keep two parallel `Set`s in sync.
- There is no `allowNone` flag: passing `noneLabel` is what enables the row. Offering an answer you cannot label is a
  state that should not be expressible.

Section headers are a `SearchSelect` primitive (`SelectOption.header`), filtered by the pure module
`ui/select/optionFilter.ts`. Headers never match a query, are skipped by keyboard navigation, and are dropped in a
second pass when the filter emptied their section: a title over an emptied section would name a category the list does not show.

## 🔗 `ReviewStep.svelte` — linked charges {: #review-linked-charges }

A charge a plugin ties to a row (`parent_ref` naming that row's `ref`, or a leg of the split, named `split:<index>`)
is drawn in the type cell (`step4Columns`, built in `ImportWizardModal.svelte` and passed to `ReviewStep`) with the
Transactions table's language (`TxTypeIconCell`):

- `↳` before the charge's icon (`import-wizard-charge-arrow-<index>`, `data-charge-of` = the parent's index);
- the «N charges» badge after the parent's label (`import-wizard-charges-badge-<index>`, `data-charges-count`), never
  clickable: this table is not folded;
- the parent's type and date as the cell's tooltip (`transactions.linkTooltip.chargeOf`).

**One definition with the hand-over.** The links drawn are computed by `chargeParents` (`importChargeNames.ts`) on the
same rows `buildFinalTxList` hands over (`handOverRows`: ticked, not before opening or history, pairs whole). The rule
is the one `completeChargeNames` applies: file + name, the first row carrying a `ref` is its parent, never the row
itself.

So the table shows what the editor will receive: an unticked parent loses its charges' `↳` (they arrive alone), and a
parent that is a pair's hidden leg answers through its shown partner.

**The order** is `chargesUnderParents` over every row of the step, ticked or not: each charge right after its parent,
in the file's order, every other row in place. It does not follow the ticks, so a row never jumps under the user's
finger. Sorting a column makes the table flat and the `↳` stays; a group may cross a page boundary.
