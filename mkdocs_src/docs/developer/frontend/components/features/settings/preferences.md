# 🎨 Preferences Tab

The user's own settings (language, currency, theme, chart line shape) and the list of onboarding guides with their
replay buttons.

<div class="screenshot-container" style="margin: 1rem 0 2rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 600px;">
    <img class="gallery-img" data-category="settings" data-name="user-preferences" alt="User Preferences" style="width: 100%; display: block;">
</div>

---

## 🎨 PreferencesTab {: #preferencestab }

`lib/features/settings/tabs/PreferencesTab.svelte`, inside a [`SettingsLayout`](layout-and-fields.md#settingslayout).
It manages user-specific settings (Language, Currency, Theme, Chart line shape) and hosts the **Onboarding** category
described below.

Its categories are `display` (Language), `currency` (Default Currency), `appearance` (Theme and Chart line shape) and
`onboarding`, plus *All Settings* when none is selected.

**Logic:**

1. **Load**: fetches Global Defaults (`/settings/global`) and User Settings (`/settings/user`) in parallel.
2. **State tracking**:
    - `originalValues`: the values saved in the DB. `theme` and `chart_line_shape` are interface preferences: the
      user's own value, or `null` when they follow the administrator's default.
    - `editedValues`: the values in the form inputs.
    - `globalDefaults`: the system-wide default values. Language and currency come from `/settings/global`; theme and
      line shape from the `ui_preference_defaults` of the user settings.
    - When they cannot be loaded, `FALLBACK_DEFAULTS` holds (`en`, `EUR`, theme `auto`, line shape `segments`).
3. **Computed states**:
    - `isModified`: `editedValues !== originalValues` (shows Save/Undo).
    - `isNonDefault`: for language and currency, `originalValues !== globalDefaults`; for theme and line shape, a saved
      own value (`originalValues.theme !== null`). Shows Reset, but only while the field has no pending edit
      (`SettingActions.svelte`).
4. **Persistence**: saves to `/settings/user` via `PUT`.
    - **Save** sends one field. Theme and line shape travel under `ui_preferences`, where `null` removes the key.
    - **Save All** sends one request for the language, one for the currency, and one for the interface preferences
      together, one after the other. It then reports what was saved and what failed in a single toast (success,
      partial or error).
    - Language and theme take effect only once their write succeeds (`currentLanguage.set()`, `applyTheme()`). A saved own
      line shape applies to every chart, the ones with a shape of their own included; a line shape reset to the
      default leaves those alone.
    - `userSettings.setDirect()` then writes the saved language and currency (and the interface preferences the server
      answers with) into the store.
    - **Reset** only changes `editedValues`: language and currency take the global default; theme and line shape become
      `null`, following the administrator's default. It still has to be saved.

### 💱 The Default Currency {: #default-currency }

The Default Currency (`base_currency`) is proposed when something new is created:

- `BrokerForm.svelte` uses it for the first initial balance;
- `AssetModal.svelte` for a new asset's currency;
- `PlannerShell.svelte` (the planner of the PAC tool) for a new plan's valuation currency.

The pages that show a display currency (the Dashboard, the Brokers list and detail pages, the Assets page and its risk
panel, the FX pair page) start from `defaultDisplayCurrency` (`lib/stores/app/settings.ts`), a derived store:

1. the user's `base_currency` first;
2. the instance's `default_currency` (`$globalSettings`, the one *new* users get) only as the fallback for a user who
   has none;
3. `'EUR'` as the last resort.

---

## 🧭 OnboardingReplaySection {: #onboardingreplaysection }

`OnboardingReplaySection.svelte` (in `frontend/src/lib/features/onboarding/components/`) is the **Onboarding** category
of `PreferencesTab` (`{id: 'onboarding', icon: Compass, labelKey: 'onboarding.settings.category'}`).

- The tab renders it when that category is selected and in the *All Settings* view (no category selected).
- It lists every onboarding flow with its progress and lets the user replay any of them without changing that recorded
  progress.
- This section covers the Settings UI only. When a guide is due, what a replay does once it runs and where its position
  is kept are explained in [Onboarding Guides](../../../onboarding/index.md).

### 📋 What it lists

The section reads `onboarding.progress?.flows`, the per-user progress that the app bootstrap loads from
`GET /api/v1/settings/onboarding`. There is one `OnboardingProgressItem` for each of the **16** flows of
`ONBOARDING_FLOW_VERSIONS` (`backend/app/services/accounts/onboarding_service.py`; enum `OnboardingFlow` in
`backend/app/db/models/users.py`).

The section sorts them into collapsible groups; *Setup* and *Core tour* start open:

| Group (`onboarding.settings.groups.*`) | Flows |
|---|---|
| `setup` | `welcome` |
| `core` | `intro_tour` |
| `transactions` | `transactions_page_guide`, `transaction_create_guide`, `transaction_bulk_guide`, `import_guide` |
| `broker` | `broker_page_guide`, `broker_guide`, `broker_detail_guide` |
| `fx` | `fx_page_guide`, `fx_guide`, `fx_detail_guide` |
| `asset` | `asset_page_guide`, `asset_guide`, `asset_detail_guide` |
| `tools` | `tools_page_guide` |

- A group header counts its flows that are completed at the current version (*{completed}/{total} guides completed*).
- Each row shows the flow name (`onboarding.flows.<flow>`), its status (*Pending*, *Completed* or *Skipped*) and the
  *Seen v{seen} · current v{current}* label.
- Statuses are display-only: nothing in the section calls a complete or skip endpoint.
- **New version.** When the version the user went through is older than the current one (`update_available`), the row
  adds the **New version to view** badge and its group does not count it as completed. Such a guide is due again and
  starts by itself at its next trigger.
- **Step-managed flows.** The rows of `transaction_bulk_guide` (4 steps) and `import_guide` (9 steps) add a collapsible
  list of their steps, each with its status, under a *{completed}/{total}* counter.
- In that counter a skipped step counts as done and a step with a newer version does not. The row's own status
  summarizes its steps.

### ▶️ Replay per flow

The row button depends on the flow:

- `welcome` → **Replay** arms a Welcome replay (`onboarding.startReplay`) and opens `/welcome`. There, **Continue**
  saves the chosen language, currency and avatar through the regular `PUT /api/v1/settings/user` without touching the
  Welcome status, and **Exit tour** saves nothing.
- `intro_tour` → **Replay** starts the tour at once, in replay mode, from its opening scene
  (`onboardingGuide.startIntroReplay()`), and opens `/dashboard`.
- every other flow → **Replay at next trigger** only arms the replay (`onboardingGuide.armReplay(flow)`; for Import and
  Bulk, with all their steps), and a toast says the guide is ready in this browser.
- The guide starts the next time its page, modal or wizard asks for it. While armed, the row reads *Ready in this
  browser: {flow} starts at its next trigger.* and the button becomes **Cancel activation** (`onboarding.clearReplay`).

**Replay all** arms every flow in list order — Welcome with `onboarding.startReplay`, the intro with
`onboardingGuide.prepareIntroReplay()`, all the others with `armReplay` — then opens `/welcome`.

- If one of them cannot be armed (for example when `localStorage` is unavailable), the section clears the replays it
  already armed, then shows the error.
- Every button is disabled while an action runs.
- When the progress could not be loaded at all, the list is replaced by the error and a **Retry** button
  (`appBootstrap.load(true)`).
