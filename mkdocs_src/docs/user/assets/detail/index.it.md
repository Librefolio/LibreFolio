# 🔍 Pagina di dettaglio dell'asset

Clicca su un asset nella [pagina Asset](../index.md) per aprire la sua pagina: il suo storico dei prezzi, gli strumenti per analizzarlo e i dati che ne stanno alla base.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart" alt="Pagina di dettaglio dell'asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La pagina ha tre schede: **Panoramica**, descritta di seguito, **[Profilo](profile/index.md)** e **[Rischio e scenari](#risk-scenarios)**.

---

## 🧭 Cosa mostra la Panoramica

Dall'alto verso il basso:

### 📊 [Segnali](signals.md)

Disegna sul grafico uno qualsiasi dei **24 indicatori tecnici**, oppure un altro asset, una coppia di valute o una curva di riferimento.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals" alt="Pannello dei segnali dell'asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📈 [Grafico interattivo](chart.md)

Lo storico dei prezzi, oppure il **[Rendimento rolling](chart.md#rolling-return)** su una finestra a tua scelta (1W, 1M, 3M, 1Y o una durata personalizzata). Fai zoom, sposta il grafico e convertilo in un'altra valuta.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart-rolling-return" alt="Grafico dell'asset in modalità Rendimento mobile con la finestra 1Y e un asset di confronto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ✏️ [Editor dati](data-editor.md)

Aggiungi, correggi o elimina prezzi ed eventi, uno alla volta o da un file CSV.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-editor" alt="Editor dati dell'asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📐 [Misure](measures.md)

Clicca su due punti del grafico per leggere la variazione tra i due.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-measures" alt="Pannello delle misure dell'asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🗂️ [Classificazione](classification.md)

La ripartizione per settore e paese, in cima alla scheda **Profilo**, con la descrizione dell'asset, le cifre chiave e i dettagli.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="Pannello di classificazione dell'asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 👤 [Profilo](profile/index.md)

La scheda **Profilo** nel suo insieme: cos'è l'asset, gli arricchitori che lo leggono una volta a settimana, **Riallinea**, **Modifica dati**, le ultime modifiche e la cronologia di ogni voce.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-profile-changes" alt="Il pannello Ultime variazioni: il costo annuo letto da justETF, corretto a mano, poi letto di nuovo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📅 [Eventi](events.md)

Dividendi, split, interessi e altri eventi dell'asset, disegnati come marcatori sul grafico.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-events" alt="Grafico dell'asset con un marcatore di evento sotto il puntatore" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛡️ Rischio e scenari {: #risk-scenarios }

Una radiografia di questo singolo asset, disegnata con gli stessi blocchi della [scheda Rischio](../../dashboard/risk/index.md) della dashboard, sul periodo e nella valuta mostrati dalla pagina. I suoi blocchi:

- 📉 **[Quanto può farmi male?](../../dashboard/risk/hurt.md)** — le perdite che questo asset ha effettivamente subito: una brutta giornata, trenta brutte giornate, il calo peggiore, quanto è oggi sotto il suo massimo.
- 📈 **[Come si muove?](../../dashboard/risk/move.md)** — i gemelli verdi: la giornata migliore, trenta buone giornate, il rialzo più ampio e com'erano le sue giornate.
- 🔮 **[E se…?](../../dashboard/risk/what-if.md)** — una crisi passata riprodotta sull'asset, detta in una frase; uno shock per settore o area geografica; su un'obbligazione, tassi in salita o in discesa; una simulazione.

Come sulla Dashboard, uno schermo stretto mostra una domanda alla volta e uno largo ha una barra con i loro nomi.

Il **tasso privo di rischio** sotto la riga del periodo (nelle altre pagine di rischio si trova accanto a **Confronta con**) è quello della dashboard e di ogni pagina di rischio: cambiarlo qui lo cambia anche lì → [scheda Rischio](../../dashboard/risk/index.md#risk-free-rate).

Cosa cambia rispetto alla dashboard:

- **La tua posizione**: quando possiedi l'asset, gli importi si riferiscono al valore della tua posizione oggi, presso tutti i tuoi broker, e una riga sopra i blocchi indica di quale valore si tratta. Quando non lo possiedi, i blocchi mostrano solo percentuali.
- **Nessun blocco di diversificazione**: un singolo asset non ha nulla da diversificare.
- **Nessun confronto con un riferimento**: [Sono pagato per questo rischio?](../../dashboard/risk/paid.md) non è disegnato qui, perché un asset accanto a un riferimento non vale una tabella; resta nella dashboard, nella pagina di un broker e nel [laboratorio di insiemi di asset](../correlation/index.md).
- **Tassi in salita o in discesa**: quando il profilo dell'asset contiene una duration modificata (su un'obbligazione la pubblica Borsa Italiana), *E se…?* offre uno strumento **Tassi in salita o in discesa**. Scegli **I tassi salgono** o **I tassi scendono**, di mezzo punto, un punto o due: indica di quanto circa si muoverebbe il prezzo — la duration moltiplicata per la variazione, con il segno opposto — e, quando possiedi l'asset, a quanto ammonta questo sulla tua posizione. Indica la duration usata, la sua fonte e il giorno in cui è stata letta; quando quella duration non è confermata da più di 30 giorni, dice anche che non è aggiornata e quando è stata confermata l'ultima volta, come fa la scheda **Profilo**. È una stima di primo ordine: ignora la convessità e le cedole che ricevi, quindi è più precisa per piccoli movimenti. Su un'obbligazione il cui profilo non ha duration, una riga lo dice e rimanda alla scheda **Profilo**.
- **Prezzi da un piano**: su un investimento programmato e su un asset di tipo *Crowdfund*, *Real estate crowdfunding* o *Held asset*, una nota dice che i prezzi provengono dal piano, non dal mercato — volatilità e VaR indicano allora quanto è regolare il piano, non quanto è rischioso l'asset.
- **I pulsanti della barra degli strumenti**: la scheda non ha un proprio **Sincronizza** — i pulsanti **Sincronizza** e **Ricarica** della barra degli strumenti la aggiornano anch'essi, e il suo **Intervallo di date** e **Converti in** ne impostano periodo e valuta. Un avviso sui dati mancanti può comunque offrire un proprio pulsante **Sincronizza**.

---

## 🔧 Intestazione e barra degli strumenti

- **←** torna all'elenco, o alla pagina da cui sei arrivato, in un solo passaggio, anche dopo aver navigato con le frecce.
- **L'asset** — un pallino (verde attivo, rosso archiviato), il suo nome, tipo e valuta, un badge **⇄ Transazioni** con il loro numero quando ne ha, e il suo badge del provider (oppure **✏️ Manuale**). Quando l'asset ha una pagina web — quella che gli hai impostato, o altrimenti quella del provider — il badge del provider mostra ↗ e la apre in una nuova scheda.
- **‹ n/N ›** — l'asset precedente o successivo, mantenendo le stesse date (vedi il pannello sotto).
- Su un telefono, ← e ‹ n/N › condividono la riga superiore, il nome occupa quella successiva e i badge seguono.
- **Intervallo di date** e **Converti in** — il periodo e la valuta del [grafico](chart.md). Passa il mouse sulla variazione accanto al prezzo per vedere il giorno da cui parte.
- **AI Export** — copia i dati dell'asset per un assistente AI ([AI Export dell'asset](../../ai-export/asset.md)).
- **Modifica** (✏️) — apre il modulo dell'asset ([Crea e modifica](../create-edit/index.md)).
- **Sincronizza** (🔄) — scarica gli ultimi prezzi, insieme a quelli degli asset confrontati e ai tassi di cambio necessari al grafico; per un investimento programmato mostra **Ricalcola**. Non è disponibile per un asset senza provider o archiviato.
- **Ricarica** (↻) — ricarica i dati della pagina da ciò che LibreFolio ha memorizzato.

??? info "🧭 Quale ordine seguono le frecce ‹ ›"

    - **Aperto dalla pagina Asset**: l'elenco come l'hai lasciato — la sua ricerca, i filtri, la vista griglia o tabella e, nella tabella, il suo ordinamento e i filtri di colonna.
    - **Aperto in qualsiasi altro modo** (un link o un segnalibro, un ricaricamento, la dashboard, Transazioni…), o per un asset che quell'elenco non mostra: tutti gli asset nell'ordine predefinito della pagina Asset, quelli archiviati solo quando l'asset che hai aperto è archiviato.
    - Il contatore (per esempio 3/12) mostra dove ti trovi. Le frecce si fermano a entrambe le estremità e scompaiono quando c'è un solo asset da sfogliare.

---

## 🔗 Correlati

- ➕ **[Crea e modifica](../create-edit/index.md)** — Creare e configurare gli asset
- 📋 **[Panoramica degli asset](../index.md)** — Torna alla pagina dell'elenco degli asset
