# 🧑‍🏫 Onboarding: the contextual import guide {: #import-guide-wiring }

The [Import Wizard](../import-wizard.md) drives the `import_guide` flow of `onboardingGuide.svelte.ts`, one of the
sixteen versioned flows in `ONBOARDING_FLOW_VERSIONS` (`backend/app/services/accounts/onboarding_service.py`).
`TransactionBulkModal` takes over for its last step.

Its nine step ids (`IMPORT_GUIDE_STEP_IDS`, defined in `lib/features/onboarding/onboardingGuideCatalog.ts` and
re-exported by `onboardingGuide.svelte.ts`) are `import.upload` / `select` / `analyze` / `assets` / `fix` /
`duplicates` / `review` / `gapFix` / `bulk`. The first eight mirror `StepId` 1:1
([Wizard flow](../import-wizard.md#wizard-flow)), plus a synthetic `bulk` step that has no counterpart in the wizard's
own stepper.

```mermaid
flowchart LR
    W[wizard currentStepId] -- startImportAt / setStep --> G[onboardingGuide]
    F[WizardFooter anchors] --> R[guideAnchors registry]
    R --> H[OnboardingOverlayHost]
    G --> H
    W -- handOffToEditor --> B[TransactionBulkModal: import.bulk]
```

---

## 🏦 The `import.gapFix` step

**`import.gapFix`** sits between `import.review` and `import.bulk` in the backend (`ONBOARDING_FLOW_STEPS`), in
`IMPORT_GUIDE_STEP_IDS`, in the `OnboardingOverlayHost` table and in the Settings replay section.

Being `import.${StepId}` like the others, it follows the step by itself:

1. clicking **Import N transactions** (anchor `import.action.review`) finishes `import.review`;
2. when the wizard opens `gapFix`, its step-sync `$effect` starts `import.gapFix`, anchored on the step's **Continue**
   (`import-wizard-gapfix-continue`, anchor `import.action.gapFix`).

That anchor is all the guide code the step needs. Like the other conditional steps, it stays pending until an import
shows the step.

The flow is at **version 1**: a flow moves to a new version only when its content changes, and
`test_settings_service.py` pins which flows are not at 1 (`broker_detail_guide` and `asset_detail_guide`, both at 2). A
user whose progress has no row for a step still gets it, because `ensure_onboarding_progress` creates every missing
step row as `pending`.

## 🔌 Wiring, not scripting

The wizard never imports guide *content*: it only reports its own state to the guide and renders anchors for it to
point at.

### 🔁 Step sync

An `$effect` in `wizardGuide.svelte.ts`, keyed on `open` and `currentStepId`, calls `onboardingGuide.startImportAt(...)` the first time the modal
opens, then `onboardingGuide.setStep(...)` on every subsequent step change. It acts only while
`onboardingGuide.active?.flow === 'import_guide'` and its `handedOff` flag is `false`.

Closing the modal while the guide is still attached calls `onboardingGuide.dismissHost({restartAtFirst: true})`. But
`import_guide` is step-managed and `dismissHost` ignores `restartAtFirst` for such flows, so nothing is rewound. The
next open's `startImportAt(...)` shows the guide at the wizard's current step only if that step is still due
(automatic) or still among the replay's remaining steps (replay).

### ⚓ Anchors

Anchors are registered, through the `guideAnchor` action or `guideAnchors.register(id, el)` from an `$effect`, against
`createGuideAnchorRegistry()` (`lib/features/onboarding/guideAnchors.svelte.ts`). The registry is a plain
`Map<string, HTMLElement>` keyed by string id.

`OnboardingOverlayHost.svelte` reads it back. It owns the single `OnboardingCoachmark` instance and the per-step
copy/anchor table (`steps: Record<GuideStepId, StepPresentation>`).

The wizard has no coachmark-specific markup of its own. Each step's forward button, rendered only in that step's footer
branch, is registered under a fixed id by `WizardFooter.svelte` (`guideAnchors.register('import.action.upload', el)`,
`'import.action.select'`, …), which the table maps to the matching `import.*` step. When a registered anchor counts as
present is covered in [Anchor presence and stalls](#guide-anchor-stall).

### 🪟 Nested-modal suspension

Suspension is generic, not wizard-specific. `OnboardingOverlayHost` tracks `document.body.dataset.modalScrollLockCount`
(bumped by every open modal, including `ParseDetailModal`, the N-way compare modal, and the asset editor) and derives
`suspended = modalDepth > step.allowedModalDepth`.

- Every `import.*` step declares `allowedModalDepth: 2` except `import.bulk`, which declares `1`.
- The Import Wizard itself is depth 1, so the coachmark remains visible with one child dialog at depth 2 and hides if
  that child opens another dialog at depth 3.
- `TransactionBulkModal` is depth 1; any child dialog at depth 2 hides its coachmark.

### ↩️ The duplicate-recheck bounce

The wizard goes back to `duplicates` inside `handleImport()` (`importHandOver.svelte.ts`) when the final
`refreshDuplicateReport(true)` returns changed groups, after the `tx.import.duplicates.changed` notification (see
[Final recheck](duplicates.md#final-recheck)):

```ts
if (changedGroups.length > 0) { … goTo('duplicates'); return; }
```

The guide does not special-case this: it observes the same `currentStepId` effect firing again with `'duplicates'` and
follows.

### 🤝 The `bulk` handoff

The handoff is one-way and explicit. `handOffToEditor()` is the only way out to the editor: `handleImport()` calls it
when there is nothing to align, `handleGapFixContinue()` from the `gapFix` step.

1. It passes the rows to `onImportBatch(...)` and, while the import guide is attached, sets `handedOff = true`
   (`markHandedOff()`): from that point the wizard's own step-sync effect is inert (`!handedOff` guards it).
2. `TransactionBulkModal`'s `onImportBatch` arms `import.bulk`, and the editor starts it
   (`onboardingGuide.startImportAt('import.bulk', …)`) once no nested modal is open and no guide step is active.
3. Only its **Save All** button (`guideAnchors.register('import.bulk.save-all', el)` in `TransactionBulkModal.svelte`)
   is highlighted.

`OnboardingOverlayHost` swaps the coachmark's **Next** button for **Finish guide** only on this step (and on the
tour's last step); pressing it calls `onboardingGuide.finish()`.

- **Automatic pending mode**: `finish()` completes that step on the server. `import_guide` is step-managed, so every
  `import.*` step is recorded on its own through `completeStep`, here
  `POST /api/v1/settings/onboarding/import_guide/steps/import.bulk/complete`.
- The earlier steps are completed the same way when the user activates the control their coachmark points at
  (`handleTargetActivate` in `OnboardingOverlayHost.svelte`).
- **Replay mode**: the same button only removes `import.bulk` from the stored replay (deleting the key once no step
  remains) and never calls the endpoint.

The guide never calls `Save All` itself: finishing the guide and saving the batch are two independent user actions.

## 👁️ The coachmark remains observational

For `import.upload` through `import.gapFix`, `OnboardingOverlayHost` does not render its own **Back** or **Next**
controls; the one exception is **Continue anyway** on a [stalled step](#guide-anchor-stall). The user's actions in the
real wizard drive `currentStepId`, and the guide follows.

It never clicks a wizard control, uploads a file, or reconstructs an earlier wizard draft. Only after the user invokes
**Import N transactions** — or **Continue** on `gapFix` — does the explicit `import.bulk` handoff highlight **Save
All**.

The coachmark's top row holds only **X** (`showSkip={false}`), whose accessible label is *Skip this tour* in automatic
pending mode and *Exit tour* in replay mode. **X** calls `onboardingGuide.exit()`, which is `skip()`:

- in automatic pending mode it skips the current step on the server (`skipStep`);
- in replay mode, **X** and **Finish guide** only remove the current step from the stored replay (deleting the key
  once no step remains), so neither calls a complete/skip endpoint nor changes the backend onboarding status.

Closing the wizard before handoff is not an exit. `dismissHost({restartAtFirst: true})` rewinds nothing for this
step-managed flow, the active in-memory guide is cleared, and the stored position (an armed replay included) is kept.
No complete/skip endpoint is called, and there is no automatic wizard-draft restoration.

!!! note "Browser-stored replay vs. server-terminal status"

    `onboarding.startReplay`/`updateReplayStep` (`lib/stores/app/onboarding.svelte.ts`) persist the in-progress step
    under a `localStorage` key scoped to the flow, its content version, and the current user id
    (`lf_{userId}_onboarding_replay_{flow}_v{version}`). It survives a closed tab or a browser restart; a newer content
    version drops the older key on the next read or write.

    None of this touches the server's `pending` / `completed` / `skipped` status. Only an **automatic pending** guide
    calls the server, completing or skipping the current step (`completeStep`/`skipStep`); terminal replays are
    strictly non-destructive.

    Logging out or switching account keeps every stored key and resets only the in-memory state
    (`createOnboardingSessionResetter` for the controller, `registerClientSessionReset('onboardingGuide', ...)` for the
    guide). So the same account resumes from its own key after logging back in on this browser; a page refresh loses
    only the in-memory guide, and the next trigger resumes from the stored key.

    All tabs of the browser share the key. When another tab removes it (for example because the guide ended or was
    cancelled there), the `storage` listener registered at the bottom of
    `lib/features/onboarding/onboardingGuide.svelte.ts`
    (`createReplayStorageListener(onboarding, undefined, () => onboardingGuide.dismissHost())`) drops this tab's
    in-memory replay and closes its step, so the stale step cannot write the key back.

---

## ⏳ Anchor presence and stalls {: #guide-anchor-stall }

These rules apply to every coachmark step of every guide, not only to the import steps.

`OnboardingCoachmark.svelte` measures the anchor in `refreshPosition()` and, through `isRendered()`, treats it as
**absent** — exactly like an anchor that was never registered — when:

- it is not mounted;
- its box is 0×0 (`display:none`, a box-less wrapper);
- `checkVisibility({visibilityProperty: true})` is available and returns `false` (`visibility:hidden`, which keeps its
  box).

Opacity is deliberately not a criterion: hover-revealed controls start transparent and are real targets.

**Waiting.** An absent anchor keeps the step `waiting`: the panel is centred, without highlight or pointer, and reads
*Waiting for this area to become available…*.

**Stalled.** After `GUIDE_STALL_MS` (3,000 ms) the step turns `stalled`: the panel reads *This part of the page didn't
load in time. You can continue with the guide.*, and `OnboardingOverlayHost` shows **Continue anyway** as the primary
button. For `import.upload` through `import.gapFix`, it is the only forward control their coachmark ever shows.

- In a step-managed flow (`import_guide`, `transaction_bulk_guide`) **Continue anyway** calls
  `onboardingGuide.skip()`: an automatic guide persists the step as `skipped` (`skipStep`), never `completed`, because
  the step was never actually shown; a replay only drops the step from the stored replay.
- Every other flow keeps its usual **Next**/**Finish** behaviour, labelled **Continue anyway**.
- The countdown does not run while the panel shows a controller error or a nested modal suspends the step.

**Recovery.** Once the anchor is rendered, the step anchors normally, the stall clears (`onstallend`) and **Continue
anyway** is withdrawn. An anchored target that later collapses to 0×0 (its `ResizeObserver` fires) sends the step back
to `waiting`, from where it can stall again.

### 📐 Page-author rule

Bind `use:guideAnchor` only to the element that is actually visible for that step. When a view hides a region — a tab,
a collapsed panel — unmount it or leave the anchor off; never hide a registered anchor. The registry keeps a single
element per id, the last one registered, so a hidden duplicate can shadow the visible one and stall the step.

The broker-detail guide shows the pattern: its tab steps anchor the `TabBar` buttons (the `guideAnchor` of each
`TabItem`), never the panels, which are `{#if activeTab === …}` branches.

The guide observes the page: it may scroll a target into view, and the intro tour requests its own route and sidebar,
but it never switches a tab or clicks a control for the user.
