# 📋 What Each Setting Does {: #what-each-setting-does }

**Where:** the named category of the **Global Settings** tab.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Global Settings, tab locked: the categories on the left, every setting with its value, then the scheduler status, its schedule and the server caches"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**In the `.env` file**, two variables decide, if set, only until you save the setting for the first time: from the first save, your value wins, even when it is the default again (`EUR`, `en`). See [Environment Variables](../configuration_accounts/sign_ups.md#accounts).

```env
LIBREFOLIO_DEFAULT_CURRENCY=EUR
LIBREFOLIO_DEFAULT_LANGUAGE=en
```

New users start from the three defaults: the [Welcome setup](../../user/getting-started/welcome.md#welcome-setup) shows language and currency already pre-filled. Changing a default later does not touch the [Preferences](../../user/settings/preferences.md) of existing users.

## ⏳ Session Duration {: #setting-session-duration }

How long users stay signed in. Shorten it on shared devices. A new value applies from each user's next login. Whoever signs in from a [provider](../configuration_accounts/sso.md#sso) stays in for 24 hours at most.

**Where**: ⏳ Session · **Default**: 24 hours.

## 🛡️ Registration {: #setting-registration }

Who can create an account: **Open**, **By invitation** or **Closed**. **Open** lets in anyone who reaches the login page: avoid it if the instance is reachable from the internet. Modes, warning and `LIBREFOLIO_REGISTRATION`: [Who Can Sign Up](registration.md#registration).

**Where**: 🛡️ Security · **Default**: By invitation.

## 🛡️ Password Sign-in {: #setting-password-sign-in }

Who may sign in with a LibreFolio password: **Everyone**, **Administrators only** or **Nobody**. It shows only with a sign-in provider set up. What each choice costs, and the way back in: [Reserving or Turning Off the Password](../configuration_accounts/password_login.md#password-login).

**Where**: 🛡️ Security · **Default**: Everyone.

## 🛡️ Require Email Verification {: #setting-require-email-verification }

New accounts must open a link sent to their address before they can sign in; the first account never waits and existing accounts are not affected. It turns on only while email works and `LIBREFOLIO_PUBLIC_URL` can be used: until then the switch is disabled. See [Email Verification](../email_flows/verification.md#verification).

**Where**: 🛡️ Security · **Default**: Off.

## 🔄 Scheduler Enabled {: #setting-scheduler-enabled }

Turns the automatic price and exchange-rate updates, and the weekly asset profile read, on or off: [Market Data Scheduler](scheduler.md#market-data-scheduler).

**Where**: 🔄 Update Job · **Default**: On.

## 🔄 Check for a New Version {: #setting-check-for-a-new-version }

When an administrator opens LibreFolio, the server asks GitHub for the latest release, and keeps the answer for an hour. Turned off, nothing asks until an administrator clicks **Check for updates** in the changelog. See [Update Notifications](../index.md#update-notifications).

On a `managed` instance it is off and locked: the hosting provider does the updates.

**Where**: 🔄 Update Job · **Default**: On.

## 🧠 Max File Upload Size {: #setting-max-file-upload-size }

The largest file users can upload, broker reports included. Raise it if a large export is refused.

**Where**: 🧠 Memory · **Default**: 10 MB.

## 🧠 LibreFolio total space (MB) {: #setting-librefolio-total-space-mb }

The most megabytes the instance may take: it is the line the space bar of **Files** is drawn against. `0` means no limit: the bar then shows the disk. The same field is under that bar, in **Advanced**.

`LIBREFOLIO_STORAGE_LIMIT_MB`, when set, wins and locks it: the field is read-only and says that whoever hosts the instance sets it ([Environment Variables](../configuration/backup_space.md#librefolio-storage-limit-mb)).

**Open the settings**, on a refusal of the limit, opens this tab with the row highlighted; the tab stays locked. See [The Space Bar](../backup_restore/space.md#space-used).

**Where**: 🧠 Memory · **Default**: `0`, no limit.

## 🌍 Default Currency {: #setting-default-currency }

The currency new users report in. Before the first save, `LIBREFOLIO_DEFAULT_CURRENCY` decides (above).

**Where**: 🌍 Defaults · **Default**: `EUR`.

## 🌍 Default Language {: #setting-default-language }

🇬🇧 `en`, 🇮🇹 `it`, 🇫🇷 `fr` or 🇪🇸 `es`. It is also the language of the emails sent to people who have no account yet. Before the first save, `LIBREFOLIO_DEFAULT_LANGUAGE` decides (above).

**Where**: 🌍 Defaults · **Default**: `en`.

## 🌍 Default Theme {: #setting-default-theme }

☀️ `light`, 🌙 `dark` or 🖥️ `auto`, which follows the device. Applies to every user who has not chosen a theme of their own, not only to new users; a change reaches them at their next sign-in.

**Where**: 🌍 Defaults · **Default**: `auto`.

## 🌍 Default Chart Line Shape {: #setting-default-chart-line-shape }

`segments`, `steps` or `spline` (smooth curve). Applies to every user who has not chosen a line shape of their own; a change reaches them at their next page load.

**Where**: 🌍 Defaults · **Default**: `segments`.
