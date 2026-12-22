# 🚫 Esclusioni {: #exclusions }

Un asset può uscire dall’analisi in due momenti diversi, e la distinzione viene registrata:

- **Prima che si tenti di calcolare qualsiasi metrica**, quando i suoi dati di origine non sono in grado di supportarla: nessun prezzo utilizzabile, nessuna conversione di valuta utilizzabile, una valuta non valida. Questi vengono segnalati come asset inutilizzabili, ciascuno con la propria motivazione.
- **Quando viene risolto l’ambito**, se l’asset non dispone di alcuna serie di rendimenti preparata e utilizzabile. L’ambito viene ridotto agli asset che sopravvivono, ogni esclusione mantiene la propria motivazione e un avviso per ciascuna motivazione indica gli asset esclusi.

In nessuno dei due casi l’analisi rifiuta di essere eseguita: viene eseguita su ciò che rimane e lo dichiara. Un asset escluso cambia *ciò che è stato misurato*, quindi fa uscire dallo stato pulito ogni risultato la cui misurazione è cambiata — e solo quelli.

---

## 🎯 Quali risultati riportano un’esclusione {: #which-results-carry-an-exclusion }

Un’esclusione è un buco nella serie per asset dell’ambito: la serie di rendimenti di ciascuna posizione, allineata sul [calendario condiviso](alignment.md#alignment-what-missing-data-actually-costs). Ogni risultato costruito da tali serie la eredita: l’asset è elencato come escluso, l’avviso che lo nomina viaggia con il risultato e il risultato è `partial`.

Ciò comprende:

- correlazione, contributo al rischio, rischio/rendimento e la simulazione;
- i KPI, il Value at Risk e il confronto rieseguiti sulla composizione attuale — i pesi odierni vengono applicati a quelle serie;
- le analisi di un insieme di asset scelti direttamente.

### 📜 La modalità storica di un portafoglio {: #the-historical-mode-of-a-whole-portfolio }

L’eccezione è la modalità storica di un portafoglio: tutti i suoi broker, una selezione di essi, oppure una *fetta*, cioè una selezione dei suoi asset. In questo caso, quattro analisi leggono il [rendimento ponderato per il tempo](../../performance-metrics/portfolio-engine/twrr.md) (TWRR) del portafoglio stesso nei suoi [giorni di osservazione](alignment.md#coverage), invece delle serie per asset:

- i KPI (volatilità, Sharpe, Sortino, …);
- il [Value at Risk](../value-at-risk/index.md) storico e il [VaR condizionale](../conditional-value-at-risk.md);
- il drawdown;
- il confronto con un benchmark, che aggiunge solo la serie del benchmark stesso.

Per una fetta quella storia contiene solo gli asset selezionati, giorno per giorno, compresi quelli venduti durante il periodo. Quando in un giorno il valore della fetta non è noto, per esempio perché manca un tasso di cambio, le quattro analisi non vengono calcolate.

Quella storia valuta già ogni posizione — una senza quotazioni di mercato al prezzo del suo ultimo acquisto o della sua ultima vendita, oppure al suo costo quando non dispone di nessuno dei due.

Quindi un asset assente dalle serie per asset non fa perdere loro alcun valore: al massimo, i giorni in cui era quotato solo quell’asset smettono di essere giorni di osservazione, e i loro rendimenti vengono concatenati a quello successivo.

Queste quattro non ereditano né l’esclusione né l’avviso che la nomina. Né riportano l’avviso secondo cui la parte della composizione odierna conteggiata a rendimento zero include valore in transito: un’affermazione su una composizione che non usano mai. La stessa richiesta segnala comunque l’esclusione su ogni risultato che legge le serie per asset.

Ciò che può comunque rendere `partial` queste quattro analisi sono i dati alla base della storia del portafoglio stesso e, per il confronto, la preparazione del suo benchmark — vedi [Stato del risultato](result-status.md#interpretation).

### ⚡ Gli stress test {: #the-stress-tests }

Gli stress test applicano regole proprie:

- Un [replay storico](../historical-replay/index.md) prepara le proprie serie sulla finestra del suo episodio. Esclude gli asset a cui non riesce ad assegnare un prezzo a entrambi gli estremi di quella finestra, per motivazioni proprie, indicate nei propri avvisi.
- Uno [shock ipotetico](../hypothetical-shock.md) non legge alcuna serie di rendimenti: applica uno shock a ogni posizione tramite la sua classificazione. Un’esclusione dalle serie per asset non gli costa nulla, e lo shock non ne eredita né l’esclusione né l’avviso.

---

## 🏷️ Motivazioni delle esclusioni {: #exclusion-reasons }

Ogni asset escluso riporta una motivazione, e ogni motivazione ha una propria frase nell’avviso:

| Motivazione | Perché l’asset è stato escluso |
|---|---|
| `no_price_source` | Non gli è assegnata alcuna fonte di prezzo e non è mai stato registrato alcun prezzo per esso. Uno stato permanente più che una lacuna nei dati — tipicamente un investimento privato, come un prestito di crowdfunding, che nessun mercato quota. |
| `missing_price` | Ha una fonte di prezzo, o prezzi registrati, ma nessun prezzo utilizzabile per il periodo: la fonte non ha restituito nulla per esso, oppure tutti i prezzi registrati sono successivi al periodo. |
| `missing_fx` | Non è stato possibile convertire i suoi prezzi nella valuta di destinazione. |
| `invalid_currency` | I suoi prezzi non riportano una valuta valida. |
| `zero_price` | Ha un prezzo a zero in un giorno che il calcolo legge, o parte da uno zero: da lì non si può calcolare un rendimento. La serie del portafoglio conta ancora quel giorno. Nel grafico rischio/rendimento nel tempo restano senza punto solo le finestre che contengono quel giorno. |
| `insufficient_history` | Non c’è storia sufficiente nel periodo per fornirgli una serie di rendimenti utilizzabile. |

I prezzi registrati solo *prima* del periodo non causano mai un’esclusione: l’ultimo di essi viene trasportato nel periodo, come descritto in [Allineamento](alignment.md#alignment-what-missing-data-actually-costs).

Solo il risultato permette di distinguere le prime due motivazioni: nel suo report sui dati di origine, un asset a cui nessuna fonte assegna un prezzo è comunque elencato tra gli asset inutilizzabili come `missing_price`.

---

## ⚖️ Il peso escluso {: #excluded-weight }

Le analisi della composizione attuale che indicano i pesi — contributo al rischio e rischio/rendimento — mantengono una posizione esclusa al suo peso e la conteggiano a rendimento zero. Le cifre che calcolano sono esattamente quelle che darebbe lo stesso denaro tenuto in liquidità.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Il blocco «Sono diversificato quanto penso?» della scheda Rischio della Dashboard: tre schede — il numero effettivo di posizioni, il rapporto di diversificazione e la quota non misurata, suddivisa in liquidità e posizioni senza prezzi — sopra le barre del peso rispetto al contributo al rischio per posizione e la matrice di correlazione" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Il risultato nomina quella parte separatamente, come fa la terza scheda qui sopra:

- `excluded_weight` è la somma dei pesi delle posizioni dell’ambito rimaste senza una serie — la parte *senza prezzi* della scheda;
- `cash_weight` è il residuo a rendimento zero: la quota del valore dell’ambito detenuta al di fuori delle posizioni che hanno una serie — liquidità, qualsiasi valore in transito e le posizioni escluse.

In ogni risultato prodotto da queste due analisi, il peso escluso fa parte di quel residuo. Le due grandezze potrebbero non annidarsi solo se le posizioni valessero più del patrimonio netto — un saldo di cassa negativo non compensato da valore in transito — e in tal caso nessuna delle due analisi produce un risultato: viene restituito `unavailable`.

Le selezioni senza pesi, come un insieme di asset scelti direttamente, non riportano nessuno dei due.
