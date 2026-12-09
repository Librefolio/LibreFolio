# 🚪 From login to the first guide

After sign-in the `(app)` layout loads the onboarding state, sends a new account to **Welcome**, then starts the
**intro tour**. Frontend paths are relative to `frontend/src/`.

```mermaid
flowchart LR
    A["appBootstrap.load()"] --> B{"state"}
    B -->|"blocked"| X["Retry / Log out"]
    B -->|"ready / degraded"| C{"Welcome due?"}
    C -->|"yes"| W["/welcome"]
    C -->|"no"| P["requested page"]
    W --> T["intro tour"]
    P --> T
```

## 🚧 The layout gate {: #layout-gate }

The `(app)` route group renders on the client only (`routes/(app)/+layout.ts` sets `ssr = false`). Once the auth check
succeeds, `routes/(app)/+layout.svelte` runs `appBootstrap.load()`: user settings, onboarding progress and global
settings load in parallel, and the bootstrap settles on one state.

| State | When | The layout renders |
|---|---|---|
| `blocked` | user settings failed, or progress failed and no completed or skipped Welcome was loaded before | `OnboardingBootstrapBlock`, with a retry and a logout button |
| `degraded` | progress failed, but a completed or skipped Welcome was already loaded | the app, with `OnboardingBootstrapBanner` and its retry button |
| `ready` | everything loaded | the app |

**The open-registration warning.** As soon as `load()` knows the user, before the loaders and before the early return
for a user already loaded, it calls `startOpenRegistrationNotice()`, a dependency of `createAppBootstrap()`. The
default starts the [open-registration warning](../components/features/auth/after-login.md#open-registration-notice)'s
`startOpenRegistrationNotice()`, ignoring the stop function. So the warning starts even when a loader fails or hangs,
never without a user; only the first start watches.

**The destination.** `appBootstrap.resolveDestination()`: while Welcome is **due**, or a Welcome replay is armed,
every app route resolves to `/welcome?returnTo=<requested path>`; otherwise
`/welcome` resolves back to its `returnTo`, or to `/dashboard`. Only same-origin absolute paths are accepted as
`returnTo`.

**The settlement.** `lib/features/onboarding/onboardingRouteSettlement.ts` acts once per route snapshot (state, path,
destination): it navigates with `replaceState` when the destination differs, and otherwise starts the intro tour
(`onboardingGuide.maybeStartIntro()`). The initial load owns the settlement; the layout's reactive gate claims only
snapshots not handled yet, and never while the load owns it.

The layout is a legacy (non-runes) component: it reads `appBootstrap.ready` through `toStore()`, so its `$:` gate
re-runs when the bootstrap settles. `routes/(app)/layout.gate.test.ts` pins it: while a redirect is
pending, the layout shows `onboarding-redirecting`, never the requested page.

## 👋 Welcome {: #welcome }

`routes/(app)/welcome/+page.svelte` renders the form: language, base currency and avatar, pre-filled from the user's
settings. A new account's settings row is created by its first `GET /api/v1/settings/user`
(`get_or_create_user_settings` in `backend/app/services/accounts/settings_service.py`) from the instance defaults
`default_language` and `default_currency`, as the hint says (`onboarding.welcome.defaultsHint`). The theme has no
stored preference and follows `default_theme` until the user chooses. Changing the language previews it
immediately; skipping restores the saved one.

| Action | Effect |
|---|---|
| **Continue** | Completes the flow with the choices attached (`welcome_settings`); `complete_welcome_onboarding()` saves the settings and the completion in one transaction |
| **Skip setup permanently** | Skips the flow and saves no setting |
| **Continue**, in a replay | Saves through `PUT /api/v1/settings/user` and leaves the onboarding status alone |
| **Exit tour**, in a replay | Saves nothing |

Every path ends in `onboardingGuide.maybeStartIntro(returnTo)`: the page then moves to `/dashboard` if the tour
starts, and to `returnTo` otherwise.

Under its card, `WelcomePage.svelte` shows the instance's legal notice,
[`LegalNotice`](../components/features/settings/about.md#legal-notice). It is not part of the flow: no anchor, no step, and a
change to it needs no version bump.

## 🎬 Intro tour {: #intro-tour }

`intro_tour` opens with `intro.scene`, a full-screen scene (`OnboardingIntroScene.svelte`) that plays three phrases
and starts the tour on **Start tour**, or by itself after 8 seconds. Eight coachmark stops follow, all on navigation
controls:

1. `intro.navigation` — the sidebar toggle.
2. `intro.dashboard`, `intro.transactions_nav`, `intro.brokers_nav`, `intro.fx_nav`, `intro.assets_nav`,
   `intro.tools_nav`, `intro.settings_nav` — anchored on the sidebar links (`nav.dashboard`, `nav.transactions`, …,
   derived from each link's `href` in `lib/components/layout/Sidebar.svelte`).

During the tour the overlay host keeps the user on `/dashboard` and opens the sidebar (the mobile drawer) for the
stops that point into it. The layout makes the app shell `inert` (`data-guide-inert="true"`). **Finish** and **X**
both lead to the `returnTo` that Welcome received, or to `/dashboard`.
