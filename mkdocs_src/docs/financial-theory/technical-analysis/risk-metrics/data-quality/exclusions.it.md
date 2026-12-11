# 🚫 Esclusioni {: #exclusions }

Un asset può uscire dall'analisi in due momenti diversi, e la distinzione viene registrata.

**Prima che qualsiasi metrica sia tentata**, quando i suoi dati di origine non possono sostenerne una: nessun prezzo utilizzabile, nessuna conversione di valuta utilizzabile, una valuta non valida. Questi sono riportati come asset inutilizzabili, ciascuno con la propria motivazione.

**Quando il perimetro viene risolto**, se l'asset non ha alcuna serie di rendimenti preparata utilizzabile. Il perimetro richiesto viene allora ridotto agli asset che sopravvivono, ogni esclusione mantiene la propria motivazione, e un avviso per ogni motivazione nomina esattamente quali asset sono stati esclusi.

In nessuno dei due casi l'analisi rifiuta di essere eseguita: viene eseguita su ciò che resta e lo dichiara. Un asset escluso è un cambiamento in *ciò che è stato misurato*, ed è per questo che fa uscire dallo stato pulito ogni risultato la cui misurazione è cambiata — e solo quelli.

---

## 🎯 Quali risultati portano un'esclusione {: #which-results-carry-an-exclusion }

Un'esclusione è un buco nella serie per asset del perimetro: la serie di rendimenti di ogni posizione, allineata sul [calendario condiviso](alignment.md#alignment-what-missing-data-actually-costs). Ogni risultato costruito da quelle serie la eredita — l'asset è elencato come escluso, l'avviso che lo nomina viaggia con il risultato, e il risultato è `partial`. Questo copre correlazione, contributo al rischio, rischio/rendimento e la simulazione; i KPI, il Value at Risk e il confronto riprodotti sulla composizione attuale, cioè i pesi di oggi eseguiti su quelle serie; le analisi di un insieme di asset scelti direttamente; e le analisi di una *porzione* di un portafoglio, una selezione delle sue posizioni. Una porzione non può essere ritagliata dalla storia propria del portafoglio, quindi anche in modalità storica viene riprodotta dalle serie delle posizioni selezionate.

L'eccezione è la modalità storica di un portafoglio nel suo complesso — tutti i suoi broker o una selezione di essi, ma non una porzione delle sue posizioni. Lì quattro analisi leggono la storia dei rendimenti propria del portafoglio, il suo [rendimento ponderato per il tempo](../../performance-metrics/portfolio-engine/twrr.md) (TWRR), nei suoi [giorni di osservazione](alignment.md#coverage), anziché le serie per asset: i KPI (volatilità, indice di Sharpe, indice di Sortino, …), il [Value at Risk](../value-at-risk/index.md) storico e il [VaR condizionale](../conditional-value-at-risk.md), il drawdown e il confronto con un benchmark, che aggiunge solo la serie propria del benchmark. Quella storia valorizza già ogni posizione — una senza quotazioni di mercato al prezzo del suo ultimo acquisto o vendita, o al suo costo quando non ha né l'uno né l'altro — quindi un asset assente dalla serie per asset non costa nulla, in valore, a queste quattro: al massimo, i giorni in cui era quotato solo quell'asset smettono di essere giorni di osservazione, e i loro rendimenti vengono concatenati in quello successivo. Non ereditano né l'esclusione né l'avviso che la nomina, né l'avviso secondo cui la parte della composizione odierna conteggiata a rendimento zero include valore in transito, affermazione su una composizione che non usano mai. La stessa richiesta riporta comunque l'esclusione su ogni risultato che legge la serie per asset. Ciò che può ancora rendere queste quattro `partial` sono i dati dietro la storia del portafoglio stesso e, per il confronto, la preparazione del suo benchmark — vedi [Interpretazione](result-status.md#interpretation).

Gli stress test applicano regole proprie. Un [replay storico](../historical-replay/index.md) prepara le proprie serie sulla finestra del suo episodio e tralascia — per ragioni proprie, nominate nei propri avvisi — gli asset che non riesce a prezzare a entrambi gli estremi di quella finestra. Un [shock ipotetico](../hypothetical-shock.md) non legge alcuna serie di rendimenti: applica i suoi shock a ogni posizione tramite la classificazione della posizione, quindi un'esclusione dalla serie per asset non gli costa nulla, e non eredita né l'esclusione né il suo avviso.

---

## 🏷️ Motivi di esclusione {: #exclusion-reasons }

Ogni asset escluso porta un motivo, e ogni motivo ha una propria frase nell'avviso:

| Motivo | Perché l'asset è stato lasciato fuori |
|---|---|
| `no_price_source` | Non gli è assegnata alcuna fonte di prezzo e nessun prezzo è mai stato registrato per esso. Nulla è configurato per prezzarlo, quindi si tratta di uno stato permanente più che di un vuoto nei dati — tipicamente un investimento privato, come un prestito di crowdfunding, che nessun mercato quota. |
| `missing_price` | Ha una fonte di prezzo, o prezzi registrati, ma nessun prezzo utilizzabile per il periodo: la fonte non ha restituito nulla per esso, oppure ogni prezzo registrato cade dopo il periodo. |
| `missing_fx` | I suoi prezzi non hanno potuto essere convertiti nella valuta di destinazione. |
| `invalid_currency` | I suoi prezzi non portano una valuta valida. |
| `insufficient_history` | Non c'è storia sufficiente nel periodo per dargli una serie di rendimenti utilizzabile. |

I prezzi registrati solo *prima* del periodo non causano mai un'esclusione: l'ultimo di essi viene mantenuto nel periodo, come descritto in [Allineamento](alignment.md#alignment-what-missing-data-actually-costs). Solo il risultato distingue i primi due motivi: nel suo report sui dati di origine, un asset che nulla prezza è comunque elencato tra gli asset inutilizzabili come `missing_price`.

---

## ⚖️ Il peso escluso {: #excluded-weight }

Le analisi della composizione attuale che dichiarano pesi — contributo al rischio e rischio/rendimento — mantengono una posizione esclusa al suo peso e la contano a rendimento zero: le cifre che calcolano sono esattamente quelle che darebbe lo stesso denaro tenuto in liquidità. Il risultato nomina separatamente quella parte. `excluded_weight` è la somma dei pesi delle posizioni del perimetro rimaste senza serie, ed è dichiarato accanto a `cash_weight`, il residuo a rendimento zero: la quota del valore del perimetro detenuta al di fuori delle posizioni che hanno una serie — liquidità, qualsiasi valore in transito e le posizioni escluse. In ogni risultato che queste due analisi producono, il peso escluso fa parte di quel residuo. I due potrebbero non annidarsi solo se le posizioni valessero più del patrimonio netto — un saldo di cassa negativo non compensato da valore in transito — e in quel caso nessuna delle due analisi produce un risultato: torna `unavailable`. Le selezioni senza pesi, come un insieme di asset scelti direttamente, non portano né l'uno né l'altro.
