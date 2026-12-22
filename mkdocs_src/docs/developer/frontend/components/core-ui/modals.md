# 🪟 Modals

The modal system in LibreFolio. Every modal is built on `ModalBase`, directly or through
`ConfirmModal` and `SyncModalBase`. All three live in `lib/components/ui/modals/`.

```mermaid
graph TD
    MB["ModalBase<br/><small>Backdrop · Escape · Scroll lock<br/>z-index · Opt-in focus trap · Transitions</small>"]
    MB --> CM["ConfirmModal<br/><small>Confirm · discard · results</small>"]
    MB --> SMB["SyncModalBase<br/><small>Multi-section sync with countdown</small>"]
    SMB --> PSM["PageSyncModal"]
    SMB --> ASM["AssetSyncModal"]
    SMB --> FSM["FxSyncModal"]

    MB -.->|used by| BM["BrokerModal"]
    MB -.->|used by| TFM["TransactionFormModal"]
    MB -.->|used by| DBD["DeleteBrokerDialog"]
    MB -.->|used by| IEM["ImageEditModal"]
    MB -.->|used by| CSM["ChartSettingsModal"]
    MB -.->|used by| DIM["DataImportModal"]
    CM -.->|used by| DT["DataTable action confirmations"]
    CM -.->|used by| DIS["Discard-draft confirmations"]

    style MB fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
    style CM fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
    style SMB fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
```

---

## 🏗️ ModalBase {: #modalbase }

The **foundation for all modals** in LibreFolio. It renders nothing while `open` is false; when
open it draws a backdrop (`role="dialog"`, `aria-modal="true"`) and the content box, and injects
the caller's content as `children`.

### 📋 Props {: #modalbase-props }

| Prop | Type | Default | Description |
|---|---|---|---|
| `open` | `boolean` | `false` | Shows the modal. |
| `onRequestClose` | `() => void` | no-op | Called when the user asks to close: backdrop click or Escape. The modal never closes itself — the parent decides and sets `open` to `false`. |
| `closeOnBackdropClick` | `boolean` | `true` | Whether a backdrop click calls `onRequestClose`. |
| `closeOnEscape` | `boolean` | `true` | Whether Escape calls `onRequestClose`. |
| `trapFocus` | `boolean` | `false` | Opt-in: focus moves to the first focusable control and Tab / Shift+Tab wrap inside the modal. |
| `restoreFocus` | `boolean` | `false` | Opt-in: focus returns to the element that had it when the modal opened, once it closes. |
| `labelledBy` | `string` | — | Id of the title element, set as `aria-labelledby`. |
| `zIndex` | `number` | `50` | Stacking level: 50 first-level, 60 second-level, 70 third-level. |
| `maxWidth` | `string` | `'lg'` | A preset (`sm`…`6xl`, also as `max-w-*`, or `none`) or any CSS length. |
| `allowOverflow` | `boolean` | `false` | Lets the content box overflow, for dropdowns inside compact modals. |
| `noTransition` | `boolean` | `false` | Skips the fade (backdrop, 150 ms) and scale (content, 200 ms) transitions. |
| `contentClass` | `string` | `''` | Extra classes on the content box (layout only, never a colour). |
| `tone` | `'default' \| 'danger'` | `'default'` | `'danger'` draws a 2 px danger border, for a modal about a destructive or irreversible change. |
| `testId` | `string` | `''` | `data-testid` of the backdrop element. |

### ⚙️ Behaviour

- **Backdrop click** closes only when both the press and the release land on the backdrop, so a
  text selection dragged out of the content does not close the modal.
- **Escape** is handled on the modal's own backdrop element and stops propagating: in a stack,
  only the topmost modal reacts.
- **Focus**: on open the backdrop itself takes focus, so keyboard events reach the modal. Focus
  trapping and focus restoration are **opt-in** (`trapFocus`, `restoreFocus`), off by default.
  `ModalBase.test.ts` pins the two behaviours.
- **Who turns them on**: `trapFocus` in `PlannerDialog`, `SocialShareModal`, `AccountDeletionDialog`,
  `InviteDialog`, `ResetLinkDialog`, `PluginSettingsModal`, `PluginNotConfiguredModal`, the restore
  dialogs and `EventReconciliationChooseModal`, among others. `PlannerDialog`, `SocialShareModal`,
  `EventReconciliationChooseModal` and the restore dialogs also turn on `restoreFocus`.
- **Scroll lock**: the page is frozen at its scroll position (`position: fixed` plus a negative
  `top`) while any modal is open. A counter on `document.body.dataset.modalScrollLockCount`
  makes stacked modals share one lock; the last one to close restores the scroll position.
- The [app header](../index.md#app-header) watches the same counter to stay visible while a modal
  is open.

```svelte
<ModalBase {open} onRequestClose={() => (open = false)} maxWidth="2xl" labelledBy="my-title" trapFocus restoreFocus>
    <h2 id="my-title">…</h2>
</ModalBase>
```

---

## ⚠️ ConfirmModal {: #confirmmodal }

A confirmation dialog on `ModalBase`, for destructive actions, discard flows and operation results.
It is exported from `$lib/components/table` as well.

### 🎨 Variants {: #confirmmodal-variants }

The confirm button takes one of three colours; the header shows a warning icon in the same tone for
the last two.

| Props | Confirm button | Use it for |
|---|---|---|
| default (`danger={false}`, `warning={false}`) | Primary (brand green) | Plain confirmations |
| `danger` | Red | Destructive actions: deletions |
| `warning` | Amber | Non-destructive but attention-worthy actions: discarding a draft |

`danger` wins when both are set.

### 📋 Props {: #confirmmodal-props }

| Prop | Type | Default | Description |
|---|---|---|---|
| `open` | `boolean` | **Required** | Shows the modal. |
| `title`, `message` | `string` | **Required** | Header and body text. |
| `description` | `string` | `''` | Secondary text under the message; `descriptionItalic` sets it in italics. |
| `items`, `itemsLabel` | `string[]`, `string` | `[]`, `''` | Collapsible list of the affected items; a single item is always shown. |
| `confirmText`, `cancelText` | `string` | `common.confirm`, `common.cancel` | Button labels. |
| `danger`, `warning` | `boolean` | `false` | See [Variants](#confirmmodal-variants). |
| `onConfirm` | `() => void` | **Required** | Confirm button. |
| `onCancel` | `() => void` | **Required** | Cancel button, the ✕ in the header, Escape and backdrop click. |
| `zIndex` | `number` | `60` | Above a first-level modal. |
| `results` | `{label, success, detail?, action?}[]` | `[]` | Results mode, see below. |
| `testId` | `string` | `''` | Identifies which confirmation is on screen (on the header). |
| `headerData` | `Record<data-*, string \| undefined>` | — | Extra `data-*` attributes on the header, beside `testId`: which variant of a confirmation is on screen. |
| `details` | `Snippet` | — | Content under the message, always open: what the user must read before confirming (a list of changes). |
| `extraAction` | `{label, onclick, testId, tone?}` | — | An optional third button, beside Cancel and the confirm. `tone` is `'danger'` (default) or `'primary'` when it is the way forward. |
| `lead` | `Snippet` | — | A block drawn **before** the message: what the confirmation is about, read first (the change of a linked row, for example). |
| `confirmIcon` | lucide icon | — | An icon on the confirm button (`Unlink` on «Unlink»). |

The buttons carry stable test ids: `confirm-modal-confirm`, `confirm-modal-cancel` and, in results
mode, `confirm-modal-close`.

The confirm button also publishes its tone, `data-tone` (`danger`, `warning` or `primary`).

### 🔘 The footer with three buttons {: #confirmmodal-footer }

With an `extraAction` the footer (`confirm-modal-footer`) is laid out by `buttonsFit`
(`lib/actions/buttonsFit.ts`). The rule is «fit or not», never a screen width: the buttons at their natural width,
plus the gaps, against the room they have. The same three buttons can fit in English and not in French.

- **They fit** (`data-layout="row"`): one row, the extra button apart on the left.
- **They do not** (`data-layout="column"`): each button as wide as the dialog, «Cancel» first and the most
  destructive last (`columnOrder`). The order changes in the DOM, not with CSS, so Tab follows what is seen, and a
  focused button keeps the focus.
- With two buttons the footer has no layout.

The linked-charge windows use it: [Linked Charges, «The buttons»](../../../backend/transactions/linked_charges/windows.md#window-buttons).

### 📊 Results mode

When `results` is not empty, the body lists one row per item — ✅ or ❌, the `label`, then the
`detail` — and the footer keeps a single **Close** button, which calls `onCancel`.

- `detail` is rendered as **text**: markup coming from the backend stays inert.
- `action` (`{href, label, testId?}`) adds a link at the end of the row. Deleting an asset that
  still has transactions uses it: the ❌ row links to the Transactions page filtered on that asset.

### 🗑️ Discard-draft flows {: #discard-draft-flows }

A modal or panel holding unsaved edits asks before throwing them away: it opens a `ConfirmModal` with
`warning` (amber), and `confirmText` set to *Discard*.

The global settings tab (`lib/features/settings/tabs/GlobalSettingsTab.svelte`) is the reference: locking the panel
with pending edits opens the confirmation.

- **Confirm** discards the draft and completes the action (closes the parent, locks the panel).
- **Cancel, ✕, Escape and backdrop click** all reach `onCancel`, which only closes the confirmation:
  the draft is **kept** and the parent stays as it was. `GlobalSettingsTab.test.ts` checks the four
  paths, and that a second request still finds the same draft.

Implement `onCancel` as "close this dialog" and nothing else — never as "discard".

**Used by**: `DataTable` (row and bulk actions with `requireConfirm`), the discard confirmations of
`GlobalSettingsTab`, `BrokerSharingModal`, `FxPairAddModal`, `ChartSettingsModal`,
`DataImportModal` and `ImportWizardModal`, and the delete flows of the Assets and FX pages.

---

## 🔄 Sync modals {: #sync-modals }

`SyncModalBase.svelte` is the shared shell of the provider-sync dialogs: header, date-range bar,
timeout setting, progress bar with countdown, one result list per section, per-item and
retry-all-failed actions, and a summary.

- Each specialization passes `SyncSection[]` with its own sync function and result-row snippet;
  sections without targets are hidden.
- All sections run in parallel under one countdown.
- Closing the modal does not cancel the backend request, but each opening is a new session: a late
  answer from an abandoned run is not shown in the next one.

```mermaid
flowchart LR
    SMB["SyncModalBase"] --> ASM["AssetSyncModal"]
    SMB --> FSM["FxSyncModal"]
    SMB --> PSM["PageSyncModal"]
    ASM -.->|below| PBR["ProfileBulkRefreshSection"]
    SRR["SyncResultRow"] -.->|one line| SMB
```

### ⏱️ Timeout {: #sync-timeout }

The **Timeout** field (default `max(20, item count)` s) drives the countdown and the limit of every
request, retries included. `syncRequestTimeoutMs()` (`utils/sync/syncHelpers.ts`) hands each
section's sync function `max(120 s, field + 5 s)`, and the timeout message names that limit, which
can be longer than the field.

### 🧩 The three modals {: #sync-modals-list }

| Component | Syncs | Used by |
|---|---|---|
| `AssetSyncModal` (`features/assets/`) | Asset prices; below, an **Enrichers** section of its own (`profileAssets`) reads the assets' enrichers together, started by the same Start | Assets list (Sync All, the selection's Sync) |
| `FxSyncModal` (`features/fx/`) | FX rates | FX list, transaction form, PAC planner |
| `PageSyncModal` (`ui/modals/`) | Asset prices **and** the FX pairs they need, in parallel | Asset detail, FX detail, risk panels |

`PageSyncModal` reports `onsynced({accepted})`: `accepted` is true when at least one item of the
current run came back `ok` or `partial`, so callers refresh only after a run that changed something.
`SyncResultRow.svelte` renders one result line for the three modals.

The three dialogs send through one module, `utils/sync/syncRequests.ts`:

- `requestAssetSync` and `requestFxSync` post the sync and turn the answer into result rows.
- A pair already syncing ends `requestFxSync` with a translated message; `fxSyncBusyReason` gives the same reason
  before Start.
- `createStoredPriceCountsLoader` (`utils/sync/storedPriceCountsLoader.svelte.ts`) holds those counts for
  `AssetSyncModal` and `PageSyncModal`: it counts when the dialog opens, again when its assets or range change, and
  drops a late answer.
- `storedPriceWarning` turns the stored-price counts into an asset section's `existingIds` and `manualCount`
  ([the warning](#sync-overwrite-warning)).

### 📎 A section of the caller's own {: #sync-below }

`below`, a snippet, sits under the sync's results: it is no `SyncSection` and never enters the
countdown or the summary.

- `onstart` starts it with the sync (Start only, never a retry).
- `belowCount` says how much work it has: Start is on when the sync or the section has some.

`AssetSyncModal` puts `ProfileBulkRefreshSection` there, on the state of
`profileBulkRefresh.svelte.ts`:

- one `POST /assets/profile/refresh` with every asset that has enrichers (`assetsWithEnrichers`,
  `profileEnrichers.ts`)
- its own 15-minute wait (`PROFILE_BULK_REFRESH_TIMEOUT_MS`); a wait that ends first is «the server
  is still reading», never a failure
- no progress drawn, and the run outlives a closed window
- a Start that comes while the section still asks who has enrichers starts it when the answer
  arrives; with no asset that has enrichers the section draws nothing, as a `SyncSection` with no
  targets

**The same section, for one asset**, is in the **Realign** window of the Profile tab
(`ProfileRealignModal.svelte`). It hands the section the list of the asset's enrichers
(`enrichers`, a snippet) and has the Timeout field (`SyncTimeoutField`, the field of
`SyncModalBase`) and its own Start. Opening it reads nothing from the enrichers, and Start waits
`syncRequestTimeoutMs()` for the answer instead of the 15 minutes.

### 🔍 Which syncs read the enrichers too {: #sync-enrichers }

These syncs, the ones the user asks for on the Assets page, read the enrichers too:

- **Sync All** and the Sync of the selected rows (`AssetSyncModal`)
- the Sync of a card or a row (`refreshIfEnriched`, with its own notice)
- **Realign** on the Profile tab

The others read the prices only, because they repair data or read it for something else: the asset
page's **Sync** (`PageSyncModal`), the sync of a compared asset on a chart, the stale-prices banner,
the sync after a creation or a provider change, the rebuild after a currency change.

After a save that wrote enrichers, the asset page and the Assets page start `profileRealign`, the
one realign of the app (`profileRealign.svelte.ts`). The asset page hears its end
(`onRealigned`) and reads its tab again.

### ⚠️ The warning before the start {: #sync-overwrite-warning }

A sync replaces the stored rows of its period with the provider's values, manual edits included. A
section's optional `existingIds` lists the targets whose shown data already holds a stored row in
the period.

Before **Start**, `SyncModalBase` shows one warning per active section whose targets meet it, and
hides it once the run starts:

- `data-testid="{testId}-overwrite-warning"`, with `data-section`, `data-existing` and `data-total`
- the section title leads it only when several sections are active

**FX pairs.** The page passes the ids: `FxSyncModal` takes them as `withDataInRange`,
`PageSyncModal` as `fxPairsWithDataInRange`. The FX pages and the detail pages pass them for their
pairs.

- The ids are computed from what the page already shows, with `hasStoredPointInRange()`
  (`utils/sync/syncHelpers.ts`).
- A point counts unless it was filled backward from an earlier date (`extractDaysBack()`,
  `features/assets/assetPriceDerived.ts`, the one home of that rule).

**Assets.** The pages pass nothing: `AssetSyncModal` and `PageSyncModal` count the stored prices on
the server (`loadStoredPriceCounts()`, `utils/sync/storedPriceCounts.ts`) when the dialog opens.

- They build `existingIds` from the assets that hold some, plus the section's `manualCount`, the
  prices entered by hand.
- When `manualCount` is above zero the warning adds a sentence about them and carries `data-manual`.
- A count that cannot be read leaves the dialog without a warning.

A compared asset is not counted, and the transaction form, the PAC planner and the risk panels pass
none, so they show no warning.
