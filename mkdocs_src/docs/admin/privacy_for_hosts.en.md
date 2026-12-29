# 🔒 Privacy for Hosts

You run the instance, so you hold the data of everyone who uses it. This page says what is kept, what leaves your
server and how to answer someone who asks about their data.

---

## 👁️ Who Can Read the Data {: #who-can-read }

**You can read all of it.** The database, the uploaded files and the full backup are yours, and they hold every
account's transactions, reports and settings. Tell the people who use your instance.

LibreFolio sends no usage statistics and no telemetry: nothing reports to its authors what you or your users do.

---

## 💾 What the Browser Stores {: #browser-storage }

A `…` in a name stands for the account or for one screen. Nothing here is sent to another site.

| Name | What it remembers | Kept until |
|---|---|---|
| Cookie `session` | Who is signed in. Scripts cannot read it | The [session duration](settings/what_each_setting.md#setting-session-duration) ends, or sign-out. One day at most after a sign-in through a provider |
| Cookie `oidc_flow` | One sign-in through an external provider, while it goes on | One hour at most |
| `librefolio-theme`, `librefolio-locale`, `librefolio-privacy` | Theme, language, and whether figures are masked | You clear the site's data |
| `librefolio-update-check` | The last answer about a new version, and a version you chose to skip | You clear the site's data |
| `librefolio-provider-session` | That the last session came from your sign-in provider, so the sign-in page can say why it ended | You sign out, or sign in with a password |
| `global_settings`, `lf_…_user_settings` | A copy of the instance settings and of your preferences | You clear the site's data |
| `lf_…_dataTable_…` | Columns, sorting and page size of the tables | You clear the site's data |
| `lf_…_assetsViewMode`, `lf_…_fxViewMode`, `lf_…_profileMapChartMode`, `lf_…_filesPage_viewMode`, `lf_…_filesPage_activeTab`, `lf_…_portfolio-coupons-form` | Cards, table or map, the tab of the Files page, and months or bonds in the coupon calendar | You clear the site's data |
| `lf_…_sidebar-collapsed`, `lf_…_backupsSection_open`, `lf_…_wacPreviewUnitMode`, `librefolio-event-picker-days` | Panels open or closed, and a few choices of forms | You clear the site's data |
| `lf_…_dashboard-allocation-view`, `lf_…_dashboard-allocation-tab`, `lf_…_dashboard-positions-allocation-view`, `lf_…_dashboard-positions-grouping`, `lf_…_dashboard-positions-chart-view`, `lf_…_dashboard-positions-semantic`, `lf_…_dashboard-positions-visual`, `lf_…_dashboard-growth-mode`, `lf_…_dashboard-growth-pnl-submode`, `lf_…_dashboard-growth-operations`, `lf_…_dashboard-growth-operations-hidden` | Which views of the Dashboard you chose, whether the growth chart marks your operations, and the kinds you switched off | You clear the site's data |
| `lf_…_allocation-filters:…`, `lf_…_chartSettingsStore` | Filters of the allocation and settings of the charts | You clear the site's data |
| `lf_…_risk_free_rate_percent`, `lf_…_risk_benchmark_asset`, `lf_…_assetGlobal.riskSelection.v1`, `lf_…_risk.l4.openTools` | Your choices in the risk views | You clear the site's data |
| `lf_…_onboarding_replay_…` | Where you are in a guide | The guide ends |
| `librefolio_dateRange`, `librefolio_dashboardView:…` | The period and the Dashboard view | You close the tab |
| `librefolio.backup.job`, `librefolio.backup.adopted`, `librefolio.backup.restore.stage` | A backup or a restore in progress | You close the tab |
| `librefolio.forgotPassword.nextRequestAt`, `lf-email-change-link` | The wait before asking again for a password link, and the link that confirms an email change | You close the tab |
| `librefolio-csp-blocked`, `lf-chunk-reload-at`, `lf-suggest-delta-days` | What the browser blocked, the last reload of the page, and the day range of pairing suggestions | You close the tab |
| `lf_…_ai_export_session_…` | The text and choices of an AI Export not finished | You close the tab |
| `lf-demo-read-again` | Only on the public demo site: that the page has already reloaded itself once, after the demo was published again | You close the tab |

The app also keeps one page in the browser's cache: the one that says you are offline. The guide has its own few
entries, listed in [Privacy of This Guide](../community/privacy.md).

---

## 🌐 What Leaves Your Server {: #outside-services }

The server makes these requests. The other side sees your server's address.

| Who | When | What is sent |
|---|---|---|
| [Price providers](../user/assets/providers/index.md) | A sync, the [scheduler](settings/scheduler.md#market-data-scheduler), a search for an asset, or a page that asks for today's price | Identifiers such as an ISIN or a ticker, or the words searched |
| [Sources of the asset profile](../user/assets/detail/profile/enrichers.md) | The weekly read, or when a user asks | The asset's identifiers |
| [Exchange rate providers](../user/fx/providers/index.md) | A sync or the scheduler | Currency codes and dates |
| Sites that hold an icon or an avatar | A page shows an image of another site: an asset's icon, a broker's portal's, a search result's, a user's avatar | A request for that image |
| An address a user typed | A price read from a web page | A request for that address |
| Your mail server | Only with [email](email/index.md) set up | The messages: invitations, links, notices |
| GitHub (`api.github.com`) | When an administrator opens the app, or a user clicks **Check for updates** | Nothing about your instance or its users |
| jsDelivr | The first time a PDF needs Chinese, Japanese or Korean characters | The name of a font file |
| Your sign-in provider | Only if you set one with `LIBREFOLIO_OIDC_ISSUER` | What the sign-in needs |

---

## 🧭 What the Viewer's Browser Contacts {: #browser-requests }

The pages of the app come from your server. In three cases the browser reaches another site, which then sees the
viewer's IP address:

- **An icon or an avatar your server cannot fetch.** The browser loads it from the other site, without saying which
  instance sent it.
- **The preview of an address being typed**: the icon of a broker or an asset, or a user's avatar.
- **A sign-in through your provider.** The browser goes to the provider and comes back.

The copy of the guide inside your installation contacts GitHub and the public guide from the browser: see
[Privacy of This Guide](../community/privacy.md). The update check setting does not change that.

---

## 🔌 Turn Things Off {: #turn-off }

- **Check for a new version**: [Check for a New Version](settings/what_each_setting.md#setting-check-for-a-new-version).
  An administrator can still click **Check for updates**.
- **Automatic price and rate updates**: [Scheduler Enabled](settings/what_each_setting.md#setting-scheduler-enabled).
- **Email**: leave the [mail settings](email/index.md) empty.
- **Sign-in through a provider**: leave `LIBREFOLIO_OIDC_ISSUER` unset.

---

## 📨 Answer a Request About Data {: #data-requests }

- **A copy of their data**: each user takes it with **Download my data**, in
  [Profile](../user/settings/profile/index.md#your-data).
- **Removal**: a user removes their account with **Delete Account**, in Profile
  ([what goes and what stays](../user/settings/profile/delete-account.md)); you can
  [delete an account](users/delete.md) yourself.

!!! warning "Backups keep what was deleted"

    A backup made before the deletion still holds the data, until you delete the backup: see
    [Backups on the Server](backup_restore/kept.md).
