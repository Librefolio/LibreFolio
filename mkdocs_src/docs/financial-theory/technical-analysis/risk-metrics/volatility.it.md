# 📊 Volatilità

La volatilità misura la **dispersione dei rendimenti** — quanto il prezzo di un asset fluttua nel tempo. È la misura di rischio più fondamentale in finanza e la base di quasi tutte le altre metriche di rischio.

---

## 🔢 Formula {: #formula }

### 📐 Deviazione Standard dei Rendimenti {: #standard-deviation-of-returns }

$$
\sigma = \sqrt{\frac{1}{N-1} \sum_{i=1}^{N} (R_i - \bar{R})^2}
$$

dove $R_i$ sono i rendimenti dei singoli periodi e $\bar{R}$ è il rendimento medio.

### 📈 Annualizzazione {: #annualization }

La volatilità per periodo viene annualizzata moltiplicandola per la radice quadrata del numero di periodi contenuti in un anno:

$$
\sigma_{annual} = \sigma_{period} \times \sqrt{f}
$$

Il fattore $f$ è **misurato dai dati osservati**, non fissato in anticipo: è il numero di rendimenti effettivamente utilizzati, riscalato a un anno solare completo in base all'intervallo temporale che coprono.

$$
f = \frac{N \times 365}{D}
$$

dove $N$ è il numero di rendimenti di periodo e $D$ i giorni di calendario che essi coprono.

!!! info "Perché una radice quadrata?"

    Si assume che i rendimenti siano indipendenti tra i periodi. La varianza di una somma di $f$ variabili indipendenti è $f$ volte la varianza individuale. Pertanto:

    $$\text{Var}_{annual} = f \times \text{Var}_{period}$$

    $$\sigma_{annual} = \sqrt{f} \times \sigma_{period}$$

!!! info "√252 è un risultato, non una costante"

    Un titolo con prezzo giornaliero contribuisce con circa 252 rendimenti nell'arco di un anno solare completo, quindi $f = 252 \times 365 / 365 = 252$ e si ritrova il familiare $\sqrt{252}$ — come esito della misurazione, non come assunzione scritta al suo interno. Uno strumento che viene scambiato ogni giorno di calendario, come le criptovalute, dà $f \approx 365$ e quindi $\approx \sqrt{365}$: un $\sqrt{252}$ codificato in modo fisso **sottostimerebbe** la sua volatilità annualizzata. Un fondo con prezzo settimanale dà $f \approx 52$.

    → Vedi **[Annualizzazione Osservata](observed-annualization.md)** per la derivazione, gli esempi svolti e cosa aggiunge la copertura a questi elementi.

---

## 💡 Interpretazione {: #interpretation }

| Volatilità Annualizzata | Asset Tipici |
|---|---|
| 1-5% | Mercato monetario, obbligazioni a breve termine |
| 5-15% | Titoli di Stato, obbligazioni societarie investment-grade |
| 15-25% | Azioni large-cap, ETF azionari diversificati |
| 25-40% | Azioni small-cap, singoli titoli azionari |
| 40-80%+ | Criptovalute, azioni meme, prodotti a leva |

---

## 📊 Volatilità Realizzata vs Implicita {: #realized-vs-implied-volatility }

### 📈 Volatilità Realizzata (Storica) {: #realized-historical-volatility }

Calcolata dai dati di prezzo **passati**. È quella che calcola LibreFolio:

$$
\sigma_{realized} = \text{StdDev}(\text{rendimenti storici})
$$

### 🔮 Volatilità Implicita {: #implied-volatility }

Estratta dai **prezzi delle opzioni** utilizzando il modello di Black-Scholes. Rappresenta l'**aspettativa** del mercato sulla volatilità futura:

$$
C = f(S, K, T, r, \sigma_{implied})
$$

La volatilità implicita è prospettica ma disponibile solo per asset su cui esistono opzioni.

---

## 🔄 Volatilità a Finestra Mobile {: #rolling-window-volatility }

Invece di calcolare un singolo valore di volatilità per l'intero periodo, la **volatilità a finestra mobile** calcola $\sigma$ su una finestra scorrevole di $w$ osservazioni di rendimento — una per ogni giorno di quotazione con un rendimento, ad esempio $w = 30$ — producendo una serie temporale che mostra come la volatilità evolve:

$$
\sigma_t^{(w)} = \text{StdDev}(R_{t-w+1}, R_{t-w+2}, \ldots, R_t)
$$

Questo è utile per:

- Identificare i **regimi di volatilità** (periodi calmi vs turbolenti)
- Rilevare il **clustering della volatilità** (i giorni ad alta volatilità tendono a seguire giorni ad alta volatilità)
- Impostare dimensioni di posizione dinamiche (ridurre l'esposizione durante i periodi ad alta volatilità)

---

## 🎛️ Equivalente nell'elaborazione del segnale — L'inviluppo RMS dei rendimenti {: #signal-processing-equivalent }

Il segnale del grafico **Volatilità mobile** è un **rivelatore di potenza**: i rendimenti vengono elevati al quadrato, mediati da una
finestra FIR rettangolare di $w$ osservazioni (30 per impostazione predefinita), e la radice quadrata riporta il risultato alle unità dei rendimenti. Scritta
con la [media mobile semplice](../indicators/sma.md) $\text{MA}_w$:

$$
\sigma_t^{(w)} = \sqrt{\frac{w}{w-1}\Big(\text{MA}_w\big(R^2\big)_t - \text{MA}_w(R)_t^{\,2}\Big)} \times \sqrt{f}
$$

Sottrarre la media al quadrato elimina la parte lenta dei rendimenti (il trend), quindi ciò che si misura è l'energia delle
fluttuazioni attorno ad essa. La finestra è un boxcar: ogni rendimento pesa allo stesso modo finché è al suo interno, e nulla dopo.

!!! example "Un crollo entra ed esce dalla finestra"

    Trenta rendimenti di −1% e +1% alternati, a 252 rendimenti all'anno, danno 16,1%. Si metta un giorno di −8% al posto del primo: la linea salta
    a 28,2% e vi resta per 30 osservazioni, poi scende di colpo quando il −8% esce dalla finestra. Quel calo non è
    la calma che ritorna — è il boxcar che dimentica.

Un [ATR](../indicators/atr.md) misura la stessa ampiezza sugli intervalli di prezzo, con una finestra esponenziale che dimentica
gradualmente anziché tutto in una volta.

---

## 📐 Volatilità e Teoria del Portafoglio {: #volatility-and-portfolio-theory }

La volatilità gioca un ruolo centrale nella [Teoria Moderna del Portafoglio](../index.md):

- È il **denominatore** dell'[indice di Sharpe](sharpe-ratio.md)
- Determina l'**ampiezza** delle [Bande di Bollinger](../../technical-analysis/indicators/bollinger-bands.md)
- È l'input chiave per l'ottimizzazione del portafoglio (minimizzare $\sigma_p$ per un $R_p$ obiettivo)
- La [Diversificazione](../../portfolio-theory/diversification.md) riduce la volatilità del portafoglio quando le correlazioni tra asset sono inferiori a 1

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "Volatilità ≠ Rischio"

    La volatilità tratta allo stesso modo i movimenti al rialzo e al ribasso. Un asset che registra frequentemente picchi verso l'alto ha un'elevata volatilità ma può essere molto attraente. Per una misura focalizzata sul ribasso, usa l'[indice di Sortino](sortino-ratio.md) o il [drawdown massimo](max-drawdown.md).

!!! warning "Non normalità"

    I rendimenti finanziari tipicamente presentano:

    - **Code spesse** (eventi più estremi di quanto preveda una distribuzione normale)
    - **Asimmetria negativa** (grandi cali più frequenti dei grandi guadagni)
    - **Clustering della volatilità** (periodi calmi e turbolenti)

    La sola deviazione standard non cattura queste caratteristiche.

---

## 🔗 Correlati {: #related }

- 📐 **[indice di Sharpe](sharpe-ratio.md)** — Usa la volatilità come denominatore del rischio
- 📊 **[indice di Sortino](sortino-ratio.md)** — Variante della volatilità solo al ribasso
- 📏 **[Bande di Bollinger](../../technical-analysis/indicators/bollinger-bands.md)** — Inviluppo di volatilità sui grafici
- 🔀 **[Diversificazione](../../portfolio-theory/diversification.md)** — Ridurre la volatilità del portafoglio
