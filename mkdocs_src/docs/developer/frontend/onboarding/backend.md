# 🗄️ Backend {: #backend }

The backend owns the flow registry and the progress rows. The frontend reads `current_version` from it, so a version
bump is a backend change.

## 📋 Registry and transitions {: #registry }

In `backend/app/services/accounts/onboarding_service.py`:

| Name | Role |
|---|---|
| `ONBOARDING_FLOW_VERSIONS` | Current content version of each flow |
| `ONBOARDING_FLOW_STEPS` | Step ids of the step-managed flows (`transaction_bulk_guide`, `import_guide`) |
| `get_onboarding_progress()` | Inserts any missing flow or step row as `pending` (`INSERT … ON CONFLICT DO NOTHING`, never rewriting stored progress), then returns every flow in registry order |
| `transition_onboarding_progress()` | Completes or skips a flow; on a step-managed flow, applies the status to every registered step |
| `transition_onboarding_step_progress()` | Completes or skips one step, then recomputes its flow |
| `complete_welcome_onboarding()` | Saves the Welcome settings and completes `welcome` in one transaction |
| `reset_onboarding_progress()` | Puts every flow of a user, or one, back to `pending`, steps included, clearing `completed_at` and `skipped_at`; for administrators: `POST /api/v1/users/{user_id}/onboarding/reset` ([Administrator API](../../architecture/access_control/admin_api.md#admin-user-api)) and `./dev.py user reset-onboarding` |

A step-managed flow stays `pending` until every registered step is terminal at the current version; it then becomes
`skipped` if all its steps were skipped, and `completed` otherwise.

Rows live in `user_onboarding_progress` (one per user and flow) and `user_onboarding_step_progress` (one per user,
flow and step), both deleted with their user; see [Users & Access](../../architecture/database/users_access.md). The
`flow` column is a plain string without a CHECK on its values, so a new flow needs no schema change.

## 🔌 Endpoints {: #endpoints }

Declared in `backend/app/api/v1/settings.py`, for the signed-in user:

| Method | Path | Body |
|---|---|---|
| `GET` | `/api/v1/settings/onboarding` | — |
| `POST` | `/api/v1/settings/onboarding/{flow}/complete` | `expected_version`; `welcome_settings` for `welcome` only |
| `POST` | `/api/v1/settings/onboarding/{flow}/skip` | `expected_version` |
| `POST` | `/api/v1/settings/onboarding/{flow}/steps/{step_id}/complete` | `expected_version` |
| `POST` | `/api/v1/settings/onboarding/{flow}/steps/{step_id}/skip` | `expected_version` |

| Error | When |
|---|---|
| **409** with `code`, `flow`, `expected_version`, `current_version` | The version the client rendered is not the current one |
| **422** | `welcome_settings` anywhere but the Welcome completion, or a step the flow does not register |

The frontend client, `frontend/src/lib/features/onboarding/onboardingApi.ts`, validates responses with strict Zod
schemas that list the flows explicitly: a flow the client does not know makes the progress load fail, so the backend
and frontend lists change together.

## 👴 Accounts older than 1.2.0 {: #grandfathering }

Migration `backend/alembic/versions/004_release_1_2_0_schema.py` creates both tables and seeds every user that exists
when it runs:

- `welcome` as `completed`, because their settings are already configured;
- fourteen other flows as `skipped`, with `skipped` rows for the steps it lists (four Bulk steps, eight Import
  steps).

`skipped` silences the triggers like `completed` but records that the guide was never shown, so it can still be
offered later, by a version bump for instance.

Later accounts get their rows as `pending` on the first progress read, so a new user lands on
[Welcome](login-to-first-guide.md#welcome).

!!! note "The seed lists are frozen"

    The migration lists flows and steps in literal SQL; it does not read the service registry. Any flow or step it
    does not list reaches older accounts as `pending` through the lazy insert, like everybody else: `tools_page_guide`
    is such a flow, `import.gapFix` such a step. Keeping a flow or step from older accounts takes a migration of its
    own.

**Test accounts.** On a fresh test database the migration runs before the E2E users exist, so
`_grandfather_onboarding_for_test_users` (`backend/test_scripts/test_db/populate_mock_data.py`) marks the canonical
users — among them `e2e_test_admin` and `e2e_test_empty`, which the gallery logs in with — `completed` on every flow
and step, at its current version. `demo_year.py` does the same for `Demo`, the user whose portfolio the gallery's
Dashboard, broker and transaction shots show.

Guide specs never walk them: `frontend/e2e/fixtures/onboarding-accounts.ts` registers a disposable account, takes it
through the real Welcome, closes the intro scene, skips over the API every due flow except the ones under test, and
provides `deleteDisposableUser()` to remove it at the end.
