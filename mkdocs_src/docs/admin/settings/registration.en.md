# 🚪 Who Can Sign Up {: #registration }

**Where:** **Global Settings › Security › Registration**, or the [Users](../users/places.md#registration) tab, next to **Invite**: there the mode is saved at once, asking first only for **Open**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-registration" alt="The Users tab's top, with the Registration selector open on its three modes"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Mode | Who can create an account |
|---|---|
| 🌐 **Open** | Anyone who reaches the login page, with **Register here**. |
| ✉️ **By invitation** (default) | Only people with an invitation link. Create one link per person from the [Users](../users/invitations.md#invitations) tab or from the [command line](../users/command_line/invite.md#invite), and send it. The login page shows no **Register here**. |
| 🔒 **Closed** | Nobody, not even with an invitation link. The login page shows no **Register here**. |

- 👑 The first account of a new instance can always be created, whatever the mode: see the warning below.
- 🆕 A new instance starts **By invitation**.
- ✉️ An invitation link works once, for 7 days, and can make the new account an administrator. With **Open**, nobody needs one, but a link still gives its role.
- 💻 Whatever the mode, the [command line](../cli_tools/index.md) can create accounts with `user create`.
- 📏 With a user limit, nobody can sign up without an invitation once the instance is full: [When the Instance Is Full](../configuration_accounts/user_limit.md#user-limit).
- 🪪 With a [sign-in provider](../configuration_accounts/sso.md#sso), the mode holds for its people too, and the first account of a new instance may come from there. **Open** lets in anyone who has an account at the provider: with a public one, anyone at all ([Who Comes In from the Provider](../configuration_accounts/sso_people.md#first-sign-in)).
- 🔒 **In the `.env` file**, `LIBREFOLIO_REGISTRATION` fixes the mode: the field shows it in both places, cannot be changed and says *Set on the server by LIBREFOLIO_REGISTRATION: change it there*. **Reset All to Defaults** leaves it alone. See [Accounts and Sign-ups](../configuration_accounts/sign_ups.md#accounts).

??? info "Data from an earlier version"

    An instance upgraded from an earlier version keeps the mode it had, and its **Enable Registration** switch becomes **Open** when it was on, **Closed** when it was off. An **Open** instance stays so until you change it (**Reset to Default** proposes **By invitation**): once everyone has an account, choose **By invitation** or **Closed**.

!!! warning "🆕 A new instance: create your account first"

    Until the first account exists, anyone who reaches the login page can create it with **Register here**, whatever the mode, `LIBREFOLIO_REGISTRATION` included, and that account becomes the administrator.

    Register as soon as the server is up, before you make it reachable from the internet. From the second account on, the mode applies: with **By invitation**, the default, the login page no longer shows **Register here**.

    Or create the first administrator **in the server's terminal**, without a browser ([command line](../cli_tools/index.md)):

    ```bash
    pipenv run ./dev.py user create <username> <email> <password>
    ```

    With Docker: `docker compose exec librefolio python dev.py user create <username> <email> <password>`.

    Or set `LIBREFOLIO_ADMIN_EMAIL` **in the `.env` file** before the first start: LibreFolio creates the administrator itself, with a setup link for you, and nobody can register in its place ([The Initial Administrator](../configuration_accounts/initial_admin.md#initial-admin)).

---

## 📢 The Open-Registration Warning {: #open-registration-warning }

While **Registration** is **Open**, an administrator who opens LibreFolio at an address outside the local network reads, above the pages of the app:

*Registration is open and this instance is reachable from outside your local network: anyone who finds it can create an account.*

Its link, **Change who can sign up**, opens **Settings › Administration › Global Settings**. When `LIBREFOLIO_REGISTRATION` fixes the mode, the warning names that variable instead and has no link: only the server's configuration (`.env` file) can change it ([Accounts and Sign-ups](../configuration_accounts/sign_ups.md#accounts)).

- 👑 Only administrators see it.
- 🌐 Your browser decides, from the name or IP address in the address bar (the port does not matter). Nothing is sent to the server and nothing tests whether the instance is really reachable from the internet. These count as local, with no warning:
    - `localhost` and every name ending in `.localhost`;
    - a name without a dot, such as `nas`, and every name ending in `.local`, `.lan`, `.home.arpa` or `.internal`;
    - the IPv4 addresses of `127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` and `100.64.0.0/10` (carrier-grade NAT, the range where Tailscale numbers its devices);
    - the IPv6 address `::1` and those of `fc00::/7` and `fe80::/10`; an IPv4 address written as IPv6, such as `::ffff:192.168.1.10`, counts as the IPv4 address it carries.

    Capitals and a final dot change nothing. Every other address counts as outside, the Tailscale names ending in `.ts.net` included: Tailscale Funnel can publish them on the internet.
- ✖️ The close button hides it until the page is loaded again.
- 🔄 It goes away as soon as the mode is no longer **Open**: saving **Registration** updates it at once.
- 🛡️ The [Security](security_tab.md#security-tab) tab lists the same warning among its findings as long as it holds, even after you have closed it.

How it decides, for developers: [The Open-Registration Warning](../../developer/architecture/security/endpoints.md#open-registration-warning).
