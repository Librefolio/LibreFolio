# 📊 Metriche di Rischio

Le metriche di rischio forniscono **misure quantitative** del rischio di portafoglio. Ogni metrica coglie un aspetto diverso dell'incertezza e nessuna singola metrica racconta tutta la storia. Utilizzare più metriche insieme offre una visione completa del rischio di portafoglio.

---

## 🧭 Le Quattro Domande {: #the-four-questions }

Ogni pagina di questa sezione esiste per rispondere a una di quattro domande, oppure per descrivere l'altro aspetto della prima domanda — come si muove una serie quando non sta scendendo. Una metrica si guadagna il suo posto rispondendo a una di esse; due pagine trasversali spiegano come vengono calcolate le risposte e fino a che punto ci si può fidare di esse. Le due tabelle più sotto confrontano fianco a fianco le quattro più note di queste metriche e suggeriscono quando ricorrere a ciascuna di esse.

### 📉 Quanto Può Fare Male? {: #how-much-can-it-hurt }

| Metrica | A cosa risponde |
|--------|-----------------|
| **[Drawdown massimo](max-drawdown.md)** | La maggiore discesa da picco a minimo della curva di rendimento composto prima di un nuovo picco: la caduta peggiore che un investitore avrebbe effettivamente vissuto. |
| **[Drawdown attuale](current-drawdown.md)** | Quanto un portafoglio si trova attualmente al di sotto del proprio picco storico, rispetto alla caduta peggiore che abbia mai subito. |
| **[Drawdown a rischio](drawdown-at-risk.md)** | Il drawdown a rischio applica l'idea del quantile ai drawdown anziché ai rendimenti: è la profondità di drawdown che non dovrebbe essere superata a un livello di confidenza scelto. |
| **[Drawdown a rischio condizionale](conditional-drawdown-at-risk.md)** | Il drawdown a rischio condizionale calcola la media dei drawdown che hanno effettivamente superato la soglia del drawdown a rischio, rispondendo a quanto è profonda la caduta una volta oltrepassato quel punto. |
| **[Indice di Ulcer](ulcer-index.md)** | L'indice di Ulcer combina la profondità della caduta di un portafoglio con il tempo in cui rimane in territorio negativo, così una discesa contenuta ma persistente può ottenere un punteggio peggiore di una brusca che si riprende rapidamente. |
| **[Value at Risk](value-at-risk/index.md)** | Una domanda volutamente ristretta: su un dato orizzonte e a un livello di confidenza scelto, qual è la perdita che non dovrebbe essere superata? |
| **[VaR condizionale](conditional-value-at-risk.md)** | Prende il testimone esattamente dove si ferma il Value at Risk: la perdita media nei casi in cui la soglia del Value at Risk è stata effettivamente superata. |
| **[Peggior realizzazione](worst-realization.md)** | Il rendimento meno favorevole di un singolo periodo effettivamente osservato nella storia disponibile: un fatto osservato, non una stima. |

*Le prime cinque leggono il **percorso** che il portafoglio ha effettivamente seguito; le ultime tre leggono la **distribuzione** dei suoi rendimenti. Se si rimescola l'ordine di quei rendimenti, le ultime tre restano invariate, mentre le prime cinque possono cambiare completamente.*

La scheda Rischio della Dashboard pone la stessa domanda in [un blocco a parte](../../../user/dashboard/risk/hurt.md):

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Il blocco Quanto può fare male? della scheda Rischio della Dashboard"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📈 Come Si Muove? {: #how-does-it-move }

I gemelli positivi delle misure qui sopra, calcolati sugli stessi giorni: i momenti migliori del periodo e com'era una giornata ordinaria.

| Metrica | A cosa risponde |
|--------|-----------------|
| **[La Forma dei Giorni](return-shape.md)** | Il giorno migliore, i migliori 30 giorni e il rialzo più ampio; la quota di giorni positivi, il rendimento medio dei giorni positivi e di quelli negativi e la serie positiva più lunga; quanto in media la serie è rimasta sotto il proprio picco; quanto sono grasse le sue code; e quando ciascuno di questi valori è vuoto. |
| **[Guadagni contro Perdite (Omega)](omega-ratio.md)** | Per ogni euro perso sotto il tasso privo di rischio, quanti ne sono stati guadagnati sopra: il dato principale del blocco, letto rispetto a 1×. |

La scheda Rischio della Dashboard pone la stessa domanda in [un blocco a parte](../../../user/dashboard/risk/move.md):

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-move" alt="Il blocco Come si muove? della scheda Rischio della Dashboard"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧩 Sono Diversificato? {: #am-i-diversified }

| Metrica | A cosa risponde |
|--------|-----------------|
| **[Correlazione](correlation.md)** | Come si muovono le posizioni le une rispetto alle altre: è per questo che la diversificazione dipende da come le posizioni si comportano insieme, non da quante sono. |
| **[Contributo al Rischio](risk-contribution.md)** | Come il rischio totale di portafoglio viene attribuito alle singole posizioni — quanto ciascuna posizione contribuisce non è in genere uguale alla quota di portafoglio che rappresenta. |
| **[Concentrazione](concentration.md)** | Quanto il peso di un portafoglio si concentra in poche posizioni, offrendo una lettura che un semplice conteggio delle posizioni non può dare. |

La scheda Rischio della Dashboard pone la stessa domanda in [un blocco a parte](../../../user/dashboard/risk/diversification.md):

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Il blocco Sono diversificato come credo? della scheda Rischio della Dashboard"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ⚖️ Sono Pagato per il Rischio? {: #am-i-paid-for-the-risk }

| Metrica | A cosa risponde |
|--------|-----------------|
| **[Volatilità](volatility.md)** | La dispersione dei rendimenti — quanto fluttua il valore, e il fondamento di quasi ogni altra metrica di rischio. |
| **[Indice di Sharpe](sharpe-ratio.md)** | Quanto rendimento in eccesso è stato guadagnato per unità di volatilità totale. |
| **[Indice di Sortino](sortino-ratio.md)** | Lo stesso confronto, con solo la volatilità al ribasso al denominatore. |
| **[Beta e Rendimento Attivo](beta-active-return.md)** | Quanto fortemente un portafoglio tende a seguire il proprio benchmark, e quale parte del risultato il benchmark non spiega. |
| **[Selezione del Benchmark](benchmark-selection.md)** | Ogni valore relativo a un benchmark eredita il benchmark rispetto al quale è stato misurato, quindi la scelta del termine di confronto è essa stessa parte del verdetto. |

La scheda Rischio della Dashboard pone la stessa domanda in [un blocco a parte](../../../user/dashboard/risk/paid.md):

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Il blocco Sto venendo pagato per questo rischio? della scheda Rischio della Dashboard"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🎲 E Se…? {: #what-if }

| Metrica | A cosa risponde |
|--------|-----------------|
| **[Replay Storico](historical-replay/index.md)** | Cosa farebbero i movimenti di un episodio passato realmente accaduto al portafoglio così com'è composto oggi. |
| **[Shock Ipotetico](hypothetical-shock.md)** | Sostituisce l'episodio storico con uno scelto, il che rende possibile testare uno scenario che la storia disponibile non ha mai contenuto. |
| **[Modalità di Simulazione](simulation-modes/index.md)** | Ogni modalità si basa sui propri presupposti, e tali presupposti determinano tanto ciò che i suoi risultati non possono dire quanto ciò che possono dire. |

La scheda Rischio della Dashboard pone la stessa domanda in [un blocco a parte](../../../user/dashboard/risk/what-if.md):

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="Il blocco Cosa succede se…? della scheda Rischio della Dashboard"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔧 Metodo {: #method }

| Pagina | A cosa risponde |
|------|-----------------|
| **[Annualizzazione Osservata](observed-annualization.md)** | Come una cifra per periodo diventa una cifra annuale, con il numero di periodi in un anno misurato dai dati anziché assunto in anticipo. |
| **[Qualità dei Dati](data-quality/index.md)** | Una cifra di rischio è affidabile solo quanto le osservazioni che la sostengono, quindi la quantità e la freschezza dei dati sottostanti fanno parte della lettura del risultato. |

---

## 📋 Panoramica Comparativa {: #comparative-overview }

| Metrica | Cosa Misura | Formula | Intervallo | Dettagli |
|--------|-----------------|---------|-------|---------|
| **[Indice di Sharpe](sharpe-ratio.md)** | Rendimento corretto per il rischio (vol. totale) | $\frac{R_p - R_f}{\sigma_p}$ | $(-\infty, +\infty)$ | [📖](sharpe-ratio.md) |
| **[Indice di Sortino](sortino-ratio.md)** | Rendimento corretto per il rischio (solo volatilità al ribasso) | $\frac{R_p - R_f}{\sigma_d}$ | $(-\infty, +\infty)$ | [📖](sortino-ratio.md) |
| **[Drawdown massimo](max-drawdown.md)** | Peggiore discesa da picco a minimo | $\frac{Trough - Peak}{Peak}$ | $[-100\%, 0\%]$ | [📖](max-drawdown.md) |
| **[Volatilità](volatility.md)** | Dispersione dei rendimenti | $\sigma = \sqrt{\text{Var}(R)}$ | $[0, +\infty)$ | [📖](volatility.md) |

---

## 🔑 Quando Usare Ciascuna Metrica {: #when-to-use-each-metric }

| Scenario | Metrica Migliore | Perché |
|----------|-------------|-----|
| Confronto tra due fondi | **Indice di Sharpe** | Normalizza il rendimento per il rischio totale |
| Distribuzioni dei rendimenti asimmetriche | **Indice di Sortino** | Penalizza solo la volatilità al ribasso |
| Pianificazione dello scenario peggiore | **Drawdown massimo** | Mostra il punto di massimo dolore |
| Valutazione generale del rischio | **Volatilità** | Fondamento di tutte le altre metriche |
| Ottimizzazione del portafoglio | **Tutte e quattro** | Ciascuna coglie una dimensione diversa |

---

## ⚠️ Errori Comuni {: #common-pitfalls }

!!! warning "Limiti"

    - **Metriche storiche ≠ rischio futuro**: la volatilità passata potrebbe non prevedere la volatilità futura
    - **Ipotesi di distribuzione normale**: l'indice di Sharpe e l'indice di Sortino presuppongono rendimenti all'incirca normali; i rendimenti finanziari hanno code grasse
    - **Sensibilità alla finestra di osservazione**: le metriche cambiano in modo significativo a seconda dell'intervallo temporale
    - **Dipendenza dal benchmark**: l'indice di Sharpe, l'indice di Sortino, Omega e la semi-deviazione dipendono dal tasso privo di rischio, che cambia nel tempo mentre LibreFolio applica un unico tasso fisso all'intera finestra — vedi [Il Tasso Privo di Rischio](sharpe-ratio.md#risk-free-rate)

---

## 🔗 Correlati {: #related }

- 🔀 **[Diversificazione](../../portfolio-theory/diversification.md)** — Come funziona matematicamente la riduzione del rischio
- ⚖️ **[Allocazione degli asset](../../portfolio-theory/asset-allocation.md)** — Usare le metriche di rischio per guidare l'allocazione
- 📈 **[Rendimenti e Tassi di Crescita](../../fundamentals/returns.md)** — Il lato "rendimento" del rapporto rischio-rendimento
