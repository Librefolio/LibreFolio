# 🗺️ Set the description, sectors and countries {: #set-sector-and-country-distributions }

The description and the sector and geographic breakdowns are part of the asset's **profile**. The asset's enrichers
fill them when they can; for other assets, set them yourself. The breakdowns feed the dashboard's allocation charts
and the AI Export.

To choose the enrichers (the **Enrichers** button beside **Ask Provider**) and for the rest of the profile, see
[Profile](../detail/profile/index.md).

---

## ✏️ Where to edit them

- **The description** is the **Description** field of the asset form. It is saved with the asset.
- **The sectors and the countries** are in the **Profile data** window, which opens from two places:
    - in the asset form, the **Profile data** row under the description. **Keep the changes** hands them back to the
      form, which saves them with the asset;
    - on the asset page, **Edit data** in the **Profile** tab. There **Save all** saves them at once.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Sector Distribution" alt="Sector distribution editor in the Profile data window">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Geographic Distribution" alt="Geographic distribution editor in the Profile data window">
</div>

## ⚖️ Fill a breakdown

**Sector Distribution** and **Geographic Distribution** each list one row per sector or country, with its weight in
percent.

1. **Add sector** / **Add country** adds a row: pick the entry, then type its weight.
2. Watch the **Total**: green at 100 %, amber when something is missing, red when you go over.
3. Close the gap with **Balance to 100%**, a row action that moves the whole gap into that row. Or tick several rows
   and click **Balance** in the bar of the section's title: it shares the gap among them, in proportion to their
   weights.

**Remove** deletes a row, and **Delete** in the same bar removes the ticked rows, after asking. Removing the last row
clears the breakdown when you save. **Ask the source** fetches the enrichers' breakdown.

!!! example "Balance two rows"

    USA 50 % and Europe 30 % make 80 %. Tick both and click **Balance**: the 20 points are shared in proportion, so
    USA becomes 62.5 % and Europe 37.5 %.

---

## 📥 Import a distribution from CSV {: #importing-a-distribution-csv }

**Import CSV** loads a breakdown from a file with a `name,weight` header, then one row per country or sector, with
weights in percent:

```csv
name,weight
USA,60
Italy,40
```

- **Names** must match exactly, ignoring letter case and surrounding spaces. Countries: an ISO code (`IT`, `ITA`) or
  the name in your language. Sectors: the sector key (such as `Government Bonds`) or the name in your language.
- **Weights** go from `0` to `100` and must total 100 (within 0.005 points); each name appears once.
- The import is **all-or-nothing**: one bad row blocks it. When it succeeds, it **replaces** the whole distribution.

!!! warning "Decimal commas"

    The separator, `,` or `;`, is read from the header. With `,`, the row `Italy,12,5` is silently read as `12`. Use
    `;` throughout (`name;weight`, then `Italy;12,5`), quote the value (`Italy,"12,5"`), or write `Italy,12.5`.

---

## 🔗 Related

- 👤 **[Profile](../detail/profile/index.md)** — the asset's profile and its enrichers
- ➕ **[Create & Edit Assets](index.md)** — the asset form
