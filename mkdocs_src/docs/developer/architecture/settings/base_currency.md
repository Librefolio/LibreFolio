# 💱 Base Currency Resolution

`settings_service.get_effective_base_currency(session, user_id)` (`backend/app/services/accounts/settings_service.py`)
answers *«which currency does this user's portfolio report in?»* with an explicit chain:

1. the per-user `UserSettings.base_currency` — wins whenever a settings row exists;
2. the global `default_currency`;
3. `"EUR"` as the last-resort constant.

New `UserSettings` rows are seeded **from** the global defaults at creation (`get_or_create_user_settings`). So the
global default reaches users who never chose, while an explicit user choice always wins afterwards.

!!! example "Two users, one instance"

    The administrator sets **Default Currency** to `CHF`. A user created afterwards gets a row with `CHF` and reports
    in `CHF`. Another user picks `USD` in Preferences: their reports use `USD`, whatever the global default says later.

---

## 📏 Rules

- **Always call the helper.** There is no `base_currency` global key: code that needs «the user's base currency» calls
  `get_effective_base_currency()`. Its consumers are `financial_math/portfolio/engine.py`,
  `portfolio/lots_analysis_service.py` and `portfolio/data_access.py`, under `backend/app/services/`.
- **ISO 4217 codes only.** Both values are written only as alphabetic ISO 4217 codes: the global `default_currency`
  through the settings layer's own check (`GLOBAL_SETTINGS_CONSTRAINTS`, format `currency`), a user's `base_currency`
  (`PUT /settings/user`, the welcome flow) through `IsoCurrencyCode`.

??? info "Data from an earlier version"

    A stored `base_currency` may hold a value that is not an ISO code, such as `978` or `XYZ`, written by an API client
    when the field checked only its length. The stored-currency check reports it: see
    [Currency Codes That Are Not ISO Codes](../../../admin/cli_tools/currency_codes.md#currency-codes).
