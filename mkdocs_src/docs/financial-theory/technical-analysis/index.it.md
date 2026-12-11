# 📊 Analisi tecnica

L'analisi tecnica studia **i pattern di prezzo e le dinamiche di mercato** per identificare trend, momentum e volatilità. A differenza dell'analisi fondamentale (che valuta il valore intrinseco di un'azienda), l'analisi tecnica si concentra esclusivamente sui dati storici di prezzo e volume.

---

## 📖 Cosa contiene

### 📉 [Indicatori](indicators/index.md)

Sovrapposizioni grafiche che estraggono dai dati di mercato informazioni su trend, momentum, volatilità, volume o rischio. LibreFolio implementa **24 indicatori backend**, ciascuno spiegato sia da una prospettiva **finanziaria** sia da una prospettiva di **elaborazione dei segnali**:

- 📈 **[Trend](indicators/trend.md)** — EMA, SMA, KAMA, ADX, Aroon
- ⚡ **[Momentum](indicators/momentum.md)** — RSI, MACD, ROC, Stochastic RSI, PPO, CCI
- 🌊 **[Volatilità](indicators/volatility.md)** — Bollinger Bands, ATR, NATR, Donchian Channels
- 📊 **[Volume](indicators/volume.md)** — OBV, MFI
- ⚠️ **Rischio** — Drawdown sotto il picco, Rendimento rolling, Volatilità rolling, Indice di Sharpe rolling, Semi-deviazione rolling, Guadagni / Perdite rolling (Omega), Beta rolling (solo per asset; i concetti sono trattati in [Metriche di rischio](risk-metrics/index.md), mentre il concetto di Rendimento rolling è trattato in [Rendimenti](../fundamentals/returns.md#rolling-return))

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-tree" alt="La ricerca degli indicatori nel grafico dell'asset, raggruppati per famiglia"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🎯 [Benchmark sintetici](synthetic-benchmarks/index.md)

Curve di riferimento matematiche sovrapposte ai grafici per il confronto. A differenza degli indicatori (calcolati *a partire dai* dati di mercato), i benchmark sono generati esclusivamente da parametri:

- **[Crescita lineare](synthetic-benchmarks/linear.md)** — Modello a interesse semplice
- **[Crescita composta](synthetic-benchmarks/compound.md)** — Modello a interesse composto
- **[Onda sinusoidale](synthetic-benchmarks/sine-wave.md)** — Riferimento ciclico per la stagionalità

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart-synthetic-benchmark" alt="Un grafico dell'asset con un benchmark Crescita Composta disegnato sopra il prezzo"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⚡ L'intuizione dietro "Fast" vs "Slow"

In finanza, *fast* e *slow* si riferiscono alla **costante di tempo** ($\tau$) del filtro sottostante.

| Proprietà | Fast ($N$ piccolo) | Slow ($N$ grande) |
|---|---|---|
| Frequenza di taglio $f_c$ | Più alta | Più bassa |
| Reiezione del rumore | Scarsa — lascia passare le alte frequenze (HF) | Buona — forte smussamento |
| Ritardo di fase | Piccolo — reagisce rapidamente | Grande — ritardo significativo |
| $N$ tipico | 9, 12, 14 | 26, 50, 200 |

---

## 🔗 Sezioni correlate

- 🏦 **[Strumenti](../instruments/index.md)** — Gli asset analizzati da questi indicatori
- 📐 **[Fondamentali](../fundamentals/index.md)** — Rendimenti, convenzioni di conteggio dei giorni
- 📈 **[Teoria del portafoglio](../portfolio-theory/index.md)** — Metriche di rischio e allocazione
