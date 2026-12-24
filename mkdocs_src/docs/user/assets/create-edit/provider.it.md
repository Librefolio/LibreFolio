# 🔌 Provider di prezzi

Un provider di prezzi scarica i prezzi di un asset, e spesso i suoi dettagli. Un asset ha al massimo un provider; vedi
[Providers](../providers/index.md) per ciò che offre ciascuno.

---

## 🔌 Collegare un provider di prezzi

Scegliere un risultato di **Search Online** collega automaticamente il suo provider. Per impostarne uno manualmente:

1. Nel modulo dell'asset, espandi **Provider Assignment** (togli prima la spunta a **No Provider** se è selezionato).
2. Scegli il **Provider**, poi inserisci l'**Identifier**, il suo **Identifier Type** e le impostazioni
   richieste dal provider.
3. Clicca **Test Configuration**: LibreFolio recupera un **Current Price** e qualche giorno di **History**.

| Risultato | Cosa significa |
|---|---|
| ✅ | Il provider ha risposto |
| ⚠️ | Il provider non offre quei dati o non ne ha al momento (CSS Scraper non ha cronologia, per esempio). Il test passa comunque |
| ❌ | Un errore: controlla l'identificatore e le impostazioni |

Il test legge solo gli ultimi giorni: un nuovo asset riceve l'intera cronologia dei prezzi quando viene creato.
Seleziona **No Provider** se inserirai i prezzi tu stesso.

Per un provider salvato, **Storico aggiornato** sotto queste impostazioni dice quando LibreFolio ne ha scaricato lo storico dei prezzi l'ultima volta. Il prezzo a schermo può essere più recente.

??? info "⚠️ In pausa per troppe richieste"

    *Paused for too many requests until …* significa che il provider ha rifiutato le richieste di LibreFolio perché
    erano troppo numerose. LibreFolio non lo interroga fino all'ora indicata, nel tuo orario locale. Le tue
    impostazioni potrebbero benissimo essere corrette, quindi il test passa comunque.

    Quando la fine della pausa non è nota, vedi *Too many requests: try again later*. Nel frattempo, la lista Assets e
    la pagina dell'asset continuano a mostrare l'ultimo prezzo salvato.

---

## ⚖️ Controllare i dati del provider {: #provider-data-comparison }

LibreFolio confronta i dettagli del provider con il tuo modulo dopo che scegli un risultato di **Search Online**,
e quando clicchi **Ask Provider**: in cima a **Asset Details** per tutto, oppure
accanto a **Identifiers** solo per i codici.

- I campi vuoti vengono compilati, e i codici extra del provider si aggiungono a **Other identifiers**.
- *All data matches provider* significa che non c'è nulla da rivedere.
- Qualunque differenza apre la finestra di dialogo **Provider Data Comparison**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="La finestra di dialogo Provider Data Comparison sopra il modulo Add Asset: la riga TICKER chiede quale codice sia quello principale, con il codice del provider scelto al posto di quello già salvato, che viene mantenuto come alternativo; la riga Type con i suoi valori attuali e del provider come badge con icona; e Select All, Deselect All, Cancel e Apply Selected">
</div>

Ogni riga mostra il tuo **Current Value** accanto al **Provider Value**, e parte selezionata:

1. Togli la spunta alle righe in cui vuoi mantenere il tuo valore (**Select All** e **Deselect All** aiutano).
2. Su una riga di identificatore, scegli il codice principale; l'altro viene mantenuto sotto **Other identifiers**. Viene
   proposto il codice del provider, poiché è normalmente quello quotato.
3. Clicca **Apply Selected**, che conta le righe che prendi (per esempio *Apply Selected (2/3)*), oppure **Cancel**.

I valori accettati compilano solo il modulo: vengono memorizzati quando salvi l'asset. La descrizione, i settori e i
paesi non vengono confrontati qui: appartengono al [profilo dell'asset](profile-data.md).

!!! example "Un tipo affinato viene mantenuto"

    Borsa Italiana riporta ogni strumento ETFplus come semplice **ETF**. Se hai scelto **Equity ETF**, questo è
    considerato concordante e nessuna riga appare. Un tipo *più specifico* del tuo viene comunque offerto.

??? info "Codici e unità nel confronto"

    - **Ogni domanda viene posta una sola volta.** Quando un risultato di ricerca porta un ISIN diverso da quello nel
      modulo, LibreFolio chiede prima quale sia quello principale, e il confronto non lo chiede di nuovo.
    - **Il campo Unità per singolo prezzo viene proposto, mai compilato.** Una differenza con il suggerimento del provider (o, in
      assenza di esso, con 100 per un'obbligazione e 1 per qualsiasi altro tipo) è una riga spuntata con una nota che ne
      dà il motivo. Togli la spunta per mantenere il tuo valore.

---

## 🔄 Cambiare o rimuovere il provider {: #changing-or-removing-the-provider }

Alcuni cambi di provider eliminano dati che LibreFolio aveva memorizzato. Prima di salvare, il modulo chiede al server
cosa andrebbe perso. Se qualcosa andrebbe perso, **una** conferma riporta i numeri. Nulla viene eliminato finché non
confermi; **Cancel** lascia l'asset com'era.

| Cosa cambi | Cosa viene eliminato |
|-----------------|-----------------|
| Nuove impostazioni per un piano di [investimento programmato](../providers/scheduled-investment.md) | Tutti i prezzi dell'asset, e gli eventi generati dal piano: vengono generati di nuovo |
| Un altro provider, quando l'asset era su un piano di investimento programmato | Tutti i prezzi e gli eventi generati dal piano; il nuovo provider fornisce la cronologia |
| **No Provider** | Gli eventi generati dal provider (i suoi dividendi, split o cedole). I prezzi vengono **mantenuti** |
| Un altro provider online, o nuove impostazioni per uno online; un primo provider | Nulla, e non viene posta alcuna domanda |

!!! example "Da un piano a Yahoo Finance"

    > La cronologia di questo asset è stata generata da un piano di investimento programmato. Passare a Yahoo Finance
    > elimina 1.240 punti di prezzo e 6 eventi generati dal provider. 3 transazioni perdono il loro
    > collegamento a un evento eliminato (le transazioni stesse vengono mantenute). […] Questa operazione non può essere
    > annullata. Continuare?

- **Le transazioni non vengono mai eliminate.** Una transazione registrata in relazione a un evento eliminato, come un
  dividendo, resta ma perde il collegamento: il suo campo **Linked Event** è vuoto. Ricollegala con
  [Ricollegare gli eventi](../../transactions/relink-events.md).
- **Gli eventi che hai aggiunto tu restano**, con i loro collegamenti.
- Se non andrebbe perso nulla, o il conteggio non è stato ottenuto, il modulo salva senza finestra.

!!! warning "Uno split con rettifiche senza valore di acquisto"

    Se uno split generato dal provider ha rettifiche collegate senza un [valore di acquisto](../../transactions/form.md),
    il cambio viene rifiutato: con lo split rimosso, quelle unità conterebbero come acquistate a un prezzo sconosciuto.

    Il messaggio indica lo split con la sua data, e il resto della tua modifica viene salvato. Assegna a quelle
    rettifiche un valore di acquisto, poi cambia di nuovo il provider.

---

## 🔗 Correlati

- 🔌 **[Providers](../providers/index.md)** — cosa offre ciascun provider
- 🛠️ **[Modificare un asset](edit.md)** — la valuta, gli identificatori, l'unione dei duplicati
