# 🗂️ Classification

The **Profile** tab of the asset page opens with the asset's **sector** and **geographic** distribution, when this data is in the asset's profile (set by hand or read by its enrichers). Below it come the description, the key figures and the details: the whole tab is explained in [Profile](profile.md). The 🕘 clock beside the title of each chart, and of the description, opens its [history](profile.md#data-history): every change of that data, with who made it.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="Asset Classification Panel" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📊 Sector Distribution

A **pie chart** showing the breakdown by industry sector (e.g., Technology 35%, Healthcare 20%, Finance 15%...). This is especially useful for ETFs and diversified funds to understand the underlying sector allocation.

## 🌍 Geographic Distribution

### World Map

An **interactive world map** with countries colored by allocation weight. Hover over a country to see its percentage.

### Country Breakdown

A **pie chart** showing the percentage breakdown by country or region (e.g., United States 60%, Europe 25%, Asia 15%...).

---

## 🛠️ How to Use

1. Open the **Profile** tab, between **Overview** and **Risk & Scenarios**
2. The classification is at the top, with the date of its data («data as of …», or «from …» when the source gives none)
3. When the composition changed in the period chosen at the top of the page, pick another date to see that day's
   composition. Each date of the source («data as of …») is listed once, with its latest reading
4. Hover over pie chart slices or map regions for details

---

## ⚙️ Configuring Classification

Classification data is part of the asset's profile, and can be set in two ways:

1. **From its sources**: the asset's [enrichers](profile.md#enrichers) (justETF, Yahoo Finance, Borsa Italiana…) read the sector and geographic data and fill the profile. They read again every week, and **[Realign](profile.md#refresh)** reads them now. An asset without enrichers shows the box **[No enricher configured](profile.md#no-enricher)** instead
2. **By hand**: **Edit data** in the **Profile** tab, or the **Profile data** row of the asset form (✏️), opens the **Profile data** window, where each distribution has its own editor

---

## 🔗 Related

- 👤 **[Profile](profile.md)** — The whole Profile tab: enrichers, Refresh, latest changes and history
- ➕ **[Create & Edit](../create-edit.md#set-sector-and-country-distributions)** — Set the description, sectors and countries by hand

