# ⏸️ Provider Pauses {: #provider-pauses }

When a price or rate provider (Yahoo Finance, the European Central Bank…) answers «too many requests» (HTTP 429), LibreFolio pauses it: until the pause ends, no request reaches it, neither from the [market data scheduler](scheduler.md#market-data-scheduler) nor from a user. A pause holds for every user and every job of the server.

The pauses are on by default. `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS=0` turns them off.

**Where:** **in the `.env` file** (or in the container's environment). These are the defaults:

```env
LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS=60
LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS=3600
```

| Variable | Default | What it does |
| --- | --- | --- |
| `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` | `60` | The first pause, in seconds, doubled at each refusal in a row: a whole number from `0` to `86400` (one day). `0` turns the pauses off. |
| `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` | `3600` | The longest pause the doubling reaches, in seconds: a whole number from `1` to `86400`, not below the first pause while the pauses are on. A provider's `Retry-After` may still ask for more, up to one day. |

Restart LibreFolio. With Docker Compose, run `docker compose up -d`.

- A value LibreFolio cannot use does not stop the server: the log has an error ([In the Log](#provider-pauses-log)) and both defaults apply, 60 and 3600: the pauses stay on.
- With the pauses off, every request goes to the provider again; the scheduler still counts a refused request as deferred ([below](#provider-pauses-effects)).

---

## ⏱️ How Long a Pause Lasts {: #provider-pauses-length }

- **The first refusal** pauses the provider for `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS`, 60 seconds by default.
- **Each refusal in a row** doubles the pause, up to `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS`. With the defaults: 2 minutes, then 4, 8, 16 and 32, then an hour at each further refusal. Requests refused together count as one refusal.
- **A `Retry-After`**, when the provider sends one, is the shortest pause LibreFolio takes: honoured even beyond the longest pause, up to one day.
- **A random extra** of up to 10 % is added to each pause, never past one day.
- **When a pause ends**, one request goes through to try the provider; the others still count as paused until it has an outcome, a minute at most.

    An answer ends the series: the next refusal starts again from the first pause. The same goes for a refusal that comes, from the end of the previous pause, after a gap longer than the longest pause.
- **A pause holds for the whole provider**, except with the CSS Scraper: a site that refuses pauses only the pages of that site; the other sites are still read.

---

## 👀 Who Waits, and What You See {: #provider-pauses-effects }

| Where | During a pause |
| --- | --- |
| 🕐 [Market data scheduler](scheduler.md#market-data-scheduler) | The assets and FX pairs of a paused provider are **deferred**: neither updated nor failed, and their job is **Partial**. The job runs again when the first of those pauses ends, or at its regular time if that comes first. How **Scheduler Status** and the **Scheduler Execution Log** show it: [Read the scheduler log](scheduler.md#read-the-scheduler-log). |
| 💰 Live prices, in the Assets list and on an asset's page | The last stored price stays, with no new message. How the page refreshes: below the table. |
| 🔌 **Test Configuration**, in the asset dialog | ⚠️ *Paused for too many requests until …*, with the time the pause ends; the test still passes. See [Connect a price provider](../../user/assets/create-edit/index.md). |
| 🔎 Asset search | A paused provider returns no result until its pause ends; the others answer as usual. |
| 💱 Exchange rates | A paused provider counts as a route that failed: a pair with another route gets its rate there, as when a central bank does not answer ([Provider Configuration](../../user/fx/detail/provider.md)). Otherwise the scheduler defers the pair, as it does an asset. |

How a page with live prices refreshes during a pause:

- when every asset the page asks about has its provider paused, the page asks again by itself only once the first of
  those pauses is over;
- while one provider still answers, the refresh goes on, and LibreFolio does not call the paused ones;
- after a refresh that fails, the next one waits twice as long, and so on up to ten minutes, until one works again.

---

## 💤 In Memory {: #provider-pauses-memory }

- **Each server process keeps its own pauses in memory.** A restart forgets them, a deploy included. With several server processes (`--workers N`), each one learns a pause from a refusal of its own; the Docker image runs one.

---

## 📋 In the Log {: #provider-pauses-log }

| Level | The log says | When |
| --- | --- | --- |
| ⚠️ `warning` | `Provider refused for too many requests: paused`, with `domain` (`asset` or `fx`), `provider`, `scope` (the site, with the CSS Scraper), `wait_s`, the seconds of pause ahead, and `retry_after`, the wait the provider asked for, if any | A provider refused a request |
| ℹ️ `info` | `Provider answering again after a pause`, with `refusals`, the refusals in a row before it | The first answer after a pause |
| ❌ `error` | `Provider pause settings cannot be used: the defaults apply`, with `variable`, `code` (`PROVIDER_COOLDOWN_BASE_INVALID` or `PROVIDER_COOLDOWN_MAX_INVALID`) and `reason` | One of the two variables has a value that cannot be used: once per server process, the first time LibreFolio is about to call a provider |

At `DEBUG` level, `Provider call skipped: paused after too many requests`, with `wait_s`, marks each request a pause kept from being sent. The scheduler's lines, `Scheduler: current-price refresh` and `Scheduler: history sync`, give the deferred items in `deferred`, with `retry_at`.
