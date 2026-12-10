# 🧩 Impostazioni dei plugin

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins" alt="Impostazioni dei plugin">
</div>

La scheda **Plugin** contiene ciò che chiedono le fonti di prezzi e tassi di cambio: la chiave API di una
fonte di dati a pagamento, una regione o una preferenza personale. Apri **Impostazioni** (icona a ingranaggio nella barra laterale),
poi la scheda **Plugin**, dopo **Preferenze** (su un telefono, la scheda con l'icona del pezzo di puzzle).
Ogni utente ce l'ha; ciò che puoi modificare lì dipende da
[di chi è l'impostazione](#personal-and-instance). L'icona del libro in cima apre questa pagina.

Sono elencati i plugin che richiedono qualcosa e lo stesso vale per ogni plugin che chiama un servizio esterno,
per il suo blocco [Chiamate](#calls): sotto **Prezzi** per i
[provider di prezzi](../assets/providers/index.md), **Tassi di cambio** per i
[provider di tassi di cambio](../fx/providers/index.md) e **Importazioni** per i
[plugin di importazione del broker](../transactions/import/index.md), ciascuna intestazione compare dopo l'icona della sua famiglia (un grafico
a colonne per i prezzi, monete per i tassi di cambio); un'intestazione che non contiene un plugin di questo tipo viene omessa.

Dei
plugin forniti con LibreFolio, **JustETF** e **Borsa Italiana** hanno ciascuno una preferenza di ricerca personale
(vedi [Preferenze di ricerca](#search-preferences)); altri plugin richiedono altre cose: **CoinGecko** ha una scheda account (chiave API e piano) e
alcune impostazioni proprie, mentre i provider di tassi di cambio **Banxico** e **BOK** necessitano ciascuno di una chiave
(un token per Banxico). Il plugin di importazione **CSV generico** ha un **Formato delle date** personale, l'ordine di giorno, mese
e anno nei tuoi file ([Formato della data](../transactions/import/generic-csv.md#day-month-order)). Gli altri che chiamano un servizio esterno, come **Yahoo Finance** e la maggior parte
delle banche centrali che forniscono tassi di cambio, mostrano solo il loro blocco **Chiamate**. Un plugin aggiunto
alla tua installazione può richiedere altro. La scheda ha anche un gruppo **Strumenti**, per gli [Strumenti](../tools/index.md) che hanno impostazioni proprie; nessuno di essi le ha ancora, quindi oggi non lo vedrai. Quando nessun plugin richiede nulla, la scheda dice *Nessun plugin installato
richiede impostazioni.*

## 🧭 Il menu {: #menu }

A sinistra della scheda, come in **Impostazioni globali**, un menu sceglie cosa mostra la pagina:

- **Tutti**, ogni plugin una volta, sotto la sua famiglia (le schede delle impostazioni condivise non sono ripetute qui: sono sotto **Condivise**, e un plugin che ne legge una vi rimanda);
- **Da configurare**, solo i plugin a cui manca ancora qualcosa (compare quando ce n'è uno);
- una famiglia: **Prezzi**, **Tassi FX**, **Importazioni** (i plugin di importazione del broker, con l'icona Transazioni), **Strumenti**,
  **Profilo dell'asset** e **Condivise** (una scheda di impostazioni condivisa da più plugin, come
  l'[account CoinGecko](coingecko-key.md)).

Ogni voce mostra quanti plugin contiene; un punto ambra contrassegna una famiglia con un plugin da configurare. Su un telefono il
menu è l'elenco **Categoria** sopra la pagina. **Apri** nella riga delle impostazioni condivise di un plugin le mostra anche quando il menu
le nasconde.

### 🔎 Ricerca {: #search }

Il campo **Cerca plugin o impostazioni** sopra le schede mantiene le schede che contengono **ogni parola** che digiti, in uno qualsiasi dei
loro testi: il nome e il codice del plugin, la sua descrizione e i nomi e le descrizioni delle sue impostazioni, nella
lingua della pagina. Maiuscole e accenti non contano; le parole devono essere scritte come sono (*gecko*, non *geko*).
I numeri non vengono mai cercati: un conteggio o un limite non è una parola.

- *swiss* trova la **Swiss National Bank**, la cui descrizione lo dice (*svizzera* in italiano);
- *gecko limite giornaliero* trova solo la scheda dell'account **CoinGecko**: il plugin dei prezzi CoinGecko non ha un limite proprio.

I numeri del menu seguono la ricerca e le sue voci restano (con 0). Quando nulla corrisponde, la pagina lo dice; all'interno di una
scelta del menu, un link cerca in ogni famiglia.

L'indirizzo della pagina conserva la scelta e la ricerca, come in `…/settings/plugins?family=fx&q=swiss`: puoi aggiungerlo ai segnalibri o
inviarlo, e **Indietro** torna alla scelta precedente. Il link della finestra *da configurare* apre la pagina sul suo
plugin.

## 🧾 Un plugin, un modulo {: #form }

Ogni plugin ha un modulo proprio: la sua icona e il suo nome (un pezzo di puzzle quando il plugin non ha un'icona), un
[badge](#configured) che dice se può funzionare, poi le sue impostazioni. Ogni impostazione mostra il suo nome,
un **\*** rosso quando è obbligatoria, di chi è — **Personale** o **Intera istanza** — e cosa
fa.

- Modifica ciò che ti serve, poi clicca **Salva** in fondo al modulo di quel plugin: ogni plugin viene
  salvato per conto suo. **Scarta** elimina le modifiche che non hai salvato.
- **Salva** conserva tutte le modifiche del plugin, o nessuna: quando una viene rifiutata, non viene salvato nulla, e l'impostazione in errore dice perché.
- Prima di salvare, LibreFolio verifica ciò che hai digitato in base alle regole del plugin — un numero, un numero
  intero, un minimo o un massimo, una lunghezza, una delle opzioni — e indica sotto l'impostazione cosa non
  va, ad esempio *Almeno 8 caratteri*. **Salva** resta disabilitato finché non viene corretto.
- Una modifica salvata si vede nell'impostazione stessa, senza alcun messaggio. Un plugin le cui impostazioni non puoi
  modificare non ha pulsanti.

??? note "💬 Quando un salvataggio non va a buon fine"

    | Messaggio | Cos'è successo |
    |---|---|
    | *Non è stato salvato nulla: controlla le impostazioni qui sotto.* | Un'impostazione è stata rifiutata. Sotto di essa: *Il valore non è valido per questa impostazione.*, *Solo un amministratore può modificare questa impostazione.*, *Una variabile del server la imposta: non può essere modificata qui.* oppure *Questa impostazione non esiste più: ricarica la pagina.* |
    | *Queste impostazioni sono cambiate nel frattempo: sono state ricaricate, salva di nuovo.* | Qualcuno ha salvato le stesse impostazioni nello stesso momento: non è stato salvato nulla di tuo. Controlla i valori mostrati, poi salva di nuovo. |
    | *Impossibile salvare i segreti: la chiave di questa istanza non può essere usata (vedi i controlli di configurazione).* | Non è stato salvato nulla: un segreto non può essere cifrato. Un amministratore trova la causa nei [controlli all'avvio](../../admin/configuration_security/startup_checks.md#startup-checks). |
    | *Impossibile salvare le impostazioni.* | Nessuna risposta dal server: riprova. |

---

## 👥 Impostazioni personali e dell'intera istanza {: #personal-and-instance }

Accanto al suo nome, ogni impostazione dice di chi è:

| | **Personale** | **Intera istanza** |
|---|---|---|
| **Il suo valore** | Il tuo: ogni utente ha il suo | Uno per tutti su questo LibreFolio |
| **Chi la modifica** | Tu | Un amministratore |
| **Chi la vede** | Solo tu: nemmeno un amministratore | Tutti; gli utenti che non sono amministratori la vedono in sola lettura, con *Solo un amministratore può modificarla.* Di un segreto, vedono solo se è impostato |
| **Cosa cambia** | Ciò che LibreFolio fa solo per te: le tue ricerche e i controlli del provider nella finestra di dialogo dell'asset, come **Verifica configurazione** | Tutto ciò che fa il plugin, prezzi e tassi di cambio inclusi |

I prezzi, gli storici dei prezzi e i tassi di cambio sono condivisi da tutti, quindi non dipendono mai dalla scelta di un
singolo utente: per essi, un'impostazione personale assume sempre il valore predefinito del plugin.

!!! info "🛡️ Per gli amministratori"

    Qui modifichi le impostazioni dell'intera istanza, come tutti gli altri modificano le proprie personali. Un'impostazione
    dell'intera istanza può anche essere fornita, invece, dalla configurazione del server: vedi
    [Impostata dal server](#set-by-the-server) e [Impostazioni dei plugin](../../admin/configuration_secrets/plugin_settings.md#plugin-settings)
    nel manuale degli amministratori per le variabili.

---

## 🔐 Segreti {: #secrets }

Alcune impostazioni sono segreti, come una chiave API. Un segreto è di sola scrittura:

- **Digitalo, poi salva.** Ciò che hai digitato viene inviato una volta, poi rimosso dalla pagina: da quel momento
  l'impostazione mostra solo *Impostato il* con la data e l'ora in cui è stato salvato, mai il segreto stesso — nemmeno
  a te. Il campo è contrassegnato come nuova password, così il browser non lo compila con una delle
  tue password salvate.
- **Sostituisci** apre il campo per un nuovo valore; **Annulla** mantiene quello salvato.
- **Cancella** elimina il segreto quando clicchi **Salva** (*Sarà eliminato al salvataggio.*);
  **Annulla** lo mantiene.

Gli utenti che non sono amministratori vedono un segreto dell'intera istanza come *Impostato il …* (*Impostato* quando lo
[imposta il server](#set-by-the-server)) oppure *Non impostato*, e nient'altro. LibreFolio conserva cifrato un segreto
salvato: vedi [Segreti salvati e la chiave dell'istanza](../../admin/configuration_secrets/plugin_settings.md#plugin-secrets).

---

## 🔒 Impostata dal server {: #set-by-the-server }

Un amministratore può anche fornire un'impostazione dell'intera istanza tramite la configurazione del server, con una
variabile d'ambiente. L'impostazione mostra allora il suo valore in sola lettura, un segreto solo come *Impostato*, con
:material-lock-outline: *Impostata dal server*: nessuno può modificarla qui, nemmeno un amministratore.
Gli amministratori vedono anche il nome della variabile, che segue *Impostata dalla variabile del server*.

Per modificare una tale impostazione, un amministratore cambia la variabile e riavvia LibreFolio: vedi
[Una variabile blocca l'impostazione](../../admin/configuration_secrets/plugin_settings.md#plugin-variable-lock).

---

## ↩️ Ritorno al valore predefinito {: #use-the-default }

Una volta salvato un valore tuo in un'impostazione che puoi modificare, sotto di essa compare **Usa il valore predefinito**.
Elimina il valore salvato quando clicchi **Salva**, e l'impostazione torna al
valore predefinito del plugin: *Il valore salvato sarà eliminato al salvataggio: si applica il valore predefinito.*, con
**Annulla**. Svuotare un campo di testo che mostra un valore salvato fa lo stesso. Un segreto non ha un valore predefinito:
**Cancella** lo elimina ([Segreti](#secrets)).

---

## ⚠️ Quando un'impostazione ha un problema {: #problems }

| L'impostazione dice | Cos'è successo | Cosa fare |
|---|---|---|
| *La variabile del server … non è valida: il plugin resta non configurato finché non viene corretta.* | La variabile che la imposta contiene un valore che l'impostazione rifiuta, oppure indica un file che non può essere letto. LibreFolio non applica mai un fallback a un valore salvato né al valore predefinito. Gli amministratori vedono il nome della variabile | Un amministratore corregge la variabile e riavvia LibreFolio |
| *Il valore salvato non è più valido: si applica il valore predefinito.* | Il plugin non accetta più il valore salvato in precedenza, ad esempio dopo un aggiornamento | Scegli di nuovo un valore e salvalo, oppure lascialo così: nel frattempo si applica il valore predefinito |
| *Salvato, ma la chiave di questa istanza non può leggerlo. Se un amministratore può rimettere la vecchia chiave, è la prima cosa da fare; altrimenti inseriscilo di nuovo.* | Un segreto salvato non può più essere letto, perché la chiave di cifratura dell'istanza è cambiata. LibreFolio lo conserva, ma non lo usa mai | Se un amministratore può ancora rimettere la vecchia chiave dell'istanza, è la prima cosa da fare: un segreto salvato con la nuova chiave diventerebbe illeggibile una volta ripristinata la vecchia (vedi [Segreti salvati e la chiave dell'istanza](../../admin/configuration_secrets/plugin_settings.md#plugin-secrets)). Altrimenti, digita di nuovo il segreto e salvalo; per un segreto dell'intera istanza, lo fa un amministratore |

---

## 🚦 Configurato o da configurare {: #configured }

Il badge accanto al nome di ogni plugin dice se può funzionare:

- **Configurato**: ogni impostazione obbligatoria ha un valore che LibreFolio può usare.
- **Da configurare**: un'impostazione obbligatoria non ha un valore utilizzabile — mai impostata, o un segreto che non può più
  essere letto — oppure una variabile del server che imposta una delle sue impostazioni non è valida.

LibreFolio non chiama un plugin **Da configurare**: i suoi prezzi o tassi di cambio non vengono
aggiornati, una ricerca dice che deve essere configurato e **Verifica configurazione** fallisce con ❌ *Questo
provider deve essere configurato prima dell'uso*. Alcuni plugin forniti con LibreFolio non richiedono impostazioni per
funzionare: **JustETF** e **Borsa Italiana** sono sempre **Configurati**. Altri restano **Da configurare**
finché non viene impostata una chiave obbligatoria: **CoinGecko** (la chiave API dell'account), **Banxico** (il token) e
**BOK** (la chiave API).

---

## 📊 Le chiamate e i loro limiti {: #calls }

Ogni plugin che chiama un servizio esterno ha un blocco **Chiamate** nel suo modulo, dopo le sue impostazioni: quante chiamate
questo LibreFolio ha fatto a quel servizio e quante ne può fare. Ha cinque riquadri, **Minuto**, **Ora**, **Giorno**,
**Settimana** e **Mese**: cinque affiancati su uno schermo largo, tre e due dove la scheda è più stretta, uno per riga su
un telefono. Ognuno mostra le chiamate della finestra corrente e
il suo limite, *412 / 2.000*, oppure solo le chiamate e *Nessun limite*.

- **Finestre di calendario, in UTC**: il giorno ricomincia alle 00:00 UTC, la settimana inizia di lunedì e il mese inizia il giorno 1. I
  conteggi vengono letti all'apertura della pagina e dopo un salvataggio: ricarica la pagina per vederne di più recenti.
- **I limiti sono impostazioni dell'intera istanza.** Un amministratore digita un numero intero in un riquadro e clicca
  **Salva** nel modulo; un riquadro vuoto significa nessun limite. **0** ferma il plugin: nessuna chiamata parte finché un amministratore
  non lo cambia. Gli altri utenti vedono i limiti in sola lettura, con *Solo un amministratore può modificare i limiti.*
- **Una finestra piena** fa diventare ambra il riquadro corrispondente, e una riga dice quando riprende, ad esempio *Limite giornaliero raggiunto: 2.000 su
  2.000. Riprende il 18 novembre alle 00:00 UTC.* (per le finestre Minuto e Ora è indicato solo l'orario). Fino ad allora LibreFolio
  non effettua chiamate a quel servizio, e le chiamate ripartono da sole.
- **Un limite impostato dal server** mostra il suo valore con un lucchetto e, sotto i riquadri, *Mese — Impostato dal server*
  ([Impostata dal server](#set-by-the-server)).
- **Una variabile di limite con un valore non valido** ferma il plugin: il modulo lo dice in cima, in rosso, e il riquadro dice
  *valore non valido*. La variabile richiede un numero intero maggiore o uguale a 0, o nulla: un amministratore la corregge sul server.
- **Un account condiviso da più plugin** (CoinGecko): le chiamate di ogni plugin che lo usa contano sull'account,
  quindi il blocco **Chiamate** è sulla scheda dell'account, sotto **Impostazioni condivise**. Il modulo di ogni plugin dice *Le sue chiamate contano
  su CoinGecko: il contatore e i limiti sono lì.*, e **Apri** porta quella scheda in vista.
- **Un servizio ospitato** può impostare i limiti da sé: il blocco mostra allora solo i conteggi, senza i limiti, e
  *Limite dell'istanza raggiunto: riprende …* quando una finestra è piena.

---

## 🛠️ Configurare, da un asset {: #configure }

Non devi uscire da un asset per modificare le impostazioni del suo provider: **Configura** apre lo stesso
modulo di questa scheda, per quel solo provider di prezzi, sopra la finestra di dialogo in cui ti trovi.

- **Nella finestra di dialogo dell'asset** (**+ Aggiungi asset**, o **Modifica** su un asset), sotto **Assegnazione del provider**:
  quando il provider scelto ha impostazioni, **Configura** si trova accanto al suo
  link di aiuto :material-help-circle-outline: — su un telefono, la sua sola icona :material-tune:. Quando il
  provider non può ancora funzionare, un triangolo di avvertimento giallo sostituisce l'icona dei cursori su **Configura**,
  con un tooltip che dice che deve essere configurato (su un pannello in sola lettura, il solo triangolo, senza
  **Configura**). Dopo un salvataggio il triangolo si aggiorna, e l'asset che stai modificando resta com'era.
- **In Cerca online**: quando un provider deve essere configurato prima di poter cercare, l'elenco dei
  risultati inizia con una riga *… deve essere configurato prima di poter cercare*, che nomina il provider, e
  il suo pulsante **Configura**. Una volta salvato, la ricerca viene eseguita di nuovo. Così un provider che non ha potuto
  cercare non viene mai scambiato per uno che non ha trovato nulla.

---

## 🔎 Preferenze di ricerca: JustETF e Borsa Italiana {: #search-preferences }

Entrambe sono impostazioni **Personali**, ed entrambe mostrano tutto finché non scegli diversamente. Scelgono solo
quali righe elencano le tue ricerche: nessun prezzo cambia, e neppure un asset che hai già. Inoltre, nessuno strumento scompare:
ognuno esiste in ogni valuta o lingua, quindi una preferenza ne lascia solo una delle righe.

| Plugin | Impostazione | Scelte | Cosa cambia in **Cerca online** |
|---|---|---|---|
| **JustETF** | **Valuta preferita** | **Tutte le valute** (il valore predefinito), 🇪🇺 EUR, 🇺🇸 USD, 🇨🇭 CHF, 🇬🇧 GBP | Con una valuta, ogni fondo compare una volta, in quella valuta. Con **Tutte le valute**, ogni fondo compare quattro volte, una per valuta |
| **Borsa Italiana** | **Lingua preferita** | **Entrambe le lingue** (il valore predefinito), 🇮🇹 Italiano, 🇬🇧 Inglese | Con una lingua, ogni strumento compare una volta, in quella lingua: quella in cui compaiono il suo nome e i suoi dettagli. Con **Entrambe le lingue**, prima l'italiano, poi l'inglese. Il sito di Borsa Italiana viene cercato allo stesso modo qualunque cosa scegli |

Impostale qui, sotto **JustETF** e **Borsa Italiana**, oppure con **Configura** nella finestra di dialogo dell'asset
quando quel provider è selezionato.

Anche **CoinGecko** ha una **Valuta preferita**, anch'essa **Personale**, ma funziona diversamente: la sua ricerca mostra sempre
ogni moneta una volta, in quella valuta (EUR per impostazione predefinita), e quella valuta diventa la valuta di prezzo di un asset che crei
da un risultato. Vedi [CoinGecko](../assets/providers/coingecko.md#preferred-currency).

### 👑 La corona nei risultati JustETF {: #crown }

👑 contrassegna la valuta propria di un fondo, quella in cui è calcolato il suo NAV — non necessariamente quella in cui fai
trading. Ogni volta che un risultato la mostra, una riga in fondo all'elenco lo dice: *👑 la valuta propria
del fondo*. Con una valuta preferita, 👑 compare solo sui fondi calcolati in quella valuta: con
🇪🇺 EUR, un fondo calcolato in dollari USA mostra solo 🇪🇺.

Come funziona la valuta di un asset justETF: [Scegliere la valuta nella ricerca](../assets/providers/justetf.md).

---

## 🔗 Correlati

- 🎛️ **[Preferenze utente](preferences.md)** — Lingua, valuta di base, tema e guide
- ⚙️ **[Panoramica delle impostazioni](index.md)** — Ogni scheda delle Impostazioni
- 📡 **[justETF](../assets/providers/justetf.md)** e 🇮🇹 **[Borsa Italiana](../assets/providers/borsa-italiana.md)** — I due provider con una preferenza di ricerca
- 🔑 **[Ottenere e impostare la chiave CoinGecko](coingecko-key.md)** — Un account condiviso: la chiave che ogni plugin CoinGecko usa
- 🛠️ **[Impostazioni dei plugin per gli amministratori](../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Le variabili del server, la chiave dell'istanza e la cifratura dei segreti
- 🧩 **[Impostazioni dei plugin per gli sviluppatori](../../developer/architecture/patterns/plugin_settings/index.md)** — Come un plugin dichiara le sue impostazioni
