# 🔍 Pair Detail Page

Click a pair in the [FX list](../index.md) to open its page: a large chart of its rates, with tools
to analyse, edit and configure the pair.

---

## 🗺️ The page at a glance

- **Header** — ⇄ swaps the pair's direction and the list card follows (with unsaved changes in the
  rate editor, LibreFolio asks first); ← goes back to the list.
- **Toolbar** — the period, the latest rate with its change, and the **AI Export**, **Providers**,
  **Sync** and **Reload** buttons. **Reload** reads the stored rates again; **Sync** downloads new
  ones, see [Synchronization](../sync.md).
- **Below** — the folded **Signals** panel, the chart, then the folded **Measures** panel.

---

## 🧭 Features

### 📈 [Interactive Chart](chart.md)

The rate history, with zoom, pan, an **Abs** / **%** view and period presets.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-chart" alt="FX Detail Chart" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 [Signals](signals.md)

Indicators, comparisons and benchmark curves drawn on the chart; ten indicators work on FX rates.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-signals" alt="FX Signals Panel" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📐 [Measures](measures.md)

The change, the change in % and the yearly rate between two points of the chart.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-measures" alt="FX Measures Panel" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ✏️ [Data Editor](data-editor.md)

Add, edit or delete single rates, or import many at once from a CSV file.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-editor" alt="FX Data Editor" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ⚙️ [Provider Config](provider.md)

**Providers** changes where the rates come from: the provider, backup routes and chains.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="provider-config" alt="Provider Configuration" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧠 AI Export

**AI Export** prepares a snapshot of the pair, or an **FX Pair Analysis** or **FX Exposure Impact**
request, to paste into an AI assistant. FX Exposure Impact counts only the cash and the positions
held directly in the pair's currencies: it does not look inside funds. See
[FX AI Export](../../ai-export/fx.md).

---

## 🔗 Related

- ⚙️ **[Chart Settings](../chart-settings.md)** — Chart look and overlay signals
- 📋 **[FX Overview](../index.md)** — Back to the FX list page
