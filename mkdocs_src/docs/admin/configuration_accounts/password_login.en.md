# 🔑 Reserving or Turning Off the Password {: #password-login }

With a [provider set up](sso.md#sso), you choose who may still sign in with a LibreFolio password. Without one, everyone
does, and the setting does not show.

**Where**: **Settings › Administration › Global Settings › Security › Password Sign-in**, or `LIBREFOLIO_PASSWORD_LOGIN`
[in `.env`](#librefolio-password-login).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-login"
         alt="Global Settings, Security category: the Password Sign-in setting with its list open on Everyone, Administrators only and Nobody"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Choice | Who uses a password | If the provider stops |
| --- | --- | --- |
| **Everyone** (default) | Everybody who has one | They still come in |
| **Administrators only** | Administrators, as a spare key | An administrator comes in and can set **Everyone** again |
| **Nobody** | Nobody, not even you | **Nobody comes in**, until you [reopen it from the server](#way-out) |

**Administrators only** is the one to choose when everyone has the provider: one door for all, and a spare key for you.

---

## ▶️ Change It {: #change }

1. **Ask everybody to link their account first**: **Settings › Profile › Link SSO account**
   ([SSO Account](../../user/settings/profile/sso.md#link)). It takes their password once, while it still works.
2. In **Global Settings**, unlock the tab and choose the new value in **Password Sign-in**.
3. Save, and read the confirmation: it says how many active accounts are not linked and would stay out.

LibreFolio keeps you from locking yourself out, and says why a choice is off:

| Choice | Only when |
| --- | --- |
| **Administrators only** | At least one active administrator has a password |
| **Nobody** | You are linked, and have already signed in from the provider: the proof that it works. Never on a managed instance |

!!! warning "Nobody is signed out"

    Whoever is in with a password stays in until their session expires, which can take up to a year
    ([Session Duration](../settings/what_each_setting.md#setting-session-duration)), even if you remove them from the
    provider meanwhile. To end the sessions of an account at once, use **Sign out everywhere** in the
    [Users](../users/accounts.md#actions) tab.

---

## 👁️ What Changes for Your Users {: #what-changes }

For whoever may not use a password any more:

- the login page has the provider's button alone. With **Administrators only** a small link under it, *Are you an
  administrator? Sign in with your password*, opens the password form;
- **Can't sign in?** takes the place of **Forgot Password?** and says whom to ask. It has no form, for an administrator
  either: a forgotten administrator's password takes a [link](../users/reset_links.md#reset-links) from another
  administrator, or the [command line](../users/command_line/reset_link.md#reset-link);
- the password can be neither changed nor reset, and a new account comes only from the provider;
- the password still proves who they are, to change the email address or link the account.

In the **Users** tab, the badge **No way in** marks who cannot **sign in**. They may still be in, with a session
opened before: [The Badges](../users/accounts.md#badges).

---

## 🆘 Getting Back In {: #way-out }

If the provider is down, or a restore or another issuer left nobody with a way in, the server is the way back:

1. **In LibreFolio's `.env`**, write:

    ```env
    LIBREFOLIO_PASSWORD_LOGIN=on
    ```

2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`. Everybody who has a password uses it again.
3. **If you have no password**, give yourself one **in the server's terminal**
   ([Reset a Password](../users/command_line/reset_lock.md#reset-a-password-or-lock-an-account); with Docker,
   [inside the container](../docker_advanced/commands.md#docker-exec)):

    ```bash
    pipenv run ./dev.py user reset <username> <new_password>
    ```

4. Once the provider works again, remove the variable and restart: the saved choice applies again.

!!! warning "A saved «Nobody» stays, even when nobody can come in"

    LibreFolio never reopens the password by itself: not after a restore on another server, not after a change of the
    provider's address, not when the only linked administrator is deactivated. On a managed instance a restored **Nobody**
    counts as **Administrators only**.

    With no provider set at all, the saved choice does not count, and everyone uses their password.

---

## 🔧 `LIBREFOLIO_PASSWORD_LOGIN` {: #librefolio-password-login }

Fixes the choice from the server: `on` (everyone), `admins` (administrators only) or `off` (nobody). The setting then
shows it and cannot be changed from the app.

**Default**: not set: the **Password Sign-in** setting decides.

These stop the server at startup:

- any value other than the three, whose case and spaces around do not matter;
- `admins` or `off` without [`LIBREFOLIO_OIDC_ISSUER`](sso.md#librefolio-oidc-issuer): nobody else could come in;
- `off` on a managed instance.

Unlike the setting, the variable asks for no proof: before you write `off`, sign in from the provider yourself.

### 👑 With an Initial Administrator {: #with-initial-admin }

With `off`, the [setup link](initial_admin.md#initial-admin) still opens the first session, but the password chosen there
does not sign in afterwards. Link the account to the provider from the Profile before that session ends. The start log
warns about it.
