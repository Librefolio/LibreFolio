# 🔌 Provider di prezzi

## 🔌 Collegare un provider di prezzi

Scegliere un risultato di **Search Online** collega automaticamente il suo provider. Per impostarne uno manualmente, espandi
**Provider Assignment** (togli prima la spunta a **No Provider** se è selezionato):

1. Scegli il **Provider**, poi inserisci l'**Identifier**, il suo **Identifier Type** e le impostazioni
   richieste dal provider.
2. Clicca **Test Configuration**: LibreFolio recupera un **Current Price** e qualche giorno di
   **History**. ⚠️ significa che il provider non offre quei dati o non ne ha al momento (CSS Scraper
   non ha cronologia, per esempio); il test passa comunque. ❌ è un errore: controlla l'identificatore e
   le impostazioni. Quando **History** risponde, ⚠️ compreso, una nota ricorda che il test legge solo
   gli ultimi giorni: un nuovo asset riceve l'intera cronologia dei prezzi quando viene creato.

⚠️ *Paused for too many requests until …* significa che il provider ha rifiutato le richieste di LibreFolio
perché erano troppo numerose: LibreFolio non lo interroga fino all'ora indicata, nel tuo orario locale,
con la data, se la pausa termina in un altro giorno. Le tue impostazioni potrebbero benissimo essere corrette, quindi il test
passa comunque. Quando la fine della pausa non è nota, vedi *Too many requests: try again later*.
Nel frattempo, la lista Assets e la pagina dell'asset continuano a mostrare l'ultimo prezzo salvato.

Un asset ha al massimo un provider; seleziona **No Provider** se inserirai i suoi prezzi tu stesso. Vedi
[Providers](../providers/index.md) per ciò che offre ciascuno.

## ⚖️ Controllare i dati del provider {: #provider-data-comparison }

LibreFolio confronta i dettagli del provider con il tuo modulo dopo che scegli un risultato di **Search Online**,
e quando clicchi **Ask Provider**: in cima a **Asset Details** per tutto, oppure
accanto a **Identifiers** solo per i codici. Serve un provider e un identificatore.

- I campi vuoti vengono compilati, e i codici extra del provider si aggiungono a **Other identifiers**.
- *All data matches provider* significa che non c'è nulla da rivedere.
- Qualunque differenza apre la finestra di dialogo **Provider Data Comparison**.

La descrizione, i settori e i paesi non vengono confrontati qui: appartengono al profilo
dell'asset, che i suoi arricchitori compilano (vedi [Impostare descrizione, settori e paesi](profile-data.md)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="La finestra di dialogo Provider Data Comparison sopra il modulo Add Asset: la riga TICKER chiede quale codice sia quello principale, con il codice del provider scelto al posto di quello già salvato, che viene mantenuto come alternativo; la riga Type con i suoi valori attuali e del provider come badge con icona; e Select All, Deselect All, Cancel e Apply Selected">
</div>

Ogni riga della finestra mostra il tuo **Current Value** accanto al **Provider Value**, e parte
selezionata:

1. Togli la spunta alle righe in cui vuoi mantenere il tuo valore (**Select All** e **Deselect All** aiutano).
2. Su una riga di identificatore, scegli il codice principale; l'altro viene mantenuto sotto **Other identifiers** (vedi
   [Modificare gli identificatori](edit.md#one-instrument-several-codes)). Viene proposto il codice del provider, poiché
   è normalmente quello quotato.
3. Clicca **Apply Selected**, che conta le righe che prendi (per esempio *Apply Selected (2/3)*),
   oppure **Cancel** per non cambiare nulla.

I valori accettati compilano solo il modulo: vengono memorizzati quando salvi l'asset.

- **Il tuo tipo rifinito viene mantenuto.** Borsa Italiana, per esempio, riporta ogni strumento ETFplus come
  semplice **ETF**: se hai scelto **Equity ETF**, questo è considerato concordante e nessuna riga appare (lo stesso
  vale per **Crowdfunding**). Un tipo *più specifico* del tuo viene comunque offerto.
- **Ogni domanda viene posta una sola volta.** Quando un risultato di ricerca porta un ISIN diverso (o un altro codice)
  da quello nel modulo, LibreFolio chiede prima quale sia quello principale, e il confronto
  non lo chiede di nuovo.
- **Units per single price viene proposto, mai compilato.** Un controllo di tutto (dopo aver scelto un risultato di ricerca, o con **Ask Provider** in cima a **Asset Details**) lo confronta con il suggerimento
  del provider o, in assenza di esso, con 100 per un'obbligazione e 1 per qualsiasi altro tipo (il tipo che il provider
  propone, se ne propone un altro). Una differenza è una riga spuntata sotto **Asset Details**, con una
  nota che ne dà il motivo: il suggerimento del provider, oppure che le obbligazioni sono di solito quotate per 100 (una
  riga che propone il solito 1 non ne ha). Togli la spunta per mantenere il tuo valore. Se un controllo torna senza
  il suggerimento del provider (ci ha messo troppo tempo, per esempio), quello che aveva dato in precedenza per lo stesso
  provider e identificatore, nel risultato di ricerca o in un controllo precedente, conta comunque: LibreFolio
  non propone di annullarlo.

## 🔄 Cambiare o rimuovere il provider {: #changing-or-removing-the-provider }

Alcuni cambi di provider eliminano dati che LibreFolio aveva memorizzato. Prima di salvare, il modulo chiede al
server cosa andrebbe perso, e se qualcosa andrebbe perso, mostra **una** conferma che riporta i numeri.
Nulla viene eliminato finché non confermi; **Cancel** lascia l'asset com'era.

| Cosa cambi | Cosa viene eliminato |
|-----------------|-----------------|
| Nuove impostazioni per un piano di [investimento programmato](../providers/scheduled-investment.md) | Tutti i prezzi dell'asset e gli eventi generati dal piano: vengono generati di nuovo con le nuove impostazioni |
| Un altro provider, quando l'asset era su un piano di investimento programmato | Lo stesso: tutti i prezzi e gli eventi generati dal piano; il nuovo provider fornisce poi la cronologia |
| **No Provider** | Gli eventi generati dal provider (i suoi dividendi, split o cedole). I prezzi che hai già vengono **mantenuti** |
| Un altro provider online, o nuove impostazioni per uno online (Yahoo Finance, justETF…); un primo provider per un asset che non ne aveva | Nulla, e non viene posta alcuna domanda |

Per esempio, passando da un piano a Yahoo Finance chiede:

> La cronologia di questo asset è stata generata da un piano di investimento programmato. Passare a Yahoo Finance
> elimina 1.240 punti di prezzo e 6 eventi generati dal provider. 3 transazioni perdono il loro
> collegamento a un evento eliminato (le transazioni stesse vengono mantenute). […] Gli eventi manuali vengono mantenuti.
> Questa operazione non può essere annullata. Continuare?

Cosa significa la finestra:

- **Punti di prezzo ed eventi** sono conteggiati come memorizzati in questo momento. I prezzi includono quelli che hai inserito
  tu stesso, quando cambiano le impostazioni o il provider di un piano; con **No Provider** restano.
- **Le transazioni non vengono mai eliminate.** Una transazione registrata in relazione a un evento eliminato, come un
  dividendo o una cedola, resta nel tuo portafoglio ma perde il collegamento: il suo campo **Linked Event**
  è vuoto. La finestra conta tutte queste transazioni, comprese quelle su broker
  che non puoi vedere, e non le nomina.
- **Gli eventi che hai aggiunto tu restano**, con i loro collegamenti.
- Se non andrebbe perso nulla, o il conteggio non è stato ottenuto, il modulo salva senza finestra.

⚠️ **Un caso viene rifiutato.** Se uno split generato dal provider ha rettifiche collegate senza un
[valore di acquisto](../../transactions/form.md), il cambio o la rimozione non viene effettuato: con lo split rimosso,
quelle unità conterebbero come acquistate a un prezzo sconosciuto. Il modulo mostra il messaggio invece della
finestra, indica lo split con la sua data, e il resto della tua modifica viene salvato. Assegna a quelle rettifiche un
valore di acquisto, poi cambia di nuovo il provider.
