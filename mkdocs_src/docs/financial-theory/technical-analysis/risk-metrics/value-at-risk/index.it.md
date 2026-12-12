# 📉 Value at Risk

Il Value at Risk risponde a una domanda volutamente ristretta: su un dato orizzonte e a un livello di confidenza scelto, qual è la perdita che non dovrebbe essere superata?

La ristrettezza è il punto, ed è anche la trappola. Il VaR segna **dove inizia la coda** — è una soglia, non un massimo, e tace su tutto ciò che sta oltre.

---

## 🔢 Formula {: #formula }

A un livello di confidenza $c$, il Value at Risk è il quantile della distribuzione delle perdite:

$$
VaR_c = \inf\left\{\, \ell : P(L \le \ell) \ge c \,\right\}
$$

In pratica si tratta di un esercizio di ordinamento: le perdite osservate nella finestra analizzata vengono ordinate, e il valore viene letto nella posizione indicata dal livello di confidenza — quale posizione, e su quanti valori, è in [Quale osservazione è il VaR](order-statistic.md).

Il risultato è un'**affermazione di frequenza**. Al 95%, dice che in 19 periodi su 20 la perdita non è peggiore del valore riportato — e che nel ventesimo è peggiore, di un importo che questa misura non specifica.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Il blocco Quanto può fare male? della scheda Rischio della Dashboard: le schede Una giornata storta e Trenta giorni storti, La peggior discesa e Sotto il massimo, oggi, il grafico sott'acqua del tempo trascorso sotto il massimo, e l'istogramma dei rendimenti giornalieri con una linea tratteggiata sulla soglia del VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

L'istogramma in basso è il campione ordinato visto di lato: la linea tratteggiata è il Value at Risk, e il 5% dei giorni alla sua sinistra è la coda su cui non dice altro. Le prime due schede sopra di esso leggono invece la profondità di quella coda — il [VaR condizionale](../conditional-value-at-risk.md).

---

## 📜 Misurato, non modellato {: #measured-not-modelled }

Il Value at Risk di LibreFolio è **storico**: è il quantile empirico delle perdite che il portafoglio ha effettivamente subito. Non c'è alcuna distribuzione ipotizzata al suo interno — una scelta deliberata contro l'alternativa più comune, in cui si assume che i rendimenti siano distribuiti normalmente e il quantile viene letto da quella curva.

!!! warning "L'ipotesi gaussiana fallisce proprio quando il numero conta"

    I rendimenti di mercato reali hanno **code più spesse** di una distribuzione normale: i movimenti estremi si verificano più spesso, e sono più grandi, di quanto consenta la curva a campana. Un VaR parametrico gaussiano promette quindi che i giorni peggiori siano più rari di quanto siano in realtà — e fa questa promessa con maggior sicurezza ai livelli di confidenza elevati, che sono proprio quelli usati per pensare alle crisi.

    È una misura di rischio che rassicura in proporzione a quanto è sbagliata. L'approccio empirico non può commettere quell'errore, perché non pretende mai una forma: conta ciò che è accaduto.

Il vantaggio è guadagnato, non gratuito, e il prezzo è sulla stessa pagina del beneficio:

!!! warning "Non può mostrarti una perdita che non hai mai vissuto"

    Un quantile empirico è limitato dal campione da cui è tratto. Uno storico breve, o calmo, produce un Value at Risk calmo — non perché il portafoglio sia sicuro, ma perché non è ancora stato osservato nulla di peggio. Una finestra che non contiene crisi non contiene perdite di dimensioni da crisi.

---

## 💡 Interpretazione {: #interpretation }

Leggi il valore come *quanto spesso*, mai come *quanto nel caso peggiore*:

- **È una soglia, non un limite.** Le perdite oltre la soglia non sono escluse — per costruzione, ci si aspetta che si verifichino alla frequenza dichiarata.
- **Non dice nulla sulla profondità oltre la soglia.** Due portafogli possono riportare lo stesso VaR mentre uno lo supera in modo modesto e l'altro in modo catastrofico. È a questo che serve il [VaR condizionale](../conditional-value-at-risk.md), ed è il motivo per cui questa sezione inizia con quel valore anziché con questo.
- **È una frequenza, non un calendario.** "Un periodo su venti" non significa un periodo negativo ogni venti. I periodi negativi arrivano a grappoli, e un quantile non ha memoria dell'ordine.

Quest'ultima proprietà separa questa misura da metà della sezione: **rimescola l'ordine dei rendimenti osservati e il Value at Risk non si sposta affatto.** Legge la distribuzione, non la sequenza.

I valori che leggono la sequenza — [Drawdown massimo](../max-drawdown.md) e [Drawdown attuale](../current-drawdown.md) — possono cambiare completamente con lo stesso rimescolamento. Nessuna delle due viste è completa da sola, ed è per questo che entrambe sono pubblicate.

L'osservazione singola meno favorevole è riportata come valore a sé, la [peggior realizzazione](../worst-realization.md): dove il Value at Risk dice *un periodo su venti va peggio di questo*, quella dice *e il peggiore è stato questo, in questa data*.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "Silenzioso oltre la soglia"

    La misura si ferma al confine della coda. Che le perdite oltre la soglia siano leggermente peggiori o molte volte peggiori è un'informazione che la misura non contiene, e nessun livello di confidenza la recupera. Usa il [VaR condizionale](../conditional-value-at-risk.md) per la profondità.

!!! warning "Il livello di confidenza cambia la domanda, non la precisione"

    Passare dal 95% al 99% non produce una risposta più accurata; riguarda un evento più raro, stimato da meno osservazioni: una fetta più sottile dello stesso storico.

!!! warning "Un orizzonte lungo conta finestre sovrapposte, non indipendenti"

    Oltre un giorno, la coda viene letta da finestre **sovrapposte**: `horizon_compounded_returns` compone ogni sequenza di $n$ rendimenti consecutivi, iniziando un'osservazione dopo la sequenza precedente, quindi due finestre vicine condividono $n - 1$ dei loro $n$ rendimenti. Il conteggio $T = N - n + 1$ sovrastima quindi la quantità di evidenza indipendente su cui si basa il valore.

    Il Value at Risk a 30 giorni — la scheda Trenta giorni storti, `historical_var` e `asset_set_var` con un orizzonte di 30 giorni — rende concreto il divario. Un anno di giorni di negoziazione fornisce $N \approx 252$ e $n = 21$, quindi $T = 232$ finestre; ma contengono solo circa $252 / 21 = 12$ mesi **non sovrapposti**.

    La coda al 5% di $T = 232$ è di circa 12 finestre che condividono 20 dei loro 21 giorni: per lo più uno o due periodi negativi visti da giorni di partenza adiacenti. La soglia di 20 finestre composte è raggiunta a partire da $N = 40$ rendimenti, meno di due mesi indipendenti.

    Il valore a 1 giorno non ha tale sovrapposizione: ciascuna delle sue $T = N$ osservazioni è un giorno separato.

    Alla stessa finestra e allo stesso livello di confidenza, il Value at Risk a 30 giorni è una **stima molto più rumorosa** — una finestra diversa, o un solo mese di crisi in più, lo sposta di molto — e va letto come ordine di grandezza anziché fino all'ultima cifra.

!!! warning "Eredita la propria finestra"

    Il valore è calcolato dai rendimenti del periodo analizzato, sul calendario di osservazione condiviso da quelle serie. La finestra, il numero di osservazioni e la base utilizzata sono pubblicati con il risultato — vedi [Qualità dei dati](../data-quality/index.md).

---

## 🔗 Correlati {: #related }

- 🌊 **[VaR condizionale](../conditional-value-at-risk.md)** — quanto è profonda la coda una volta superata la soglia
- 📉 **[Drawdown massimo](../max-drawdown.md)** — la caduta peggiore lungo il percorso, che un quantile non può vedere
- 📊 **[Volatilità](../volatility.md)** — la dispersione nel suo complesso, anziché un singolo punto della distribuzione
- ⏮️ **[Replay storico](../historical-replay/index.md)** — un episodio specifico invece di una statistica riassuntiva
- 🔻 **[peggior realizzazione](../worst-realization.md)** — l'osservazione singola più profonda, come fatto datato anziché come frequenza
- 🎯 **[Quale osservazione è il VaR](order-statistic.md)** — la posizione letta nella coda e il numero di finestre composte che la sostengono
- 🧪 **[Qualità dei dati](../data-quality/index.md)** — la finestra e le osservazioni da cui è stato letto il quantile
