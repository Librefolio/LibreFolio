# ➕ Crea e modifica asset

Aggiungi uno strumento che possiedi o che segui, collegalo a un provider di prezzi e mantieni corretti i suoi dettagli.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-create" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="create-modal" data-title="➕ Modulo di creazione manuale" alt="Modale di creazione manuale">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="create-wizard-modal" data-title="🧙 Modulo di creazione automatica dalla procedura guidata di importazione" alt="Crea asset dalla procedura guidata">
</div>

## 🚀 Creare un asset {: #asset-creation-flows }

=== "Dalla pagina Assets"

    1. Nella pagina **Assets**, clicca **+ Add Asset**.
    2. In **Search Online**, digita un nome, un ticker o un ISIN e scegli un risultato: LibreFolio compila il
       modulo, collega quel provider e [controlla i suoi dati](#provider-data-comparison). Nessun risultato?
       Compila il modulo tu stesso e segnala la ricerca con [**Let us know**](#let-us-know).
    3. Controlla i campi qui sotto, poi clicca **Create Asset**.

=== "Da un'importazione da broker"

    1. Nella sezione **Resolve Assets** della procedura guidata di importazione, scegli **Create new asset** nel
       selettore del titolo.
    2. Il modulo si apre con i codici e i nomi del report. Se il report non ha un nome, **Name**
       inizia con l'ISIN (o con il ticker).
    3. Clicca una delle **Suggestions** sotto **Search Online** per cercare il titolo, oppure compila
       il modulo tu stesso. Poi clicca **Create Asset**.

    Se il risultato che scegli ha lo stesso nome di uno dei tuoi asset, LibreFolio propone di usare quell'asset; **Use it and add the key** salva anche i codici del report su di esso.

Controlla questi campi prima di salvare:

- **Name**: obbligatorio e univoco; appare un avviso se un altro asset lo usa già.
- **Type**: vedi [Scegliere il tipo di asset](#choosing-the-asset-type).
- **Units per single price**: a quante unità si riferisce un prezzo, di solito 1, e 100 per la maggior parte
  delle obbligazioni. Scegliere un risultato di **Search Online** lo imposta, come imposta il nome: al suggerimento
  del provider, quando ne fornisce uno, con una nota sotto il campo che ne spiega il motivo
  ([Yahoo Finance](providers/yahoo-finance.md) suggerisce 100 per una quotazione londinese espressa in pence, per
  esempio); altrimenti a 100 per un **Bond** e 1 per qualsiasi altro tipo. Lo fa anche in **Edit Asset**,
  sovrascrivendo il valore salvato, che cambia solo quando salvi. Digitare nel campo rimuove la
  nota. Scegliere manualmente il **Type** lascia il campo così com'è; per un **Bond**, un suggerimento ti ricorda
  che le obbligazioni sono di solito quotate per 100.
- **Currency**: la valuta in cui sono espressi i prezzi. Per un fondo quotato in euro è EUR,
  anche quando il fondo è denominato in un'altra valuta.

Dopo il salvataggio dalla pagina **Assets**, la conferma rimanda al nuovo asset. Se l'asset ha un
provider, la sua cronologia dei prezzi inizia a scaricarsi subito.

## 🔎 Risultati di Search Online {: #search-online-results }

**Search Online** interroga tutti i provider contemporaneamente e ordina i loro risultati man mano che arrivano:
prima le fonti **premium** (quelle garantite dalla tua istanza, come i dati con licenza), poi
quelle **community**, ciascun gruppo per priorità. Nessuno dei provider inclusi in LibreFolio è
premium, e tutti hanno la stessa priorità: i risultati appaiono man mano che i provider rispondono, a meno che il tuo
amministratore [modifichi l'ordine](../../admin/configuration_accounts.md#provider-order).

Quando la ricerca ha incluso una fonte premium, la lista ha due parti:

- **Premium**: i risultati delle fonti premium, oppure *No results from the premium sources.*
- **Non-premium sources (community) · N risultati**, chiusa. Aprendola, prima appare un avviso: queste
  sono fonti di terze parti, LibreFolio non garantisce i loro prezzi o dati, e sceglierne una
  vale solo per questo asset. La sezione viene richiusa la volta successiva in cui apri il modulo.

### 📨 Non lo trovi? Facci sapere {: #let-us-know }

Una volta terminata una ricerca, qualunque cosa abbia trovato, anche dopo un errore o un timeout, la lista offre
*Can't find it?* **Let us know** (tra le due parti, quando ce ne sono due), purché l'app
sappia dove inviare il report. Il report va a chi fornisce supporto per la tua istanza. Se la lista si è
chiusa, clicca nella casella di ricerca per farla riapparire; svuotare la casella dimentica la ricerca.

Dove porta il link dipende dall'indirizzo di supporto della tua istanza; il suo tooltip te lo indica:

| Indirizzo di supporto | Cosa fa **Let us know** |
|---|---|
| Un indirizzo email | Si apre la tua app di posta con oggetto e dettagli già compilati |
| Una pagina web | La pagina si apre in una nuova scheda con l'oggetto e i dettagli nel suo indirizzo, così un modulo di supporto può compilarsi da solo. I dettagli vengono anche copiati, pronti da incollare lì; un messaggio conferma la copia, oppure dice che è fallita |
| Nessuno (il valore predefinito), su un'istanza self-hosted | Una nuova issue GitHub si apre in una nuova scheda, già compilata. È **pubblica**: rileggila prima di inviarla |

Il link manca, anche con un indirizzo di supporto, quando l'app non è riuscita a leggere la configurazione della tua istanza;
ricaricare la pagina riprova.

I dettagli sono in inglese: il testo che hai cercato; ogni provider interrogato e il suo esito (quanti
risultati, *nessuna risposta*, o un errore, con il suo codice quando ne ha uno; mai il messaggio dell'errore); gli
identificatori già presenti nel modulo, e la valuta e il tipo del modulo, a meno che siano ancora i valori predefiniti di un
modulo nuovo e vuoto (la tua valuta di base e Stock); la tua versione di LibreFolio, il profilo dell'istanza e la lingua dell'app. Quando modifichi un asset, i dettagli includono quindi
gli identificatori propri dell'asset (ISIN, ticker…), la sua valuta e il suo tipo, così come il modulo li mostra.
Non includono mai chi sei, un indirizzo email, l'indirizzo della tua istanza o alcun dato del portafoglio. Sei tu a inviare
il report, dal tuo dispositivo: non passa mai attraverso il server
LibreFolio.

## 🗂️ Scegliere il tipo di asset {: #choosing-the-asset-type }

Il campo **Type** apre un menu ricercabile dei
[tipi di asset](../../financial-theory/instruments/asset-types/index.md). **ETF** e
**Crowdfunding** sono famiglie: aprine una per vedere prima il suo membro generico (**ETF**, **Crowdfund**),
poi quelli specifici come **Equity ETF** o **Real estate crowdfunding**. Digita qualche lettera per
cercare a entrambi i livelli, per nome o codice (per esempio `etf_bond`).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="type-picker-open" alt="Menu dei tipi con la famiglia ETF espansa, ogni tipo di ETF specifico mostra la sua icona composita">
</div>

!!! note "Un asset con transazioni non può diventare un Index"

    **Index** serve per un benchmark che segui, non per uno che negozi: una transazione non può essere registrata
    su un Index. Un asset che ha già transazioni quindi non può essere cambiato in quel
    tipo, in questo modulo né nell'[editor per più asset](#bulk-edit): il salvataggio viene rifiutato e ne viene spiegato il motivo. Un Index che ha già transazioni viene lasciato com'è.

**Search Online** di solito imposta un tipo generico come **ETF**. Se sai cosa detiene il fondo,
affinalo, per esempio a **Equity ETF**: il suo badge e la sua icona mostrano allora cosa detiene. Un successivo
[controllo rispetto ai dati del provider](#provider-data-comparison) mantiene la tua scelta.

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
[Providers](providers/index.md) per ciò che offre ciascuno.

## ⚖️ Controllare i dati del provider {: #provider-data-comparison }

LibreFolio confronta i dettagli del provider con il tuo modulo dopo che scegli un risultato di **Search Online**,
e quando clicchi **Ask Provider**: in cima a **Asset Details** per tutto, oppure
accanto a **Identifiers** solo per i codici. Serve un provider e un identificatore.

- I campi vuoti vengono compilati, e i codici extra del provider si aggiungono a **Other identifiers**.
- *All data matches provider* significa che non c'è nulla da rivedere.
- Qualunque differenza apre la finestra di dialogo **Provider Data Comparison**.

La descrizione, i settori e i paesi non vengono confrontati qui: appartengono al profilo
dell'asset, che i suoi arricchitori compilano (vedi [Impostare descrizione, settori e paesi](#set-sector-and-country-distributions)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="La finestra di dialogo Provider Data Comparison sopra il modulo Add Asset: la riga TICKER chiede quale codice sia quello principale, con il codice del provider scelto al posto di quello già salvato, che viene mantenuto come alternativo; la riga Type con i suoi valori attuali e del provider come badge con icona; e Select All, Deselect All, Cancel e Apply Selected">
</div>

Ogni riga della finestra mostra il tuo **Current Value** accanto al **Provider Value**, e parte
selezionata:

1. Togli la spunta alle righe in cui vuoi mantenere il tuo valore (**Select All** e **Deselect All** aiutano).
2. Su una riga di identificatore, scegli il codice principale; l'altro viene mantenuto sotto **Other identifiers** (vedi
   [Modificare gli identificatori](#one-instrument-several-codes)). Viene proposto il codice del provider, poiché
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

## 🛠️ Modificare un asset {: #editing-an-asset }

Nella [pagina di dettaglio](detail/index.md) dell'asset, clicca **Edit** (✏️), cambia ciò che ti serve nel
modulo **Edit Asset**, e clicca **Save Changes**.

### 💱 Cambiare la valuta {: #changing-the-currency }

Una nuova **Currency** è sempre consentita, ma prezzi ed eventi sono memorizzati nella valuta in cui sono stati quotati,
quindi quelli vecchi non possono restare accanto ai nuovi. Cambiare la valuta elimina parte di ciò che è
memorizzato per l'asset e conserva il resto:

| Memorizzato per l'asset | Dopo il cambio |
|----------------------|------------------|
| La sua **cronologia dei prezzi** | Eliminata |
| I suoi **dividendi, interessi e altri eventi**, quelli che hai inserito e quelli generati dal provider | Eliminati |
| Le tue **transazioni** | Sempre **mantenute**. Quelle collegate a un evento eliminato restano, ma perdono quel collegamento |
| I suoi **split** | **Mantenuti**, e così le transazioni collegate: le rettifiche di uno split mantengono il loro collegamento e il loro costo |

Gli split sono un rapporto, non un importo di denaro, quindi valgono lo stesso in qualsiasi valuta.

Prima che qualsiasi cosa venga salvata, il modulo chiede al server cosa andrebbe perso. Se la risposta non può essere letta, il modulo
mostra l'errore e non salva nulla. Se non andrebbe perso nulla (l'asset non ha ancora prezzi, eventi o transazioni collegate), il cambio
viene semplicemente salvato. Se invece qualcosa andrebbe perso, una finestra **Change asset currency** lo elenca:

- i **punti di prezzo** che saranno eliminati, con il periodo che coprono;
- gli **eventi manuali** e gli **eventi generati dal provider** che saranno eliminati;
- le transazioni che **perdono il loro collegamento a un evento eliminato** (le transazioni stesse vengono mantenute);
- gli **eventi di split** che restano, con le transazioni collegate.

Nulla viene eliminato finché non clicchi **Delete & change currency**; **Cancel** lascia l'asset com'era.
La finestra ti permette anche di scaricare prima un **backup** dei prezzi e degli eventi (CSV o JSON), quando ce ne sono.

Dopo il cambio, se l'asset ha un provider e aveva prezzi, vengono scaricati di nuovo dal
provider, dalla data più vecchia che avevi, nella nuova valuta. Senza un provider, importi i prezzi
di nuovo tu stesso. Le transazioni che hanno perso il collegamento a un evento possono essere ricollegate in un colpo solo: vedi
[Relink events](../transactions/index.md#relink-events).

Cambiare o rimuovere il provider ha le sue regole, qui sotto.

### 🔄 Cambiare o rimuovere il provider {: #changing-or-removing-the-provider }

Alcuni cambi di provider eliminano dati che LibreFolio aveva memorizzato. Prima di salvare, il modulo chiede al
server cosa andrebbe perso, e se qualcosa andrebbe perso, mostra **una** conferma che riporta i numeri.
Nulla viene eliminato finché non confermi; **Cancel** lascia l'asset com'era.

| Cosa cambi | Cosa viene eliminato |
|-----------------|-----------------|
| Nuove impostazioni per un piano di [investimento programmato](providers/scheduled-investment.md) | Tutti i prezzi dell'asset e gli eventi generati dal piano: vengono generati di nuovo con le nuove impostazioni |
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
[valore di acquisto](../transactions/form.md), il cambio o la rimozione non viene effettuato: con lo split rimosso,
quelle unità conterebbero come acquistate a un prezzo sconosciuto. Il modulo mostra il messaggio invece della
finestra, indica lo split con la sua data, e il resto della tua modifica viene salvato. Assegna a quelle rettifiche un
valore di acquisto, poi cambia di nuovo il provider.

## 🏷️ Modificare gli identificatori {: #one-instrument-several-codes }

Un titolo può avere diversi codici. LibreFolio mantiene **un unico asset** con tutti loro, sotto
**More Info** nel modulo dell'asset:

- **Identifiers**: i codici principali, uno per tipo (ISIN, ticker…). **Add identifier** aggiunge una riga e
  **Ask Provider** li recupera. Se spunti più righe, accanto al titolo della sezione appare **Delete** con il loro numero; chiede conferma prima di rimuoverle.
- **Other identifiers**: qualsiasi codice extra o etichetta di broker. Digita uno e premi Invio, virgola, punto e virgola
  o Tab. Questi codici sono ricercabili e aiutano a riconoscere l'asset nelle importazioni successive.

!!! tip "Mantieni il codice quotato come ISIN principale"

    Un prezzo è il valore dell'ultimo scambio, quindi solo un codice negoziabile ha un prezzo. Metti quel codice in
    **ISIN** e tutto il resto in **Other identifiers**, altrimenti nessun provider può fornire un prezzo per l'asset.

### 🏛️ Titoli di Stato italiani per il retail (BTP Valore, BTP Più, BTP Italia)

Questi titoli vengono sottoscritti con un ISIN e negoziati con un altro:

| Fase | Codice | Cosa fa |
|---|---|---|
| Sottoscrizione all'emissione | l'ISIN "CUM" | Dà diritto al **premio di fedeltà** se lo detieni fino a scadenza. **Non negoziabile**, quindi nessun provider lo quota |
| Mercato secondario | un ISIN diverso | Liberamente negoziato e **quotato**: è questo ad avere un prezzo |

Per vendere prima della scadenza, il titolo viene convertito nel codice di mercato. Mantieni entrambi i codici su un unico asset:

1. Metti l'**ISIN di mercato** in **ISIN**.
2. Metti l'**ISIN CUM** in **Other identifiers**.
3. Registra il **premio di fedeltà**, quando viene pagato, come transazione **Interesse** su quell'asset.
   Questo funziona anche dopo la scadenza: un asset disattivato resta selezionabile.

Quando un'importazione porta il codice CUM per un asset che ha quello di mercato, LibreFolio chiede quale
codice debba guidare e mantiene l'altro sotto **Other identifiers**.

## 🗺️ Impostare descrizione, settori e paesi {: #set-sector-and-country-distributions }

La descrizione e le distribuzioni settoriali e geografiche fanno parte del **profilo** dell'asset. Gli
arricchitori dell'asset le compilano quando possono; per gli altri asset, impostale tu stesso. Le distribuzioni alimentano
i grafici di allocazione della dashboard e l'AI Export. Per scegliere gli arricchitori (il pulsante **Enrichers**
accanto a **Ask Provider**) e per il resto del profilo, vedi [Profile](detail/profile.md).

- **La descrizione** è il campo **Description** del modulo dell'asset. Ciò che digiti lì viene
  salvato con l'asset, come modifica al suo profilo.
- **I settori e i paesi** sono nella finestra **Profile data**:
    - nel modulo dell'asset, clicca la riga **Profile data**, sotto la descrizione. La finestra si apre sopra il modulo;
      **Keep the changes** restituisce le tue modifiche al modulo, che le salva con l'asset,
      e la riga le conta fino a quel momento;
    - nella pagina dell'asset, clicca **Edit data** nella scheda **Profile**. Lì **Save all** le salva
      in un colpo solo.

Nella finestra, **Sector Distribution** e **Geographic Distribution** elencano ciascuna una riga per settore
o paese, con il suo peso in percentuale.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Distribuzione settoriale" alt="Editor della distribuzione settoriale nella finestra Profile data">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Distribuzione geografica" alt="Editor della distribuzione geografica nella finestra Profile data">
</div>

- **Add sector** / **Add country** aggiunge una riga: scegli la voce, poi digita il suo peso.
- Il **Total** diventa verde a 100%, ambra quando manca qualcosa, rosso quando superi.
- **Balance to 100%**, un'azione di riga, sposta l'intero scarto in quella riga. Se spunti più righe, la
  barra nella riga del titolo della sezione offre **Balance** con il loro numero: ripartisce lo scarto tra
  loro, in proporzione ai loro pesi. A un totale del 100% non c'è scarto, e non appare.
  **Delete** nella stessa barra rimuove le righe spuntate, dopo aver chiesto conferma.
- **Remove** elimina una riga, **Ask the source** recupera la distribuzione dagli arricchitori, e **Import CSV**
  ne carica una da un file. Rimuovere l'ultima riga cancella la distribuzione quando salvi.

### 📥 Importare una distribuzione da CSV {: #importing-a-distribution-csv }

**Import CSV** si aspetta un'intestazione `name,weight`, poi una riga per paese o settore, con pesi in
percentuale:

```csv
name,weight
USA,60
Italy,40
```

- I **nomi** devono corrispondere esattamente, ignorando maiuscole/minuscole e spazi circostanti. Paesi: un codice ISO
  (`IT`, `ITA`) o il nome nella tua lingua. Settori: la chiave del settore (come `Government Bonds`)
  o il nome nella tua lingua.
- I **pesi** vanno da `0` a `100` e devono totalizzare 100 (entro 0,005 punti); ogni nome appare
  una volta.
- L'importazione è **tutto o niente**: una riga errata la blocca. Quando riesce, **sostituisce** l'intera
  distribuzione.

!!! warning "Virgole decimali"

    Il separatore, `,` o `;`, si legge dall'intestazione. Con `,`, la riga `Italy,12,5` viene letta
    silenziosamente come `12`. Usa `;` dappertutto (`name;weight`, poi `Italy;12,5`), metti tra virgolette il valore
    (`Italy,"12,5"`), oppure scrivi `Italy,12.5`.

## 🧺 Modificare più asset insieme {: #bulk-edit }

Per dare lo stesso tipo, stato o collegamento a un intero gruppo di asset, selezionali invece di aprire
ciascuno.

1. Nella pagina **Assets**, passa alla vista **tabella** e spunta gli asset. Possono trovarsi in una qualsiasi delle
   tre tabelle (i tuoi, quelli di altri utenti e quelli osservati); la selezione li comprende tutti. La vista a schede
   non ha selezione.
2. Nella barra di selezione che appare in fondo allo schermo (resta lì finché le righe sono selezionate, anche dopo un salvataggio), clicca **Edit selected (N)** (su uno schermo stretto il pulsante dice solo **Edit**). La finestra **Edit N assets**
   si apre sul passo **Fields**.

### 🧩 Passo 1: Campi {: #bulk-edit-fields }

Ogni campo parte su **Leave as is** e dice cosa contengono ora gli asset selezionati, con conteggi: i
tipi come badge (*ETF ×3*, *Equity ETF ×1*…, i primi tre e **+N** quando ce ne sono più di
quattro), le unità, **Active** e **Benchmark** come *Yes ×4* e *No ×1*, quanti asset hanno un'icona
e quanti hanno collegamenti diversi. I campi sono in due zone:

- **Details and classification**: **Icon** (clicca il cerchio per sceglierne una), **User URL** e **Type**, lo stesso menu del [modulo dell'asset](#choosing-the-asset-type).
- **Price and status**: **Units per single price** (un numero intero da 1), **Active** e
  **Benchmark**, gli ultimi due con tre scelte: **Leave as is**, **Yes**, **No**.

Un campo che tocchi riceve un chip **modified**, una riga che dice per quanti asset cambia
(*Changes for 4 of 5 · 1 already have it*) e il suo **Undo**, che lo riporta su **Leave as
is**; **Undo All**, nella barra del titolo, lo fa per ogni campo. Il valore che scegli è lo stesso per
tutti gli asset, e **viene inviato solo ciò che cambia**: un asset che ce l'ha già viene escluso.

!!! note "Rimuovere un'icona o un collegamento"

    Un **User URL** vuoto, o nessuna icona scelta, significa **Leave as is**. Per togliere un'icona o un collegamento
    dagli asset che ne hanno uno, usa **Remove icon** o **Remove URL**: un asset che non ne ha viene
    lasciato com'è, e il riepilogo elenca solo gli asset che cambiano. Scegliere un'icona annulla una
    rimozione di icona; per un collegamento, premi di nuovo il pulsante (nel frattempo il campo è disattivato) oppure usa
    **Undo**. Il nome, la valuta, gli identificatori e il provider non sono in questa finestra, né
    lo sono la descrizione e le distribuzioni settoriali e geografiche: usa il
    [modulo proprio dell'asset](#editing-an-asset).

**Continue to summary** si attiva non appena almeno un asset cambierebbe. Un valore di unità che non è
un numero intero da 1 mostra un errore e tiene disattivato il pulsante.

### ⚡ Validate now {: #bulk-edit-validate }

**⚡ Validate now** è facoltativo: chiede a LibreFolio cosa succederebbe, senza salvare nulla, e
mostra la risposta in cima alla finestra. Quando non trova nulla, non appare nulla.

- 🟥 **Blocks** vengono per primi. Quello che esiste oggi: **"Index" does not accept transactions**,
  con gli asset che le hanno e quante sono. Il campo riceve un chip **blocked**. Finché un blocco
  resta, non si può salvare nulla.
- 🟧 **Warnings** non fermano mai il salvataggio. Quello che esiste oggi è un **family change**, per
  esempio crowdfunding → ETF: è consentito, ma insolito. Un asset bloccato non riceve anche
  un avviso.

Ogni banner offre **Remove from the edit**, che toglie quegli asset da questa modifica (i loro
chip restano nella lista, barrati, e la tabella dietro la finestra non viene toccata); un avviso offre anche **That's fine**, che lo chiude definitivamente. Modificare un campo qualsiasi, o gli asset, scarta
la risposta, perché riguardava qualcos'altro.

### 📋 Passo 2: Riepilogo {: #bulk-edit-summary }

**Continue to summary** esegue da solo lo stesso controllo e mostra cosa cambierà: quanti asset
cambiano, quanti per ciascun campo, e una tabella, una riga per asset, **prima → dopo**, con *already …*
dove l'asset ha già il valore. Un avviso ancora aperto rende ambra la sua riga; un blocco, rossa,
e disattiva **Save**. Su un telefono, ogni asset è una scheda invece di una riga di tabella.

**Back** torna ai campi come li hai lasciati. **Save N assets** invia tutto in una volta, e
il salvataggio è **tutto o niente**:

- Se ogni asset passa, un messaggio dice quanti asset e quali campi sono stati aggiornati e la
  lista si ricarica. La finestra resta aperta sul riepilogo con un **✓ Saved** verde accanto ai pulsanti
  (**Cancel** diventa **Close**) e la tua selezione resta, così puoi andare **Back** e cambiare
  di nuovo gli stessi asset; il controllo sparisce non appena lo fai.
- Se uno non passa (è stato eliminato nel frattempo, per esempio), **non viene salvato nulla**: il riepilogo resta,
  un banner rosso dice *no asset was changed* e nomina quello che l'ha fermato. Toglilo dalla modifica
  e salva il resto, oppure torna indietro.

Chiudere la finestra senza salvare non cambia nulla e mantiene la tua selezione.

## 🧲 Unire asset duplicati

Se lo stesso strumento è finito come due asset, ciascuno detiene parte della sua cronologia. Per fondere uno
nell'altro:

1. Nella pagina **Assets**, usa **Merge with…** sull'asset che dovrebbe sparire: il pulsante sulla
   sua scheda, o il menu del tasto destro nella tabella.
2. Scegli l'asset da mantenere (anche quelli inattivi) e clicca **Continue**. In un giorno in cui entrambi hanno un prezzo,
   vince il prezzo dell'asset mantenuto; e lo stesso vale per il suo provider di prezzi, se ne ha uno.
3. Leggi **What moves**: i conteggi esatti di transazioni, prezzi ed eventi. Dove entrambi gli asset
   hanno un codice diverso dello stesso tipo, scegli quello che guida.
4. Clicca **Merge and delete**. Il primo asset viene eliminato; questo non può essere annullato.

Nessun identificatore va perso: ogni codice dell'asset eliminato riempie un campo vuoto di quello mantenuto o si unisce
ai suoi **Other identifiers**. Gli eventi identici vengono fusi.

Durante un'importazione, quando due dei tuoi asset portano l'ISIN di un titolo, la sua scheda **Resolve Assets**
dice *Two stored assets match this security* e offre **Merge**. La sola corrispondenza dei nomi non
lo attiva mai.

## 🔗 Correlati

- 📊 **[Pagina di dettaglio dell'asset](detail/index.md)** — Visualizza e analizza i dati dell'asset
- 👤 **[Profile](detail/profile.md)** — Il profilo dell'asset e i suoi arricchitori
- 🔌 **[Providers](providers/index.md)** — Provider di prezzi disponibili
- 🧬 **[Asset Identity](../../developer/frontend/components/features/asset-identity.md)** — Per gli sviluppatori: come funzionano identificatori, confronti con i provider e fusioni
