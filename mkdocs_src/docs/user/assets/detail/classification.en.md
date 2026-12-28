# 🗂️ Classification

The **Profile** tab of the asset page opens with the asset's **sector** and **geographic** distribution, when this data is in the asset's profile (set by hand or read by its enrichers). Below it come the description, the key figures and the details: the whole tab is explained in [Profile](profile/index.md). The 🕘 clock beside the title of each chart, and of the description, opens its [history](profile/changes.md#data-history): every change of that data, with who made it.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="Asset Classification Panel" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📊 Sector Distribution

A **pie chart** showing the breakdown by industry sector (e.g., Technology 35%, Healthcare 20%, Finance 15%...). This is especially useful for ETFs and diversified funds to understand the underlying sector allocation.

## 🌍 Geographic Distribution

### World Map

An **interactive world map** with countries colored by allocation weight. Hover over a country to see its percentage. The geography is shown only as this map, with no separate pie chart; countries without data are hatched.

---

## 🛠️ How to Use

1. Open the **Profile** tab, between **Overview** and **Risk & Scenarios**
2. The classification is at the top, with the date of its data («data as of …», or «from …» when the source gives none)
3. When the composition changed in the period chosen at the top of the page, **‹** and **›** beside the date show the
   older and the newer version. Each date of the source («data as of …») counts as one version, with its latest reading
4. Hover over pie chart slices or map regions for details

### 🕘 Versions over time

With two versions or more, the **Versions over time** panel, closed at first, draws one line for the countries and one
for the sectors. Each mark's shape and colour say who wrote the version: a circle for a source, a diamond for one written
by hand, a hollow diamond for one from before the profile. Click a mark to see the composition of that day.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-classification-timeline" alt="The Versions over time panel of the classification: a line for the countries and one for the sectors, coloured where a source or a hand gave a value, with a mark for each version, a circle for a source and a diamond for one written by hand, and the legend of who wrote them" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⚙️ Configuring Classification

Classification data is part of the asset's profile, and can be set in two ways:

1. **From its sources**: the asset's [enrichers](profile/enrichers.md) (justETF, Yahoo Finance, Borsa Italiana…) read the sector and geographic data and fill the profile. They read again every week, and **[Realign](profile/realign.md)** reads them now. An asset without enrichers shows the box **[No enricher configured](profile/realign.md#no-enricher)** instead
2. **By hand**: **Edit data** in the **Profile** tab, or the **Profile data** row of the asset form (✏️), opens the **Profile data** window, where each distribution has its own editor

---

## 🔗 Related

- 👤 **[Profile](profile/index.md)** — The whole Profile tab: enrichers, Refresh, latest changes and history
- ➕ **[Create & Edit](../create-edit/profile-data.md)** — Set the description, sectors and countries by hand

