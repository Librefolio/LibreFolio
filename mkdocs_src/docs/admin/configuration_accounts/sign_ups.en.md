# 👥 Accounts and Sign-ups {: #accounts }

**Where**: in LibreFolio's `.env`, **Accounts** section of `.env.example`: uncomment a line to set it. All
optional; an empty value counts as not set, and the [Global Settings](../settings/index.md) decide.

Three more variables create the [initial administrator](initial_admin.md#initial-admin) of a new instance, for installs
made with a script and Docker Compose.

## `LIBREFOLIO_REGISTRATION` {: #librefolio-registration }

Who may create an account: `open` (anyone), `invite` (only with an invitation link) or `disabled` (nobody). In the
app: **Registration**, in the Global Settings. See [Who Can Sign Up](../settings/registration.md#registration).

**Default**: not set: the **Registration** setting decides.

- Not set: on a new instance it is **By invitation**, unless an administrator changed it. Set: this value wins,
  and the global setting cannot be changed from the app. Case and spaces around the value do not matter.
- Whatever the value, the first account of a new instance can be created from the login page, with
  **Register here**, and becomes the administrator ([Who Can Sign Up](../settings/registration.md)); with
  `LIBREFOLIO_ADMIN_EMAIL`, LibreFolio creates that administrator directly instead
  ([The Initial Administrator](initial_admin.md#initial-admin)).
- `open` also shows the administrators who open the app from an address outside the local network a warning
  that names this variable ([The Open-Registration Warning](../settings/registration.md#open-registration-warning)).
- With a [sign-in provider](sso.md#sso), the same mode decides who gets an account from there
  ([The First Sign-in of a Person](sso_people.md#first-sign-in)).

## `LIBREFOLIO_MAX_USERS` {: #librefolio-max-users }

The most accounts the instance may hold. See [When the Instance Is Full](user_limit.md#user-limit).

**Default**: not set: no limit.

A whole number, at least `1`; any other value (`0`, `abc`, `-3`, `1.5`) stops the server at startup.

Active accounts count, and so does each invitation until it is used, revoked or expires, each account waiting for
its email verification while its link is live, and the [initial administrator](initial_admin.md#initial-admin) while
it waits for its setup; deactivated accounts do not.

## `LIBREFOLIO_DEFAULT_LANGUAGE` {: #librefolio-default-language }

The language of the accounts that have not chosen one, and of the emails to people who have no account yet: `en`,
`it`, `fr` or `es`, in any case. In the app: **Default Language**, in the
[Global Settings](../settings/what_each_setting.md#setting-default-language).

**Default**: not set: the **Default Language** setting decides; on a new instance, English.

The variable holds until an administrator saves that setting for the first time; from that first save the
administrator's value wins, even when it goes back to the default.

## `LIBREFOLIO_DEFAULT_CURRENCY` {: #librefolio-default-currency }

The currency new accounts start with: an ISO 4217 code that LibreFolio knows, such as `EUR`, `USD` or `CHF`, in any
case. In the app: **Default Currency**, in the [Global Settings](../settings/what_each_setting.md#setting-default-currency).

**Default**: not set: the **Default Currency** setting decides; on a new instance, `EUR`.

Same rule as `LIBREFOLIO_DEFAULT_LANGUAGE`: it holds until the setting is saved for the first time.

## `LIBREFOLIO_DEFAULT_TIMEZONE` {: #librefolio-default-timezone }

The timezone of the app, the one the times of the [market data scheduler](../settings/scheduler.md#market-data-scheduler)
are read in: an IANA name such as `Europe/Rome` or `America/New_York`. In the app: **Timezone**, in the scheduler's
configuration.

**Default**: not set: the **Timezone** setting decides; on a new instance, `UTC`.

Same rule as `LIBREFOLIO_DEFAULT_LANGUAGE`: it holds until the setting is saved for the first time. The server itself
always works in UTC.

## `LIBREFOLIO_PUBLIC_URL` {: #librefolio-public-url }

The address your users open LibreFolio at, with `http://` or `https://`, such as `https://librefolio.example.com`:
the start of the invitation and password-reset links, and of the links in the emails. See
[Emails with a Link](../email_flows/public_url.md#public-url).

**Default**: not set.

Who uses it:

- the [Users](../users/index.md) tab of Settings › Administration: the invitation and password-reset dialogs fill in
  their **Server address** field with it; without it, with the address the administrator's browser is
  using. The administrator can change it, and the browser then checks that this LibreFolio answers there;
- the [command line](../users/command_line/index.md): it puts it in front of the invitation and password-reset links it
  prints; without it, it prints the path only (`/invite#token=…`) and you add the address yourself;
- the [sign-in provider](sso.md#sso): the address it sends people back to;
- the emails with a link, with no fallback to the browser's address: without it, no invitation email,
  no email with the password-reset link and no forgotten-password email
  ([Email](../email/index.md)).

An address that holds a user name or a password is refused: LibreFolio works as if it were not set.

## `LIBREFOLIO_LOGIN_LIMIT` {: #librefolio-login-limit }

The limit on failed sign-ins. `off` for a test instance only. See [Failed Sign-ins](login_limit.md#login-limit).

**Default**: `on`.

`on` or `off`, in any case, spaces around the value included. Any other value, `true`, `1` and `yes` included, stops
the server at startup.

## ❌ A Wrong Value {: #wrong-value }

Two behaviours:

- **`LIBREFOLIO_REGISTRATION` and `LIBREFOLIO_PUBLIC_URL` do not stop the server**, unlike the
  [main options](../configuration/index.md). LibreFolio stays on the safe side and logs the error
  `Invalid account configuration` the first time each server process needs the value.

    **With a [sign-in provider](sso.md#variables) set**, a missing or wrong `LIBREFOLIO_PUBLIC_URL` does stop the server.

    In `problem`, the variable and its value; an address that holds an `@` is not shown, as it may carry a user name
    or a password. In `consequence`, what it costs until you fix it:

    | Wrong value | What LibreFolio does | `consequence` in the log |
    | --- | --- | --- |
    | `LIBREFOLIO_REGISTRATION` other than the three modes | Registration is closed and the global setting stays locked | `registration stays closed until it is fixed` |
    | `LIBREFOLIO_PUBLIC_URL` without `http://` or `https://`, or with a user name or a password | Ignored, as if it were not set (see [who uses it](#librefolio-public-url)). The [command line](../users/command_line/index.md) says why under each link; while email works, the start log has a [warning](../configuration_security/startup_checks.md#startup-checks) too | `links show the bare path until it is fixed` |

- **The other five stop the server at startup** with a value their section does not allow, as an unusable value of
  the [initial administrator](initial_admin.md#initial-admin) does.

    The error is in the server's console output (`docker compose logs librefolio` with Docker) and names the variable
    and the value: `LIBREFOLIO_LOGIN_LIMIT='yes': expected on or off`,
    `LIBREFOLIO_MAX_USERS='abc': expected a whole number of at least 1`.

Fix the value, then restart LibreFolio. With Docker Compose, run `docker compose up -d`.
