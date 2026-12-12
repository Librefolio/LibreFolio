# ⚙️ Settings

LibreFolio's Settings panel lets you personalise the application and, if you are an administrator, manage global configuration.

<div class="lf-screenshot-carousel" data-carousel="settings-tabs" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="profile" data-title="Profile"
         alt="The Profile tab, locked: the avatar, the Username and Email fields, the Account Created date, and the Security block with Change Password and Delete Account">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="user-preferences" data-title="Preferences"
         alt="The Preferences tab: Display, Currency, Appearance and Onboarding on the left, then Language, Default Currency, Theme, Line shape and the Onboarding and guides card">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="plugins" data-title="Plugins"
         alt="The Plugins tab: the menu of families on the left, the search field and the sources of each family">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="about" data-title="About"
         alt="The About tab: the LibreFolio logo and version, the project description and the Official Website, GitHub Repository and License cards">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="global-settings" data-title="Administration"
         alt="Global Settings, the first tab of Administration: the categories on the left, every setting with its value">
</div>

Everyone has four tabs; administrators also have the **Administration** group, which gathers the tabs of the instance:

- 👤 **[Profile](profile/index.md)** — Username, email, avatar, password, and account deletion.
- 🎛️ **[Preferences](preferences.md)** — Language, base currency, and theme.
- 🧩 **[Plugins](plugins/index.md)** — What the price and exchange-rate sources ask for: your own search preferences, and the instance's settings, which only administrators change.
- ℹ️ **[About](about/index.md)** — License info, version numbers, installed plugins, and the in-app changelog.
- 🗂️ **Administration** — The tabs of the instance, for administrators only, on the right of the bar on a wide screen:
    - ⚙️ **[Global Settings](../../admin/settings/index.md)** — Instance-wide configuration, which applies to every user.
    - 👥 **[Users](../../admin/users/index.md)** — The accounts of the instance, invitations and password-reset links.
    - 💾 **[Backup](../../admin/backup_restore/create_app.md#settings-backup)** — The data of the whole instance in one archive, made and downloaded from the app.
    - ✉️ **[Email](../../admin/email/email_tab.md#email-tab)** — Whether LibreFolio can send emails, and a test email.
    - 🛡️ **Security** — How the instance is configured, with what needs attention first: see «Security» in [Global Settings](../../admin/settings/index.md).

---

## 🗂️ The Administration Group {: #administration }

Only administrators have this group. Click **Administration** to open its first tab, **Global Settings**: a second row of tabs then shows under the first one, with **Global Settings**, **Users**, **Backup**, **Email** and **Security**. Clicking **Administration** again while one of them is open keeps you on it.

- 👤 **Not an administrator?** You have no **Administration**: your tabs end with **About**, and a link to one of the administration tabs opens your **Profile** instead. The instance's settings still apply to you: your administrator changes them.
- 🔢 **A number on Security**, repeated on **Administration**, counts what the security checks of the instance ask an administrator to look at.
- 🔗 **Each tab has its own address**, which you can bookmark or share: `/settings/profile`, `/settings/preferences`, `/settings/plugins`, `/settings/about` and, for administrators, `/settings/admin/global`, `/settings/admin/users` and the other tabs of the group. The address follows the tab you open, and **Back** returns to the tab before. An address the app does not know opens the first tab.
- 📱 **On a phone**, the tabs show their icons only, and the title above them names the open tab.

## ↔️ When the Tabs Do Not Fit {: #tabs-overflow }

In a narrow window, or in a language with longer names such as French or Spanish, a row of tabs can be wider than the panel. The row then scrolls sideways, and fades out on each side where more tabs are hidden. When you open a tab, resize the window or change the language, the row scrolls so that the open tab shows whole.

---

## 🔗 Related

- 🏦 **[Brokers](../brokers/index.md)** — Manage your broker accounts
- 👥 **[Multi-User & Sharing](../brokers/sharing.md)** — Invite collaborators and manage access
