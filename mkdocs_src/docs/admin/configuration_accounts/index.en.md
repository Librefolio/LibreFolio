# 👥 Configuration: Accounts and Asset Search

Who can **sign up** to your LibreFolio, how many accounts it may hold, the limit on failed sign-ins,
the **initial administrator** and the sign-in with **your own provider**; then the options of the asset search: which providers are active, their order in
the results and the optional web search.

- **Where to write it**: in LibreFolio's `.env` file ([Configuration](../configuration/index.md), the guide's first page,
  explains the file and its other options). Then restart LibreFolio. With Docker Compose, run `docker compose up -d`.
- **From inside the app**: the matching choices are in the [Global Settings](../settings/index.md)
  (**Settings › Administration**). A set variable wins: each page says how.

| Page | What it sets |
| --- | --- |
| 👥 [Accounts and Sign-ups](sign_ups.md) | Who may register, the account limit, the defaults of a new account, the address of the links |
| 📏 [When the Instance Is Full](user_limit.md) | What happens at the account limit, and when the active accounts are over it |
| 🚦 [Failed Sign-ins](login_limit.md) | The limit that stops password guessing, behind a proxy, and turning it off |
| 👑 [The Initial Administrator](initial_admin.md) | An administrator created at the first start, with a setup link |
| 🪪 [Sign-in with Your Own Provider (SSO)](sso.md) | The button that lets people in with your own sign-in server, its variables, what to check when it fails |
| 🧩 [SSO: Examples by Provider](sso_examples.md) | Authelia, Authentik, Keycloak, Rauthy and Pocket ID, step by step |
| 👥 [SSO: Who Comes In from the Provider](sso_people.md) | New accounts, email addresses, people who leave, another provider |
| 🔑 [Reserving or Turning Off the Password](password_login.md) | Who may still use a password beside the provider, and how to get back in |
| 🔌 [Search Order and Active Providers](providers.md) | Which providers an instance keeps, and which come first in the search |
| 🔎 [Web Search for New Assets](web_search.md) | The web search that finds an asset's page when no provider does |

---

## 🔗 Related {: #related }

- 📄 **[Configuration](../configuration/index.md)** — Create the `.env` File, Main Options, Parameters Set by the Tools, …
- 📄 **[Configuration: Secrets and Plugin Settings](../configuration_secrets/index.md)** — Secrets, Plugin Settings
- 📄 **[Configuration: Checks and Protections](../configuration_security/index.md)** — Startup Checks, Browser Protections, Stopping the Server
