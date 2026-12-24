# 🛡️ Security Tab

The administrator's list of what in the instance's configuration needs attention, and the count behind the tab's
badge. Its count also shows outside Settings, as a dot on the sidebar: see [The sidebar's dot](security-dot.md).

```mermaid
flowchart LR
    API["GET /security/checks"] --> Store["securityChecks"]
    Browser["browser state"] --> Store
    Store --> Tab["SecurityTab"]
    Store --> Badge["tab badge"]
    Store --> Dot["sidebar dot"]
```

---

## 🛡️ SecurityTab {: #securitytab }

`lib/features/settings/security/`, the registry's `security` entry: administrators only, no props, with a `badge` and
a `prefetch`.

- It lists the [configuration checks](../../../../architecture/security/configuration-checks.md#configuration-checks) that
  [`GET /api/v1/security/checks`](../../../../architecture/security/configuration-checks.md#security-checks-endpoint) evaluates, and the
  checks that only the browser can make, most severe first.
- Administrator side: «Security» in [Global Settings](../../../../../admin/settings/index.md).

| File | Role |
|---|---|
| `securityChecksApi.ts` | The seam over the generated client: `fetchSecurityChecks()` calls `list_security_checks_api_v1_security_checks_get` once and resolves to `{checks, notices}`: the `items` of the answer as they came, `SecurityCheck[]` (`{check_id, severity, i18n_key, detail}`, `severity` one of `ok`, `info`, `warning`, `error`), and its [notices](../../../../architecture/security/configuration-checks.md#admin-notices), `AdminNotice[]`. `markNoticesSeen()` sends the [seen ones](../../../../architecture/security/configuration-checks.md#admin-notices-seen). A refusal or a network error propagates |
| `securityFindings.ts` | Pure: what the tab lists, from the server's checks and from what only the browser knows |
| `securityChecks.svelte.ts` | The state: one read per page load, shared by the tab, the badges and the [sidebar's dot](security-dot.md#security-attention-dot) |
| `SecurityTab.svelte` | The body |

---

## 🔎 The findings {: #security-findings }

`securityFindings(checks, browser)`, where `browser` is `{registrationMode, registrationLocked, hostname, blockedScripts?}`,
returns `{attention, passed}`, two lists of `SecurityFinding`, `{id, severity, messageKey, params, action?, source}`.
It changes neither of its inputs.

**From the server.**

- `attention`: every check that is not `ok`, its `check_id` as `id`, its `i18n_key` as `messageKey`, a copy of its
  `detail` as `params`, `source: 'server'`.
- They are sorted error → warning → info by a stable sort, so that within a severity the server's order holds.
- `passed`: the `ok` checks, in the server's order, with the severity `info` and never an action; their message is the
  check's own `ok` sentence.

**From the browser.**

- The open registration: `openRegistrationNoticeFor({isAdmin: true, ...browser})`
  ([Open-Registration Warning](../auth/after-login.md#open-registration-notice)), registration `open` reached through a host that
  `isLocalHost()` does not call local.
- Its notice becomes a `warning` with the notice's `id` (`accounts.openRegistration`), `messageKey`, `params` (`{}`)
  and `action`, `source: 'browser'`, and nothing else of it (no `dismissible`).
- Pushed after the server's findings, the stable sort puts it after the server's warnings and before the infos. With
  the mode pinned by `LIBREFOLIO_REGISTRATION` the notice is `auth.notices.openRegistrationLocked`, without an action.
- The finding holds whether or not the notice was closed: the tab does not read the
  [instance notices](../../../state/app-state/instance-notices.md#instance-notices).
- The blocked scripts: when `blockedScripts` (the sources of the scripts the Content-Security-Policy blocked in this
  tab, read by `readBlockedScripts()`) is not empty, a `warning` with the id `platform.blockedScript`
  (`BLOCKED_SCRIPT_ID`).
- Its `messageKey` is `settings.securityTab.blockedScript`, its `params` `{sources}` (the sources joined with `, `); no
  action, `source: 'browser'`, pushed after the registration notice.

**Actions**, the in-app links where a setting of the app fixes the finding (`SERVER_ACTIONS`):

| Finding | Link |
|---|---|
| `email.smtp`, `email.smtp_encryption`, `email.links` | `settings.securityTab.openEmail` (*Open the Email tab*), `/settings/admin/email` |
| `platform.plugin_secrets`, `platform.instance_key_check` | `settings.securityTab.openPlugins` (*Open the plugin settings*), `/settings/plugins` |
| The open-registration finding | Its notice's action, `auth.notices.openRegistrationAction` (*Change who can sign up*), `/settings/admin/global` |

The other checks are fixed in the server's configuration: no link.

**Counts.**

- `attentionCount(findings)`: the errors and the warnings of `attention`, the browser's included, never an info. It is
  the badge.
- `attentionSeverity(findings)`: how serious what `attentionCount` counts is. `'error'` when an attention finding is
  an error, wherever it sits in the list, else `'warning'` when one is a warning, else `null`.
- An info never counts, so `attentionSeverity` is `null` exactly when `attentionCount` is `0`. It changes nothing it
  reads. It is the colour of the [sidebar's dot](security-dot.md#security-attention-dot).

---

## 🗃️ The state {: #security-state }

`createSecurityChecks({fetch?, browser?})` builds a store; `securityChecks` is the app's, created at import, asking
nothing until it is told to.

- Its getters are reactive: `status` (`idle`, `loading`, `ready` or `error`), `checks`, `answered` (true once a read
  has succeeded), `findings`, `attentionCount` and `attentionSeverity`.
- The last three are `securityFindings(checks, browser())`, its count and its severity once `answered`; empty lists,
  `0` and `null` before.
- The notices are apart from them: `notices`, `noticeCount(tab?, section?)` and `hasNotice(id)`. `totalCount` and
  `totalSeverity` add them to the checks, for the dots that lead to Settings.
- `see(tab, section?)` turns [seen notices](../../../../architecture/security/configuration-checks.md#admin-notices-seen)
  off: at once in the store, then on the server with `markNoticesSeen()`. A send that fails is not retried: the next
  read says what the server kept. `BackupTab` calls it when open, `GlobalSettingsTab` when **Update Job** (`sync`) or
  **Memory** is chosen; «All», the view it opens on, calls nothing.
- `ensureLoaded()` reads once: nothing while a read is under way, whose promise concurrent calls share, nor once
  `ready`; again after a failure. There is no retry of its own.
- `reload()` always reads, sharing a read under way. The last checks stay listed meanwhile, and after a failure, which
  only sets `status` to `error`.
- The default `fetch` is `fetchSecurityChecks()`.

**The default `browser()`** takes the registration from `instanceConfig.config.accounts` only once
`instanceConfig.loaded`. Before, the configuration in force is the default one, whose mode is `open`, and an
invite-only instance would warn for nothing. The host is `window.location.hostname`.

As `findings` is computed on each read, the browser's finding follows `instanceConfig`: a save of `registration_mode`
in [GlobalSettingsTab](global-settings.md#registration-mode), which reloads it, adds or removes the finding, badge and
dot included, without a new request.

**The badge.** The registry's `security` entry reads `securityChecks.attentionCount` as its `badge`, summed on the
`administration` entry. Its `prefetch` calls `securityChecks.ensureLoaded()` for an administrator, nothing for a user.

- The page runs the prefetch when it opens, so the number shows before the tab is opened; the tab's own `onMount`
  calls `ensureLoaded()` too.
- The sidebar's connection line has usually asked already, on the first page of the load
  ([The sidebar's dot](security-dot.md#security-attention-dot)): the prefetch and the tab then share its read, or read
  nothing once it has succeeded.
- The store lives as long as the page load: leaving Settings and coming back reads nothing again (unless the last read
  failed); «check again» or a reload of the page does.

---

## 🖥️ The body {: #security-body }

`SecurityTab.svelte`, prop `checks`: the store to show, `securityChecks` unless a test hands its own. The root,
`security-tab`, carries `data-status` (the store's `status`), and `data-busy` and `aria-busy`, true while a read runs.

- **Header** (`security-header`): `settings.securityTab.title` (*Security checks*), `settings.securityTab.description`,
  the docs link `security-docs`, and **Check again** (`security-refresh`, `settings.securityTab.refresh`).
- **Check again** calls `reload()`; it is disabled while a read runs, its icon spinning.
- **Before the first answer** (`idle` or `loading`): `security-loading`, two pulsing placeholder rows.
- **A failed read**: `security-load-error`, `role="alert"`, `settings.securityTab.loadError` (*The security checks could
  not be loaded.*) with **Try again** (`security-retry`, `reload()`). After a failed «check again», the last findings
  stay listed under it.
- **The findings**: one `security-finding` per attention finding, with `data-check-id` and `data-severity`.
- Each shows the severity's icon (`AlertCircle`, `AlertTriangle`, `Info`, hidden from screen readers), and the severity
  in words for screen readers only (`sr-only`, `settings.securityTab.severity.error`, `.warning`, `.info`: *Error*,
  *Warning*, *Information*, then a colon).
- Then the message `$_(messageKey, {values: params})`, and the action as a link (`security-finding-action`).
- **No finding**: `security-all-clear`, `settings.securityTab.allClear` (*Nothing needs your attention.*). An info is a
  finding, so it is not all clear.
- **The passed checks**: a closed `<details>`, `security-passed`, whose summary counts them (a neutral chip and
  `settings.securityTab.passed`, an ICU plural: *1 check passed*, *N checks passed*). It holds one
  `security-passed-check` (`data-check-id`) per `ok` check.
- **Colours**: roles only, after the state convention of `STATUS_TONES` (`lib/theme/toneClasses.ts`), written in the
  component.
- That is a tint per severity, `bg-lf-X-soft text-lf-X-on-soft border-lf-X-line` with `X` `danger`, `warning` or
  `info` (`success` for the all-clear), and a neutral chip, `bg-lf-neutral text-lf-secondary`, for the count of the
  passed checks.

### 🆘 The help of a check {: #check-help }

`CheckHelp.svelte` (`features/instance/components/`) sits on every finding and passed check, from `checkGuides.json`:

- a `guide` shows the «Guide» `DocsLink` (`security-guide`);
- a `support` check that has not passed shows «Contact support» (`check-support`, `settings.securityTab.support`), a
  link to the instance's `LIBREFOLIO_SUPPORT_URL` with the report of `buildCheckReport()` (code, severity, instance
  address, version, date);
- without a usable address, a line, `check-support-missing` (`settings.securityTab.supportMissing`), never a GitHub
  issue.

See [The Checks on Demand](../../../../architecture/security/configuration-checks.md#security-checks-endpoint).

---

## 🧪 Tests {: #security-tests }

| File | Action |
|---|---|
| `security/securityChecksApi.test.ts`, `security/securityFindings.test.ts`, `security/securityChecks.test.ts` | `./dev.py test front-utility core-unit` |
| `security/SecurityTab.test.ts` | `./dev.py test front-utility component-unit` |
| `frontend/e2e/settings/security-tab.spec.ts` | `./dev.py test front-utility security-tab` |

- `securityChecksApi.test.ts`: one call of the generated client, its items and notices as they came, an empty
  answer, a failure that propagates.
- `securityFindings.test.ts`: the order by severity and within one, the passed checks, which findings link where, the
  browser's finding against `openRegistrationNoticeFor()` for every mode, pin and host, the inputs left as they were,
  `attentionCount`.
- It also covers `attentionSeverity`: an error wherever it sits among warnings, warnings with or without infos, `null`
  for infos only or for nothing, `null` exactly when `attentionCount` is `0` on what `securityFindings` lists, the
  browser's warning included, a frozen list left as it was.
- `securityChecks.test.ts`: idle at creation, `ensureLoaded()` once and shared, `reload()` keeping the last checks, the
  failures, the findings following the browser's state, the reactive getters, the notices and `see()`.
- It also covers the defaults (the generated client, `instanceConfig` and the page's host) and the getter
  `attentionSeverity`: `null` before the first answer, even after a failed read, then the most severe of each answer, a
  reactive read following `reload()` and the browser's state.
- `SecurityTab.test.ts`: the store it is given, the placeholder, the findings and their words, the links, the
  all-clear, the passed checks, «check again», the failures, colour roles only, every key a message of the four
  catalogues.
- `BackupTab.test.ts` and `GlobalSettingsTab.test.ts`: when each tab says its notices were seen.
- `security-tab.spec.ts`: the tab inside the «Administration» group on the test server, its badge, «check again», and a
  member who sees neither the group nor the tab.
