# 🌍 Global Settings Tab

The instance-wide settings, for administrators: `lib/features/settings/tabs/GlobalSettingsTab.svelte`, with the cache
panel in its *Memory* category.

<div class="screenshot-container" style="margin: 1rem 0 2rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 600px;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Global Settings" style="width: 100%; display: block;">
</div>

---

## 🌍 GlobalSettingsTab (administrators only) {: #globalsettingstab-admin-only }

System-wide configuration with a lock toggle, by category (each with its own entry in the
[`SettingsCategoryNav`](layout-and-fields.md#settingscategorynav), prefix `global-settings`):

| Category | Settings |
|---|---|
| `session` | `session_ttl_hours` |
| `security` | `registration_mode`, [`password_login`](#password-login), `require_email_verification` |
| `sync` | `scheduler_enabled` (the scheduler's other keys through `SchedulerConfigModal`), `update_check_enabled` |
| `memory` | `max_file_upload_mb`, `storage_limit_mb`; the [cache panel](#cachepanel) |
| `defaults` | The new-user defaults: `default_currency`, `default_language`, `default_theme`, `default_chart_line_shape` |
| `other` | Any other app-wide setting |

**Who sees it.** Only a superuser has this tab. Its entry in the [tab registry](tab-registry.md#tab-registry)
(`admin`, labelled *Global Settings*) has `visible: (ctx) => ctx.isSuperuser`, like every other member of the
`administration` [group](tab-registry.md#tab-groups), of which it is the first.

- A regular user has no group at all, and a `?tab=admin` opens their `profile`
  ([The page](tab-registry.md#settings-page)).
- The entry passes `canEdit` through `props: (ctx) => ({canEdit: ctx.isSuperuser})`, so the tab always gets
  `canEdit: true` on screen.
- With `canEdit: false` it would show a read-only indicator (`settings-readonly-indicator`) instead of the lock toggle
  (`settings-lock-toggle`) and the bulk Save/Undo/Reset actions: a branch the interface does not reach.
- Hiding the tab hides no value: the app reads the global settings for every signed-in user, through
  `GET /api/v1/settings/global` ([Settings System](../../../../architecture/settings/index.md)).

**Shared wrappers.** For the four new-user defaults (`default_language`, `default_currency`, `default_theme`,
`default_chart_line_shape`) and for `registration_mode`, the tab reuses the **same shared `Setting*` wrappers as the
PreferencesTab**. It passes the `embedded` prop ([Field Components](layout-and-fields.md#field-components)) so they
sit inside the tab's own cards without double separators.

### 💾 Space limit {: #space-limit }

`storage_limit_mb`, in the *Memory* category, is a `SettingNumber` (default `0`, no limit). It is named and explained
as in Files › Advanced (`storage.limit.label`, `storage.limit.hint`, through the label and hint override maps).

The hosting provider can fix it with `LIBREFOLIO_STORAGE_LIMIT_MB`. The tab learns it from the same answer as the space
bar, `limit_locked` of `GET /backup/instance/storage` (`getInstanceStorage`). Then:

- the field is disabled even with the tab unlocked, and its hint becomes `storage.limit.locked`;
- **Reset All to Defaults** skips it;
- its card `global-setting-storage_limit_mb` carries `data-locked="true"` (`"false"` otherwise).

**Open the settings** on a refusal of the limit links `/settings/admin/global?setting=storage_limit_mb`
(`STORAGE_LIMIT_SETTINGS_HREF`).

- Once the list is in, `?setting=<key>` selects the row's category, brings the row into view and highlights it
  (`data-highlighted="true"`), once per value.
- The lock stays closed: the administrator opens it by hand.
- A key the tab hides, or no row, changes nothing.

### 🔔 Update check {: #update-check-switch }

`update_check_enabled`, in the *Update Job* category, is a `SettingToggle` (default on) for the
[update check](../../../../architecture/security/deployment.md#update-check-gate). On a managed instance
(`managedConfirmed()`):

- the switch is disabled, the hint becomes `updateCheck.settingLocked`, and **Reset All to Defaults** skips it;
- its card `global-setting-update_check_enabled` carries `data-locked="true"` (`"false"` otherwise).

After a save that includes it, the tab calls `instanceConfig.load({force: true})`, so the changelog's button
follows on this page load.

### 🚪 Registration mode {: #registration-mode }

`registration_mode`, in the *Security* category, is a `SettingSelect` with three options, `open`, `invite` and
`disabled` (`settings.registrationModes.*`: **Open**, **By invitation**, **Closed**).

- Its default is `invite` (`SETTING_DEFAULTS`, as in `GLOBAL_SETTINGS_DEFAULTS`): **Reset to Default** and **Reset All
  to Defaults** propose `invite`, also on an instance that holds `open`.
- `lib/features/settings/registrationMode.ts` is the one place that knows the mode: the options, the variable and what
  a save does, shared with the [Users tab](users.md#userstab).

The server variable `LIBREFOLIO_REGISTRATION` can pin it
([Registration Modes](../../../../architecture/access_control/registration.md#registration-modes)). The tab learns it from the
[instance configuration](../../../state/app-state/instance-config.md#instance-config),
`instanceConfig.config.accounts.registration_locked`:

- **Locked by the variable**: the select shows the mode in force, `instanceConfig.config.accounts.registration_mode`,
  not the stored row. It is disabled even with the tab unlocked.
- Its hint becomes `settings.lockedByEnv` with `{variable: LIBREFOLIO_REGISTRATION}` (*Set on the server by
  LIBREFOLIO_REGISTRATION: change it there.*), and **Reset All to Defaults** skips it.
- Its card, `global-setting-registration_mode`, carries `data-locked="true"` (`"false"` otherwise).
- **A save that meets the lock anyway** — for example before the configuration arrived — gets `409`
  `SETTING_LOCKED_BY_ENV`; the tab shows `settings.lockedByEnv` with the `variable` of the answer.
- **After a save that includes `registration_mode`**, alone or with **Save All**, the tab calls
  `instanceConfig.load({force: true})`.
- So the login page's **Register here**, the `/invite` page, the
  [open-registration warning](../auth/after-login.md#open-registration-notice) and the Security tab's
  [finding](security.md#securitytab) of the same name, with its badge, follow the new mode on this page load.

### 🔑 Who signs in with a password {: #password-login }

`password_login`, in the *Security* category, exists only where a
[sign-in provider](../../../../architecture/security/sign-in-provider.md) is configured: without one the server does not list
it. It is a `SettingSelect` with `on`, `admins` and `off`. `lib/features/settings/passwordLoginMode.ts` knows its rules.

- **The value shown is the rule in force**, `mode` of `GET /settings/global/password-login`, not the stored one.
- **A choice the server would refuse** is off, with its reason under the row (`password-login-refused`, its code in
  `data-code`). `off` on a managed instance is not listed at all.
- **Pinned by `LIBREFOLIO_PASSWORD_LOGIN`**, or when the server's answer cannot be read, the row is read-only
  (`data-locked="true"`) and **Reset All to Defaults** skips it.
- **A narrower rule asks first**, from its own Save and from **Save All**. The state is read again, then
  `PasswordLoginConfirm` (`password-login-confirm`, `data-mode`) names every account left without a way in
  (`password-login-left-out`, `data-count`). A wider rule is saved at once.
- **A refusal of the save** (`409` `PASSWORD_LOGIN_NO_ADMIN` or `PASSWORD_LOGIN_NOT_PROVEN`) shows the same words, and the
  row goes back to the rule in force.
- After a save the tab reads the rule again and calls `instanceConfig.load({force: true})`: Profile, Users and the login
  page follow it.

---

## 🧹 CachePanel {: #cachepanel }

`CachePanel.svelte` shows the status of every named backend cache (the theine registry): name,
`current_size / maxsize`, and a human-formatted TTL, refreshed on demand.

- It sits in the Memory category of the Global Settings tab, so only administrators see it, although
  `GET /api/v1/settings/cache/status` answers any authenticated user.
- The per-cache **Clear** and **Clear all** buttons appear only when the `canEdit` prop is set: the tab passes
  `canEdit && !isLocked`, so it mirrors the Global-settings lock.
- Both clear actions pass through a danger confirmation modal: after a clear, the next fetch hits the providers again.

Backend contract: [Cache Registry & Admin](../../../../architecture/settings_cache.md).
