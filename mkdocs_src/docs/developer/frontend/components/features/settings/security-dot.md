# 🔴 The Sidebar's Security Dot

The [Security tab](security.md#securitytab)'s count, shown to an administrator on every page of the app shell.

---

## 🔴 The sidebar's dot {: #security-attention-dot }

An administrator sees the tab's count from every page of the app shell, in two places:

- as a dot on the sidebar's connection line, `lib/components/layout/ConnectionSecurityIndicator.svelte`;
- on a phone, on the menu button of [`Header.svelte`](../../index.md#app-header).

Both only read `securityChecks` and the auth store. Neither has a branch for the managed profile: the dot is the same
there.

```mermaid
flowchart LR
    Line["Sidebar line"] -- "ensureLoaded()" --> Store["securityChecks"]
    Store --> Dot["dot + link"]
    Store --> Burger["phone menu dot"]
    Settings["Settings prefetch"] -- "shares the read" --> Store
```

### 👤 Who sees it {: #security-dot-who }

- `isAdmin` is `$auth.user?.is_superuser === true`. The line's count, `attention`, is `securityChecks.attentionCount`
  for an administrator and `0` for anyone else.
- Its severity is `securityChecks.attentionSeverity` while `attention > 0`, none otherwise.
- The role is checked in the components, not in the store: `securityChecks` forgets its answer when the account
  changes (`reset()`, registered with `registerClientSessionReset('securityChecks', …)`).
- A read still on its way for the account that left is dropped through `isClientSessionCurrent(generation)`. So a
  member who signs in after an administrator in the same tab finds the store empty, and is shown none of it anyway.

### 📥 One read per page load {: #security-dot-read }

- An `$effect` of the line calls `securityChecks.ensureLoaded()` for an administrator, inside `untrack()`, for the
  reason the [page's prefetch](tab-registry.md#settings-page) is untracked: `ensureLoaded()` reads the store's
  `status` and moves it.
- The effect depends on `isAdmin` alone. The sidebar belongs to the app shell, on every page and on a phone too
  (off-screen until the menu opens).
- `ensureLoaded()` reads nothing more once a read has succeeded: one read per page load, on its first page.
- A failed read is not retried by the line: the next page load retries it, and so do Settings (its prefetch and the
  tab's mount) and **Try again**.
- Anyone else never asks: no request to `GET /api/v1/security/checks`, which would answer them `403`. The header never
  asks either: it reads what the line loaded.

### 🏷️ The root {: #security-dot-root }

The root, `connection-security`, publishes, beside `data-level`, `data-reason` and `data-server-checked`:

- `data-security-attention`, the count (`0` for anyone not an administrator, and until the answer);
- `data-security-severity`, `error`, `warning` or `none`;
- `data-security-checks`, where the checks stand.

| `data-security-checks` | When |
|---|---|
| `off` | Anyone not an administrator |
| `pending` | An administrator, until the first answer |
| `ready` | From the first answer on (while **Check again** reloads, and after a later reload failed, too) |
| `error` | The first read failed and nothing has answered yet |

The expression is
`!isAdmin ? 'off' : securityChecks.answered ? 'ready' : securityChecks.status === 'error' ? 'error' : 'pending'`.
Invisible to the user, it is there for the tests and the gallery to wait on the checks instead of guessing a delay.

### 🔴 The dot, its name and its link {: #security-dot-look }

- **The dot**, `connection-security-attention-dot`: on the corner of the level's icon, inside the toggle
  (`connection-security-toggle`), with `data-severity` the severity and `aria-hidden="true"`.
- It is drawn while `attention > 0`, with the sidebar expanded or collapsed. A dot, not a number: `bg-lf-bar-danger`
  for an error, `bg-lf-bar-warning` for warnings only, with a `ring-2 ring-lf-bar` in the bar's colour that cuts it out
  of the icon.
- **The name.** Colour is not the only sign (WCAG 1.4.1): while `attention > 0`, the toggle's `aria-label` is
  «‹level label› — ‹attention text›», expanded and collapsed, and its `title` the same when collapsed.
- The attention text is `$_('connectionSecurity.attention', {values: {count}})`, an ICU plural in the four catalogues
  of the `app` subsystem (*1 security warning*, *2 security warnings*: the errors are counted in it).
- Without attention the toggle is named by the level label in `aria-label` and `title` when collapsed, by its visible
  label when expanded.
- **The link**, `connection-security-attention-link`: in the details, after the reason and before the administrator's
  cookie line and the docs link.
- It is an `<a href="/settings/admin/security">` (`settingsTabHref('security')`) whose text is the attention text after
  a `ShieldAlert` icon, with `data-severity` the severity and its border and icon in `lf-bar-danger` or
  `lf-bar-warning`.
- A click calls `closeDetails()` while the app navigates to the tab.

### 📱 The menu button {: #security-dot-menu }

On a phone the sidebar, and the line with it, hide behind `mobile-menu-toggle`.

- Its dot, `mobile-menu-security-dot`, is drawn while the connection is insecure or an administrator's `totalCount`
  (checks and notices) is above `0`: one dot either way.
- Its `data-severity` is `error` when the connection is insecure or `totalSeverity` is `error`, `warning`
  otherwise; `bg-lf-danger` or `bg-lf-warning`, with `ring-2 ring-lf-header` and `aria-hidden="true"`.
- The button's `aria-label` starts with `$_('nav.toggleMenu')`, the translated «Toggle menu», a key of the base
  catalogue.
- It is followed by the insecure level's label when the connection is insecure, and by the attention text with
  attention, each after « — ». With notices among them the text is `settings.attention.count` with `totalCount`
  (*3 things to look at*).

### ⚙️ The Settings entry {: #security-dot-settings }

The sidebar's **Settings** entry carries a dot, `sidebar-settings-attention-dot`, while an administrator's
`totalCount` is above `0`: the start of the path of dots that leads to the row to look at.

- On the corner of the entry's icon, which does not change, with `data-severity` the `totalSeverity`.
- The entry's name adds `settings.attention.count` for a screen reader.
- It only reads the store: the connection line, above it, loads it.

---

## 🧪 Tests {: #security-dot-tests }

`./dev.py test front-utility component-unit` runs `lib/components/layout/ConnectionSecurityIndicator.test.ts`,
`lib/components/layout/Sidebar.attention.test.ts` (the Settings entry's dot) and
`lib/components/layout/Header.test.ts` (the latter also in `onboarding-component-unit`).

- Each file fakes the checks' store over a reactive box: one list of findings from which `findings`, `attentionCount`
  and `attentionSeverity` derive as in the real store, with `ensureLoaded` and `reload` spied and the answer landed by
  the case.
- Each gives `connectionSecurity.attention` an ICU message of its own, so that a name reads the key, the plural branch
  and the count, never a translation.

### 🔴 The dot's describes

In `ConnectionSecurityIndicator.test.ts` the describe «the security-attention dot» is the last but one; in
`Header.test.ts` the describe «Header menu dot: an administrator's security attention» is the last.

The line, 6 cases:

- an administrator with warnings: `2` and `warning` on the root, the dot in the toggle, the count in the name, the
  link after the reason, which closes the details;
- with an error among them: `error` on the root and the dot;
- with infos only: `0` and `none`, no dot nor link, the name without attention, expanded and collapsed;
- a member over a store holding an administrator's warnings: `0` and `none`, no dot nor link, and no call of
  `ensureLoaded()`, `reload()` or the generated client;
- collapsed: the dot, and the singular in the name and the title;
- an administrator's line asking the store once from its mount and following the answer when it lands.

The header, 6 cases:

- an administrator with warnings, then with an error among them, on a secure connection: the dot and its severity, the
  count appended to the name, nothing for infos only;
- a member on an insecure connection: the insecure-connection dot, `data-severity="error"`, nothing about the checks
  in the name;
- an administrator with warnings on an insecure connection: one dot, `error`; the name carries the level, then the
  count;
- a member over an administrator's warnings, then an administrator signed in on the same header, the control;
- notices beside the checks: a notice alone draws the dot, and the name counts checks and notices together.

The header never calls `ensureLoaded()` nor `reload()`.

### 🏷️ The root signal and the menu's name

The last describe of the indicator's file, «the checks signal on the root», has 10 cases:

- a member over a store that holds the answer, a failed first read or a read under way, and nobody signed in: `off`
  each time, and a member's line never asks the checks;
- an administrator before the answer: `pending`, the line's own request having moved the store to `loading`;
- an answer already there at mount: `ready`, an answer with nothing to look at included;
- `pending` then `ready` when the answer lands;
- `ready` kept during a **Check again** reload and after a later reload failed;
- a first read that failed: `error`, and no second request.

Inside the header's dot describe, «the burger's name starts with the translated «toggle menu»» has 4 cases:

- a member on a secure connection (the first part alone) and on an insecure one (then the level);
- an administrator with warnings, on a secure connection (then the count) and on an insecure one (the level, then the
  count, in that order).

The describe gives `nav.toggleMenu` a marker of its own (`⟦nav.toggleMenu⟧`, through `addMessages`), so that the name
must start with that key's text and not with a literal.

### 🌐 End to end

`./dev.py test front-utility connection-security` runs `frontend/e2e/layout/connection-security.spec.ts` on the
desktop and the mobile projects.

Its describe of the administrator's security dot runs under a loopback name, where the browser adds no
open-registration finding of its own, and reads the root's two attributes, the dots and the link:

- **ADOT-E-01**, the test server as it is: `accounts.login_limit` is a warning on every test server
  (`dev.py server --test` sets `LIBREFOLIO_LOGIN_LIMIT=off`), read first as a precondition.
    - The page reads the checks once, and the line's count and severity are those of that very read
      (`platform.client_address` may differ from one server process to another), with, on a phone, the burger's dot.
    - Its link opens **Settings › Administration › Security** and closes the details, and the tab lists as many
      errors and warnings without a second read.
- **ADOT-E-02**, stubbed (`page.route`), one error and two warnings, an info and an ok besides: `3` and `error`, the dot
  expanded and, on desktop, collapsed, the burger's on a phone, the link.
- **ADOT-E-03**, stubbed, every check ok: `0` and `none` once the Security tab has settled on the same answer, no dot
  on the line nor, on a phone, on the burger, no link.
- **ADOT-E-04**, stubbed, one warning: `1` and `warning`, on the line and, on a phone, on the burger.
- **ADOT-E-05**, a member: `0` and `none`, no dot, and no read of the checks through a sign-in, a page load and a
  navigation to Settings.

A stubbed case counts one read for its page load, answered by the stub.
