# 🎯 Quale osservazione è il VaR {: #what-the-correction-changes }

La media della coda usata dal [VaR condizionale](../conditional-value-at-risk.md) è stata corretta, e la domanda naturale è se anche il Value at Risk si muova di conseguenza.

Lo fa per alcune configurazioni e non per altre, e il confine tra le due è esatto. Da quale lato cade un dato valore è deciso dall'aritmetica, non dall'ispezione, quindi può essere verificato anziché dato per assunto.

!!! info "La condizione, per intero"

    Il Value at Risk riportato cambia **esattamente quando $(1-c) \cdot T$ è un numero intero**, dove $c$ è il livello di confidenza e $T$ è il numero di osservazioni che entrano nel calcolo della coda.

    Quando quel prodotto non è un numero intero, entrambe le convenzioni selezionano la stessa osservazione e il valore non è soltanto vicino ma identico.

---

## 🎚️ Perché il cambiamento è tutto o niente {: #why-the-change-is-all-or-nothing }

Uno studio di misurazione su 24 combinazioni di livello di confidenza e lunghezza dello storico, 300 campioni ciascuna — 7.200 prove — ha rilevato che ogni combinazione era una di quelle in cui **o ogni campione si muoveva o nessuno lo faceva**. Nessuna combinazione ha prodotto una proporzione intermedia.

Ciò deriva da cos'è il valore. Qui il Value at Risk è una **statistica d'ordine**: il calcolo ordina le perdite osservate e legge quella nella posizione indicata dal livello di confidenza, quindi il numero riportato è sempre una perdita che il portafoglio ha effettivamente subito. È una funzione a gradini di un indice, non una funzione continua dei dati.

Quando la condizione sopra è soddisfatta, l'indice si sposta di una posizione — e un indice che si sposta non si sposta di poco. Seleziona un'**osservazione diversa**. Il valore salta quindi di un'intera statistica d'ordine, e il salto più grande misurato di questo tipo è stato **+4.587%**. Quando il prodotto non è un numero intero, le due convenzioni arrotondano allo stesso indice e l'output è identico bit per bit.

!!! info "Dove il valore si muove, si muove verso l'alto"

    Questo valore e il [VaR condizionale](../conditional-value-at-risk.md) si muovono entrambi nella stessa direzione: verso l'alto. Non è stata trovata alcuna configurazione in cui uno dei due numeri si muovesse verso una lettura più ottimistica. Dove un Value at Risk è cambiato, il rischio precedentemente riportato era **troppo basso**.

---

## 📅 Quali storici sono interessati {: #which-histories-are-affected }

$(1-c) \cdot T$ è un numero intero quando $T$ è divisibile per 10 al 90% di confidenza, per 20 al 95% e per 100 al 99%:

| Osservazioni $T$ | 90% | 95% | 99% |
|---|---|---|---|
| 250 | si muove | — | — |
| 500 | si muove | si muove | si muove |
| 750 | si muove | — | — |
| 1000 | si muove | si muove | si muove |
| 1003 | — | — | — |
| 2000 | si muove | si muove | si muove |

Lo schema in quella tabella merita un nome, perché è l'opposto di un raro caso limite: **gli storici interessati sono quelli tondi**. Un anno, due anni, tre anni, mille giorni — i numeri tondi sono precisamente i numeri divisibili, e i numeri tondi sono quelli che un'interfaccia ti invita a digitare. Uno storico di 1.003 osservazioni, al contrario, non è interessato a nessun livello di confidenza.

Questo è il fatto che risponde alla domanda che la correzione di solito suscita — **perché un'analisi è cambiata e quella di un collega no**. Due analisi dello stesso portafoglio allo stesso livello di confidenza possono discordare sul fatto che sia cambiato qualcosa, perché una è stata eseguita su una finestra tonda e l'altra no. Nessuna delle due è sbagliata, e la differenza tra loro non è una questione di grado: è la divisibilità di un singolo numero intero.

---

## ⏳ Il numero di osservazioni non è la lunghezza dello storico {: #the-observation-count-is-not-the-history-length }

$T$ non è il numero di giorni nella finestra. La coda è calcolata da rendimenti **composti sull'orizzonte** — ogni sequenza di $n$ rendimenti consecutivi composta in uno solo — quindi il numero di valori che entrano nel calcolo è

$$
T = N - n + 1
$$

dove $N$ è il numero di rendimenti nella finestra e $n$ è l'orizzonte contato in osservazioni. Il parametro **Orizzonte (giorni)** $h$ è in **giorni di calendario**, e viene convertito in osservazioni al ritmo con cui la serie è stata effettivamente osservata — il suo [fattore di annualizzazione osservato](../observed-annualization.md) $f$:

$$
n = \max\left(1,\ \operatorname{round}\left(\frac{h \cdot f}{365}\right)\right)
$$

Un orizzonte copre quindi lo stesso arco di calendario su ogni serie, all'osservazione più vicina. Trenta giorni — la scheda Trenta giorni negativi che l'app mostra accanto al giorno negativo — sono $n = 21$ osservazioni di una serie quotata nei giorni di contrattazione ($f \approx 252$) e $n = 30$ di una quotata ogni giorno di calendario ($f = 365$).

L'analisi calcola esattamente queste quantità e pubblica entrambe con il risultato: $n$ come orizzonte in osservazioni, $T$ come numero di osservazioni. È quel numero pubblicato, non la lunghezza della finestra, il $T$ a cui si applica la regola. È anche il numero rispetto al quale viene verificato il minimo di 20 osservazioni: con meno di 20 finestre composte il valore non viene calcolato, e il risultato viene restituito come non disponibile per storico insufficiente. Un mese negativo richiede quindi $N \ge 40$ rendimenti con $f \approx 252$, dove $n = 21$, e $N \ge 49$ con $f = 365$.

L'orizzonte è un campo del modulo dell'analisi, con valore predefinito $h = 1$ e valori accettati da 1 a 365. Con il valore predefinito, $n = 1$ su ogni serie — nessuna è osservata più di una volta per giorno di calendario, quindi $f \le 365$ — e si ha $T = N$; è per questo che gli storici tondi sono quelli interessati.

Alzandolo, la tabella sopra si inverte. Con $h = 10$, una serie quotata nei giorni di contrattazione compone $n = 7$ osservazioni, quindi un $N$ tondo produce $T = N - 6$, un numero che termina con 4; una serie quotata ogni giorno di calendario compone $n = 10$, e $T = N - 9$ termina con 1. Nessuno dei due valori è mai divisibile per 10, 20 o 100, e lo stesso vale per qualsiasi serie osservata almeno 54,75 volte all'anno ($f \ge 54.75$): dieci giorni contengono allora tra 2 e 10 osservazioni, quindi un $N$ tondo ne perde tra 1 e 9. Sulle stesse lunghezze di storico, con $h = 10$ **250, 500, 750, 1000, 1250 e 2000 osservazioni non sono interessate a nessuno dei tre livelli di confidenza**, su entrambi i tipi di serie. L'orizzonte predefinito di 1 è proprio l'impostazione in cui gli storici tondi si muovono; un orizzonte di 10 lascia quegli stessi storici intatti — tranne su una serie osservata meno spesso, come un fondo settimanale ($f \approx 52$), dove dieci giorni arrotondano comunque a una singola osservazione e $T = N$. Questa è una conseguenza dell'aritmetica, non un suo difetto, ma significa che un confronto tra due analisi deve combaciare anche per l'orizzonte, oltre che per la finestra e il livello — e, poiché lo stesso orizzonte contiene un $n$ diverso a un $f$ diverso, anche per la frequenza osservata della serie.

!!! info "Come verificare un caso specifico"

    Prendi il numero di osservazioni che il Value at Risk pubblica con i suoi valori — `observations`, già al netto dell'orizzonte e pubblicato accanto a `horizon_observations` — e moltiplicalo per $1 - c$. Un numero intero significa che il valore si è spostato, di un'osservazione; qualsiasi altro risultato significa che è invariato. Il numero di osservazioni nei metadati del risultato (`n_observations`, vedi [Qualità dei dati](../data-quality/index.md)) è $N$, contato prima della composizione: è uguale a $T$ solo quando $n = 1$.
