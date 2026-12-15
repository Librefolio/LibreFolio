# <img src="https://www.coingecko.com/favicon.ico" alt=""> CoinGecko

CoinGecko fornisce i prezzi delle criptovalute: bitcoin, ether, stablecoin e migliaia di token, nella tua valuta. È anche
una fonte del loro [profilo](#profile): cos'è la moneta, il suo sito web, la sua capitalizzazione di mercato. Entrambe le cose richiedono un account
CoinGecko gratuito e la relativa chiave API, che un amministratore imposta una volta per l'intera istanza.

**[Powered by CoinGecko](https://www.coingecko.com/)**

## 🔍 Cosa offre

- **Prezzo corrente**: il prezzo più recente della moneta, nella valuta che hai scelto per l'asset. Per impostazione predefinita, LibreFolio lo richiede di nuovo ogni
  30 minuti.
- **Storico**: un prezzo di chiusura al giorno. Le criptovalute vengono scambiate tutto il giorno: la chiusura di ogni giorno è il prezzo a mezzanotte UTC.
- **Ricerca**: per nome o simbolo («bitcoin», «BTC»), prima le monete più grandi.
- **Dettagli**: il nome, il tipo (Crypto), il logo e il simbolo come ticker.
- **Profilo**: la descrizione, il sito web e gli altri dati della scheda **Profilo** ([sotto](#profile)).

## 🔑 Cosa serve

- **Un account CoinGecko gratuito** con una chiave API **Demo** ([come ottenerla e impostarla](../../settings/coingecko-key.md)). Non richiede carta di credito. Il piano Demo consente 10 000 chiamate al
  mese e 100 al minuto ([piani di CoinGecko](https://www.coingecko.com/en/api/pricing)): più che sufficienti per un portafoglio personale
  (vedi [Crediti](#credits)).
- **Un amministratore** inserisce la chiave in **Impostazioni › Plugin**, nella scheda **CoinGecko** sotto **Impostazioni condivise**:
  **Chiave API** e **Piano** «Demo (gratuito)». In alternativa, può essere impostata dall'ambiente del server
  (`LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY`). La chiave è un [segreto](../../settings/plugins/secrets.md#secrets): una volta salvata,
  nessuno può più leggerla.
- **Un LibreFolio self-hosted.** CoinGecko è pensato per le istanze che gestisci tu stesso ([perché](#self-hosted)); un servizio
  in hosting potrebbe disattivarlo.

Finché la chiave non è impostata, CoinGecko è [da configurare](../../settings/plugins/status.md#configured): il suo chip in **Cerca online**
è disattivato, non puoi assegnarlo a un asset e non ne viene letto alcun profilo.

## ✏️ Configuralo

**Cerca online** lo configura per te: cerca «bitcoin» e scegli il risultato CoinGecko. LibreFolio compila il nome,
il tipo e la valuta, e il simbolo della moneta come ticker. L'ID CoinGecko (`coingecko:bitcoin`) si aggiunge agli altri identificatori dell'asset.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="coingecko-search" alt="La finestra Aggiungi asset: Cerca online «bitcoin» con tre risultati CoinGecko — Bitcoin, Wrapped Bitcoin e Bitcoin Cash — ciascuno con il proprio ID CoinGecko, valuta e tipo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Manualmente, in **Assegnazione provider**:

1. Scegli **CoinGecko** come **Provider**.
2. Digita l'**ID CoinGecko** della moneta: il nome che CoinGecko le assegna, ad esempio `bitcoin`, `ethereum` o `usd-coin`. È
   l'ultima parte dell'indirizzo della moneta su coingecko.com (`coingecko.com/en/coins/bitcoin`).
3. In **Valuta del prezzo**, scegli la valuta dell'asset stesso (EUR per impostazione predefinita). Deve essere la valuta dell'asset: un
   prezzo in un'altra valuta non viene memorizzato.

### ⭐ La tua valuta preferita {: #preferred-currency }

La ricerca mostra ogni moneta in una sola valuta. Sceglila come **Valuta preferita** nella scheda **CoinGecko** sotto
**Prezzi** in **Impostazioni › Plugin**, oppure con **Configura** accanto al provider nella finestra dell'asset (EUR per impostazione predefinita). È un'impostazione
personale: cambia solo le tue ricerche, mai un prezzo o un asset che hai già.

## 👤 Il profilo {: #profile }

CoinGecko è anche un [arricchitore](../detail/profile/enrichers.md): una fonte che compila la scheda **Profilo** della pagina dell'asset,
**solo per le criptovalute**. Legge:

| Voce | Cosa ottieni |
|---|---|
| **Descrizione** | Il testo di CoinGecko, in inglese |
| **Sito web** | La pagina iniziale della moneta, come link |
| **Data di lancio** | Il giorno di lancio della moneta: il giorno del suo primo blocco. Molti token non ne hanno |
| **Capitalizzazione di mercato** | Nella valuta che scegli ([sotto](#market-cap-currency)), datata con il giorno di CoinGecko. Segue la lettura settimanale, non il prezzo. CoinGecko scrive 0 quando non la conosce: in quel caso LibreFolio non mostra nulla |
| **Categorie** | Le parole di CoinGecko, tutte, come un unico testo. Mescolano cose diverse: tipi di moneta, gli ecosistemi in cui vive, gli indici che la contengono |

Non compila mai la **forma giuridica** né l'offerta della moneta: CoinGecko non indica la prima e il profilo non ha spazio
per la seconda. Ciò che CoinGecko non fornisce resta vuoto.

### 🔎 Collegalo a una moneta

Apri la finestra **Arricchitori** dal modulo dell'asset ([Scegli gli arricchitori](../detail/profile/enrichers.md#choose-enrichers)):

- **Una moneta di cui CoinGecko fornisce già il prezzo** viene riconosciuta subito, all'apertura della finestra. CoinGecko compare in
  **Arricchitori scelti** già collegato, con la valuta dei suoi prezzi; su un asset che ha già altri arricchitori
  attende in **Non in elenco**, con **+**.
- **Qualsiasi altra moneta** (con prezzo fornito da un altro provider o manualmente): usa **Cerca online** e digita il suo nome o il suo simbolo. Molte
  monete condividono lo stesso simbolo: controlla il nome prima di aggiungerne una.
- **Manualmente**: l'identificatore è l'**ID CoinGecko**, lo stesso usato per i prezzi (`bitcoin`). **Testa Configurazione** indica
  quale moneta trova.

Poi **Usa questi arricchitori** e salva l'asset. Da quel momento il profilo viene letto una volta a settimana e quando premi
**[Riallinea](../detail/profile/realign.md)**.

### 💶 Valuta della capitalizzazione di mercato {: #market-cap-currency }

Apri la riga di CoinGecko nella finestra **Arricchitori** (✏️, **Cambia il legame**) e scegli **Valuta della capitalizzazione**.
È EUR per impostazione predefinita, oppure la valuta dei prezzi quando CoinGecko fornisce il prezzo della moneta. Cambia solo la capitalizzazione di mercato, mai un prezzo.

## 📅 Un anno di storico {: #one-year }

Il piano Demo gratuito fornisce i prezzi degli **ultimi 365 giorni**, non di più. Quando richiedi una data di inizio precedente (un nuovo asset richiede
tutto il suo storico), LibreFolio memorizza l'anno che riceve e il risultato della sincronizzazione indica da quale giorno iniziano i prezzi.

I prezzi che LibreFolio salva restano: lo storico cresce di un giorno ogni giorno. Per gli anni precedenti:

1. Trova i vecchi prezzi giornalieri altrove, ad esempio sul sito di un exchange o in un foglio di calcolo che tieni.
2. Apri l'asset, poi l'[Editor dati](../detail/data-editor.md).
3. Caricali con **Importa CSV** ([come](../detail/data-editor.md#import-from-csv)).

Un piano CoinGecko a pagamento offre più storico: due anni con Basic, risalendo al 2013 da Analyst in su. Imposta la relativa chiave e scegli
il piano «Pro (a pagamento)».

## 🪙 Crediti {: #credits }

Ogni chiamata a CoinGecko consuma un credito dell'account. LibreFolio richiede il prezzo corrente di **tutti i tuoi
asset CoinGecko in un'unica chiamata**, quindi il costo dipende poco da quanti ne possiedi. Con l'aggiornamento predefinito di
30 minuti, un mese di prezzi costa circa:

| Asset CoinGecko | 5 | 20 | 50 |
|---|---|---|---|
| Crediti al mese | ~1 800 | ~2 700 | ~4 400 |

Per consumarne meno, un amministratore può impostare un **Aggiornamento del prezzo** più lungo (60, 120 o 240 minuti) nella scheda **CoinGecko**
sotto **Prezzi** in **Impostazioni › Plugin**. La [Dashboard per sviluppatori](https://www.coingecko.com/en/developers/dashboard) di CoinGecko mostra
l'utilizzo esatto dell'account.

LibreFolio tiene un proprio conteggio: il blocco **Chiamate** della scheda **CoinGecko** sotto **Impostazioni condivise** mostra le chiamate
di questa istanza e un amministratore può porre un limite a ogni finestra, ad esempio fissando quello mensile a un valore inferiore ai crediti del piano
(vedi **Chiamate e i loro limiti** in [Impostazioni plugin](../../settings/plugins/index.md)). Il mese di CoinGecko può ricominciare in un giorno diverso da
quello di LibreFolio, quindi i due conteggi possono differire.

Il [profilo](#profile) consuma gli stessi crediti, ma non è conteggiato nella tabella:

- **La lettura settimanale: un credito per moneta**, circa 4–5 al mese per ogni moneta collegata al profilo CoinGecko. Una lettura richiesta da te
  (**Riallinea**, **Chiedi**) costa lo stesso, a meno che gli stessi dati siano già stati letti nell'ultima ora.
- **Un credito ogni volta che LibreFolio chiede a CoinGecko quale moneta sia**: quando la finestra **Arricchitori** la riconosce, per ogni
  ricerca e per ogni **Testa Configurazione**.

Prezzi e profilo si contano insieme in quel blocco **Chiamate**. Quando uno dei limiti di quel blocco è esaurito, LibreFolio non effettua più chiamate a
CoinGecko, né per i prezzi né per il profilo, finché non ricomincia la finestra del limite: anche le ricerche e i test vengono rifiutati
e puoi riprovare più tardi. Ciò che è già salvato resta.

## 🏷️ Termini e attribuzione {: #attribution }

I prezzi e i dati del profilo sono di CoinGecko, secondo i [termini API di CoinGecko](https://www.coingecko.com/en/api_terms): chi crea
la chiave li accetta. Leggili. Tra le altre cose, sconsigliano di conservare i dati di CoinGecko, mentre LibreFolio memorizza
ogni prezzo che recupera e ogni valore di profilo che legge, da qualsiasi fonte. Chiedono anche che i dati siano mostrati con
**«Powered by CoinGecko»** e un link al suo sito. LibreFolio lo mostra nelle pagine dedicate a CoinGecko: in cima a questa pagina
e nella scheda CoinGecko sotto **Prezzi** in **Impostazioni › Plugin**. Le pagine dell'asset, inclusa la scheda **Profilo**, non
lo ripetono: un asset CoinGecko porta l'icona di CoinGecko e la sua pagina rimanda alla moneta su coingecko.com.

### 🏠 Istanze self-hosted {: #self-hosted }

I prezzi e il profilo di CoinGecko sono pensati per le istanze self-hosted, quelle che gestisci tu stesso. Nulla nel codice di LibreFolio
li blocca altrove. L'amministratore che attiva CoinGecko per un servizio a pagamento o in hosting, o che usa un piano
CoinGecko a pagamento, è responsabile del rispetto dei termini di CoinGecko.

## ⚠️ Limiti

- **Un anno di storico** con il piano gratuito ([sopra](#one-year)).
- **Nessun volume**: CoinGecko somma il volume di tutti gli exchange, quindi LibreFolio non lo usa.
- **I prezzi molto piccoli** mantengono le loro prime 15 cifre significative, per quanti zeri seguano la virgola: una moneta che vale 0,0000000000001234 viene memorizzata così com'è.
- **Il profilo è solo per le criptovalute**: CoinGecko non è offerto come arricchitore per nessun altro tipo di asset.
- **La chiave è dell'istanza**: gli asset CoinGecko, i prezzi e il profilo di ogni utente consumano i crediti dello stesso account.

## 🔗 Correlati

- 🔌 **[Provider asset](index.md)** — Confronta i provider
- 👤 **[Profilo](../detail/profile/index.md)** — La scheda Profilo, i suoi arricchitori e quando leggono
- 🔑 **[Ottenere e impostare la chiave CoinGecko](../../settings/coingecko-key.md)** — Da nessun account al primo prezzo
- 🧩 **[Impostazioni plugin](../../settings/plugins/index.md)** — La chiave, il piano e la tua valuta preferita
- ✏️ **[Editor dati](../detail/data-editor.md)** — Importa i prezzi più vecchi
- 🛠️ **Per gli sviluppatori: [Provider CoinGecko](../../../developer/backend/assets/provider_coingecko.md)** — L'SDK, le
  chiusure giornaliere e gli errori
- 🛠️ **Per gli sviluppatori: [l'arricchitore CoinGecko](../../../developer/architecture/patterns/enricher_plugin_guide/core.md#coingecko)** —
  Il profilo, sullo stesso account
