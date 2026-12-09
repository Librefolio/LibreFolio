# 🧭 Onboarding Progress

Two tables record which guided onboarding flows, and which steps of them, each user went through. How the app reads
them and starts a guide: [From login to the first guide](../../frontend/onboarding/login-to-first-guide.md#layout-gate).

## 📐 ER Diagram

```mermaid
erDiagram
    USER ||--o{ USER_ONBOARDING_PROGRESS : "tracks flows"
    USER ||--o{ USER_ONBOARDING_STEP_PROGRESS : "tracks steps"
    USER_ONBOARDING_PROGRESS ||..o{ USER_ONBOARDING_STEP_PROGRESS : "aggregates (same user and flow)"

    USER_ONBOARDING_PROGRESS {
        int id PK
        int user_id FK "ON DELETE CASCADE"
        string flow "OnboardingFlow"
        string status "pending, completed, skipped"
        int version "content version, at least 1"
        datetime completed_at "nullable"
        datetime skipped_at "nullable"
    }

    USER_ONBOARDING_STEP_PROGRESS {
        int id PK
        int user_id FK "ON DELETE CASCADE"
        string flow "OnboardingFlow"
        string step_id
        string status "pending, completed, skipped"
        int version "content version, at least 1"
        datetime completed_at "nullable"
        datetime skipped_at "nullable"
    }
```

## 🧭 `USER_ONBOARDING_PROGRESS`

Table `user_onboarding_progress`: one row per user and flow, `UNIQUE (user_id, flow)`
(`uq_user_onboarding_progress_user_flow`). `user_id` references `users.id` with `ON DELETE CASCADE`.

- 🧭 **`flow`** (`VARCHAR(50)`): an `OnboardingFlow` value — `welcome`, `intro_tour`, `transactions_page_guide`,
  `transaction_create_guide`, `transaction_bulk_guide`, `import_guide`, `broker_page_guide`, `broker_guide`,
  `broker_detail_guide`, `fx_page_guide`, `fx_guide`, `fx_detail_guide`, `asset_page_guide`, `asset_guide`,
  `asset_detail_guide`, `tools_page_guide`.
- 🚦 **`status`** (`VARCHAR(20)`): an `OnboardingStatus` value — `pending`, `completed` or `skipped` — enforced by
  `CHECK` (`ck_user_onboarding_progress_status`). `completed_at` and `skipped_at` record the last terminal
  transition: the service sets one and clears the other.
- 🔢 **`version`**: the content version the status refers to, `CHECK (version >= 1)`
  (`ck_user_onboarding_progress_version`). The current version of every flow is `ONBOARDING_FLOW_VERSIONS` in
  `backend/app/services/accounts/onboarding_service.py`.

A row behind the current version is reported with `update_available` (an optional replay). A complete or skip request
sends the current version as `expected_version`, or it gets `409` `onboarding_version_mismatch`.

**Rows are created lazily.** Reading a user's progress (`GET /api/v1/settings/onboarding`), or any transition, first
inserts the missing flow and step rows as `pending` (`INSERT … ON CONFLICT DO NOTHING`), and never rewrites an
existing row.

## 🪜 `USER_ONBOARDING_STEP_PROGRESS`

Table `user_onboarding_step_progress`: the per-step progress of the step-managed flows, those listed in
`ONBOARDING_FLOW_STEPS`:

- `transaction_bulk_guide`: the `transaction.bulk.*` steps;
- `import_guide`: the `import.*` steps, one per import wizard step, plus `import.bulk`
  ([The contextual import guide](../../frontend/components/features/import-wizard/onboarding-guide.md#import-guide-wiring)).

The same columns as the flow table plus `step_id` (`VARCHAR(100)`), with `UNIQUE (user_id, flow, step_id)`
(`uq_user_onboarding_step_progress_user_flow_step`), the same `status` and `version` checks and the same cascading
foreign key to `users`.

### 🔗 Flow row and step rows

There is no foreign key between the two tables: a step row belongs to its flow row through `(user_id, flow)`. For a
step-managed flow, the flow row is an aggregate that the service recomputes on every step transition:

- `pending` until every registered step is `completed` or `skipped` at the current version;
- then `skipped` if all of them were skipped, `completed` otherwise.

!!! example "An import guide half done"

    A user completed `import.upload` and skipped every other `import.*` step: `import_guide` reads `completed`. Had
    they skipped `import.upload` too, it would read `skipped`.

## 🧓 Existing Accounts

`skipped` suppresses the automatic trigger like `completed`, but keeps «never shown this» distinct from «went through
it», so a flow can still be offered later.

??? info "Accounts that existed when migration `004` ran"

    Migration `004_release_1_2_0_schema` seeds every user that exists when it runs:

    - `welcome` as `completed` (their settings are already configured);
    - fourteen other flows as `skipped`: every flow but `tools_page_guide`, which is not in its list;
    - `skipped` rows for the steps the migration lists for `transaction_bulk_guide` and `import_guide`.

    Users created after the migration get no seeded rows: their `pending` rows appear on the first read of their
    progress. The same lazy insert adds any row the migration did not seed, such as the `tools_page_guide` flow or the
    `import.gapFix` step, for every user.
