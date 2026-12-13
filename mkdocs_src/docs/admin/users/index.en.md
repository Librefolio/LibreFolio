# 👥 Users and Invitations {: #users-and-invitations }

An administrator looks after the accounts of the instance — who can sign in, who is an administrator, who is
invited — in one tab: **Settings › Administration › Users**. The same on every installation.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="The Users tab: places, accounts and account links"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧭 Open the Tab {: #open-the-tab }

1. Open **Settings** (gear icon in the sidebar), then **Administration**, then the **Users** tab, next to
   **Global Settings**.

    Only administrators see this tab.

The tab reads from top to bottom: the places taken and who can sign up, the accounts, the single-use links. After
each change it reloads its lists: it always shows what the server holds.

---

## 📚 What You Do Here

| Page | What it covers |
|---|---|
| 📏 **[Places and Sign-ups](places.md)** | The count at the top, the user limit, and who can sign up |
| 👤 **[Accounts](accounts.md)** | The badges of a row, what each action does, and why an action is off |
| ⏳ **[Waiting Accounts](waiting.md)** | An account waiting for its email, or the initial administrator waiting for its setup link |
| ✉️ **[Invitations](invitations.md)** | A link that lets someone create an account |
| 🔑 **[Password-Reset Links](reset_links.md)** | A link to choose a new password |
| 🌐 **[Share a Link](share_link.md)** | The server address of a link, and sending it by email |
| 📋 **[Account Links](account_links.md)** | Every single-use link and where it stands; revoking one |
| 🗑️ **[Delete an Account](delete.md)** | What a deletion takes with it |
| 💻 **[From the Command Line](command_line/index.md)** | The same tasks on a server without a browser, and a few more |

!!! tip "💻 On a server without a browser"

    The command line does most of these things, and also goes past the user limit. It cannot delete an account or
    revoke an invitation: [From the Command Line](command_line/index.md).

---

## 🔗 Related {: #related }

- 📝 **[Environment Variables](../configuration_accounts/sign_ups.md#accounts)** — «Accounts and Sign-ups»: `LIBREFOLIO_MAX_USERS`, `LIBREFOLIO_REGISTRATION` and `LIBREFOLIO_PUBLIC_URL`
- ⚙️ **[Global Settings](../settings/index.md)** — «Who Can Sign Up»: the **Registration** setting
- 👤 **[Profile](../../user/settings/profile/index.md)** — Your own account and how to delete it
- 🧑‍💻 For developers: **[Administrator API](../../developer/architecture/access_control/admin_api.md#admin-user-api)** and **[Settings Components](../../developer/frontend/components/features/settings/users.md#userstab)**
