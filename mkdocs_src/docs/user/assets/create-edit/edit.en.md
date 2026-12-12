# 🛠️ Edit an asset {: #editing-an-asset }

1. On the asset's [detail page](../detail/index.md), click **Edit** (✏️).
2. Change what you need in the **Edit Asset** form.
3. Click **Save Changes**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="edit-modal" alt="The Edit Asset form of an existing asset"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The price provider has its own page: [Changing or removing the provider](provider.md#changing-or-removing-the-provider).

---

## 💱 Changing the currency {: #changing-the-currency }

A new **Currency** is always allowed. But prices and events are stored in the currency they were quoted in, so the old
ones cannot stay next to the new ones: changing the currency deletes some of what is stored for the asset.

| Stored for the asset | After the change |
|----------------------|------------------|
| Its **price history** | Deleted |
| Its **dividends, interest and other events**, entered by you or by the provider | Deleted |
| Your **transactions** | Always **kept**. The ones linked to a deleted event stay, but lose that link |
| Its **splits** | **Kept**, with the transactions linked to them: a split is a ratio, the same in any currency |

1. Change the **Currency** and click **Save Changes**. The form asks the server what would go.
2. If something would, the **Change asset currency** dialog lists it: price points with their period, manual and
   provider events, transactions that lose their link, splits that stay.
3. Download a **backup** of the prices and events (CSV or JSON) if you want one.
4. Click **Delete & change currency**, or **Cancel** to leave the asset as it was.

If nothing would go, the change is simply saved. If the server's answer cannot be read, the form shows the error and
saves nothing.

!!! example "From GBP to EUR"

    An asset in GBP has 800 prices and 4 dividends; you recorded 4 dividend transactions on them. After the change to
    EUR the prices and the 4 events are deleted. The 4 transactions stay, without a linked event.

After the change, an asset with a provider downloads its prices again, from the oldest date you had, in the new
currency. Without a provider, import the prices again yourself. Link the transactions again in one go with
[Relink events](../../transactions/relink-events.md).

---

## 🏷️ Edit identifiers {: #one-instrument-several-codes }

One security can have several codes. LibreFolio keeps **one asset** with all of them, under **More Info** in the
asset form:

- **Identifiers**: the main codes, one per type (ISIN, ticker…). **Add identifier** adds a row and **Ask Provider**
  fetches them. Tick several rows and **Delete** appears beside the section's title; it asks before removing them.
- **Other identifiers**: any extra code or broker label. Type one and press Enter, comma, semicolon or Tab. These
  codes are searchable and help recognise the asset on later imports.

!!! tip "Keep the quoted code as the main ISIN"

    A price is the value of the last trade, so only a tradeable code has a price. Put that code in **ISIN** and
    everything else in **Other identifiers**, or no provider can price the asset.

### 🏛️ Italian retail government bonds (BTP Valore, BTP Più, BTP Italia)

These bonds are subscribed under one ISIN and traded under another:

| Phase | Code | What it does |
|---|---|---|
| Subscription at issue | the "CUM" ISIN | Entitles you to the **loyalty premium** if you hold to maturity. **Not tradeable**, so no provider quotes it |
| Secondary market | a different ISIN | Freely traded and **quoted**: this is the one with a price |

Keep both codes on one asset:

1. Put the **market ISIN** in **ISIN**.
2. Put the **CUM ISIN** in **Other identifiers**.
3. Record the **loyalty premium**, when it is paid, as an **Interest** transaction on that asset. This works after
   maturity too: a deactivated asset stays selectable.

When an import brings the CUM code for an asset that holds the market one, LibreFolio asks which code should lead and
keeps the other under **Other identifiers**.

---

## 🧲 Merge duplicate assets

If the same instrument ended up as two assets, each holds part of its history. To fold one into the other:

1. On the **Assets** page, use **Merge with…** on the asset that should disappear: the button on its card, or the
   right-click menu in the table.
2. Choose the asset to keep (inactive ones too) and click **Continue**.
3. Read **What moves**: the exact counts of transactions, prices and events. Where both assets have a different code
   of the same type, choose the one that leads.
4. Click **Merge and delete**. The first asset is deleted; this cannot be undone.

On a day both have a price, the kept asset's price wins; so does its price provider, if it has one. No identifier is
lost: each code of the deleted asset fills an empty field of the kept one or joins its **Other identifiers**.
Identical events are merged.

During an import, when two of your assets carry a security's ISIN, its **Resolve Assets** card says *Two stored assets
match this security* and offers **Merge**. Matching names alone never trigger it.

---

## 🔗 Related

- 🔌 **[Price provider](provider.md)** — connect, check, change or remove it
- 🔁 **[Relink events](../../transactions/relink-events.md)** — link transactions to their events again
