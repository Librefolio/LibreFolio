# ➕ Create & Edit Assets

Add an instrument you hold or follow, connect it to a price provider and keep its details right.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-create" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="create-modal" data-title="➕ Manual Creation Form" alt="Manual Create Modal">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="create-wizard-modal" data-title="🧙 Import Wizard Auto-Creation Form" alt="Create Asset from Wizard">
</div>

## 🚀 Create an asset {: #asset-creation-flows }

=== "From the Assets page"

    1. On the **Assets** page, click **+ Add Asset**.
    2. In **Search Online**, type a name, ticker or ISIN and pick a result: LibreFolio fills in the form, connects
       that provider and [checks its data](provider.md#provider-data-comparison).
    3. No result? Fill in the form yourself, and report the search with [**Let us know**](#let-us-know).
    4. Check the fields below, then click **Create Asset**.

=== "From a broker import"

    1. In the import wizard's **Resolve Assets** section, choose **Create new asset** in the security's selector.
    2. The form opens with the report's codes and names. Without a name in the report, **Name** starts with the ISIN
       (or the ticker).
    3. Click one of the **Suggestions** under **Search Online**, or fill in the form yourself.
    4. Click **Create Asset**.

    If the result you pick has the same name as one of your assets, LibreFolio offers to use that asset instead.
    **Use it and add the key** also saves the report's codes on it.

Check these fields before saving:

- **Name**: required and unique; a warning appears if another asset already uses it.
- **Type**: see [Choose the asset type](#choosing-the-asset-type).
- **Units per single price**: how many units one price refers to, usually 1, and 100 for most bonds (below).
- **Currency**: the currency the prices are quoted in. For a fund listed in euros that is EUR, even when the fund is
  denominated in another currency.

After saving from the **Assets** page, the confirmation links to the new asset. If the asset has a provider, its
price history starts downloading right away.

??? info "How Units per single price is filled in"

    Picking a **Search Online** result sets it: to the provider's suggestion if it makes one, with a note under the
    field saying why, otherwise to 100 for a **Bond** and 1 for any other type. [Yahoo
    Finance](../providers/yahoo-finance.md), for example, suggests 100 for a London line quoted in pence.

    - In **Edit Asset** it does the same over the saved value, which changes only when you save.
    - Typing in the field removes the note. Choosing the **Type** yourself leaves the field as it is.

---

## 🔎 Search Online results {: #search-online-results }

**Search Online** asks the providers all at once and sorts their results as they arrive: **premium** sources first
(those your instance vouches for, such as licensed data), then **community** ones.

None of the providers that come with LibreFolio is premium, and all have the same priority: results appear as the
providers answer, unless your administrator [changes the
order](../../../admin/configuration_accounts/providers.md#provider-order).

When the search included a premium source, the list has two parts:

- **Premium**: the premium sources' results, or *No results from the premium sources.*
- **Non-premium sources (community) · N results**, closed. Opening it first shows a warning: LibreFolio does not
  vouch for their prices or data, and choosing one applies to this asset only.

### 📨 Can't find it? Let us know {: #let-us-know }

Once a search has finished, whatever it found, the list offers *Can't find it?* **Let us know**. The report goes to
whoever supports your instance; the link's tooltip tells you where.

| Support address | What **Let us know** does |
|---|---|
| An email address | Your email app opens a message with the subject and the details filled in |
| A web page | The page opens in a new tab with the details in its address; they are copied too, ready to paste |
| None (the default), on a self-hosted instance | A new GitHub issue opens in a new tab, filled in. It is **public**: review it before you submit it |

You send the report yourself, from your own device: it never goes through the LibreFolio server.

??? info "What the report contains"

    The details are in English: the text you searched, each provider asked and its outcome (results, *no answer*, or
    an error code), the identifiers, currency and type in the form, your LibreFolio version, the instance profile and
    the language of the app.

    They never include who you are, an email address, your instance's address or any portfolio data.

??? info "When the link is missing"

    The link appears only when the app knows where to send the report. It is missing when the app could not read
    your instance's configuration: reloading the page tries again. If the list has closed, click in the search box
    to bring it back; emptying the box forgets the search.

---

## 🗂️ Choose the asset type {: #choosing-the-asset-type }

The **Type** field opens a searchable menu of [asset types](../../../financial-theory/instruments/asset-types/index.md).
**ETF** and **Crowdfunding** are families: open one to see its generic member first, then specific ones such as
**Equity ETF** or **Real estate crowdfunding**. Type a few letters to search, by name or code (for example
`etf_bond`).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="type-picker-open" alt="Type menu with the ETF family expanded, each specific ETF type showing its composite icon">
</div>

**Search Online** usually sets a general type such as **ETF**. If you know what the fund holds, refine it, for example
to **Equity ETF**: its badge and icon then show it. A later [check against the provider's
data](provider.md#provider-data-comparison) keeps your choice.

!!! note "An asset with transactions cannot become an Index"

    **Index** is for a benchmark you follow, not one you trade. An asset that already has transactions cannot be
    changed to that type, in this form or in [the editor for several assets](bulk-edit.md): the save is refused and
    says why.

---

## 🔌 Connect a price provider

Connect a provider, check its data against your form, change or remove it: [Price provider](provider.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="The Provider Data Comparison dialog over the Add Asset form: the TICKER row asking which code is the main one, with the provider's code chosen over the one already saved, which is kept as an alternate; the Type row with its current and provider values as icon badges; and Select All, Deselect All, Cancel and Apply Selected" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🛠️ Edit an asset {: #editing-an-asset }

Change an asset's details or its currency: [Edit an asset](edit.md).

## 🏷️ Edit identifiers {: #one-instrument-several-codes }

One asset with all its codes: [Edit identifiers](edit.md#one-instrument-several-codes).

## 🗺️ Set the description, sectors and countries {: #set-sector-and-country-distributions }

The description and the sector and country breakdowns: [Description, sectors and countries](profile-data.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="distribution-editor-sector" alt="Sector distribution editor in the Profile data window" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📥 Import a distribution from CSV {: #importing-a-distribution-csv }

Load a breakdown from a file: [Import a distribution from CSV](profile-data.md#importing-a-distribution-csv).

## 🧺 Edit several assets at once {: #bulk-edit }

Give the same type, status or link to many assets at once: [Edit several assets](bulk-edit.md).

## 🧲 Merge duplicate assets

Fold a duplicate asset into the one you keep: [Merge duplicate assets](edit.md#merge-duplicate-assets).

---

## 🔗 Related

- 📊 **[Asset Detail Page](../detail/index.md)** — view and analyse asset data
- 👤 **[Profile](../detail/profile/index.md)** — the asset's profile and its enrichers
- 🔌 **[Providers](../providers/index.md)** — available pricing providers
- 🧬 **[Asset Identity](../../../developer/frontend/components/features/asset-identity.md)** — for developers: how
  identifiers, provider comparisons and merges work
