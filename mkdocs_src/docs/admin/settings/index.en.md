# ⚙️ Global Settings

Global settings apply to the whole instance and to every user. They live in the database.

Only administrators have the tab to see and change them. They are not secret: the app reads them for every signed-in user (the upload limit, the defaults of the [Preferences](../../user/settings/preferences.md)…) and any signed-in user can read them through the API.

Some have a variable in the `.env` file that fixes them or comes first: each setting says so in [What Each Setting Does](what_each_setting.md).


| Page | What it covers |
| --- | --- |
| [Change a Setting](change.md) | Unlock the tab, edit, save |
| [What Each Setting Does](what_each_setting.md) | Every setting, its default and when to change it |
| [Who Can Sign Up](registration.md) | **Open**, **By invitation** or **Closed**, and the warning of an open instance |
| [Market Data Scheduler](scheduler.md) | The automatic updates of prices, rates and profiles, their schedule and their log |
| [Provider Pauses](provider_pauses.md) | What happens when a provider answers «too many requests» |
| [Server Caches](server_caches.md) | The provider answers and results kept in memory, and how to clear them |
| [Security](security_tab.md) | The checks of the instance's configuration |

---

## 🗂️ Settings › Administration {: #administration }

**Where:** **Settings** (gear icon in the sidebar) › **Administration**, at the right end of the tab bar on a wide screen. Only administrators have the group.
Click **Administration**: it opens **Global Settings** and a second row of tabs under the first one.

| Tab | What it is for |
|---|---|
| ⚙️ **Global Settings** | The settings of this page |
| 👥 **Users** | The accounts, the invitations and the password-reset links: [Users & Invitations](../users/index.md) |
| 💾 **Backup** | The whole instance in one archive, and its restore: [Backup, Restore & Moving](../backup_restore/index.md); to make one from the app, start from the [quick start](../backup_restore/index.md#quick-start) |
| ✉️ **Email** | Whether LibreFolio can send emails, and a test email: [Email](../email/index.md) |
| 🛡️ **Security** | How the instance is configured and what needs your attention: [Security](security_tab.md#security-tab) |

- 👤 A user who is not an administrator has neither the group nor its tabs: their **Settings** end with **About**, and a link to a tab of the group opens their **Profile**.
- 🔁 Click **Administration** while one of its tabs is open: that tab stays open.
- 🔗 Each tab has its own address, for a bookmark or a link: `/settings/admin/global`, `/settings/admin/users`, `/settings/admin/backup`, `/settings/admin/email`, `/settings/admin/security`; `/settings/admin` opens the group's first tab. The address follows the open tab, and **Back** returns to the previous one.
- 🔢 A number on **Security**, repeated on **Administration**, counts the errors and warnings of the [security checks](security_tab.md#security-tab).
- 📱 On a phone, the tabs show their icons only; the title of the page names the open tab.

---

## 🔗 Related {: #related }

- 📝 **[Environment Variables](../configuration/index.md)** — The settings that live in the `.env` file instead
- 👥 **[Users & Invitations](../users/index.md)** — The accounts of the instance, the invitations and the password-reset links
- 👤 **[User Preferences](../../user/settings/preferences.md)** — What each user can change for themselves
- 🧑‍💻 For developers: **[Settings System](../../developer/architecture/settings/index.md)**,
  **[Cache Registry](../../developer/architecture/settings_cache.md)**,
  **[Market Data Scheduler](../../developer/backend/scheduler/index.md)** and
  **[Configuration Checks](../../developer/architecture/security/configuration-checks.md#configuration-checks)**
