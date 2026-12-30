# ⚙️ Global Settings

Global settings apply to the whole instance and to every user. They live in the database.

Only administrators have the tab to see and change them. They are not secret: the app reads them for every signed-in user (the upload limit, the defaults of the [Preferences](../../user/settings/preferences.md)…) and any signed-in user can read them through the API.

Some have a variable in the `.env` file that fixes them or comes first: each setting says so in [What Each Setting Does](what_each_setting.md).


---

## ✏️ Change a Setting {: #change }

Unlock the tab, edit, save.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Global Settings, tab locked: the categories on the left, every setting with its value, then the scheduler status, its schedule and the server caches"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Change a Setting](change.md)

## 📋 What Each Setting Does {: #what-each-setting }

Every setting, its default and when to change it.

➡️ [What Each Setting Does](what_each_setting.md)

## 🚪 Who Can Sign Up {: #who-can-sign-up }

**Open**, **By invitation** or **Closed**, and the warning of an open instance.

➡️ [Who Can Sign Up](registration.md)

## 🕐 Market Data Scheduler {: #scheduler }

The automatic updates of prices, rates and profiles, their schedule and their log.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="scheduler-config" alt="The Schedule Configuration dialog: the server's UTC clock, the timezone, the refresh interval, the sync times and days, and the lookback horizon"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Market Data Scheduler](scheduler.md)

## ⏸️ Provider Pauses {: #about-provider-pauses }

What happens when a provider answers «too many requests».

➡️ [Provider Pauses](provider_pauses.md)

## 🗄️ Server Caches {: #about-server-caches }

The provider answers and results kept in memory, and how to clear them.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="cache-panel" alt="The Cache Status panel: each cache with its size against its maximum, its lifetime and a Clear button, under Refresh and Clear all"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Server Caches](server_caches.md)

## 🛡️ Security {: #security }

The checks of the instance's configuration.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="The Security tab: the findings, then the passed checks"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Security](security_tab.md)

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

### 🟠 Dots and Numbers: What to Look At {: #attention }

Without a message, LibreFolio marks a few things an administrator should look at: a dot or a number on **Settings** in the sidebar, then on the tab and on the section to open.

| What happened | Where to look |
|---|---|
| A market data job failed three runs in a row or more | **Global Settings** › **Update Job** |
| The space used is above 90 % of its limit | **Global Settings** › **Memory** |
| A restore was rolled back | **Backup** |
| No sound backup for more than 30 days, or none left after a restore made room | **Backup** |

- 👁️ Open that place and its dots go off, for you, on every device. The other administrators keep theirs.
- 🔁 They come back for something new: another rolled-back restore, failures that start again after a run that ended well, the space back above the line after it was below, or another 30 days without a backup.
- 🛡️ The number of the security checks is different: it stays until they are solved.

---

## 🔗 Related {: #related }

- 📝 **[Environment Variables](../configuration/index.md)** — The settings that live in the `.env` file instead
- 👥 **[Users & Invitations](../users/index.md)** — The accounts of the instance, the invitations and the password-reset links
- 👤 **[User Preferences](../../user/settings/preferences.md)** — What each user can change for themselves
- 🧑‍💻 For developers: **[Settings System](../../developer/architecture/settings/index.md)**,
  **[Cache Registry](../../developer/architecture/settings_cache.md)**,
  **[Market Data Scheduler](../../developer/backend/scheduler/index.md)** and
  **[Configuration Checks](../../developer/architecture/security/configuration-checks.md#configuration-checks)**
