# ![](../../../static/icons/asset-types/index.png){: width="32" style="vertical-align: middle;" } Indice e Benchmark

Un **indice** è una misura statistica di una sezione del mercato finanziario. Traccia la performance di un gruppo di asset e funge da **benchmark** rispetto al quale gli investitori misurano la performance del proprio portafoglio.

---

## 🔑 Caratteristiche principali

| Proprietà | Dettaglio |
|----------|--------|
| **Negoziabile?** | Non direttamente — ma ETF e futures replicano gli indici |
| **Esempi** | S&P 500, MSCI World, FTSE 100, DAX, Nikkei 225 |
| **Uso in LibreFolio** | Riferimento benchmark di sola lettura per il segnale [Confronto asset](../../../user/assets/detail/signals.md); le transazioni non sono consentite |
| **Determinazione del prezzo** | Calcolata dai pesi dei componenti; l'indice non è negoziato in borsa |

---

## 📊 Come vengono costruiti gli indici

### 📈 Metodi di ponderazione

| Metodo | Formula | Esempio |
|--------|---------|---------|
| **Ponderato per capitalizzazione di mercato** | Peso ∝ capitalizzazione di mercato della società | S&P 500, MSCI World |
| **Ponderato per prezzo** | Peso ∝ prezzo delle azioni | Dow Jones, Nikkei 225 |
| **Ponderato equamente** | Tutti i componenti hanno lo stesso peso | S&P 500 Equal Weight |

### 🔄 Ribilanciamento

Gli indici vengono ribilanciati periodicamente — i componenti vengono aggiunti, rimossi o riponderati. Ciò avviene in genere ogni trimestre. Gli ETF che replicano l'indice devono adeguare di conseguenza le proprie posizioni.

---

## 📐 Utilizzo dei benchmark in LibreFolio

LibreFolio offre due tipi di benchmark:

### 📊 Benchmark reali (Confronto asset)

Confronta il grafico del tuo asset con un altro asset reale (ad es., confronta la tua azione con l'ETF S&P 500). Questo utilizza la sovrapposizione del segnale **Confronto asset**.

Qualsiasi asset può essere contrassegnato come **benchmark di confronto** tramite un flag separato (`is_benchmark`, condiviso tra gli utenti). Il flag non dipende dal tipo di asset: un indice non viene contrassegnato automaticamente e un asset non-indice può esserlo. Gli asset contrassegnati sono elencati per primi nei selettori di confronto (selettori di rischio e grafico).

### 🎯 Benchmark sintetici

Curve di riferimento matematiche che rispondono alla domanda: «e se il mio asset fosse cresciuto del X% all'anno?»:

- **[Crescita lineare](../../technical-analysis/synthetic-benchmarks/linear.md)** — Modello a interesse semplice
- **[Crescita composta](../../technical-analysis/synthetic-benchmarks/compound.md)** — Modello a interesse composto
- **[Onda sinusoidale](../../technical-analysis/synthetic-benchmarks/sine-wave.md)** — Riferimento ciclico per la stagionalità

---

## 🔗 Contenuti correlati

- 📊 **[ETF](etfs.md)** — Strumenti che replicano gli indici
- 🎯 **[Benchmark sintetici](../../technical-analysis/synthetic-benchmarks/index.md)** — Curve di riferimento matematiche
- 📈 **[Rendimenti e tassi di crescita](../../fundamentals/returns.md)** — Misurare la performance rispetto al benchmark
