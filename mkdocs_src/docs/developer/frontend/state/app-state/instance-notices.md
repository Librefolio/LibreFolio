# 📢 Instance notices {: #instance-notices }

`instanceNotices` (`lib/features/instance/instanceNotices.svelte.ts`) is the registry of the messages about the
instance shown above every page of the app shell. **A feature registers its notice; nobody edits the layout to add
one.** `InstanceNotices.svelte` (`lib/features/instance/components/`) shows the registry: `routes/(app)/+layout.svelte`
renders it once, inside the shell's `<main>`, after the bootstrap banner and before the page. The Welcome page, which
has no shell, shows no notice. Paths are relative to `frontend/src/`.

---

## ➕ Register a notice {: #register }

The `assets` keys below are illustrative:

```ts
import {instanceNotices} from '$lib/features/instance/instanceNotices.svelte';

instanceNotices.show({
    id: 'assets.disallowedProviders',
    severity: 'warning',
    messageKey: 'assets.notices.disallowed',
    params: {count: 3},
    dismissible: true,
    action: {labelKey: 'assets.notices.review', href: '/assets'},
});

instanceNotices.hide('assets.disallowedProviders');
```

| Field of a notice | Meaning |
|-------------------|---------|
| `id` | Stable and unique; it starts with the owner's area, such as `assets.disallowedProviders` |
| `severity` | `info`, `warning` or `danger` |
| `messageKey`, `params` | The i18n key of the message, and its ICU parameters |
| `dismissible` | The user may close it, until the next page load |
| `action` | An optional link after the message: `{labelKey, href}`, with `href` a path inside the app |

| Member | Effect |
|:-------|:-------|
| `show(notice)` | Adds a notice, or replaces the one with the same `id` in place |
| `hide(id)` | Removes it. A notice hidden and shown again is visible again, even if the user had closed it |
| `dismiss(id)` | The user closing a `dismissible` notice: closed until the next page load, unless it is shown again as not dismissible |
| `clear()` | Removes every notice; also runs when the signed-in account changes, signing out included (`registerClientSessionReset('instanceNotices', clear)`) |
| `list` | The notices to show: not closed, `danger` first, then `warning`, then `info`; within a severity, in the order first shown |

The feature that registers a notice decides who sees it (it knows the user and their role) and hides it when the
condition is gone. Two features register one: the catch-up of the prices
([Updating prices…](../../components/features/live-ticker/price-refresh.md#price-refresh)) and the
[open-registration warning](../../components/features/auth/after-login.md#open-registration-notice) (`accounts.openRegistration`,
for administrators).

---

## 🎨 How they render {: #render }

- Without notices, nothing. Otherwise a `<section data-testid="instance-notices">`, labelled by
  `instance.notices.label`, holds one `instance-notice` per notice, with `data-notice-id` and `data-severity`:
  `role="alert"` for `danger`, `role="status"` otherwise. The link is `instance-notice-action`, the close button
  `instance-notice-dismiss`, labelled by `common.close`.
- Colours are colour roles only (`frontend/src/lib/theme/tokens.css`). For each severity X, the notice is
  `bg-lf-X-soft border-lf-X-line text-lf-X-on-soft` and its icon `text-lf-X`. The classes are written whole in
  `NOTICE_CLASSES` and `ICON_CLASSES`, so the colour gates see every class.
