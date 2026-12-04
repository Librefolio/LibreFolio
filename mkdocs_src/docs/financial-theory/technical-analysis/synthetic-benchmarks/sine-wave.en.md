# 🌊 Sine Wave

A sine wave benchmark represents **periodic oscillation**. It is the only non-growth benchmark in LibreFolio.

---

## 💡 Financial Meaning

Useful for:

- Modelling **seasonality** (e.g. agricultural commodities, tourism-linked currencies).
- Providing a visual reference for **cyclic patterns** that traders suspect in the data.
- Testing the rendering pipeline with a known analytic waveform.

---

## 🔢 Mathematical Formula

$$
y(t) = y_0 \cdot \left(1 + \frac{\text{offset}}{100} + \frac{A}{100} \cdot \sin\!\left(\frac{2\pi t}{T}\right)\right)
$$

where:

- $A$ is the amplitude in % of the base value: the half-swing (zero to peak), so the curve moves $A$% above and below its centre line and the peak-to-peak range is $2A$%,
- $T$ is the period in days,
- $t$ is the number of days since the first data point,
- $y_0$ is the base value (first data point),
- $\text{offset}$ is a vertical shift in % of the base value.

---

## ⚙️ Parameters

| Parameter | Key | Default | Description |
|---|---|---|---|
| Amplitude | `amplitude` | 15 | Half-swing (zero to peak) as % of base value; the peak-to-peak range is twice this. |
| Period | `period` | 45 | Full cycle length in days. |
| Offset | `offset` | 0 | Vertical shift as % of base value. |

---

## 🔍 Interpretation

If the actual price roughly tracks the sine reference, the market exhibits a detectable cyclic component at that frequency. Deviations from the sine suggest non-periodic shocks or trend drift. Adjusting the period parameter lets you scan across different cycle lengths — effectively performing a manual version of spectral analysis.

:material-link: [Sine Wave on Wikipedia](https://en.wikipedia.org/wiki/Sine_wave){ target="_blank" }


