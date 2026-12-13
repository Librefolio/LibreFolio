# 📍 Contextual guides

Each page, modal or detail view starts its own guide. Frontend paths are relative to `frontend/src/`.

## 🚀 Starting and pausing a guide {: #contextual-guides }

The view calls `onboardingGuide.maybeStartContextual(flow)` once its content is ready:
`routes/(app)/brokers/+page.svelte` calls it at the end of `onMount`, after `loadBrokers()`, and the detail pages wait
until their broker, pair or asset has loaded. The engine starts the guide only if the flow is due (resuming at a
stored position when there is one) or a replay is armed for it ([Progress and positions](progress.md#progress)).

| Situation | What keeps the state consistent |
|---|---|
| Opening an Add modal from a page guide | The page dismisses its guide (`dismissHost()`, position kept), then starts the modal's guide |
| Closing a modal | `dismissHost({restartAtFirst: true})` rewinds a linear guide to its first step; step-managed flows ignore the rewind |
| Leaving the host route | Each step declares a `hostRoute`: an exact path, or a prefix when it ends with `/` (`'/brokers/'` for broker details). Elsewhere the host suspends the guide on its step; coming back resumes it |
| Another guide is running | The request is queued; the host calls `maybeStartQueued()` right after suspending a guide whose route was left |
| A nested dialog | Every modal built on `lib/components/ui/modals/ModalBase.svelte` bumps `document.body.dataset.modalScrollLockCount`. While that depth exceeds the step's `allowedModalDepth` (0 for page steps, 1 or 2 inside modals), the coachmark is hidden but the guide stays active |

**Click to advance.** On a contextual step whose `pointer` is `'cursor'`, clicking the real target also advances the
guide: to the next step, to the end on the last step, or completing the current step of a step-managed flow.

**The X.** It reads *Skip this tour* in an automatic guide and *Exit tour* in a replay; both call
`onboardingGuide.exit()`, an alias of `skip()`.

**Presentation** (the `steps` table of `OnboardingOverlayHost.svelte`):

- a step that explains an area spreads `areaPresentation` (`highlight: 'pulse'`, a pulsing green frame);
- a step on a control the user can try sets `pointer: 'cursor'` (a bouncing cursor over its centre);
- no contextual step uses both;
- the intro stops spread `corePresentation` (cursor, pulse and backdrop), the Import steps `importPresentation`
  (cursor, panel on top, `scrollPolicy: 'none'`).

## 🧩 Step-managed flows {: #step-managed }

`import_guide` and `transaction_bulk_guide` declare `completionMode: 'steps'`: the server tracks each step, an
automatic guide completes or skips one step at a time, and the owning component picks the current step:

- `ImportWizardModal.svelte` calls `startImportAt()` as the wizard moves;
- `TransactionBulkModal.svelte` queues each Bulk step when the workspace reaches the matching milestone.

The engine's `next()` and `previous()` do nothing for these flows. Bulk is also a checkpoint flow
(`navigationMode: 'checkpoint'`): no progress counter, no **Back**, and a **Got it** button.

Finishing or skipping touches the current step only (`completeStep()` or `skipStep()` on the controller), never the
steps the component did not reach. A step a clean import never shows — `import.assets`, `import.fix`,
`import.duplicates`, `import.gapFix` — stays `pending`, and its flow with it, so Settings can show the Import guide as
*Pending* after a first import.

The Import guide's wiring, including its hand-off to the bulk editor for `import.bulk`, is documented with the wizard
in [Onboarding: the contextual import guide](../components/features/import-wizard/onboarding-guide.md#import-guide-wiring).

## 🎯 Anchors and stalls {: #anchors }

A step targets an **anchor id**, never a CSS selector. A component registers the element that carries the step's test
id:

- on a hand-written element, the `guideAnchor` action (`use:guideAnchor={'id'}`);
- on a standard `Button`, `bind:element` and the registry's `register`, which returns its own release (trimmed from
  `routes/(app)/fx/+page.svelte`):

```svelte
<script lang="ts">
    let addPairButton = $state<HTMLElement | undefined>(undefined);
    $effect(() => {
        if (addPairButton) return guideAnchors.register('fx.page.add', addPairButton);
    });
</script>

<Button label={$_('fx.actions.addPair')} icon={Plus} variant="primary" bind:element={addPairButton} onclick={handleAddPair} data-testid="fx-add-pair-button" />
```

A legacy component (no runes) does the same with `$:` and releases the anchor in `onDestroy`
(`routes/(app)/brokers/+page.svelte`, `broker.page.add`). `Button` has no `guide` property: `ui/` never imports from
`features/onboarding`.

**The registry** (`lib/features/onboarding/guideAnchors.svelte.ts`) maps each id to one element, the last one
registered. It forgets elements that left the DOM, accepts several ids on one node (`use:guideAnchor={['a', 'b']}`)
and is cleared when the account changes. The `steps` table of `OnboardingOverlayHost.svelte` maps every step id to
its anchor id.

### 🔎 Is the anchor usable?

`OnboardingCoachmark.svelte` decides:

| State | Meaning |
|---|---|
| **Absent** | Not registered, disconnected, 0×0 (`display:none`, a box-less wrapper), or failing `checkVisibility({visibilityProperty: true})` (`visibility:hidden`). Opacity does not count: hover-revealed controls start transparent |
| **Settled** | The anchor's box is identical on two consecutive frames. From then on the coachmark follows resizes, scrolling and CSS transitions |
| **Waiting, then stalled** | While the anchor is absent, the panel is centred and reads *Waiting for this area to become available…*. After `GUIDE_STALL_MS` (3 s) the step stalls: the panel says the area did not load in time, and the primary button becomes **Continue anyway** |

**Continue anyway** skips the step in a step-managed flow (it was never really shown); elsewhere it behaves as
**Next** or **Finish**. The countdown does not run while a nested dialog suspends the step.

While a step shows:

- **Moving targets** — while a settled target scrolls, resizes or runs a CSS transition, the geometry is
  `revalidating`: the step keeps its text and spotlight; only a target that loses its box returns to `waiting`.
- **Panel fade** — `PANEL_FADE_MS` (3 s) after a step appears, the panel turns translucent (`bg-lf-card/80` with
  `backdrop-blur-sm`). It is opaque while the pointer is over it or focus is inside it; the timer restarts at every
  step, and a stalled or suspended step does not fade.

**Scrolling.** With the default `scrollPolicy: 'nearest-if-hidden'`, the coachmark scrolls only when the target is
outside its scroll container or under the app header; an element marked `data-guide-scroll-root` (the Import Wizard
body, the transaction form) is used as that container.

**Test hooks.** The coachmark root (`data-testid="onboarding-coachmark"`) exposes `data-step-id`, `data-guide-state`
(`waiting`, `anchored`, `stalled`, `error`) and `data-geometry-state` (`waiting`, `revalidating`, `stable`); the panel
(`onboarding-coachmark-panel`) carries `data-subdued`.

Full rules, and the page-author rule for tabs and collapsed panels:
[Anchor presence and stalls](../components/features/import-wizard/onboarding-guide.md#guide-anchor-stall).

## 📱 Desktop and mobile {: #mobile }

`OnboardingOverlayHost.svelte` switches to its mobile variant below 1024 px (`matchMedia('(max-width: 1023px)')`):

- `intro.navigation` targets `nav.toggle.mobile`, the header's menu button, instead of `nav.toggle.desktop`, the
  sidebar's collapse button. Both stay registered (`guideAnchors.test.ts` checks that they coexist); the host picks
  one by viewport.
- A step may set `mobilePanelPlacement` beside `panelPlacement`. The panel tries the preferred side first, then the
  side with the most room, avoiding the target, and is centred as a last resort.

`frontend/e2e/onboarding-guides.spec.ts` walks the guides on a desktop and a mobile viewport.
