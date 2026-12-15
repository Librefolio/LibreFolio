# 🧭 Onboarding Guides

LibreFolio onboards a user with a **Welcome** setup, a short **intro tour** of the navigation, and **contextual
guides** that start the first time a user reaches a page, an *Add* modal, a detail view, the Import Wizard or the bulk
workspace. A guide is a sequence of coachmarks on real controls. The server keeps one versioned status per user and
flow; the browser remembers where an unfinished guide stopped. The user's side:
[Getting Started](../../../user/getting-started/index.md) and [User Preferences](../../../user/settings/preferences.md).

| Page | What it covers |
|---|---|
| [From login to the first guide](login-to-first-guide.md) | Layout gate, Welcome, intro tour |
| [Contextual guides](contextual-guides.md) | Starting a guide, step-managed flows, anchors, mobile |
| [Progress and positions](progress.md) | The due rule, stored positions, replays |
| [Deferred popups](deferred-popups.md) | Popups held while a guide runs; «What's new» |
| [Backend](backend.md) | Registry, endpoints, older accounts |
| [Adding or changing a guide](add-a-guide.md) | Checklist and tests |

## 🧱 Ground rules {: #ground-rules }

1. **The guide observes; it never acts.** It may scroll its target into view, and the intro tour moves to
   `/dashboard` and opens the sidebar, but nothing clicks, fills or saves for the user. A step that advances on a
   click of its target only listens: the click still reaches the control. The `guideAnchor` action registers nodes and
   does nothing else (`guideAnchors.test.ts`).
2. **Anchor only what is rendered.** A registered anchor that is hidden counts as absent and stalls the step
   ([Anchors and stalls](contextual-guides.md#anchors)).
3. **A step describes its own section or control.** It never announces that another guide will start.
   `guideCopy.test.ts` scans every step text, in all four languages, for words naming a guide or a tour; a mention
   that describes rather than announces goes in its `REGISTRY`, with a reason.
4. **Pages talk to the engine, not to the stored state.** Starting, finishing, skipping and replaying go through
   `onboardingGuide`; persistence, resume, stall handling and the cross-tab close live behind it.

## 🗺️ The sixteen flows {: #flows }

The flows are the `OnboardingFlow` enum in `backend/app/db/models/enums.py`, mirrored by `ONBOARDING_FLOWS` in
`frontend/src/lib/types/onboarding.ts`. `welcome` is a page of its own; the other fifteen are guided flows, declared
in `ONBOARDING_GUIDE_CATALOG` (`frontend/src/lib/features/onboarding/onboardingGuideCatalog.ts`).

| Flow | Kind | Starts when | Steps |
|---|---|---|---|
| `welcome` | Setup page | the layout gate redirects to `/welcome` | — |
| `intro_tour` | Tour | Welcome hands off, or the layout settles on a page | 9 |
| `transactions_page_guide` | Page | `/transactions` has loaded | 4 |
| `transaction_create_guide` | Modal | the transaction form opens in create mode | 4 |
| `transaction_bulk_guide` | Step-managed | the bulk workspace reaches each milestone | 4 |
| `import_guide` | Step-managed | the Import Wizard shows each step; the last one in the bulk editor | 9 |
| `broker_page_guide` | Page | `/brokers` has loaded | 4 |
| `broker_guide` | Modal | the Add Broker modal opens | 3 |
| `broker_detail_guide` | Detail | `/brokers/[id]` has loaded its broker | 6 |
| `fx_page_guide` | Page | `/fx` has loaded | 4 |
| `fx_guide` | Modal | the add-pair modal opens | 2 |
| `fx_detail_guide` | Detail | `/fx/[pair]` has initialized | 4 |
| `asset_page_guide` | Page | `/assets` has loaded | 4 |
| `asset_guide` | Modal | the add-asset modal opens | 3 |
| `asset_detail_guide` | Detail | `/assets/[id]` has loaded its asset | 5 |
| `tools_page_guide` | Page | `/tools` has answered its catalog | 2 |

*Kind* is descriptive. The catalogue knows three fields: `trigger` (`automatic` for the tour, `contextual` for every
other guide), `completionMode: 'steps'` for the two step-managed flows, and `navigationMode: 'checkpoint'` for the
bulk workspace. In `ONBOARDING_FLOW_VERSIONS` (`backend/app/services/accounts/onboarding_service.py`) every flow is at
**version 1** except `broker_detail_guide` and `asset_detail_guide`, at **version 2**.

## 🏗️ Architecture {: #architecture }

```mermaid
graph TD
    Login["🔐 Login"] --> Load["🚪 (app)/+layout.svelte<br>appBootstrap.load()"]
    Load -.->|"GET progress"| API[("🗄️ /api/v1/settings/onboarding")]
    Load -->|"blocked"| Block["⛔ OnboardingBootstrapBlock<br>Retry / Log out"]
    Load -->|"ready / degraded"| Resolve{"resolveDestination()"}
    Resolve -->|"Welcome due<br>or replay armed"| Welcome["👋 /welcome?returnTo=…"]
    Resolve -->|"otherwise"| Page["📄 Requested page"]
    Welcome -->|"complete / skip"| API
    Welcome -->|"Continue / Skip"| Intro["🎬 maybeStartIntro()"]
    Page -->|"route settled"| Intro
    Page -->|"page, modal or detail ready"| Contextual["📍 maybeStartContextual(flow)"]
    Intro --> Host["🖼️ OnboardingOverlayHost<br>intro scene or coachmark"]
    Contextual --> Host
    Host -->|"position at every step"| Storage[("💾 localStorage")]
    Host -->|"automatic Finish / X"| API
```

Frontend paths below are relative to `frontend/src/`.

| Module | Role |
|---|---|
| `lib/types/onboarding.ts` | Flow list, wire types, the "due" predicates |
| `lib/features/onboarding/onboardingApi.ts` | Client for the endpoints, with strict Zod schemas |
| `lib/stores/app/onboarding.svelte.ts` | Controller: server progress, plus the positions stored in `localStorage` |
| `lib/features/onboarding/onboardingGuideCatalog.ts` | Step ids and flow definitions |
| `lib/features/onboarding/onboardingGuide.svelte.ts` | The engine, singleton `onboardingGuide`: start, step, finish, skip, replay, queue |
| `lib/features/onboarding/guideAnchors.svelte.ts` | Anchor registry and the `guideAnchor` action |
| `lib/features/onboarding/appBootstrap.svelte.ts` | Bootstrap loads and the Welcome redirect rule; starts the open-registration warning |
| `lib/features/onboarding/onboardingRouteSettlement.ts` | Applies the redirect, or starts the tour, once per settled route |
| `lib/features/onboarding/components/OnboardingOverlayHost.svelte` | Presentation table of every step; renders the intro scene or the single coachmark |
| `lib/features/onboarding/components/OnboardingCoachmark.svelte` | Measures the anchor; spotlight, pointer, panel placement, waiting and stalled states |
| `lib/features/onboarding/components/OnboardingReplaySection.svelte` | The replay list in Settings |
| `lib/features/onboarding/components/DeferredAppPopups.svelte` | Holds automatic popups while a guide runs |
| `routes/(app)/welcome/+page.svelte` | The Welcome route, rendering `WelcomePage.svelte` and `WelcomeForm.svelte` |

Each singleton resets its in-memory state when the signed-in account changes, through `registerClientSessionReset`
(`lib/stores/app/clientSession.ts`).

!!! note "Tour surfaces are not wired"

    `lib/features/onboarding/onboardingTourSurfaces.svelte.ts` keeps preview handlers for the create modals
    (`brokers.create`, `fx.create`, `assets.create`). Only tests exercise it: no component registers a handler, and no
    guide step requests one.
