# 🕐 Market Data Scheduler {: #market-data-scheduler }

The scheduler updates prices, exchange rates and asset profiles on its own, even when nobody is signed in:

- 💰 **Current price refresh** — every few minutes, the latest price of each active asset with a price provider.
- 📊 **History sync** — on the days and at the times you choose, the daily prices of those assets and the rates of every FX pair with a provider, over at least the **Lookback horizon**, to fill the gaps.

    If the last saved price or rate is older, it goes back to that day, up to a year at most; an asset with no saved price at all gets the horizon only: the scheduler never downloads a whole history. Pairs with manual rates only are skipped.
- 🪪 **Asset profile read** — once a week, by default on Saturday at `03:00`, the [profile](../../user/assets/detail/profile/index.md) of each active asset with at least one enricher: description, countries, sectors, costs, coupons… Profiles change rarely: once a week is enough. A source that refuses for too many requests is asked once more, after its pause.

Server off or asleep at the sync time: the missed sync runs as soon as the server is back, without waiting for the next time. A server off for weeks fills its whole gap. A profile read missed in the last seven days runs as soon as the server is back too.

---

## ⚙️ Configure the schedule {: #configure-the-schedule }

**Where:** **Global Settings › Update Job › Schedule Configuration › Configure…**, with the tab unlocked. The dialog has its own **Save** button.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <img class="gallery-img" data-category="settings" data-name="scheduler-config" alt="The Schedule Configuration dialog: the server's UTC clock, the timezone, the refresh interval, the sync times and days, and the lookback horizon" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Field | Default | What it sets |
|---|---|---|
| **Timezone** | `UTC` | The timezone of the times and days below; next to it, the server's UTC clock. Before the first save of the schedule, `LIBREFOLIO_DEFAULT_TIMEZONE` **in the `.env` file** decides, if set; from the first save, your value wins, even when it is `UTC` again ([Environment Variables](../configuration_accounts/sign_ups.md#accounts)). |
| **Refresh every** | 10 minutes | How often current prices are refreshed, from 1 to 1440 minutes. |
| **Sync times** | `06:00`, `23:00` | When the history sync runs; **Add time** adds a slot. |
| **Sync days** | Mon to Sat | The days of the history sync. |
| **Lookback horizon** | 14 days | How many past days each sync checks at least, from 1 to 365. It goes further back, up to a year, when the last saved price or rate is older. |
| **Read times** | `03:00` | Under **Asset profile read**: when the weekly profile read runs; **Add time** adds a slot. |
| **Read days** | Sat | Under **Asset profile read**: the days of the profile read. |

Keep at least one time and one day, for the history sync and for the profile read. A sync after the markets close (for example `22:00`) gets the most complete data.

??? warning "🌍 Changing the timezone — the jobs move in time"

    Times and days keep their values but count in the new timezone: the jobs run at another moment. They also follow the timezone's daylight saving time: `06:00` in `Europe/Rome` runs at 05:00 UTC in winter and at 04:00 UTC in summer.

---

## 📜 Read the scheduler log {: #read-the-scheduler-log }

**Where:** **Global Settings › Update Job › Scheduler Status**. Only administrators read the status and the log.

The row shows the last current price refresh, with a dot for its result.

While a retry is pending, an extra line gives its time: **Failed: next attempt at …** after a refresh that could not finish, otherwise **Paused items retried at …** for the prices deferred because their provider was paused. After several refreshes in a row that could not finish, a red line says how many: **3 failed runs in a row**.
Click the row (or **Details…**): the **Scheduler Execution Log** opens.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <img class="gallery-img" data-category="settings" data-name="scheduler-log" alt="The Scheduler Execution Log: a History Sync run with some items failed and a Current Price run with none succeeded, under the filters by job, status and period" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Each entry is one run: job (the weekly read is **Profile read**), time, duration and how many items succeeded. 🟢 **OK**: all of them, or nothing to do; 🟡 **Partial**: some failed, or were deferred because their provider paused after too many requests; 🔴 **Error**: none succeeded and none was deferred.
- Click an entry: each asset or FX pair, its provider and the prices changed (**Delta**). Hover an error to read it in full; double-click (long-press on a phone) to copy it.
- A deferred item shows a pause icon and **Deferred: provider paused**: hover the label to read the provider's message. The entry counts the deferred items with ⏸, next to ✓ and ✗ (for example `3/5 ✓ · 1 ⏸ · 1 ✗`), and **Retry at** in the header gives the time of the retry. A deferred item whose provider said how long to wait also gives its own time, **Retry at …**, beside **Deferred**.
- Filter by job, status or period, from the last hour to the last 30 days. Only the most recent runs are kept.
