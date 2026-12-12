# ⚙️ Chart Settings

The **Chart Settings** window changes how charts look and which overlays they draw. It serves both
the [FX list](index.md) and the [Assets list](../assets/index.md), and each list keeps its own
settings: changing the FX charts never touches the asset charts.

---

## 🔓 Open chart settings

- 🌐 **For all charts** — click **Settings** (⚙️) in the list toolbar. The window is titled
  **Chart Settings**. Applying it replaces the custom settings of every chart in the list, detail
  pages included, and the window warns you about it.
- 🎯 **For one chart** — click ⚙️ on a card. The window is titled **Chart Settings (Local)**, and
  its settings apply to that chart only.

!!! note "Detail pages use inline panels"

    On a [pair detail page](detail/index.md) (and on an asset detail page), ⚙️ on the chart opens
    the same appearance settings in a panel, and the **Signals** panel above the chart holds the
    overlays. They are the same settings as the card's local ones.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="chart-settings" alt="Chart Settings Modal" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 👀 Preview before you apply

The window shows a preview chart with a view selector. It is the chart's saved view, and **Apply**
saves it: **Abs**, **%** or **Rolling Return**. It is the same chart as on the
[pair](detail/index.md) and [asset](../assets/detail/chart.md) detail pages, only taller than a
card's chart: a line (no candlesticks), without the toolbar, event markers or measure tool, and you
can zoom it with the mouse wheel like on the detail page. It draws with the look and the axis ranges
you are editing, and a comparison signal shows its asset's icon and type in the tooltip. Your charts
change only when you click **Apply**; **Cancel** asks before discarding your changes.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="chart-settings" alt="Chart settings modal with the live preview">
</div>

- 🌐 **For all charts**, the preview draws a demo curve. The server computes the indicators on it,
  so they look exactly as they will on your real charts.
- 🎯 **For one chart**, the preview uses that chart's real data. Indicators show the last applied
  settings until you click **Apply**, and a banner reminds you of it.

A signal looks the same in the preview as on the card, so what you see here is what the card draws
after **Apply**.

### 🔁 Rolling Return view

On **Rolling Return** the preview draws the rolling return of the rate or of the asset, with the
rolling returns of its comparisons. For one chart it uses the card's real data and, on an FX chart,
the FX pairs compared on it; for all charts it draws a demo curve. Two more controls choose the window: **1W**, **1M**, **3M**, **1Y** or a custom
amount. Until you choose one, the window is automatic: the largest preset that fits the period
shown in the list, or **1W** when none fits. The Signals list shows only the comparisons this view draws, with another FX pair on
an FX chart and with another asset on an asset chart; technical indicators and benchmarks stay saved
but are hidden until you switch the preview back to **Abs** or **%**.

---

## 🎨 Appearance

| Setting | What it does | Default |
|---------|--------------|---------|
| **Baseline Colors** | Green above, red below the start of the period, with a dashed baseline. It applies to the cards in the lists, the detail pages and the preview | On |
| **Area Fill** | Gradient under the line | On |
| **Grid Lines** | Horizontal dashed grid | On |
| **Stale Gradient** | Fades the days without a new value, which repeat an earlier one | On |
| **Line shape** | How the chart joins its points: **Segments**, **Steps** or **Smooth curve**. This row is in the detail pages' inline appearance panel, for that chart only; the shape of every chart is a preference in your user settings | **Segments** |

### 📏 Axis ranges

**Y-Axis Scale** has one row for each axis on the chart: the main axis (the rate, or the percentage
in % view) and one for each indicator scale, such as the **RSI axis**. Indicators that share a
scale share a row.

- **Auto** fits the data on that axis. **Default** on the main axis in the **Abs** view.
- **Include 0** fits the data and also shows zero. **Default** on the main axis in the **%** view.
- **Custom** uses the **Min** and **Max** you type.

The **Abs** and **%** views keep separate ranges: switch the preview to **%** to set the
percentage one.

---

## 📈 Overlay signals

Add overlays from three dropdowns, the same as in the detail page's [Signals panel](detail/signals.md):

- 🧮 **Technical Indicators** — 10 indicators work on FX rates (asset charts offer more), grouped by
  family with a search box. The math is in
  [Technical Indicators — Financial Theory](../../financial-theory/technical-analysis/indicators/index.md).
- ↔️ **Data Comparison** — another FX pair or an asset on the same chart. On an FX card the line of
  an asset is its price in the asset's own currency, with no conversion, exactly as the
  [pair detail page](detail/index.md) draws it: read it in the **%** view, where it starts at its own
  first value like the rate. In **Abs** it sits on the rate's axis. The list loads the daily prices of
  the compared assets once for all cards, and asks nothing when no card compares an asset. In the
  window opened for **all charts** a comparison with an asset is not drawn, because the demo curve
  has no real asset to compare with (as in the [Assets list](../assets/index.md)).
  An asset is picked in the same panel as the risk comparison's: a search box, **Type** and
  **Currency** filters, each row showing the asset's icon, name, type and currency, and the benchmarks
  listed first; one click chooses and closes. The chart's own asset is greyed out, and one that
  another comparison already uses carries a warning mark but can still be chosen.
- 📐 **Synthetic Benchmarks** — reference curves built from parameters alone, not market data:
  [Linear](../../financial-theory/technical-analysis/synthetic-benchmarks/linear.md),
  [Compound](../../financial-theory/technical-analysis/synthetic-benchmarks/compound.md) and
  [Sine Wave](../../financial-theory/technical-analysis/synthetic-benchmarks/sine-wave.md).

Each signal becomes a card with its parameters, a 📖 link to its theory page and, once computed, a
diagnostics icon.

---

## 💾 Where settings are saved

- Chart settings are saved in **this browser**, for your user, separately for the FX and asset
  lists. A chart's own settings sit on top of its list's settings.
- They are not stored on the server: another browser or device starts from the defaults, and
  clearing this site's browser data resets them. The exception is the **Line shape** of every chart:
  it is a user preference kept by the server, with the administrator's default, so it follows you to
  other browsers. Only a chart's own shape stays in this browser.
- The selected period is not a chart setting: the pages of the same browser tab share it.
