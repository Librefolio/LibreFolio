# 💾 Progress and positions {: #progress }

Two stores cooperate. The **server** keeps, per user and flow, whether the guide is still due. The **browser** keeps
where an unfinished guide currently is. Frontend paths are relative to `frontend/src/`.

## 📏 When a guide is due {: #due-rule }

Each progress row has a `status` (`pending`, `completed`, `skipped`) and the `version` the user went through; the API
adds `current_version` (from `ONBOARDING_FLOW_VERSIONS`) and `update_available` (`version < current_version`). The
frontend rule, `isOnboardingProgressDue()` in `lib/types/onboarding.ts`, is:

```ts
progress.status === 'pending' || progress.version < progress.current_version
```

A guide starts by itself while pending, and again after a version bump, even if the user completed or skipped the
older version. At the current version, a completed or skipped guide only starts as a replay from Settings.
Step-managed flows apply the same rule to each step (`isOnboardingStepProgressDue()`).

Every complete or skip request carries the `expected_version` the client rendered; the server answers **409**
(`onboarding_version_mismatch`) when it is not the current one, so other content cannot be recorded as seen.

!!! warning "A version bump reaches every account"

    A bumped flow becomes due for **every** account whose row is at an older version, including the accounts older
    than 1.2.0, seeded `skipped` at version 1 ([Accounts older than 1.2.0](backend.md#grandfathering)). Bump only
    when users should really see the guide again.

## 🗂️ Positions in this browser {: #positions }

The controller (`lib/stores/app/onboarding.svelte.ts`) saves the active guide's position in `localStorage` when the
guide starts and at every step change, under one key per account, flow and content version:

```text
lf_{userId}_onboarding_replay_{flow}_v{version}
```

The value records the step id, the mode (`automatic` or `replay`), the steps left in a step-managed replay, and the
`returnTo`. From that key:

- **A guide resumes at the step it left.** A reload or a closed tab loses only the in-memory guide; its next trigger
  reads the key and resumes there. A stored step id the catalogue does not list falls back to the first step; an
  unreadable value is deleted.
- **Logging out keeps it.** An account change resets the in-memory state only (`createOnboardingSessionResetter`);
  the keys stay, and the same account resumes after signing in again on this browser. Keys are never shared across
  accounts, browsers or devices.
- **A version bump drops it.** Reading or writing a flow's key removes that flow's keys for every other version.
- **A guide that ends in one tab closes in the others.** Finishing, skipping, or cancelling an armed replay deletes
  the key. The `storage` listener at the bottom of `onboardingGuide.svelte.ts`
  (`createReplayStorageListener`) makes every other tab drop its copy and close the step, so a stale tab cannot write
  the key back. The browser's `storage` event is the whole mechanism; there is no `BroadcastChannel`.

## 🔁 Replays from Settings {: #replays }

`OnboardingReplaySection.svelte`, the **Onboarding** category of the Preferences tab, lists the flows in groups
written by hand (setup, core, transactions, broker, fx, asset, tools):

| Entry | What it does |
|---|---|
| **Welcome** | Arms a Welcome replay and opens `/welcome`; the gate redirects there while it is armed |
| **Quick tour** | Starts at once, in replay mode, on `/dashboard` |
| **Any other guide** | *Replay at next trigger* arms the key in `replay` mode; the guide starts the next time its page or modal calls the engine. An armed replay can be cancelled |
| **Replay all** | Arms every flow, then opens `/welcome` |

A replay never calls the onboarding complete or skip endpoints: its **Finish** and **X** only update or delete the
stored key, so the server status does not change. The Settings components are documented in
[Settings](../components/features/settings/index.md).
