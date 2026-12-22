# 📐 Measures

The Measures panel tells you how the rate moved between two points of the chart: the change, the
change in % and the yearly rate.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-measures" alt="FX Measures Panel" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🖱️ Take a measurement

### 📏 Step 1: Turn on measure mode

Click 📏 (**Add measurement**) at the top right of the chart. The **Measures** panel below the chart
opens and reads **Active — click chart**; over the chart the pointer becomes a crosshair.

### 📍 Step 2: Click the start point

A hint shows the date and rate you picked; a dashed line follows the pointer. A measurement needs two
different days: back over the start's day, the line disappears and the pointer shows the
*not allowed* sign (🚫), and a second click there does nothing.

### 🏁 Step 3: Click the end point

Click a point on another day. The measurement is added and measure mode turns off. The two dates are
put in order for you.

??? tip "➕ The whole period in one click — handy on a phone"

    **+ Add measurement** on the **Measures** bar (only **+** on a phone) measures the selected period
    from its first rate to its last, without clicking on the chart.

---

## 📊 Read a measurement

Each measurement is a card showing its dates, the change in % and the number of calendar days; you
can also set its line's colour and style. Expand it to change the dates, again two different days,
and to see **Start**, **End**, **Δ Abs**, **Δ %** and **Δ%/yr** for the pair and for each overlay on
the same axis.

**Δ%/yr** is the yearly rate (CAGR), with $d$ the calendar days between the two dates:

$$
\Delta\%_{yr} = \left(\frac{P_{end}}{P_{start}}\right)^{365/d} - 1
$$

It appears from 30 days on: a shorter span shows `—`, as everywhere in LibreFolio. A line that starts at 0
shows `—` for **Δ %** and **Δ%/yr**, and so does an overlay line whose value changes sign between the
two dates for **Δ%/yr**.

See [Returns & Growth Rates — Financial Theory](../../../financial-theory/fundamentals/returns.md)
for log returns and compounding.

---

## 🔁 Several measurements

Each new measurement is added next to the others, in its own colour; 🗑️ removes one. They stay until
you leave the page.

---

## 💡 Tips

- 🔍 **Zoom in** before clicking, to hit the exact points.
- 📰 Compare the move **before and after an event**, such as a central bank announcement.
- ⚠️ **Δ%/yr** waits for 30 days because compounding inflates short moves: 1 % in 7 days would
  read as about 68 % a year.
