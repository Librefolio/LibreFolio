# ➕ Create & Edit Assets

Add an instrument you hold or follow, connect it to a price provider and keep its details right.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-create" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="create-modal" data-title="➕ Manual Creation Form" alt="Manual Create Modal">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="create-wizard-modal" data-title="🧙 Import Wizard Auto-Creation Form" alt="Create Asset from Wizard">
</div>

## 🚀 Create an asset {: #asset-creation-flows }

=== "From the Assets page"

    1. On the **Assets** page, click **+ Add Asset**.
    2. In **Search Online**, type a name, ticker or ISIN and pick a result: LibreFolio fills in the
       form, connects that provider and [checks its data](#provider-data-comparison). No result?
       Fill in the form yourself, and report the search with [**Let us know**](#let-us-know).
    3. Check the fields below, then click **Create Asset**.

=== "From a broker import"

    1. In the import wizard's **Resolve Assets** section, choose **Create new asset** in the
       security's selector.
    2. The form opens with the report's codes and names. If the report has no name, **Name**
       starts with the ISIN (or the ticker).
    3. Click one of the **Suggestions** under **Search Online** to look the security up, or fill in
       the form yourself. Then click **Create Asset**.

    If the result you pick has the same name as one of your assets, LibreFolio offers to use that
    asset instead; **Use it and add the key** also saves the report's codes on it.

Check these fields before saving:

- **Name**: required and unique; a warning appears if another asset already uses it.
- **Type**: see [Choose the asset type](#choosing-the-asset-type).
- **Units per single price**: how many units one price refers to, usually 1, and 100 for most
  bonds. Picking a **Search Online** result sets it, as it sets the name: to the provider's
  suggestion if it makes one, with a note under the field saying why
  ([Yahoo Finance](providers/yahoo-finance.md) suggests 100 for a London line quoted in pence, for
  example), otherwise to 100 for a **Bond** and 1 for any other type. It does so in **Edit Asset**
  too, over the saved value, which changes only when you save. Typing in the field removes the
  note. Choosing the **Type** yourself leaves the field as it is; for a **Bond**, a hint reminds you
  that bonds are usually quoted per 100.
- **Currency**: the currency the prices are quoted in. For a fund listed in euros that is EUR,
  even when the fund is denominated in another currency.

After saving from the **Assets** page, the confirmation links to the new asset. If the asset has a
provider, its price history starts downloading right away.

## 🔎 Search Online results {: #search-online-results }

**Search Online** asks the providers all at once and sorts their results as they arrive:
**premium** sources first (those your instance vouches for, such as licensed data), then
**community** ones, each group by priority. None of the providers that come with LibreFolio is
premium, and all have the same priority: the results appear as the providers answer, unless your
administrator [changes the order](../../admin/configuration_accounts.md#provider-order).

When the search included a premium source, the list has two parts:

- **Premium**: the premium sources' results, or *No results from the premium sources.*
- **Non-premium sources (community) · N results**, closed. Opening it first shows a warning: these
  are third-party sources, LibreFolio does not vouch for their prices or data, and choosing one
  applies to this asset only. The section is closed again the next time you open the form.

### 📨 Can't find it? Let us know {: #let-us-know }

Once a search has finished, whatever it found, even after an error or a timeout, the list offers
*Can't find it?* **Let us know** (between the two parts, when there are two), as long as the app
knows where to send the report. The report goes to whoever supports your instance. If the list has
closed, click in the search box to bring it back; emptying the box forgets the search.

Where the link leads depends on your instance's support address; its tooltip tells you which:

| Support address | What **Let us know** does |
|---|---|
| An email address | Your email app opens a message with the subject and the details filled in |
| A web page | The page opens in a new tab with the subject and the details in its address, so a support form can fill itself in. The details are copied too, ready to paste there; a message confirms the copy, or says it failed |
| None (the default), on a self-hosted instance | A new GitHub issue opens in a new tab, filled in. It is **public**: review it before you submit it |

The link is missing, even with a support address, when the app could not read your instance's configuration;
reloading the page tries again.

The details are in English: the text you searched; each provider asked and its outcome (how many
results, *no answer*, or an error, with its code when it has one; never the error's message); the
identifiers already in the form, and its currency and type unless they are still the defaults of a
new, blank form (your base currency and Stock); your LibreFolio version, the instance profile and the language of the app. When you edit an asset, the details therefore
include the asset's own identifiers (ISIN, ticker…), its currency and its type, as the form shows
them. They never include who you are, an email address, your instance's address or any portfolio
data. You send the report yourself, from your own device: it never goes through the LibreFolio
server.

## 🗂️ Choose the asset type {: #choosing-the-asset-type }

The **Type** field opens a searchable menu of
[asset types](../../financial-theory/instruments/asset-types/index.md). **ETF** and
**Crowdfunding** are families: open one to see its generic member first (**ETF**, **Crowdfund**),
then specific ones such as **Equity ETF** or **Real estate crowdfunding**. Type a few letters to
search both levels, by name or code (for example `etf_bond`).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="type-picker-open" alt="Type menu with the ETF family expanded, each specific ETF type showing its composite icon">
</div>

!!! note "An asset with transactions cannot become an Index"

    **Index** is for a benchmark you follow, not one you trade: a transaction cannot be recorded
    against an Index. An asset that already has transactions therefore cannot be changed to that
    type, in this form or in [the editor for several assets](#bulk-edit): the save is refused and
    says why. An Index that already holds transactions is left alone.

**Search Online** usually sets a general type such as **ETF**. If you know what the fund holds,
refine it, for example to **Equity ETF**: its badge and icon then show what it holds. A later
[check against the provider's data](#provider-data-comparison) keeps your choice.

## 🔌 Connect a price provider

Picking a **Search Online** result connects its provider for you. To set one up by hand, expand
**Provider Assignment** (untick **No Provider** first if it is ticked):

1. Choose the **Provider**, then enter the **Identifier**, its **Identifier Type** and any settings
   the provider asks for.
2. Click **Test Configuration**: LibreFolio fetches a **Current Price** and a few days of
   **History**. ⚠️ means the provider does not offer that data or has none right now (CSS Scraper
   has no history, for example); the test still passes. ❌ is an error: check the identifier and
   the settings. When **History** answers, ⚠️ included, a note recalls that the test reads only
   the last few days: a new asset gets its whole price history when it is created.

⚠️ *Paused for too many requests until …* means the provider has refused LibreFolio's requests
because there were too many: LibreFolio leaves it alone until the time shown, in your local time,
with the date when the pause ends another day. Your settings may well be right, so the test still
passes. When the end of the pause is not known, you see *Too many requests: try again later*.
Meanwhile, the Assets list and the asset page keep showing the last saved price.

An asset has at most one provider; tick **No Provider** if you will enter its prices yourself. See
[Providers](providers/index.md) for what each one offers.

## ⚖️ Check the provider's data {: #provider-data-comparison }

LibreFolio compares the provider's details with your form after you pick a **Search Online**
result, and when you click **Ask Provider**: at the top of **Asset Details** for everything, or
next to **Identifiers** for the codes only. It needs a provider and an identifier.

- Empty fields are filled in, and the provider's extra codes join **Other identifiers**.
- *All data matches provider* means there is nothing to review.
- Anything that differs opens the **Provider Data Comparison** dialog.

The description, the sectors and the countries are not compared here: they belong to the asset's
profile, which its enrichers fill (see [Set the description, sectors and countries](#set-sector-and-country-distributions)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="The Provider Data Comparison dialog over the Add Asset form: the TICKER row asking which code is the main one, with the provider's code chosen over the one already saved, which is kept as an alternate; the Type row with its current and provider values as icon badges; and Select All, Deselect All, Cancel and Apply Selected">
</div>

Each row of the dialog shows your **Current Value** next to the **Provider Value**, and starts
ticked:

1. Untick the rows where you want to keep your value (**Select All** and **Deselect All** help).
2. On an identifier row, choose the main code; the other is kept under **Other identifiers** (see
   [Edit identifiers](#one-instrument-several-codes)). The provider's code is proposed, as it is
   normally the quoted one.
3. Click **Apply Selected**, which counts the rows you take (for example *Apply Selected (2/3)*),
   or **Cancel** to change nothing.

The accepted values only fill in the form: they are stored when you save the asset.

- **Your refined type is kept.** Borsa Italiana, for example, reports every ETFplus instrument as
  plain **ETF**: if you chose **Equity ETF**, that counts as agreeing and no row appears (the same
  goes for **Crowdfunding**). A type *more specific* than yours is still offered.
- **Each question is asked once.** When a search result brings a different ISIN (or other code)
  from the one in the form, LibreFolio first asks which is the main one, and the comparison does
  not ask again.
- **Units per single price is proposed, never filled in.** A check of everything (after a search
  pick, or with **Ask Provider** at the top of **Asset Details**) compares it with the provider's
  suggestion or, without one, with 100 for a bond and 1 for any other type (the type the provider
  proposes, if it proposes another). A difference is a ticked row under **Asset Details**, with a
  note giving the reason: the provider's suggestion, or that bonds are usually quoted per 100 (a
  row proposing the usual 1 has none). Untick it to keep your value. If a check comes back without
  the provider's suggestion (it took too long, for example), the one it gave earlier for the same
  provider and identifier, in the search result or an earlier check, still counts: LibreFolio does
  not propose to undo it.

## 🛠️ Edit an asset {: #editing-an-asset }

On the asset's [detail page](detail/index.md), click **Edit** (✏️), change what you need in the
**Edit Asset** form, and click **Save Changes**.

### 💱 Changing the currency {: #changing-the-currency }

A new **Currency** is always allowed, but prices and events are stored in the currency they were quoted
in, so the old ones cannot stay next to the new ones. Changing the currency deletes some of what is
stored for the asset, and keeps the rest:

| Stored for the asset | After the change |
|----------------------|------------------|
| Its **price history** | Deleted |
| Its **dividends, interest and other events**, the ones you entered and the ones the provider generated | Deleted |
| Your **transactions** | Always **kept**. The ones linked to a deleted event stay, but lose that link |
| Its **splits** | **Kept**, and so are the transactions linked to them: the adjustments of a split keep their link and their cost |

Splits are a ratio, not an amount of money, so they mean the same in any currency.

Before anything is saved, the form asks the server what would go. If the answer cannot be read, the form
shows the error and saves nothing. If nothing would go (the asset has no prices, events or linked
transactions yet), the change is simply saved. If something would, one **Change asset currency** dialog
lists it:

- the **price points** that will be deleted, with the period they cover;
- the **manual events** and the **events generated by the provider** that will be deleted;
- the transactions that **lose their link to a deleted event** (the transactions themselves are kept);
- the **split events** that stay, with the transactions linked to them.

Nothing is deleted until you click **Delete & change currency**; **Cancel** leaves the asset as it was.
The dialog also lets you download a **backup** of the prices and of the events (CSV or JSON) first, when there are some.

After the change, if the asset has a provider and it had prices, they are downloaded again from the
provider, from the oldest date you had, in the new currency. Without a provider, you import the prices
again yourself. The transactions that lost the link to an event can be linked again in one go: see
[Relink events](../transactions/index.md#relink-events).

Changing or removing the provider has its own rules, below.

### 🔄 Changing or removing the provider {: #changing-or-removing-the-provider }

Some changes of provider throw away data LibreFolio had stored. Before saving, the form asks the
server what would go, and if something would, it shows **one** confirmation that gives the numbers.
Nothing is deleted until you confirm; **Cancel** leaves the asset as it was.

| What you change | What is deleted |
|-----------------|-----------------|
| New settings for a [Scheduled Investment](providers/scheduled-investment.md) plan | All the asset's prices, and the events the plan generated: they are generated again from the new settings |
| Another provider, when the asset was on a Scheduled Investment plan | The same: all the prices and the events the plan generated; the new provider then supplies the history |
| **No Provider** | The events the provider generated (its dividends, splits or coupons). The prices you already have are **kept** |
| Another online provider, or new settings for an online one (Yahoo Finance, justETF…); a first provider for an asset that had none | Nothing, and no question is asked |

For example, switching from a plan to Yahoo Finance asks:

> The history of this asset was generated by Scheduled Investment. Switching to Yahoo Finance
> deletes 1,240 price points and 6 events generated by the provider. 3 transactions lose their
> link to a deleted event (the transactions themselves are kept). […] Manual events are kept.
> This cannot be undone. Continue?

What the dialog means:

- **Price points and events** are counted as stored right now. The prices include any you entered
  yourself, when a plan's settings or provider change; with **No Provider** they stay.
- **Transactions are never deleted.** A transaction you recorded against a deleted event, such as a
  dividend or a coupon, stays in your portfolio but loses its link: its **Linked Event** field
  is empty. The dialog counts all such transactions, including any on brokers
  you cannot see, and does not name them.
- **Events you added yourself stay**, with their links.
- If nothing would be lost, or the count could not be obtained, the form saves without a dialog.

⚠️ **One case is refused.** If a split the provider generated has linked adjustments without a
[purchase cost](../transactions/form.md), the change or removal is not made: with the split gone,
those units would count as bought at an unknown price. The form shows the message instead of the
dialog, names the split by its date, and the rest of your edit is saved. Give those adjustments a
purchase cost, then change the provider again.

## 🏷️ Edit identifiers {: #one-instrument-several-codes }

One security can have several codes. LibreFolio keeps **one asset** with all of them, under
**More Info** in the asset form:

- **Identifiers**: the main codes, one per type (ISIN, ticker…). **Add identifier** adds a row and
  **Ask Provider** fetches them. Tick several rows and **Delete**, with their number, appears beside
  the section's title; it asks before removing them.
- **Other identifiers**: any extra code or broker label. Type one and press Enter, comma, semicolon
  or Tab. These codes are searchable and help recognise the asset on later imports.

!!! tip "Keep the quoted code as the main ISIN"

    A price is the value of the last trade, so only a tradeable code has a price. Put that code in
    **ISIN** and everything else in **Other identifiers**, or no provider can price the asset.

### 🏛️ Italian retail government bonds (BTP Valore, BTP Più, BTP Italia)

These bonds are subscribed under one ISIN and traded under another:

| Phase | Code | What it does |
|---|---|---|
| Subscription at issue | the "CUM" ISIN | Entitles you to the **loyalty premium** if you hold to maturity. **Not tradeable**, so no provider quotes it |
| Secondary market | a different ISIN | Freely traded and **quoted**: this is the one with a price |

To sell before maturity, the bond is converted to the market code. Keep both codes on one asset:

1. Put the **market ISIN** in **ISIN**.
2. Put the **CUM ISIN** in **Other identifiers**.
3. Record the **loyalty premium**, when it is paid, as an **Interest** transaction on that asset.
   This works after maturity too: a deactivated asset stays selectable.

When an import brings the CUM code for an asset that holds the market one, LibreFolio asks which
code should lead and keeps the other under **Other identifiers**.

## 🗺️ Set the description, sectors and countries {: #set-sector-and-country-distributions }

The description and the sector and geographic breakdowns are part of the asset's **profile**. The
asset's enrichers fill them when they can; for other assets, set them yourself. The breakdowns feed
the dashboard's allocation charts and the AI Export. To choose the enrichers (the **Enrichers**
button beside **Ask Provider**) and for the rest of the profile, see [Profile](detail/profile.md).

- **The description** is the **Description** field of the asset form. What you type there is
  saved with the asset, as a change to its profile.
- **The sectors and the countries** are in the **Profile data** window:
    - in the asset form, click the **Profile data** row, under the description. The window opens over the form;
      **Keep the changes** hands your changes back to the form, which saves them with the asset,
      and the row counts them until then;
    - on the asset page, click **Edit data** in the **Profile** tab. There **Save all** saves them
      at once.

In the window, **Sector Distribution** and **Geographic Distribution** each list one row per sector
or country, with its weight in percent.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Sector Distribution" alt="Sector distribution editor in the Profile data window">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Geographic Distribution" alt="Geographic distribution editor in the Profile data window">
</div>

- **Add sector** / **Add country** adds a row: pick the entry, then type its weight.
- The **Total** turns green at 100%, amber when something is missing, red when you go over.
- **Balance to 100%**, a row action, moves the whole gap into that row. Tick several rows and the
  bar in the section's title row offers **Balance** with their number: it shares the gap among
  them, in proportion to their weights. At a total of 100% there is no gap, and it does not appear.
  **Delete** in the same bar removes the ticked rows, after asking.
- **Remove** deletes a row, **Ask the source** fetches the enrichers' breakdown, and **Import CSV**
  loads one from a file. Removing the last row clears the breakdown when you save.

### 📥 Import a distribution from CSV {: #importing-a-distribution-csv }

**Import CSV** expects a `name,weight` header, then one row per country or sector, with weights in
percent:

```csv
name,weight
USA,60
Italy,40
```

- **Names** must match exactly, ignoring letter case and surrounding spaces. Countries: an ISO code
  (`IT`, `ITA`) or the name in your language. Sectors: the sector key (such as `Government Bonds`)
  or the name in your language.
- **Weights** go from `0` to `100` and must total 100 (within 0.005 points); each name appears
  once.
- The import is **all-or-nothing**: one bad row blocks it. When it succeeds, it **replaces** the
  whole distribution.

!!! warning "Decimal commas"

    The separator, `,` or `;`, is read from the header. With `,`, the row `Italy,12,5` is silently
    read as `12`. Use `;` throughout (`name;weight`, then `Italy;12,5`), quote the value
    (`Italy,"12,5"`), or write `Italy,12.5`.

## 🧺 Edit several assets at once {: #bulk-edit }

To give the same type, status or link to a whole group of assets, select them instead of opening
each one.

1. On the **Assets** page, switch to the **table** view and tick the assets. They can sit in any of
   the three tables (yours, other users' and watched ones); the selection adds them up. The card
   view has no selection.
2. In the selection bar that appears at the bottom of the screen (it stays there while rows are selected, also after a save), click **Edit selected (N)** (on a narrow screen the button reads just **Edit**). The **Edit N assets**
   window opens on the **Fields** step.

### 🧩 Step 1: Fields {: #bulk-edit-fields }

Every field starts on **Leave as is** and says what the selected assets hold now, with counts: the
types as badges (*ETF ×3*, *Equity ETF ×1*…, the first three and **+N** when there are more than
four), the units, **Active** and **Benchmark** as *Yes ×4* and *No ×1*, how many assets have an
icon and how many different links. The fields are in two zones:

- **Details and classification**: **Icon** (click the circle to pick one), **User URL** and **Type**, the same menu as in [the asset form](#choosing-the-asset-type).
- **Price and status**: **Units per single price** (a whole number from 1), **Active** and
  **Benchmark**, the last two with three choices: **Leave as is**, **Yes**, **No**.

A field you touch gets a **modified** chip, a line telling for how many assets it changes
(*Changes for 4 of 5 · 1 already have it*) and its own **Undo**, which puts it back to **Leave as
is**; **Undo All**, in the title bar, does it for every field. The value you choose is the same for
all the assets, and **only what changes is sent**: an asset that already has it is left out.

!!! note "Removing an icon or a link"

    An empty **User URL**, or no icon chosen, means **Leave as is**. To take an icon or a link away
    from the assets that have one, use **Remove icon** or **Remove URL**: an asset that has none is
    left as it is, and the summary lists only the assets that change. Choosing an icon takes an
    icon removal back; for a link, press the button again (the field is off meanwhile) or use
    **Undo**. The name, the currency, the identifiers and the provider are not in this window, nor
    are the description and the sector and country distributions: use the
    [asset's own form](#editing-an-asset).

**Continue to summary** turns on as soon as at least one asset would change. A units value that is
not a whole number from 1 shows an error and keeps it off.

### ⚡ Validate now {: #bulk-edit-validate }

**⚡ Validate now** is optional: it asks LibreFolio what would happen, without saving anything, and
shows the answer at the top of the window. When it finds nothing, nothing appears.

- 🟥 **Blocks** come first. The one that exists today: **"Index" does not accept transactions**,
  with the assets that have them and how many. The field gets a **blocked** chip. While a block
  stands, nothing can be saved.
- 🟧 **Warnings** never stop the save. The one that exists today is a **family change**, for
  example crowdfunding → ETF: it is allowed, but unusual. An asset that is blocked does not also
  get a warning.

Each banner offers **Remove from the edit**, which takes those assets out of this change (their
chips stay in the list, crossed out, and the table behind the window is not touched), and a
warning also **That's fine**, which closes it for good. Changing any field, or the assets, discards
the answer, because it was about something else.

### 📋 Step 2: Summary {: #bulk-edit-summary }

**Continue to summary** runs the same check by itself and shows what will change: how many assets
change, how many per field, and a table, one row per asset, **before → after**, with *already …*
where the asset has the value already. A warning still open turns its row amber; a block, red,
and turns **Save** off. On a phone, each asset is a card instead of a table row.

**Back** returns to the fields as you left them. **Save N assets** sends everything at once, and
the save is **all or nothing**:

- If every asset passes, a message tells how many assets and which fields were updated and the
  list reloads. The window stays open on the summary with a green **✓ Saved** next to the buttons
  (**Cancel** becomes **Close**) and your selection stays, so you can go **Back** and change the
  same assets again; the check goes away as soon as you do.
- If one does not (it was deleted meanwhile, for example), **nothing is saved**: the summary stays,
  a red banner says *no asset was changed* and names the one that stopped it. Take it out of the edit
  and save the rest, or go back.

Closing the window without saving changes nothing and keeps your selection.

## 🧲 Merge duplicate assets

If the same instrument ended up as two assets, each holds part of its history. To fold one into
the other:

1. On the **Assets** page, use **Merge with…** on the asset that should disappear: the button on
   its card, or the right-click menu in the table.
2. Choose the asset to keep (inactive ones too) and click **Continue**. On a day both have a price,
   the kept asset's price wins; so does its price provider, if it has one.
3. Read **What moves**: the exact counts of transactions, prices and events. Where both assets
   have a different code of the same type, choose the one that leads.
4. Click **Merge and delete**. The first asset is deleted; this cannot be undone.

No identifier is lost: each code of the deleted asset fills an empty field of the kept one or joins
its **Other identifiers**. Identical events are merged.

During an import, when two of your assets carry a security's ISIN, its **Resolve Assets** card
says *Two stored assets match this security* and offers **Merge**. Matching names alone never
trigger it.

## 🔗 Related

- 📊 **[Asset Detail Page](detail/index.md)** — View and analyze asset data
- 👤 **[Profile](detail/profile.md)** — The asset's profile and its enrichers
- 🔌 **[Providers](providers/index.md)** — Available pricing providers
- 🧬 **[Asset Identity](../../developer/frontend/components/features/asset-identity.md)** — For developers: how identifiers, provider comparisons and merges work
