# ⚙️ Settings Components

The Settings page and its tabs: Profile, Preferences, Plugins and About for every user, and the «Administration» group
(Global Settings, Users, Backup, Email, Security) for administrators. The tabs come from one registry; each body is a
component of `lib/features/settings/` or of its own feature.

<div class="lf-screenshot-carousel" data-carousel="settings-main" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="user-preferences" data-title="User Preferences">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="global-settings" data-title="Global Settings (Admin)">
</div>

```mermaid
flowchart LR
    Route["settings/[...path]"] --> Reg["SETTINGS_TABS"]
    Reg --> Everyone["Profile · Preferences · Plugins · About"]
    Reg --> Admin["Administration group"]
    Admin --> Tabs["Global · Users · Backup · Email · Security"]
```

---

## 📚 Pages

- 🗂️ **[Tab registry and page](tab-registry.md)** — `SETTINGS_TABS`, the groups, addresses, `?tab=`, badges, adding a tab
- 📐 **[Layout and fields](layout-and-fields.md)** — `SettingsLayout`, `SettingsCategoryNav`, the `Setting*` field components
- 🎨 **[Preferences tab](preferences.md)** — language, currency, theme, line shape; the onboarding replay list
- 👤 **[Profile tab](profile.md)** — avatar, username, email and its password, password change
- 🌍 **[Global Settings tab](global-settings.md)** — instance settings, space limit, registration mode, cache panel
- 👥 **[Users tab](users.md)** — accounts, `UserRow`, account links table, actions and events
- 🔗 **[Account links](account-links.md)** — invitation and reset-link dialogs, `LinkShare`, the address check
- 🗑️ **[Account deletion and errors](account-deletion.md)** — `AccountDeletionDialog`, `accountErrors.ts`
- 🧪 **[Users tab tests](users-tests.md)** — unit, component and end-to-end tests of the accounts UI
- 🛡️ **[Security tab](security.md)** — the configuration checks, their store and the tab's badge
- 🔴 **[The sidebar's security dot](security-dot.md)** — the checks' count on the sidebar and the phone menu
- ℹ️ **[About tab and legal notice](about.md)** — system information, support, `LegalNotice` and `LegalLinks`

The Plugins, Backup and Email tabs live with their features: see
[Where the bodies live](tab-registry.md#tab-registry).
