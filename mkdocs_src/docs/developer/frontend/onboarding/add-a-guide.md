# ➕ Adding or changing a guide {: #add-a-guide }

Frontend paths are relative to `frontend/src/`.

## 🆕 A new guide {: #new-guide }

1. **Backend registry** — add the flow to `OnboardingFlow` (`backend/app/db/models/enums.py`) and to
   `ONBOARDING_FLOW_VERSIONS` at version 1; a step-managed flow also lists its steps in `ONBOARDING_FLOW_STEPS`.
   Update the registry test.
2. **Frontend flow lists** — `ONBOARDING_FLOWS` (`lib/types/onboarding.ts`) and the `flow` enum in `onboardingApi.ts`.
3. **Catalogue** — a `…_STEP_IDS` constant and an `ONBOARDING_GUIDE_CATALOG` entry in `onboardingGuideCatalog.ts`:
   `trigger: 'contextual'`, plus `completionMode` or `navigationMode` when needed.
4. **Presentation** — one entry per step in the `steps` table of `OnboardingOverlayHost.svelte`: `anchorId`,
   `titleKey` and `descriptionKey` as string literals (the copy gate reads them from the source), `hostRoute`,
   `allowedModalDepth`, and optionally `pointer`, `highlight`, `panelPlacement`, `mobilePanelPlacement` and
   `scrollPolicy`.
5. **Anchors** — `use:guideAnchor` on elements that are actually rendered for their step
   ([Anchors and stalls](contextual-guides.md#anchors)).
6. **Trigger** — call `onboardingGuide.maybeStartContextual(flow)` when the page or modal is ready. For a modal,
   dismiss the page guide before opening it, and call `dismissHost({restartAtFirst: true})` when it closes.
7. **Settings** — add the flow to its group in `OnboardingReplaySection.svelte`; a step-managed flow also adds its
   steps to `stepTitleKeys` there.
8. **Copy, in four languages** — the flow name under `onboarding.flows.<flow>`, and each step's `title` and
   `description` under `onboarding.<guide>.steps.<step>`, for example `onboarding.brokerPageGuide.steps.add.title`.
   The `dev.py i18n` commands are in [Internationalization](../i18n/index.md).
9. **Older accounts** — the new flow is pending for them too; hiding it needs a migration
   ([Accounts older than 1.2.0](backend.md#grandfathering)).
10. **User docs** — the guide groups in [User Preferences](../../../user/settings/preferences.md).

## ✏️ Changing a guide {: #change-guide }

| Change | What to do |
|---|---|
| Content users should see again | Increment the flow in `ONBOARDING_FLOW_VERSIONS` and in the registry test (`test_settings_service.py`). Positions stored for the old version are dropped on their next read |
| A wording fix that should not re-show the guide | Leave the version alone |
| A new step in a linear guide | Add it to the catalogue and to the presentation table. Only users for whom the guide is still due see it automatically, unless you bump the version |
| A new step in a step-managed flow | Also add it to `ONBOARDING_FLOW_STEPS`: every account receives it as a `pending` step on its next progress read |

## 🧪 Tests {: #tests }

| File | What it pins |
|---|---|
| `backend/test_scripts/test_services/test_settings_service.py` | The registry: exactly sixteen flows, the two step lists, every flow at version 1 except `asset_detail_guide` and `broker_detail_guide` |
| `backend/test_scripts/test_api/test_settings_api.py` | The endpoints, including the exact flow and step arrays of the progress read |
| `backend/test_scripts/test_db/db_schema_validate.py` | Migration 004 and its seeded rows |
| `backend/test_scripts/test_db/test_db_referential_integrity.py` | The canonical E2E users, completed on every flow and step |
| `frontend/src/lib/features/onboarding/onboardingGuideCatalog.contract.test.ts` | The catalogue and the backend registry list the same flows, and the same steps in the same order |
| `frontend/src/lib/stores/app/onboarding.test.ts` | Controller, API contract (`ONBOARDING_FLOWS` pinned by hand), storage keys, cross-tab drop, bootstrap, including the start of the open-registration warning (before the loaders, also when they fail, never without a user) |
| `frontend/src/lib/features/onboarding/guideAnchors.test.ts` | Anchor registry and action |
| `frontend/src/lib/features/onboarding/guideCopy.test.ts` | No step text announces another guide |
| `frontend/src/lib/features/onboarding/onboardingRouteSettlement.test.ts` | Welcome redirect or tour start, exactly once |
| `frontend/src/routes/(app)/layout.gate.test.ts` | The layout gate follows the bootstrap |
| `frontend/src/lib/features/onboarding/components/*.test.ts` | Coachmark geometry and stalls, intro scene, replay section, deferred popups, Welcome and its legal notice (`WelcomePage.legal.test.ts`) |
| `frontend/e2e/onboarding-guides.spec.ts` | Broker, FX and Asset guides walked to completion on desktop and mobile; pause and resume across routes; positions across tabs and logout |
| `frontend/e2e/onboarding-tour.spec.ts` | Intro-tour order and Transactions overview geometry, scroll clearance, the Import and Bulk step interplay |

Some E2E specs list the flows by hand, `frontend/e2e/settings.spec.ts` and
`frontend/e2e/transactions/tx-import-flow.spec.ts` among them: when you add a flow, search `frontend/e2e/` for an
existing flow id.
