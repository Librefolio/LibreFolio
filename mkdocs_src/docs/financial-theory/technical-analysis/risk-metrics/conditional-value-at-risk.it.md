# 🌊 VaR condizionale

Il VaR condizionale prende il testimone esattamente dove si ferma il Value at Risk: misura la perdita media nei casi in cui la soglia del Value at Risk è stata effettivamente superata.

Il [Value at Risk](value-at-risk/index.md) dice **dove inizia la coda**. Questo dice **quanto è profonda**. È tutta qui la differenza, ed è per questo che è la cifra con cui la sezione si apre.

---

## 🔢 Formula {: #formula }

A livello di confidenza $c$, il VaR condizionale è la perdita attesa **dato** che la perdita ha superato il Value at Risk:

$$
CVaR_c = E\left[\, L \mid L \ge VaR_c \,\right]
$$

Empiricamente, è la media delle perdite nella coda oltre la soglia — la media dei casi negativi, anziché il confine dei casi negativi.

Poiché fa la media di una regione invece di leggere un punto, porta con sé un'informazione che il quantile non può dare: due portafogli con lo **stesso** Value at Risk possono avere valori di VaR condizionale molto diversi, uno che supera la soglia di poco e l'altro di molto. Nulla del primo valore li distingue; questo sì.

!!! tip "Premia coerentemente anche la diversificazione"

    C'è una seconda ragione, più tecnica, per cui la pratica del rischio si è spostata verso le medie della coda. Un quantile può comportarsi in modo perverso quando i portafogli vengono combinati: è possibile che il Value at Risk di un portafoglio combinato superi la somma dei Value at Risk delle sue parti, il che significherebbe che diversificare ha aumentato il rischio. Una media sulla coda non ha questo difetto, il che la rende la misura dal comportamento più regolare quando si confronta il rischio tra composizioni diverse.

---

## 🔬 Come viene calcolata la media della coda {: #how-the-tail-average-is-taken }

La coda contiene raramente un numero intero di osservazioni. Al 95% di confidenza su qualche centinaio di periodi, il confine della coda cade **tra** due perdite osservate, e l'osservazione che si trova su quel confine appartiene alla coda solo in parte.

La media pondera quindi quell'osservazione di confine per la frazione che si trova effettivamente oltre la soglia, invece di contare allo stesso modo ogni osservazione della coda. Trattare un'osservazione parzialmente inclusa come pienamente inclusa trascina la media verso il confine — cioè verso la perdita meno severa della coda — e riporta quindi una coda meno profonda di quanto non sia.

---

## 📐 Lo stimatore coerente {: #the-correction }

Il calcolo è lo stimatore coerente di Acerbi e Tasche (Rockafellar e Uryasev). Con le $T$ perdite ordinate dalla peggiore,
$m = (1 - c) \cdot T$ e $k = \lfloor m \rfloor$:

$$
CVaR_c = \frac{1}{m} \left( \sum_{j=1}^{k} L_{(j)} + (m - k)\, L_{(k+1)} \right)
$$

la somma delle $k$ perdite peggiori più la frazione $m - k$ della successiva, divisa per $m$.

!!! example "250 giorni al 95%"

    $m = 12.5$ e $k = 12$: le dodici perdite peggiori contano per intero, la 13ª conta per metà, e il totale è diviso
    per 12,5.

!!! warning "Una media uniforme legge la coda come meno profonda"

    Contare per intero l'osservazione di confine dà a ogni osservazione della coda lo stesso peso, e quell'osservazione è la
    perdita più piccola della coda. Su 2.000 serie simulate la media uniforme è risultata più bassa di quella coerente
    in ogni singola serie, di circa lo 0,27% del suo valore in media: riporta il caso negativo medio come più mite di quanto dicano i dati.

Lo scarto tra le due cresce con il livello di confidenza: più alto è il livello, meno osservazioni giacciono nella coda,
quindi l'unica osservazione parzialmente inclusa porta una quota maggiore della media. Al 99% poche osservazioni decidono
il valore.

Il [Value at Risk](value-at-risk/index.md) accanto a questo valore è l'osservazione in posizione $\lceil m \rceil$ — vedi
[Quale osservazione è il VaR](value-at-risk/order-statistic.md#what-the-correction-changes). I due rispondono a domande
diverse: questo a come viene calcolata la media della coda, quello a dove inizia la coda.

---

## 💡 Interpretazione {: #interpretation }

Leggi questo valore come *quanto peggiora quando peggiora* — l'esito medio nei casi peggiori della finestra, non il peggiore di essi.

- È sempre almeno tanto severo quanto il Value at Risk allo stesso livello, perché fa la media di valori che sono tutti oltre quella soglia.
- Il divario tra i due è di per sé informativo: un VaR condizionale molto superiore al suo Value at Risk descrive un portafoglio i cui casi negativi, quando arrivano, sono molto peggiori di quanto suggerisca la soglia.
- Come il quantile che estende, legge la **distribuzione** e non la sequenza: rimescolare l'ordine dei rendimenti osservati lo lascia invariato. La visione dipendente dal percorso appartiene al [Drawdown massimo](max-drawdown.md) e al [Drawdown attuale](current-drawdown.md), e un quadro completo ha bisogno di entrambi.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "La coda è stimata da poche osservazioni"

    Per definizione, solo una piccola frazione della finestra giace oltre la soglia, e al 99% quella frazione è molto piccola. Il valore è quindi la meno stabile delle misure distributive: può spostarsi in modo evidente man mano che arrivano nuove osservazioni, e due finestre adiacenti possono discordare più di quanto suggerisca la loro differenza di lunghezza.

!!! warning "È comunque limitato dalla storia che gli è stata data"

    Fare la media della coda non evoca perdite che il portafoglio non ha mai vissuto. Se la finestra non contiene nessun episodio severo, la coda di cui fa la media è mite — la misura riporterà onestamente su una storia che semplicemente non è stata messa alla prova. Un [Replay storico](historical-replay/index.md) o uno [Shock ipotetico](hypothetical-shock.md) è il modo in cui uno scenario esterno alla finestra entra nell'analisi.

!!! warning "Descrive la severità, non la probabilità"

    Il valore è condizionato al raggiungimento della coda. Non dice nulla su quanto questo sia probabile oltre il livello di confidenza che l'ha definito, e nulla su quando — i periodi negativi si raggruppano, e nessuna sintesi distributiva lo cattura.

---

## 🔗 Correlati {: #related }

- 📉 **[Value at Risk](value-at-risk/index.md)** — la soglia oltre la quale questa cifra fa la media
- 📉 **[Drawdown massimo](max-drawdown.md)** — la peggior caduta cumulata lungo il percorso
- 📊 **[Volatilità](volatility.md)** — dispersione in entrambe le direzioni, anziché la sola coda delle perdite
- ⚡ **[Shock ipotetico](hypothetical-shock.md)** — uno scenario che la storia osservata non ha mai contenuto
- 🧪 **[Qualità dei dati](data-quality/index.md)** — la finestra da cui è stata tratta la coda
