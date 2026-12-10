# 🚪 After the Login

What authentication hands over once a user is signed in: the onboarding gate, and the warning an administrator gets
when anyone could register from outside the local network.

---

## 🚪 Post-login onboarding gate {: #post-login-onboarding-gate }

After a successful login the auth cards hand over to the onboarding bootstrap. The bootstrap states, Welcome, the
intro tour and the contextual guides are documented in [Onboarding Guides](../../../onboarding/index.md). What belongs to
authentication:

```mermaid
flowchart LR
    Login["LoginCard: signed in"] --> Route["routeAuthenticated()"]
    Route --> Load["appBootstrap.load()"]
    Load -->|"blocked"| Block["OnboardingBootstrapBlock"]
    Load -->|"ready or degraded"| Dest["resolveDestination()"]
    Dest --> Welcome["/welcome?returnTo=…"]
    Dest --> Page["the requested page"]
```

- **After a login**, `LoginCard` calls `onAuthenticated(redirectTo)`, which the login page (`routes/+page.svelte`)
  wires to `routeAuthenticated`: it runs `appBootstrap.load()` (`lib/features/onboarding/appBootstrap.svelte.ts`),
  then navigates with `replaceState` to `appBootstrap.resolveDestination(redirectTo)`.
- **The destination** is `/welcome?returnTo=…` while Welcome is due or a Welcome replay is armed, the requested path
  otherwise. A visitor of `/` already signed in (`auth.checkAuth()` on mount) takes the same route.
- **`redirectTo`** is the login page's `redirect` query parameter, `/dashboard` when absent. `resolveDestination`
  passes it through `safeInternalPath()` (`lib/utils/internalPath.ts`): anything but an in-app path — one leading `/`
  (not `//`), no `\`, no control character, on this origin once resolved — becomes `/dashboard`, so the parameter
  cannot send the user off the app.
- **A `blocked` bootstrap** (user settings failed to load, or onboarding progress failed with no usable cached Welcome)
  replaces the cards with `OnboardingBootstrapBlock`: **Retry** loads the bootstrap again, **Logout** signs out
  (`auth.logout()`). The authenticated layout shows the same block.
- **A `degraded` bootstrap** renders the app with `OnboardingBootstrapBanner`, whose only action is **Retry**.
- **Who signs in.** Registration and the invitation and reset [link pages](link-pages.md#link-pages) do not: they leave a
  message for the login page. The setup link does: `/setup` reads the new session with `auth.checkAuth()`, then goes to
  `/dashboard`, where the `(app)` layout runs the bootstrap and its gate, so Welcome comes first.
- **Signed-out visitors** of an app route are sent by `routes/(app)/+layout.svelte` to the login page with the page
  to come back to (`loginUrl()`: `/?redirect=<path and query>`); after a sign-out the user asked for, to plain `/`. An
  auth check that has not answered after 5 s (`AUTH_SLOW_MS`) shows a retry panel; a late answer still starts the app
  or leads to the login.

---

## 📣 Open-Registration Warning {: #open-registration-notice }

An administrator, signed in, on an instance whose
[registration mode](../../../../architecture/access_control/registration.md#registration-modes) is `open`, who reached it through a
host that is not local, gets an [instance notice](../../../state/app-state/instance-notices.md#instance-notices). It is decided in the
browser, from `location.hostname`: nothing is sent to the server.

Administrator side: «The Open-Registration Warning» in [Global Settings](../../../../../admin/settings/index.md); why it is
only advice: [The Open-Registration Warning](../../../../architecture/security/endpoints.md#open-registration-warning).

### 📝 The notice

`openRegistrationNoticeFor({isAdmin, registrationMode, registrationLocked, hostname})`
(`lib/features/auth/openRegistrationNotice.svelte.ts`) is pure: `null` unless `isAdmin`, the mode is `open` and
`isLocalHost(hostname)` is false. Then:

| | Mode set in the app | Mode pinned by `LIBREFOLIO_REGISTRATION` (`registrationLocked`) |
|---|---|---|
| `id` | `accounts.openRegistration` (`OPEN_REGISTRATION_NOTICE_ID`) | The same |
| `severity`, `dismissible` | `warning`, `true`: closed until the next page load | The same |
| `messageKey` | `auth.notices.openRegistration`: *Registration is open and this instance is reachable from outside your local network: anyone who finds it can create an account.* | `auth.notices.openRegistrationLocked`, which names `LIBREFOLIO_REGISTRATION` |
| `action` | `{labelKey: 'auth.notices.openRegistrationAction', href: settingsTabHref('admin')}` (`/settings/admin/global`): *Change who can sign up*, the Global Settings tab of Settings › Administration | None: nothing in the app can change a pinned mode |

The «Security» tab of Settings › Administration calls `openRegistrationNoticeFor()` too, with `isAdmin: true`, and
lists its notice as one of its findings — a `warning` with the same `id`, `messageKey` and `action` — whether or not
the notice was closed ([SecurityTab](../settings/security.md#securitytab)).

### 🏠 The local hosts {: #local-hosts }

`isLocalHost(hostname)` (`lib/features/auth/localHost.ts`, pure) is true for:

- `localhost` and every name under `.localhost`;
- IPv4 `127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` and `100.64.0.0/10` (carrier-grade NAT, where
  Tailscale numbers its nodes);
- IPv6 `::1`, `fc00::/7` and `fe80::/10`, and an IPv4-mapped address by the IPv4 it carries, dotted
  (`::ffff:192.168.1.10`) or in the hexadecimal form a browser writes (`[::ffff:c0a8:10a]`);
- a single-label name (`nas`), and the names under `.local`, `.lan`, `.home.arpa` and `.internal`.

Everything else is external, `*.ts.net` included: Tailscale Funnel can publish those names to the internet. Case, the
brackets of an IPv6 literal and a trailing dot do not count. A suffix counts as whole labels (`nas.mylan` is not under
`.lan`), and a name that starts like an address is a name (`10.0.0.1.example.com`).

!!! note "Not `classifyHost()`"

    `classifyHost()` in `lib/utils/security/connectionSecurity.ts`, the host classes of the
    connection-security indicator, is another rule: there a `*.ts.net` name counts as VPN and
    `169.254.0.0/16` as LAN. `isLocalHost()` lists neither as local.

### 👀 The watcher

`startOpenRegistrationNotice(dependencies?)` runs one `$effect` (in an `$effect.root`) that evaluates the notice and
calls `notices.show(notice)`, or `notices.hide(OPEN_REGISTRATION_NOTICE_ID)` when it is `null`. It returns its stop
function.

- **Outside the tracking** (`untrack`): `show()` and `hide()` read the registry's own state, so a tracked call would
  re-run on its own write.
- **A dismissal survives.** While the warning holds the watcher only calls `show()`; `hide()`, which would forget the
  dismissal, comes only when the condition ends.
- **One watcher.** Only the first start watches: a second call returns a function that does nothing, and its
  dependencies are ignored.
- **Who starts it.** `appBootstrap.load()`, as soon as a user is known
  ([From login to the first guide](../../../onboarding/login-to-first-guide.md#layout-gate)); the watcher then follows the account through
  sign-outs and sign-ins.
- **A new mode.** Saving `registration_mode` in the Global Settings tab forces `instanceConfig.load({force: true})`
  ([GlobalSettingsTab](../settings/global-settings.md#globalsettingstab-admin-only)), so the warning follows the new
  mode on the same page load.

| Dependency (replaceable in tests) | Default |
|---|---|
| `user()` | The auth store's `currentUser`, through `fromStore()`: `is_superuser` decides |
| `config()` | `instanceConfig.config`, only once `instanceConfig.loaded`, `null` before: `DEFAULT_INSTANCE_CONFIG` says `open`, and an invite-only instance would flash the warning |
| `hostname()` | `window.location.hostname`, read at each evaluation |
| `notices` | `instanceNotices` |

Tests (`./dev.py test front-utility core-unit`): `localHost.test.ts` (every range on both sides of both its
boundaries, the bracketed and the hexadecimal forms, the spellings) and `openRegistrationNotice.test.ts` (the truth
table of `openRegistrationNoticeFor()`, the watcher on injected dependencies and on the app's stores, a second start,
the stop function, and the three keys as sentences in the four catalogues).
