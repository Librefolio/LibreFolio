# 🛡️ Scheda Rischio

La scheda **Rischio** della [Dashboard](../index.md) mostra quanto è rischioso il tuo portafoglio, attraverso domande semplici — da ciò che è realmente accaduto a ciò che potrebbe accadere. Si trova tra **Allocazione** e **Transazioni**, e la pagina di ogni broker ha la stessa scheda, relativa solo a quel broker.

La scheda è una colonna di blocchi, ciascuno con una domanda. Ogni blocco qui sotto ha una sua pagina, con i suoi strumenti e come leggerli.

Su uno schermo stretto la scheda mostra una domanda alla volta: le frecce passano alla successiva e il menu le elenca tutte, ognuna con le sue cifre principali. Su uno schermo largo tutte le domande sono sulla pagina, e una barra con i loro nomi ti segue mentre scorri.

---

## 📉 Quanto può fare male? {: #how-much-can-it-hurt }

Le perdite che il tuo portafoglio ha effettivamente subito: un brutto giorno, un brutto mese, la caduta peggiore.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Il blocco Quanto può fare male?: le schede Un brutto giorno, Trenta brutti giorni e La caduta peggiore, ciascuna con il suo importo, e le relative righe di dettaglio (il giorno peggiore e quando, i 30 giorni peggiori e quando, le date della caduta peggiore e quanto è durata, recupero necessario, Drawdown a rischio, Media oltre la soglia, Indice di Ulcer); poi Tempo trascorso sotto il picco e la Distribuzione dei rendimenti giornalieri con la soglia VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le sue schede, il tempo trascorso sotto il picco e la distribuzione dei rendimenti giornalieri: [Quanto può fare male?](hurt.md)

---

## 📈 Come si muove? {: #how-does-it-move }

Il gemello positivo del primo: i momenti migliori del periodo e com'erano le giornate.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-move" alt="Il blocco Come si muove?: le schede Il giorno migliore con la sua data e il giorno medio in rialzo e in ribasso, Trenta giorni buoni con le sue date, Il rialzo più ampio con le sue date, la durata e la sequenza positiva, e Com'erano le giornate con guadagni contro perdite, giorni positivi, semi-deviazione, sotto il picco in media e giorni estremi" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le sue schede e come leggerle: [Come si muove?](move.md)

---

## 🧩 Sono diversificato quanto penso? {: #diversification }

Quali posizioni portano il rischio e quali si muovono insieme.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="Il blocco Sono diversificato quanto penso?: la frase sotto il titolo; le schede Quante scommesse indipendenti detengo davvero?, Distribuire il denaro ha ottenuto qualcosa? e Quanto di me non è misurato qui?; le posizioni con peso, contributo al rischio e barra a due lati; e Quali di queste sono la stessa scommessa?, con la sua matrice, Le più simili e Quelle che si compensano" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le scommesse indipendenti, il contributo al rischio e la matrice: [Sono diversificato quanto penso?](diversification.md)

---

## ⚖️ Mi pagano per questo rischio? {: #being-paid }

Rendimento rispetto al rischio, posizione per posizione e rispetto a un benchmark.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="Il blocco Mi pagano per questo rischio?, confrontato con MSCI World Index: la tabella aperta dalle righe Portafoglio e benchmark, con Peso, Volatilità, Rend. ann., Sortino, Sharpe, Beta e Correlazione; il grafico rischio/rendimento con i punti delle posizioni e del portafoglio dimensionati in base al peso, il rombo del benchmark e la linea tratteggiata dal tasso privo di rischio; e le note sotto il grafico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La tabella, il grafico rischio/rendimento e il benchmark: [Mi pagano per questo rischio?](paid.md)

---

## 🔮 E se…? {: #what-if }

Una crisi passata, uno shock che scegli tu o una simulazione.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="Il blocco E se…? aperto: il Replay storico: avviso Parziale, Aggiungi: Shock ipotetico e Simulazione, e il riquadro Replay storico dopo Esegui replay, con il preset Crisi finanziaria globale e il suo periodo, il riquadro dell'asset escluso, la frase totale e la tabella con Peso, Rendimento, Contributo, Impatto ed Effetto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

I tre strumenti e come leggerne i risultati: [E se…?](what-if.md)

---

## 🚩 Avvisi e dati mancanti {: #notices }

Un valore di rischio è affidabile solo quanto i prezzi su cui si basa. Quando i dati mancano o sono obsoleti, la scheda lo segnala, insieme a ciò che questo ha cambiato.

**Strumenti mostrati**

- **Qualità dei dati** — prezzi e tassi mancanti o obsoleti, e le posizioni che ne restano escluse → [Qualità dei dati](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Come leggerlo**

- **Il banner in alto** elenca prezzi e tassi di cambio mancanti o obsoleti: correggili con i suoi pulsanti, oppure con **Sincronizza** in alto a destra.
- **Una coppia di valute senza un percorso per il tasso di cambio** riceve un proprio pulsante **Aggiungi coppia FX** nel banner. Apre la finestra **Aggiungi nuova coppia di valute** già compilata con quella coppia; una volta salvata la coppia e scaricati i suoi tassi, la scheda si ricalcola da sola → [Aggiunta di una coppia di valute](../../fx/add-pair.md)
- **L'avviso sopra i blocchi** indica quali risultati sono parziali e perché.
- **Un banner dentro un blocco** nomina un valore che non è stato possibile calcolare, con il motivo.
- **Un trattino (—)** significa che un valore non è stato misurabile: non significa mai zero.
- **Per riprovare**, premi **Aggiorna**, oppure esegui di nuovo lo strumento E se…?

---

## 🔎 Da sapere {: #good-to-know }

- **La scheda della Dashboard copre il tuo portafoglio** — ogni broker di cui possiedi una quota superiore allo 0%, nella misura della tua quota — nell'intervallo di date e nella valuta della Dashboard. Un filtro broker la restringe come restringe le altre schede: il rischio è allora quello dei broker mantenuti dal filtro, e un sottotitolo lo dice.
- **Nella pagina di un broker**, la scheda mostra gli stessi blocchi solo per quel broker.
- **Passato e oggi.** Le perdite, i movimenti e la riga Portafoglio di **Mi pagano per questo rischio?** seguono il portafoglio che hai avuto davvero. Il contributo al rischio ed **E se…?** lavorano sulle posizioni che hai oggi.
- **Cambiare il periodo o la valuta** ricalcola ogni blocco e cancella i risultati di E se…?: rieseguili.
- **Dettagli di calcolo**, ripiegati in fondo a ogni blocco, mostrano su quanti dati si basano i valori.

---

## 📐 Tasso privo di rischio {: #risk-free-rate }

**Il tasso privo di rischio** è ciò che potresti guadagnare senza assumere rischio: 0% finché non lo imposti, un unico valore per ogni pagina Rischio. Impostalo accanto a **Confrontato con** in [Mi pagano per questo rischio?](paid.md) (nella scheda di un singolo asset, sotto la riga con il periodo e la valuta); viene applicato quando premi Invio o esci dal campo.

Sharpe e Sortino conteggiano il rendimento al di sopra di esso; **Guadagni / perdite** e la semi-deviazione conteggiano a partire da esso, e le rispettive frasi indicano il tasso utilizzato. L'icona ⓘ accanto suggerisce dove leggerne uno: il rendimento più recente di un titolo di Stato a breve termine → [Indice di Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)

---

## 🔗 Correlati {: #related }

- 🧪 **[Scheda Correlazione](../../assets/correlation/index.md)** — le stesse domande, applicate a una selezione di asset che scegli tu
- 📚 **[Metriche di rischio](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoria dietro ogni valore; l'icona a forma di libro di ogni blocco la apre
- 📊 **[Dashboard](../index.md)** — le altre schede, l'intervallo di date, la valuta e il filtro broker
- 🏦 **[Broker](../../brokers/index.md)** — la pagina di ogni broker, con la propria scheda Rischio
- 🛠️ **[Dettagli tecnici](../../../developer/frontend/components/features/risk-lab/dashboard-risk-tab.md#dashboard-risk-tab)** — per gli sviluppatori: come funziona questa scheda al suo interno
