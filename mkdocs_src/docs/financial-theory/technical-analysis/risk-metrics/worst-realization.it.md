# 🔻 Peggior realizzazione

La peggior realizzazione è semplicemente il rendimento di un singolo periodo meno favorevole effettivamente osservato nella cronologia disponibile — un fatto osservato anziché una stima.

Ogni altro valore in questa sezione è calcolato *a partire dalle* osservazioni. Questo valore **è** una di esse.

---

## 🔢 Che cos'è {: #what-it-is }

Dati i rendimenti della finestra analizzata, la peggior realizzazione è il loro minimo:

$$
WR = \min_t \; r_t
$$

Se lo stesso minimo si verifica in più di una data, viene riportata la data meno recente.

!!! note "Nessuna osservazione in perdita, nessuna peggior realizzazione"

    Quando ogni rendimento nella finestra è un guadagno, il minimo è positivo e non è una perdita. L'app riporta quindi **nessuna peggior realizzazione e nessuna data**, e mostra l'avviso *"Nessuna osservazione in perdita nella finestra selezionata."* Il valore è sempre e solo zero o negativo, e non viene mai mostrato come una perdita che non si è verificata.

Non c'è alcun livello di confidenza da scegliere, nessuna distribuzione da ipotizzare, nessun calcolo di media. Il valore è un rendimento che si è verificato, e viene fornito con **la data in cui si è verificato** — ed è questo che lo distingue da ogni parametro delle pagine circostanti. Una data può essere consultata. Aggancia il numero a un evento che il portafoglio ha effettivamente attraversato, anziché a una costruzione statistica.

---

## 🆚 Rispetto al Value at Risk {: #against-value-at-risk }

Il naturale complemento è il [Value at Risk](value-at-risk/index.md), e la coppia funziona per **contrasto** anziché per ripetizione:

| | Dice | Natura |
|---|---|---|
| Value at Risk | *Un periodo su venti va peggio di questo* | Una soglia, stimata |
| Peggior realizzazione | *E il caso peggiore è stato questo, in questa data* | Un singolo punto, osservato |

Il Value at Risk descrive una **frequenza** e tace sull'ampiezza oltre la soglia. La peggior realizzazione descrive un'**ampiezza** e tace sulla frequenza — si è verificata una volta, e il valore non dice nulla sulla probabilità che si ripeta. Il [VaR condizionale](conditional-value-at-risk.md) si colloca tra i due, calcolando la media dell'intera coda anziché leggerne il confine o l'estremo.

Insieme delimitano la coda: dove inizia, quanto è profonda in media e il singolo passo più profondo registrato.

---

## 🧭 Distribuzione o percorso {: #distribution-or-path }

Le metriche etichettate come *rischio* ricadono in due famiglie che rispondono a domande diverse, e nulla in una riga di otto numeri segnala quale sia quale.

!!! info "Mescola i rendimenti e guarda cosa si muove"

    **Mescola l'ordine dei rendimenti di un portafoglio e il Value at Risk non cambia di una virgola — mentre il drawdown massimo può raddoppiare.**

    Il Value at Risk, il VaR condizionale e la peggior realizzazione leggono la **distribuzione**: quali rendimenti si sono verificati, in qualsiasi ordine. Il [drawdown massimo](max-drawdown.md), il [drawdown attuale](current-drawdown.md) e le durate a essi associate leggono il **percorso**: l'ordine in cui sono arrivati.

La peggior realizzazione appartiene saldamente alla famiglia della distribuzione, e la distinzione non è accademica. Risponde a *quanto può essere negativo un singolo periodo?* — mentre un portafoglio non viene distrutto da una singola giornata negativa, ma da una **sequenza** di esse. Tre perdite consecutive del 5% fanno più danni di un'unica perdita isolata del 12%, e solo la famiglia che legge il percorso può distinguerle.

Leggere un valore distribuzionale come se descrivesse la peggiore esperienza disponibile è l'errore che questa sezione è organizzata per prevenire.

---

## 💡 Interpretazione {: #interpretation }

Usalo come controllo di realtà sui valori stimati. Un Value at Risk molto meno severo della peggior realizzazione non è una contraddizione — il quantile è pensato per essere superato qualche volta, ed è così che appariva il superamento della soglia nel suo caso più estremo.

La data conta quanto il valore. Una peggior realizzazione riconducibile a un noto evento di mercato si legge diversamente da una che si è verificata in una giornata qualunque, il che spesso indica qualcosa di specifico del portafoglio: una singola posizione, un'operazione societaria o un artefatto di prezzo che vale la pena verificare in [Qualità dei dati](data-quality/index.md).

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "È un estremo, quindi la finestra può solo peggiorarlo"

    Allungare il periodo analizzato non può mai migliorare questo valore e può solo peggiorarlo: una finestra più lunga contiene ogni osservazione contenuta in quella più breve, oltre a maggiori possibilità di trovare qualcosa di peggiore. Confrontare le peggiori realizzazioni tra portafogli è quindi privo di senso a meno che non siano state misurate sulla stessa finestra — una cronologia più lunga di solito apparirà peggiore solo per questo motivo.

!!! warning "Una singola osservazione non porta con sé alcuna frequenza"

    Il valore si basa su un singolo periodo. Non dice nulla sulla frequenza con cui si verifica un periodo simile, se qualcosa di vicino a esso si è verificato più di una volta o come si è comportato il resto della coda. Per la forma della coda anziché il suo estremo, usa il [VaR condizionale](conditional-value-at-risk.md).

!!! warning "Dipende dalla durata di un periodo"

    Un giorno peggiore, una settimana peggiore e un mese peggiore sono grandezze diverse e non si convertono tra loro. Il valore è legato alla frequenza di osservazione della serie da cui è stato letto — vedi [Annualizzazione osservata](observed-annualization.md) per come viene stabilita tale frequenza.

---

## 🔗 Correlati {: #related }

- 📉 **[Value at Risk](value-at-risk/index.md)** — dove inizia la coda, come frequenza anziché come fatto
- 🌊 **[VaR condizionale](conditional-value-at-risk.md)** — la profondità media della coda al cui estremo si colloca questo valore
- 📉 **[drawdown massimo](max-drawdown.md)** — la peggiore caduta cumulata, che legge il percorso invece della distribuzione
- 📊 **[Volatilità](volatility.md)** — la dispersione tipica, rispetto alla quale si può giudicare un estremo
- 🧪 **[Qualità dei dati](data-quality/index.md)** — la finestra e la serie su cui è stato calcolato il minimo
