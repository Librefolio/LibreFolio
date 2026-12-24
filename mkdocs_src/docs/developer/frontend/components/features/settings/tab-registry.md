# 🗂️ Tab Registry and Settings Page

The tabs of the Settings page are a registry, and the page is its runtime: it names no tab itself. This page covers
the registry, its groups, what the page does with them, and how to add a tab.

```mermaid
flowchart LR
    R["SETTINGS_TABS<br/>SETTINGS_TAB_GROUPS"] --> B["settingsBar()"]
    P["settingsPaths.ts"] --> R
    B --> T["Top bar"]
    B --> S["Second bar"]
    R --> Body["Active tab body"]
```

---

## 🗂️ Tab registry {: #tab-registry }

`SETTINGS_TABS` in `lib/features/settings/settingsTabs.ts` lists the tabs.
`routes/(app)/settings/[...path]/+page.svelte` draws its two bars and the active body from that list. Each entry is a
`SettingsTab`:

| Field | Role |
|---|---|
| `id` | The suffix of its `settings-tab-{id}` test id, and the `?tab=` value that `/settings?tab=<id>` links carry |
| `path` | Its address, from the table of `settingsPaths.ts`: `/settings/<tab>`, or `/settings/admin/<tab>` for a member of Administration |
| `labelKey` | Catalogue key of the label, drawn as `$_(labelKey)` on the tab and in the heading shown on a phone |
| `icon` | Lucide icon of the tab button |
| `order` | Position in the bar, left to right; for a member of a group, in the group's second bar |
| `component` | The tab body |
| `visible?(ctx)` | Who sees the tab; when absent, everyone does |
| `props?(ctx)` | Props spread on the body |
| `group?` | The `id` of the [group](#tab-groups) of `SETTINGS_TAB_GROUPS` the tab belongs to: the top bar shows the group as one entry, and a second bar lists its members |
| `badge?(ctx)` | The number its button shows, none for `0`; a group's entry shows the sum of its visible members' |
| `prefetch?(ctx)` | What the page starts loading before the tab is opened, so that `badge` can count: run when the page opens, and again when the context changes, for every visible tab that has one |
| `alignEnd?` | On a wide screen, starts the right-hand side: this entry and every entry after it sit on the right (`sm:ml-auto` on its button). One tab or one group carries it: the `administration` group, and no tab |

`ctx` is a `SettingsTabContext`, `{isSuperuser}`, which the page derives from the auth store
(`$auth.user?.is_superuser ?? false`). The registry holds nine tabs:

| `id` | `order` | Body | Visible to | `group` | Extras |
|---|---|---|---|---|---|
| `profile` | 10 | [`ProfileTab`](profile.md#profiletab) | everyone | — | — |
| `preferences` | 20 | [`PreferencesTab`](preferences.md) | everyone | — | — |
| `plugins` | 25 | `PluginSettingsTab` | everyone | — | — |
| `about` | 30 | [`AboutTab`](about.md#abouttab) | everyone | — | — |
| `admin` | 100 | [`GlobalSettingsTab`](global-settings.md#globalsettingstab-admin-only) | administrators | `administration` | Label `settings.globalSettings` (*Global Settings*), icon `Settings2`; `visible: (ctx) => ctx.isSuperuser`; `props: (ctx) => ({canEdit: ctx.isSuperuser})`; `badge: () => securityChecks.noticeCount('admin')` |
| `users` | 110 | [`UsersTab`](users.md#userstab) | administrators | `administration` | `visible: (ctx) => ctx.isSuperuser` |
| `backup` | 120 | `BackupTab` | administrators | `administration` | `visible: (ctx) => ctx.isSuperuser`; `badge: () => securityChecks.noticeCount('backup')` |
| `email` | 130 | `EmailSettingsTab` | administrators | `administration` | `visible: (ctx) => ctx.isSuperuser` |
| `security` | 140 | [`SecurityTab`](security.md#securitytab) | administrators | `administration` | `visible: (ctx) => ctx.isSuperuser`; `badge: () => securityChecks.attentionCount` |

The Global Settings tab has the id `admin`, so its address names what it holds: `/settings/admin/global`; its icon
is `Settings2` because the group carries the `Shield`.

Where the bodies live:

- Five bodies are in `lib/features/settings/tabs/`, the Security tab's in `lib/features/settings/security/`.
- The Plugins tab's body is `lib/features/plugin-settings/PluginSettingsTab.svelte` (label `pluginSettings.tab.label`):
  see [Plugin Settings › The Interface](../../../../architecture/patterns/plugin_settings/interface.md#interface). It takes no
  props: every user sees it, and the catalogue the API returns already says which fields this user may change.
- The Backup tab's body is `lib/features/backup/BackupTab.svelte` (label `backup.tab`).
- The Email tab's body is `lib/features/email/EmailSettingsTab.svelte` (label `email.tab.label`): see
  [The Email Tab](../../../../backend/email/frontend.md#email-tab).

### 👥 Groups {: #tab-groups }

`SETTINGS_TAB_GROUPS`, in the same module, holds the groups of the top bar, each a `SettingsTabGroup`,
`{id, labelKey, icon, path, alignEnd?}`. There is one, `administration`: label `settings.administration`
(*Administration*), icon `Shield`, path `/settings/admin`, `alignEnd: true`.

- Its members are `admin`, `users`, `backup`, `email` and `security`; `profile`, `preferences`, `plugins` and `about`
  belong to no group.
- A group's `id` is a `?tab=` value and a test-id suffix too (`settings-tab-administration`): it is URL-safe, and no
  tab's `id`.

`settingsBar(tabs, groups, ctx)` gives the entries of the top bar, `SettingsBarEntry[]`, as a new array, and leaves the
lists it is given as they were:

- the tabs of `visibleSettingsTabs(tabs, ctx)`, by `order`, each a `{kind: 'tab', tab}` entry;
- except the visible members of a group, gathered into one `{kind: 'group', group, members}` entry placed where its
  first visible member would be, `members` being its visible members by `order`;
- a group without a visible member has no entry, and a tab whose `group` names none of `groups` stays a tab entry.

A regular user's bar is `profile`, `preferences`, `plugins` and `about`: every member of `administration` is an
administrator's, so the group has no entry for them. An administrator's bar ends with `administration` and its five
members.

## 🖥️ The page {: #settings-page }

The page is the runtime of the registry, written in Svelte 5 runes.

**The bars.**

- **Top bar**: `settingsBar(SETTINGS_TABS, SETTINGS_TAB_GROUPS, ctx)`, handed to `TabBar` with the labels hidden on a
  phone (`hideLabelOnMobile`). A tab entry is drawn as its tab (`settings-tab-{id}`, its icon, `$_(labelKey)`); a
  group entry with the group's icon and label, and the test id `settings-tab-{groupId}`.
- An entry whose tab or group has `alignEnd` gets `sm:ml-auto`. The top bar selects the entry of the open tab: the tab
  itself, or the group of the open member.
- **Second bar**: while the open tab is a member of a group with at least two visible members, a second `TabBar`,
  inside `data-testid="settings-subtabs"`, lists those members. Each has its own `settings-tab-{id}`, icon, label
  (hidden on a phone too) and badge; the open one is selected.
- The second bar takes the same props (`hideLabelOnMobile`, `scrollable`) and the same colour roles as the top bar.
- A group with one visible member gets no second bar: its entry opens that member directly, and the member has no
  `settings-tab-{id}` of its own. No context of the real registry makes such a group (a regular user sees no member
  of `administration`, an administrator all five), but the page handles it, as its tests show on a registry of their
  own.
- **Both bars are `scrollable`**: entries that do not fit the card (French or Spanish on a narrow screen) scroll
  sideways instead of being cut by the card's `overflow-clip`. The active one stays whole in view, and the sides that
  hide entries fade (see [Scrollable tab bar](../../core-ui/toolbar.md#tabbar-scrollable)).

**Clicks and body.**

- **Clicks** (`selectTop()`): a tab entry opens its tab. A group entry opens the group's first visible member, unless
  one of its members is open already, which stays, its body not mounted again. A member of the second bar opens that
  member.
- **Body**: the active tab's `component` alone, with `props(ctx)` spread on it. The spread is live: when the auth store
  changes, the body on screen receives the new props.
- The heading shown on a phone names the active tab, a member and never its group: *Global Settings*, not
  *Administration*.

**Addresses.**

- Every tab has one, `path`, and every group too (`/settings/admin`). One route, `settings/[...path]`, serves them all,
  `/settings` included.
- `settingsPlaceOf(pathname, tabs, groups)` reads an address back: the page, a tab, a group, or nothing the registry
  knows.
- An address opens its tab at the first render and whenever it changes (Back, Forward, a link); a group's address opens
  its first visible member.
- Choosing a tab writes its address with `goto(path, {noScroll, keepFocus})`, as a new entry of the history.
  `/settings` opens the first tab and keeps its address.
- An unknown address, or the address of a tab this user cannot see once the user is known, goes back to `/settings`
  (`replaceState`).
- Links never write an address by hand: `settingsTabHref(id, query?)` of `settingsPaths.ts`, a module that imports no
  tab body.

**Active tab** — always a tab, never a group.

- At `/settings`, the first visible tab, unless a `?tab=` query names a visible tab or a group. The address then
  becomes the tab's own (`replaceState`).
- A member's `id` opens that member inside its group (with the second bar when the group has two visible members or
  more); a group's `id` its first visible member (`?tab=administration` opens `admin`, for an administrator).
- The choice runs in `$effect.pre`, so the tab that `?tab=` names is the first body mounted: the default body never
  mounts, not even for an instant.
- A `?tab=` value is applied once: a later page update that keeps it does not take back the tab the user picked. A new
  value, or the same one after a tab's address, is applied again.
- An unknown id, the id of a tab this user cannot see, or that of a group with no visible member, is ignored: a regular
  user's `?tab=admin` or `?tab=administration` opens `profile`, and the body of Global Settings never mounts for them.
- A `?tab=` naming a tab that becomes visible later (the user is promoted while on the page) is applied when the tab
  appears, inside its group. If the active tab stops being visible, the first visible tab opens.

**Badges and prefetch.**

- **Badges**: a tab entry shows its `badge(ctx)`, a group entry the sum of its visible members', and `TabBar` draws
  none for `0`. They are read while the bars are derived, so a badge follows the reactive state it reads: a count that
  arrives after the first render shows at once.
- **Prefetch**: an `$effect` calls the `prefetch(ctx)` of every visible tab that has one, when the page mounts and
  again whenever the context changes (a promotion included, which prefetches the tab that has just appeared). It never
  runs for a tab this context does not show.
- The calls run inside `untrack()`: a prefetch reads the state it fills (`ensureLoaded()` reads the security checks'
  `status`), and a tracked read would run the effect again each time that state moves — after a failure, a new
  request, in a loop.
- So nothing else prefetches again: not a change of tab, of group or of `?tab=`, nor a change of the state a prefetch
  reads.

---

## ➕ Adding a tab {: #adding-a-tab }

A tab takes one entry in `SETTINGS_TABS`, its address in `SETTINGS_TAB_PATHS` of `settingsPaths.ts`, and the import
of its body. The `users` entry, a tab only administrators see, in the `administration` group, is a complete example:

```ts
import {Users} from 'lucide-svelte';
import UsersTab from '$lib/features/settings/tabs/UsersTab.svelte';

export const SETTINGS_TABS: readonly SettingsTab[] = [
    // profile (10), preferences (20), plugins (25), about (30), admin (100, administration)
    // Administrators only: the accounts and every account link.
    {id: 'users', labelKey: 'settings.users', icon: Users, path: SETTINGS_TAB_PATHS.users, order: 110, component: UsersTab, visible: (ctx) => ctx.isSuperuser, group: 'administration'},
];
```

- **`order`**: a free number between the neighbours. The orders leave gaps, so no other tab is renumbered; 110 puts
  `users` after Global Settings (100) in the group's second bar.
- A tab without a `group` and with an `order` between 30 and 100 lands after About, on the left; above 100, after the
  group's entry, which sits where its first member (100) would be, so on the right. Every `order` is unique.
- **`path`**: `/settings/<tab>`, or `/settings/admin/<tab>` for a member of `administration`, written once in
  `SETTINGS_TAB_PATHS`.
- **`visible`**: `(ctx) => ctx.isSuperuser` keeps the tab out of a regular user's bars altogether, and a `?tab=`
  naming it is ignored for them. Leave `visible` out for a tab everyone sees.
- **`group`**: `'administration'` for a tab that looks after the instance: it has no button of its own in the top bar,
  and shows in the group's second bar. Leave it out for a tab of the top bar.
- **`props`**: only when the body depends on the context, as `admin` does for `canEdit`
  ([GlobalSettingsTab](global-settings.md#globalsettingstab-admin-only) says what `canEdit` changes).
- **`badge` and `prefetch`**: only for a tab whose button counts something: `admin`, `backup` and `security`, which
  share one prefetch (`securityChecks.ensureLoaded()`, for an administrator). `badge` reads a reactive count
  synchronously, `0` until there is one.
- `prefetch` starts what the count needs, does nothing for a context the tab is not for, and nothing again once
  loaded, as `securityChecks.ensureLoaded()` does.
- **`alignEnd`**: one tab or one group carries it, the `administration` group; no tab does, though the page honours a
  tab's.
- **`id` and `labelKey`**: the `id` is unique, made of lowercase letters, digits and dashes, starts with a letter, and
  is no group's `id`; the `labelKey` is a sentence in all four catalogues.

---

## 🧪 Tests {: #tab-registry-tests }

| File | Action | What it covers |
|---|---|---|
| `lib/features/settings/settingsTabs.test.ts` | `./dev.py test front-utility core-unit` | The registry's content, ids, orders, labels in four catalogues, the group, `settingsBar()` |
| `routes/(app)/settings/[...path]/page.tabs.test.ts` | `./dev.py test front-utility component-unit` | The page on a registry of its own, then on the real one |

**`settingsTabs.test.ts`** pins the content of the registry through its `TODAY` table. A new tab adds:

- its row in `TODAY`, in the same change;
- its id to the `CONTEXTS` and `BARS` lists of those who see it and, when it joins the group, to `ADMINISTRATION`;
- a `vi.mock` of its body module, like the others. The cases that list the real tabs by name follow it.

What the file checks:

- `users`: STAB-01, hidden from a regular user; STAB-02, order 110 after `admin`, both members of the group.
- `admin`: hidden from a regular user, shown to an administrator, its `props` `{canEdit: isSuperuser}`.
- STAB-03 to STAB-14: the ids, the orders and the labels in the four catalogues; one group, its label, icon and
  members; no tab with `alignEnd`; `admin`, `backup` and `security` the only tabs with a badge and a prefetch; the bar
  of each context.
- STAB-15: the badge of `admin` and of `backup` counts its own notices.
- STAB-14: no `administration` entry nor any of its members in a regular user's bar, the entry once in an
  administrator's, `admin` its first member.
- SBAR-01 to SBAR-05: `settingsBar()` on lists of its own.

**`page.tabs.test.ts`** tests the page on a registry of its own, with two groups: `crew`, and `office`, which has one
visible member for a regular user. Its counts live in a reactive box.

- SPAGE-01 to SPAGE-21: the top bar, the second bar and its clicks, `?tab=` naming a member or a group, the badges
  and their sums, the prefetch at the start, again for a new context and never otherwise.
- SPAGE-22 to SPAGE-24 render the page on the real registry: a regular user's page with neither
  `settings-tab-administration` nor `settings-tab-admin`, **Profile** open.
- They also check that `?tab=admin` and `?tab=administration` open **Profile** for a regular user, the Global Settings
  body never mounted, and Global Settings, with `canEdit: true`, inside its group for an administrator.

How the file mocks the registry:

- It loads the real `settingsTabs` module (`importOriginal`), which imports every body.
- The mocked module's `SETTINGS_TABS` and `SETTINGS_TAB_GROUPS` are getters, answering the real lists while a case
  sets `mocks.registry.real` and the synthetic ones otherwise.
- Each real body is a probe named by its module (`mocks.realBodies`). A new tab adds its body there, with its
  `vi.mock`; a store the registry imports gets a no-op stand-in, as `securityChecks` does.

---

## 🔗 Related

- 📐 **[Layout and fields](layout-and-fields.md)** — the shell and field components the tab bodies use
- 🛡️ **[Security tab](security.md#securitytab)** — the checks behind its badge, and the store the other badges read
