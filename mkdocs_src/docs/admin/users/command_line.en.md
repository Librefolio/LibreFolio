# 💻 Users from the Command Line {: #manage-users }

The `user` commands of `dev.py` manage accounts and invitations on the server: for a server without a browser, or to
go past the [user limit](../configuration_accounts/user_limit.md#user-limit). In the app, the same work is in
**Settings › Administration › Users** ([Users & Invitations](index.md)).

**Where:** on the host, or in Docker with the server running: the first or the second form of
[Where to run the commands](../cli_tools/index.md). These commands write straight to the database, so they also work while
the server is running.

| Command | What it does |
|---|---|
| `user create`, `user list` | [Create an account, list the accounts](#create-and-list-users) |
| `user invite` | [Print an invitation link](#invite) |
| `user reset`, `user deactivate`, `user activate` | [Set a password, lock an account out or let it back in](#reset-a-password-or-lock-an-account) |
| `user reset-link` | [Print a password-reset link](#reset-link) |
| `user setup-link` | [A new setup link for the initial administrator](#setup-link) |
| `user set-email` | [Change the email address of an account](#set-email) |
| `user reassign-owner` | [Give a managed instance back to its owner](#reassign-owner) |
| `user promote`, `user demote` | [Grant or remove administrator rights](#grant-or-remove-administrator-rights) |
| `user reset-onboarding` | [Restart the guides of a user](#reset-onboarding) |

The command line deletes no account and revokes no invitation: both are in the app
([Delete an Account](delete.md), [Account Links](account_links.md#revoke-link)).

---

## ➕ Create and List Users {: #create-and-list-users }

```bash
# Create an administrator account
pipenv run ./dev.py user create <username> <email> <password>

# Create a regular account
pipenv run ./dev.py user create <username> <email> <password> --role user

# List all users: ID, username, email, active, administrator
pipenv run ./dev.py user list
```

`user list` prints, for each account: ID, username, email, active, administrator.

- 👑 `user create` creates an **administrator**; with `--role user`, a regular account. People can also sign up on their own: **Register here** on the login page while **Registration** is **Open** (on a new instance, also until the first account exists), or with an [invitation link](#invite) ([Who Can Sign Up](../settings/registration.md#registration)).
- 🔒 Password: same rules as in the app and the API. At least 8 characters, with an upper-case letter, a lower-case letter, a digit and a symbol. Letters and digits of any alphabet count (`É`, `é`); a symbol is any character that is neither a letter, a number nor a space (`!`, `_`, `€`).
- ❌ An invalid password changes nothing: the command prints `Password does not meet security requirements:` and one line per rule missed, starting with the rule's code (`digit: the password must contain a digit`), then exits with `1`.
- 🔤 Username: 3 to 50 characters, without `@` (at sign-in, anything containing `@` is read as an email address). Spaces, accented letters, `.`, `_`, `-`, `+` are fine.
- ❌ Refused, each with exit `1` and changing nothing:
    - `A username cannot contain @: the sign-in reads it as an email address`;
    - `A username must be 3 to 50 characters long`;
    - `Username already taken`;
    - `Email already registered`: another account has that address, or the address is another account's username ([`user set-email`](#set-email)), in any capitals.
- 📏 At the [user limit](../configuration_accounts/user_limit.md#user-limit), `user create` warns `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway`, then creates the account: the command line is how you go past the limit.

---

## ✉️ Invite Someone {: #invite }

```bash
# An invitation link for a regular account
pipenv run ./dev.py user invite

# An invitation for an administrator, with a note of whom it is for
pipenv run ./dev.py user invite --admin --email anna@example.com
```

The command prints a link that works once, for 7 days: send it to the person, who opens it and creates their own account with the username, email and password they choose ([what they see](../../user/getting-started/register.md#invitation-link)).

- 👑 `--admin`: the new account is an administrator; without it, a regular one.
- ✉️ `--email`: only a note of whom the invitation is for; the person can sign up with another address.
- 🌐 With [`LIBREFOLIO_PUBLIC_URL`](../configuration_accounts/sign_ups.md#accounts) set, the link is complete (`https://librefolio.example.com/invite#token=…`). Without it, the command prints the path only, `/invite#token=…`, and reminds you to put the address of the server in front of it (`http://192.168.1.10:6040`). If the variable is set but is not an `http://` or `https://` address, the reminder says `LIBREFOLIO_PUBLIC_URL is not valid (…)`, with the reason. This holds for every link on this page.
- 🔒 The secret part comes after `#`: browsers never send it to the server, so it does not end up in the server or proxy logs. Send the link whole.
- 🚪 Invitations work with **Registration** **Open** or **By invitation**. With **Closed**, the command stops with `Registration is disabled: invitations cannot be created` and exits with `1`; the links already sent do not work either.
- 📏 An invitation takes a place of the [user limit](../configuration_accounts/user_limit.md#user-limit) until it is used, revoked or expired. At the limit, the command warns, then creates the invitation anyway.
- ⏳ No command cancels an invitation: a link nobody used expires after 7 days. Sooner, **Revoke** in the [Users](account_links.md#account-links) tab, or through the API: `GET /api/v1/users/account-links` lists every account link with its state, `DELETE /api/v1/users/account-links/<id>` revokes an open one.

---

## 🔑 Reset a Password or Lock an Account {: #reset-a-password-or-lock-an-account }

```bash
# Set a new password (same rules as above)
pipenv run ./dev.py user reset <username> <new_password>

# Lock an account out, then let it back in
pipenv run ./dev.py user deactivate <username>
pipenv run ./dev.py user activate <username>
```

`reset` changes the password at once; `deactivate` refuses the account from its next request.

- ⏱️ `reset` ends the open sessions: every device is signed out at its next request. To lock someone out for good, `deactivate`: activating the account again does not bring its old sessions back.
- 🔗 `reset` also cancels any [reset link](#reset-link) still open for the account, whoever created it.
- 👑 `deactivate` refuses the last active administrator: `User '<username>' is the last active administrator: promote or activate another administrator first`, exit `1`.
- 📏 At the [user limit](../configuration_accounts/user_limit.md#user-limit), `activate` of a deactivated account warns `… the command line reactivates the account anyway`, then reactivates it. No warning for an account that already holds its place: one waiting for its email with a live link, or the initial administrator waiting for its setup link.
- 📬 With email verification on, `activate` lets an account waiting for its email in at once and `deactivate` ends the wait: either way its verification links stop working (*Email Verification* in [Email](../email/index.md)).
- 🏁 On the [initial administrator](../configuration_accounts/initial_admin.md#initial-admin) still waiting for its setup link, `reset` and `activate` set it up without the link and end the wait for good. Its setup links are invalidated, the one of `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` included, and neither [`user setup-link`](#setup-link) nor a new `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` gives it another one.
    - `activate` alone leaves an active account whose password nobody knows, until `reset` or a [reset link](#reset-link) gives it one;
    - `reset` alone leaves it inactive, until you step in with `activate`.
- 🚫 On that same waiting administrator, `deactivate` sets nothing up: it cancels the setup link, as [**Cancel setup link**](waiting.md#cancel-setup) does in the app. It prints `✅ User '<username>' deactivated`; every setup link of the account is invalidated, the one of `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` included.
    - The account keeps waiting: [`user setup-link`](#setup-link) gives it a new link, and so does a **new** `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` at the next start.
    - The same token, at a restart, does not: the instance has already seen it.
- 💬 The app's **Forgot Password?** screen shows this command for both installations, unless the instance can email a reset link: then it shows only the email form ([Forgotten Passwords](../email_flows/forgot_password.md#forgot-password)).
    - Docker: `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …`, the line of [`docker exec`](../docker_advanced/commands.md#docker-exec), run as the server's user, not root;
    - host: `./dev.py user reset …`, after `pipenv shell` or with `pipenv run` in front.

---

## 🔗 Send a Password-Reset Link {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

The command prints a link: the person opens it and chooses the new password themselves, instead of receiving the one you chose with `user reset` ([what they see](../../user/getting-started/sign-in.md#password-reset-link)).

- ⏱️ The link works once, for 30 minutes. A new link for the same account cancels the earlier ones; a change of the account's password or email — in the user's Profile, or with `user reset` or `user set-email` — cancels them all.
- 🚪 Once the new password is set, every signed-in device is signed out, as with `user reset`. Creating the link signs nobody out.
- 🌐 Complete link with `LIBREFOLIO_PUBLIC_URL`, the path only (`/reset-password#token=…`) without it ([as for invitations](#invite)).

---

## 🔁 A New Setup Link for the Initial Administrator {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

The command prints a new setup link for the administrator created from `LIBREFOLIO_ADMIN_EMAIL` at the first start ([The Initial Administrator](../configuration_accounts/initial_admin.md#initial-admin)), as long as nobody has used theirs: they open it, choose the password and are signed in. Use it when the link has expired, got lost or was cancelled.

- ⏱️ The link works once, for 72 hours. The earlier setup links are invalidated, the one of `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` included.
- 🚫 After a cancellation — **Cancel setup link** in [Users & Invitations](waiting.md#cancel-setup), or `user deactivate` on the waiting administrator — the administrator still waits: this command gives it a new link.
- 📮 After a new address for the waiting administrator — `LIBREFOLIO_ADMIN_EMAIL` changed before a restart, or [`user set-email`](#set-email) — its links, sent to the old address, are invalidated: this command gives it a link for the new one. The same address with other capitals of the letters A-Z is no change: the link keeps working.
- 🔚 Set up another way — `user activate`, or a password from `user reset` or from a [reset link](#reset-link) — the administrator waits no more: its links are invalidated for good and the command stops with the error below.
- 🌐 Complete link with `LIBREFOLIO_PUBLIC_URL`, the path only (`/setup#token=…`) without it ([as for invitations](#invite)).
- 📧 The command only prints the link: it sends no email.
- ❌ Without a waiting administrator, the command stops with `No administrator account is waiting for its setup link` and exits with `1`. The same if the administrator completes the setup while the command runs: the command checks again just before it issues the link and gives none to an account already set up.

---

## 📧 Change the Email Address of an Account {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

The same change as a new email in the user's [Profile](../../user/settings/profile/email-change.md#email-change), without their password: for someone who cannot change their address themselves, or to separate two accounts that share one ([Two Accounts with the Same Email Address](../cli_tools/email_case_conflict.md#email-case-conflict)).

- 🔤 An address belongs to one account only, whatever its capitals: `Anna@example.com` and `anna@example.com` are the same address. Only the letters A-Z are compared this way, not accented ones: `Émile@example.com` and `émile@example.com` are two different addresses.
- 🚪 A new address signs the account out of every device, cancels every password-reset link and every pending email-change link, and is recorded as not verified; the account can still sign in. It does not touch the password. The same address with other capitals only changes how it is written: nobody is signed out and it stays verified.
- 👑 On the initial administrator still waiting for its setup link, the new address also invalidates that link: the account still waits, and [`user setup-link`](#setup-link) gives it a new one. While `LIBREFOLIO_ADMIN_EMAIL` is set, each start of the server gives the waiting account that address again: change the variable as well, or the next start brings the old address back and invalidates the new link too.
- ❌ Refused, with exit `1` and changing nothing:
    - an address another account already has, in any capitals (`Email already registered`);
    - an address that is another account's username, in any capitals (same error). An account created by an earlier version may have an `@` in its username ([Usernames with an @](accounts.md#usernames-with-at)): if that name became someone's address, the sign-in, which reads an address first, would no longer find that account;
    - an invalid address (`Not an email address`);
    - an unknown username (`User '<username>' not found`).
- ✅ The account's own username is no obstacle: it can become its address.

---

## 🗝️ Give a Managed Instance Back to Its Owner {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

For a `managed` instance whose owner address was confirmed by mistake, or that was taken over: the account `<username>` becomes the owner, with the address of `LIBREFOLIO_ADMIN_EMAIL`. It is the same treatment a restore gives the owner's account.

- 👑 The account takes the address of `LIBREFOLIO_ADMIN_EMAIL`, becomes an active administrator and the only owner: any other account's owner mark is cleared.
- 🔑 Its password stops working and its sessions end; every link of the account is cancelled, [reset links](#reset-link) included.
- 📧 One password-reset link is emailed to that address: the owner opens it and chooses a password. The command never prints the link. If the email cannot go, the link is only in the warning *Password-reset link for the instance owner* that the command writes to its terminal; pass it to the owner, or print another with [`user reset-link`](#reset-link).
- ❌ Refused, with exit `1` and changing nothing:
    - an instance that is not `managed`: `This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`;
    - `LIBREFOLIO_ADMIN_EMAIL` not set: `LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`;
    - an unknown username: `User '<username>' not found`;
    - another account that already has that address, or has it as its username: `Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`. Free it with [`user set-email`](#set-email) first.

---

## 👑 Grant or Remove Administrator Rights {: #grant-or-remove-administrator-rights }

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

A demotion signs the account out of every device.

- 👑 `demote` refuses the last active administrator: `User '<username>' is the last active administrator: promote another user first`, exit `1`.
- 🏁 `demote` also refuses the [initial administrator](../configuration_accounts/initial_admin.md#initial-admin) still waiting for its setup link, which keeps its role until then: `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, exit `1`, changing nothing.
    - To cancel its link: `user deactivate` ([above](#reset-a-password-or-lock-an-account)).
    - To remove the account: [delete it in the app](delete.md#delete), with no demotion first.

---

## 🧭 Restart the Guides of a User {: #reset-onboarding }

```bash
# Every guide, the Welcome setup included
pipenv run ./dev.py user reset-onboarding <username>

# One guide only
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

The next time the user opens LibreFolio, the Welcome setup and the guides start again, as on their first visit; the user's data and preferences stay. `--flow` restarts one guide only: `pipenv run ./dev.py user reset-onboarding --help` lists the names (`welcome`, `intro_tour`, `import_guide`…).
