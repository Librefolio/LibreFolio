# 📉 Indicatori tecnici

LibreFolio espone **24 indicatori tecnici calcolati dal backend**, raggruppati per la proprietà di mercato che misurano. Gli stessi contratti matematici alimentano i grafici degli asset, i grafici FX compatibili, le annotazioni e i consumatori analitici come AI Export.

Gli indicatori contano le **sedute**, non i giorni di calendario: una seduta è un giorno in cui la serie ha una quotazione propria — un prezzo per un asset, un tasso di cambio pubblicato per una coppia FX. Un giorno che la serie completa con l'ultimo valore noto — un fine settimana, un giorno festivo di mercato, qualsiasi giorno senza quotazione — non è una seduta, e non lo è nemmeno un prezzo memorizzato datato in un fine settimana o in un giorno festivo di mercato che ripete solo la chiusura precedente (un [carry memorizzato](../risk-metrics/data-quality/freshness.md#stored-carries)). I periodi, il warm-up e la cronologia minima contano tutte le sedute, quindi SMA 200 calcola la media delle ultime 200 sedute, circa 290 giorni di calendario. Il grafico mantiene le proprie date di calendario: un indicatore ha valori solo nelle sedute e la sua linea collega i giorni di chiusura intermedi. La famiglia Rischio conteggia le proprie finestre in modo diverso. Rolling Volatility, Rolling Sharpe Ratio, Rolling Semi-deviation, Rolling Gains / Losses e Rolling Beta conteggiano le **osservazioni di rendimento** della serie di rendimenti preparata per l'asset: un rendimento per seduta, misurato rispetto alla seduta precedente — per Rolling Beta, per data del [calendario congiunto](../risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs) dei due asset — quindi una finestra di $w$ legge $w$ rendimenti da $w + 1$ prezzi. **Rolling Return** conta i **giorni di calendario**: confronta ogni data con la chiusura determinata esattamente $N$ giorni di calendario prima ([Rolling Return](../../fundamentals/returns.md#rolling-return-calendar)), lo stesso calcolo della [modalità Rolling Return](../../../user/assets/detail/chart.md#primary-modes) del grafico.

!!! info "I campi di prezzo sono importanti"

    Non tutti gli indicatori possono essere eseguiti su ogni serie. **10 dei 24** sono
    indicatori basati solo sulla chiusura e funzionano sia sugli asset sia sui tassi di cambio (EMA, SMA, KAMA, MACD, RSI,
    ROC, PPO, Stochastic RSI, Bollinger Bands, Rolling Return). Gli indicatori che richiedono high, low o
    volume sono solo per gli asset e si dichiarano non disponibili quando questi campi
    non esistono. Anche la famiglia **Rischio** è solo per gli asset, tranne
    Rolling Return, che viene prodotto anche per le coppie FX.

---

## 📈 Trend

Gli indicatori di trend appianano il prezzo o misurano se si è stabilito un movimento direzionale.

| Indicatore | Domanda principale | Dati | Dettagli |
|---|---|---|---|
| **EMA** | Dove si trova la tendenza ponderata recente? | Close | [📖](ema.md) |
| **SMA** | Qual è il prezzo medio a pesi uguali? | Close | [📖](sma.md) |
| **KAMA** | Come dovrebbe adattarsi il livellamento al rumore? | Close | [📖](kama.md) |
| **ADX** | Quanto è forte la tendenza? | High, Low, Close | [📖](adx.md) |
| **Aroon** | Quanto di recente si sono verificati nuovi estremi? | High, Low | [📖](aroon.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-ema" alt="Grafico dell'asset con una sovrapposizione EMA"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Panoramica del gruppo Trend](trend.md)

---

## ⚡ Momentum

Gli indicatori di momentum misurano velocità, pressione direzionale e accelerazione.

| Indicatore | Domanda principale | Dati | Dettagli |
|---|---|---|---|
| **RSI** | Stanno dominando i compratori o i venditori? | Close | [📖](rsi.md) |
| **MACD** | Il momentum della tendenza sta accelerando? | Close | [📖](macd.md) |
| **ROC** | Quanto rapidamente è cambiato il prezzo? | Close | [📖](roc.md) |
| **Stochastic RSI** | Dove si trova l'RSI all'interno del suo intervallo recente? | Close | [📖](stochastic-rsi.md) |
| **PPO** | Qual è il momentum della media mobile in termini percentuali? | Close | [📖](ppo.md) |
| **CCI** | Quanto è distante il prezzo dalla sua media statistica recente? | High, Low, Close | [📖](cci.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-macd" alt="Grafico dell'asset con il MACD, la sua linea del segnale e l'istogramma"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Panoramica del gruppo Momentum](momentum.md)

---

## 🌊 Volatilità

Gli indicatori di volatilità misurano intervallo, dispersione e ampiezza del canale anziché la direzione.

| Indicatore | Domanda principale | Dati | Dettagli |
|---|---|---|---|
| **Bollinger Bands** | Quanto è ampio l'inviluppo statistico del prezzo? | Close | [📖](bollinger-bands.md) |
| **ATR** | Quanto è ampio il true range tipico? | High, Low, Close | [📖](atr.md) |
| **NATR** | Quanto è grande la volatilità rispetto al prezzo? | High, Low, Close | [📖](natr.md) |
| **Donchian Channels** | Quali sono il massimo più alto e il minimo più basso del periodo? | High, Low | [📖](donchian-channels.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-bollinger" alt="Grafico dell'asset con le Bande di Bollinger"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Panoramica del gruppo Volatilità](volatility.md)

---

## 📊 Volume

Gli indicatori di volume combinano la direzione del prezzo con l'attività di negoziazione.

| Indicatore | Domanda principale | Dati | Dettagli |
|---|---|---|---|
| **OBV** | Il volume con segno si sta accumulando o distribuendo? | Close, Volume | [📖](obv.md) |
| **MFI** | Il flusso di denaro indica pressione all'acquisto o alla vendita? | High, Low, Close, Volume | [📖](mfi.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-obv" alt="Un grafico dell'asset con la linea OBV in un pannello a parte"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Panoramica del gruppo Volume](volume.md)

---

## ⚠️ Rischio

Gli indicatori di rischio trasformano la stessa serie dei prezzi in una misura del rischio su finestra mobile. Sono **solo per gli asset** — le coppie FX non li producono — tranne **Rolling Return**, che viene eseguito anche sulle serie dei tassi di cambio.

| Indicatore | Domanda principale | Dati | Dettagli |
|---|---|---|---|
| **Underwater Drawdown** | Quanto è distante il prezzo dal picco raggiunto finora? | Close | [📖](../risk-metrics/current-drawdown.md) |
| **Rolling Return** | Quanto si è mosso il prezzo negli ultimi $N$ giorni di calendario? | Close | [📖](../../fundamentals/returns.md#rolling-return) |
| **Rolling Volatility** | Quanto sono dispersi i rendimenti recenti? | Close | [📖](../risk-metrics/volatility.md) |
| **Rolling Sharpe Ratio** | Il rendimento in eccesso compensa il rischio che comporta? | Close | [📖](../risk-metrics/sharpe-ratio.md) |
| **Rolling Semi-deviation** | Quanto sono ampie le cadute recenti sotto un obiettivo? | Close | [📖](../risk-metrics/sortino-ratio.md#downside-deviation) |
| **Rolling Gains / Losses (Omega)** | I guadagni recenti hanno superato le perdite recenti? | Close | [📖](../risk-metrics/omega-ratio.md#rolling-signal) |
| **Rolling Beta** | Quanto è sensibile l'asset a un asset di confronto? | Close + asset di confronto | [📖](../risk-metrics/beta-active-return.md) |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-drawdown" alt="Grafico dell'asset con la linea Drawdown sotto il picco"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Panoramica delle metriche di rischio](../risk-metrics/index.md)

---

## 🔗 Correlati

- 🎯 **[Benchmark sintetici](../synthetic-benchmarks/index.md)** — Curve di riferimento matematiche
- 📈 **[Grafico interattivo](../../../user/assets/detail/chart.md)** — Dove vengono visualizzati gli indicatori
- 📊 **[Segnali](../../../user/assets/detail/signals.md)** — Come configurare gli overlay in LibreFolio
