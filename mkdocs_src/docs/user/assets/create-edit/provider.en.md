# 🔌 Price provider

A price provider downloads an asset's prices, and often its details. An asset has at most one provider; see
[Providers](../providers/index.md) for what each one offers.

---

## 🔌 Connect a price provider

Picking a **Search Online** result connects its provider for you. To set one up by hand:

1. In the asset form, expand **Provider Assignment** (untick **No Provider** first if it is ticked).
2. Choose the **Provider**, then enter the **Identifier**, its **Identifier Type** and any settings the provider asks
   for.
3. Click **Test Configuration**: LibreFolio fetches a **Current Price** and a few days of **History**.

| Result | What it means |
|---|---|
| ✅ | The provider answered |
| ⚠️ | The provider does not offer that data or has none right now (CSS Scraper has no history, for example). The test still passes |
| ❌ | An error: check the identifier and the settings |

The test reads only the last few days: a new asset gets its whole price history when it is created. Tick **No
Provider** if you will enter the prices yourself.

For a saved provider, **History updated** under these settings says when LibreFolio last downloaded its price history. The price on screen can be more recent.

??? info "⚠️ Paused for too many requests"

    *Paused for too many requests until …* means the provider refused LibreFolio's requests because there were too
    many. LibreFolio leaves it alone until the time shown, in your local time. Your settings may well be right, so the
    test still passes.

    When the end of the pause is not known, you see *Too many requests: try again later*. Meanwhile the Assets list
    and the asset page keep showing the last saved price.

---

## ⚖️ Check the provider's data {: #provider-data-comparison }

LibreFolio compares the provider's details with your form after you pick a **Search Online** result, and when you
click **Ask Provider**: at the top of **Asset Details** for everything, or next to **Identifiers** for the codes only.

- Empty fields are filled in, and the provider's extra codes join **Other identifiers**.
- *All data matches provider* means there is nothing to review.
- Anything that differs opens the **Provider Data Comparison** dialog.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="The Provider Data Comparison dialog over the Add Asset form: the TICKER row asking which code is the main one, with the provider's code chosen over the one already saved, which is kept as an alternate; the Type row with its current and provider values as icon badges; and Select All, Deselect All, Cancel and Apply Selected">
</div>

Each row shows your **Current Value** next to the **Provider Value**, and starts ticked:

1. Untick the rows where you want to keep your value (**Select All** and **Deselect All** help).
2. On an identifier row, choose the main code; the other is kept under **Other identifiers**. The provider's code is
   proposed, as it is normally the quoted one.
3. Click **Apply Selected**, which counts the rows you take (for example *Apply Selected (2/3)*), or **Cancel**.

The accepted values only fill in the form: they are stored when you save the asset. The description, the sectors and
the countries are not compared here: they belong to the [asset's profile](profile-data.md).

!!! example "A refined type is kept"

    Borsa Italiana reports every ETFplus instrument as plain **ETF**. If you chose **Equity ETF**, that counts as
    agreeing and no row appears. A type *more specific* than yours is still offered.

??? info "Codes and units in the comparison"

    - **Each question is asked once.** When a search result brings a different ISIN from the one in the form,
      LibreFolio first asks which is the main one, and the comparison does not ask again.
    - **Units per single price is proposed, never filled in.** A difference with the provider's suggestion (or, without
      one, 100 for a bond and 1 otherwise) is a ticked row with a note giving the reason. Untick it to keep your value.

---

## 🔄 Changing or removing the provider {: #changing-or-removing-the-provider }

Some changes of provider throw away data LibreFolio had stored. Before saving, the form asks the server what would go.
If something would, **one** confirmation gives the numbers. Nothing is deleted until you confirm; **Cancel** leaves the
asset as it was.

| What you change | What is deleted |
|-----------------|-----------------|
| New settings for a [Scheduled Investment](../providers/scheduled-investment.md) plan | All the asset's prices, and the events the plan generated: they are generated again |
| Another provider, when the asset was on a Scheduled Investment plan | All the prices and the events the plan generated; the new provider supplies the history |
| **No Provider** | The events the provider generated (its dividends, splits or coupons). The prices are **kept** |
| Another online provider, or new settings for one; a first provider | Nothing, and no question is asked |

!!! example "From a plan to Yahoo Finance"

    > The history of this asset was generated by Scheduled Investment. Switching to Yahoo Finance deletes 1,240 price
    > points and 6 events generated by the provider. 3 transactions lose their link to a deleted event (the
    > transactions themselves are kept). […] This cannot be undone. Continue?

- **Transactions are never deleted.** One recorded against a deleted event, such as a dividend, stays but loses its
  link: its **Linked Event** field is empty. Link it again with [Relink events](../../transactions/relink-events.md).
- **Events you added yourself stay**, with their links.
- If nothing would be lost, or the count could not be obtained, the form saves without a dialog.

!!! warning "A split with adjustments without a purchase cost"

    If a split the provider generated has linked adjustments without a [purchase cost](../../transactions/form.md),
    the change is refused: with the split gone, those units would count as bought at an unknown price.

    The message names the split by its date, and the rest of your edit is saved. Give those adjustments a purchase
    cost, then change the provider again.

---

## 🔗 Related

- 🔌 **[Providers](../providers/index.md)** — what each provider offers
- 🛠️ **[Edit an asset](edit.md)** — the currency, the identifiers, merging duplicates
