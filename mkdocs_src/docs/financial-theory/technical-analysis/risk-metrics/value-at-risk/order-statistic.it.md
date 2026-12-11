# 🎯 Quale osservazione è il VaR {: #what-the-correction-changes }

Il Value at Risk qui è una **statistica d'ordine**: il calcolo ordina le perdite osservate, a partire dalla peggiore, e legge quella nella posizione indicata dal livello di confidenza. Il numero riportato è sempre una perdita che il portafoglio ha effettivamente subito. Questa pagina indica quale posizione è, e qual è il conteggio $T$ alla base.

---

## 🔢 La posizione nella coda {: #the-position-in-the-tail }

Con $T$ perdite ordinate a partire dalla peggiore e un livello di confidenza $c$, la coda nominale contiene $m = (1-c) \cdot T$ osservazioni, e il Value at Risk è la $\lceil m \rceil$-esima perdita peggiore:

$$
VaR_c = L_{(\lceil m \rceil)}, \qquad m = (1 - c)\,T
$$

Le perdite sono limitate inferiormente a zero: quando l'osservazione in quella posizione è un guadagno, il Value at Risk è zero, mai negativo.

!!! example "250 e 500 giorni al 95%"

    Con $T = 250$, $m = 12{,}5$: il Value at Risk è la 13ª perdita peggiore. Con $T = 500$, $m = 25$ esattamente: è la 25ª perdita peggiore — l'ultima osservazione all'interno della coda nominale.

---

## 🎚️ Una funzione a gradini dell'indice {: #why-the-change-is-all-or-nothing }

Poiché legge una sola posizione, il valore è una funzione a gradini di un indice, non una funzione continua dei dati. Tra una posizione e la successiva non si muove affatto; quando la posizione cambia, seleziona un'**osservazione diversa** e salta di un'intera statistica d'ordine.

Quindi due modi di contare la coda o danno il valore identico, bit per bit, oppure differiscono di un'intera osservazione. Nulla nel mezzo è possibile.

---

## 📅 Quando $(1-c) \cdot T$ è un numero intero {: #which-histories-are-affected }

Quando $m$ non è un numero intero, $\lceil m \rceil = \lfloor m \rfloor + 1$, e i due modi comuni di contare la coda scelgono la stessa osservazione. Quando $m$ è intero, si separano: LibreFolio prende la $m$-esima perdita peggiore, l'ultima all'interno della coda; una convenzione che conta $\lfloor m \rfloor + 1$ prende la $(m+1)$-esima, una perdita più lieve.

$m$ è intero quando $T$ è divisibile per 10 al 90% di confidenza, per 20 al 95% e per 100 al 99%:

| Osservazioni $T$ | 90% | 95% | 99% |
|---|---|---|---|
| 250 | intero | — | — |
| 500 | intero | intero | intero |
| 750 | intero | — | — |
| 1000 | intero | intero | intero |
| 1003 | — | — | — |
| 2000 | intero | intero | intero |

**I casi interi sono gli storici regolari.** Un anno, due anni, mille giorni: i numeri tondi sono quelli divisibili, e i numeri tondi sono quelli che un'interfaccia ti invita a digitare. Uno storico di 1.003 osservazioni non produce mai un valore intero, a nessun livello di confidenza.

!!! tip "Confronto con un altro strumento"

    Su uno storico tondo, un valore calcolato altrove può risultare esattamente un'osservazione inferiore a questo, solo per questa ragione. Allinea la lunghezza dello storico e il livello di confidenza prima di attribuire un significato al divario.

---

## ⏳ Il conteggio delle osservazioni non è la lunghezza dello storico {: #the-observation-count-is-not-the-history-length }

$T$ non è il numero di giorni nella finestra. La coda è calcolata da rendimenti **composti sull'orizzonte** — ogni sequenza di $n$ rendimenti consecutivi composta in un unico rendimento — quindi il numero di valori che entrano nel calcolo è

$$
T = N - n + 1
$$

dove $N$ è il numero di rendimenti nella finestra e $n$ è l'orizzonte contato in osservazioni. Il parametro **Orizzonte (giorni)** $h$ è in **giorni di calendario**, convertito al tasso con cui la serie è stata osservata — il suo [fattore di annualizzazione osservato](../observed-annualization.md) $f$:

$$
n = \max\left(1,\ \operatorname{round}\left(\frac{h \cdot f}{365}\right)\right)
$$

Un orizzonte copre quindi lo stesso intervallo di calendario su ogni serie, all'osservazione più vicina.

!!! example "Trenta giorni su due tipi di serie"

    Trenta giorni — la scheda «Trenta giorni negativi» accanto a quella del «giorno negativo» — sono $n = 21$ osservazioni di una serie quotata nei giorni di negoziazione ($f \approx 252$), e $n = 30$ di una serie quotata ogni giorno di calendario ($f = 365$).

L'analisi pubblica entrambe le quantità insieme al risultato: $n$ come orizzonte in osservazioni, $T$ come conteggio delle osservazioni. È quel conteggio pubblicato, non la lunghezza della finestra, il $T$ della regola sopra.

È anche il conteggio rispetto al quale viene verificato il minimo di 20 osservazioni: con meno di 20 finestre composte il valore non viene calcolato e il risultato viene restituito come non disponibile per storico insufficiente. Un mese negativo richiede quindi $N \ge 40$ rendimenti con $f \approx 252$, dove $n = 21$, e $N \ge 49$ con $f = 365$.

### 🔀 Come l'orizzonte sposta i casi interi {: #how-the-horizon-moves-the-whole-cases }

L'orizzonte è un campo del modulo nella pagina di analisi, con valore predefinito $h = 1$ e valori accettati da 1 a 365. Al valore predefinito, $n = 1$ su ogni serie — nessuna serie è osservata più di una volta al giorno di calendario, quindi $f \le 365$ — e $T = N$: gli storici tondi sono quelli interi.

Aumentandolo, la tabella sopra si inverte:

- con $h = 10$, una serie quotata nei giorni di negoziazione compone $n = 7$ osservazioni, quindi un $N$ tondo produce $T = N - 6$, un numero che termina con 4;
- una serie quotata ogni giorno di calendario compone $n = 10$, e $T = N - 9$ termina con 1.

Nessuno dei due valori è mai divisibile per 10, 20 o 100. Lo stesso vale per qualsiasi serie osservata almeno 54,75 volte l'anno: dieci giorni contengono allora tra 2 e 10 osservazioni, quindi un $N$ tondo ne perde tra 1 e 9.

Con $h = 10$, storici da 250, 500, 750, 1000, 1250 e 2000 osservazioni non danno un valore intero per nessuno dei tre livelli di confidenza, su nessuno dei due tipi di serie.

L'eccezione è una serie osservata meno spesso, come un fondo settimanale ($f \approx 52$): dieci giorni si arrotondano comunque a una singola osservazione, e $T = N$.

Quindi un confronto tra due analisi deve coincidere per orizzonte, finestra e livello — e, poiché lo stesso orizzonte dà un $n$ diverso a un $f$ diverso, anche per la frequenza osservata della serie.

!!! info "Come verificare un caso particolare"

    Prendi il conteggio delle osservazioni che il Value at Risk pubblica insieme ai suoi valori — `observations`, già al netto dell'orizzonte e pubblicato accanto a `horizon_observations` — e moltiplicalo per $1 - c$. Un numero intero significa che il valore è esattamente la $m$-esima perdita peggiore; qualsiasi altro risultato significa che è l'osservazione appena oltre $m$.

    Il conteggio delle osservazioni nei metadati del risultato (`n_observations`, vedi [Qualità dei dati](../data-quality/index.md)) è $N$, contato prima della composizione: è uguale a $T$ solo quando $n = 1$.
