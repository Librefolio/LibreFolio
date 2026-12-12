# 🔄 Realign {: #refresh }

On the **Profile** tab, the toolbar shows **Realign** where the other tabs show **Sync**: it runs the asset's enrichers
when you ask and saves what changed. Its tooltip says when they last read (*last read: …*, or *never read yet*). On a phone
it shows as an icon only, a circular arrow with a dot, so you do not mistake it for **Sync**. **Reload**, beside it,
reads again what LibreFolio has stored, the profile included.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="realign-window" alt="The Realign window of an asset, with its Enrichers section"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Realign** opens a small window with the **Enrichers** section, the same as in the
[**Sync All** window](#refresh-all), for this asset alone. It lists the asset's enrichers, marking one that is *not
active on this instance* or still *to configure*, and has the **Timeout** field of the sync windows: how long your
browser waits for the answer. Nothing is read until you press **Start**; **Cancel** closes the window and reads nothing.
While it reads, the section says so, and **Realign** in the toolbar spins. You can close the window: the read goes on,
and the tab shows the new values when it ends. If the answer takes longer than the wait, the window says that the server
goes on reading by itself.

At the end the asset has its line, and a notice tells you how it went:

| Line | What it means |
|---|---|
| *3 data items updated* | The sources gave new values; the tab shows them. |
| *nothing changed* | Every source answered, with the values you already had. |
| *read* | A source was read moments ago by another read (a save, or another **Realign**), and LibreFolio used that read: the profile is up to date, but no count, because that read may have saved the new values first. |
| *no answer from …* | Some sources failed; the others were saved. The weekly read will try again. |
| *no active enricher* | Every enricher of the asset is turned off or not configured on this instance. |
| *not read* | Nothing could be read: try again later. |

Without enrichers, **Realign** is greyed out and crossed out: its tooltip says to choose one with **Configure**.

## 🔁 All the profiles together {: #refresh-all }

On the [Assets page](../../index.md), a sync reads the prices and the enrichers together:

- the **Sync All** window, and the window of the **Sync** of the selected rows, have an **Enrichers** section under the
  prices. The window's one **Start** syncs the prices and reads the enrichers of every asset that has some, also of an
  asset without a price provider (then **Start** is on for the enrichers alone). With no asset that has enrichers, the
  section is not shown;
- the **Sync** of a card or a row syncs that asset's prices and, when it has enrichers, reads them too, with a notice
  of its own. The card spins until both have ended.

The enrichers are still chosen asset by asset. In the **Enrichers** section:

- Each source is read slowly, so it can take a few minutes. There is no percentage to show: while it reads, the section
  says so. You can close the window: the read goes on, and a notice tells you when it ends.
- At the end each asset has its line: how many data items were updated, *nothing changed*, or which source gave no
  answer. An asset whose sources were read moments ago by another read (a save, or another **Realign**) says *read*:
  that read may have saved the new values first, so there is no count. Then the final notice counts no data either.

## 🧭 No enricher configured {: #no-enricher }

An asset without enrichers shows, at the top of the tab, the box **No enricher configured**: the data on the tab was
written by hand or arrived when the asset was created, and nothing keeps it up to date. Its **Configure** button opens
the asset form with the **Asset enrichers** window already on top ([Choose the enrichers](enrichers.md#choose-enrichers)).

## 🔗 Check a value on its source {: #enricher-sources }

At the bottom of the tab, the **Asset enrichers** box lists the asset's enrichers in their order, **#1**, **#2**…, each
with its icon and name. The order is their [priority](enrichers.md): for each item, the first enricher that has it wins.

Beside each enricher:

- **Open** opens that source's own page for this asset, in a new tab, so you can check a value of the profile against
  the source by eye. For example, Borsa Italiana for IT0005634800 opens
  `https://www.borsaitaliana.it/borsa/search/scheda.html?code=IT0005634800&lang=it`.
- **No page for this asset** means there is no page to open. ESMA (FIRDS), a public register, has none for a single
  instrument. An enricher no longer installed, or turned off by the administrator (**The Active Providers** in
  [Configuration: Accounts and Asset Search](../../../../admin/configuration_accounts/index.md)), keeps its place in the list
  but has no link, and shows its code instead of its name.

An asset with no enrichers has no such box: see [No enricher configured](#no-enricher).

---

## 🔗 Related

- 🗂️ **[Classification](../classification.md)** — The sector and geographic distribution in detail
- ➕ **[Create & Edit](../../create-edit/index.md)** — The asset form, where the enrichers are chosen
- 🔌 **[Providers](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko and the other sources
- 🕐 **[Market Data Scheduler](../../../../admin/settings/scheduler.md#market-data-scheduler)** — For administrators: the day and time of the weekly read
