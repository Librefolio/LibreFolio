# 🧩 Impostazioni dei plugin

La scheda **Plugin** raccoglie ciò che le fonti dei prezzi e dei tassi di cambio richiedono: la chiave API di una fonte dati
a pagamento, una regione o una tua preferenza. Ogni utente ne dispone; ciò che puoi modificare in quella scheda dipende da
[a chi appartiene l'impostazione](personal-and-instance.md).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins"
         alt="La scheda Plugin: il menu a sinistra con Tutti, Da configurare e le famiglie, ciascuna con il proprio conteggio; il campo di ricerca; la famiglia Prezzi con i moduli Borsa Italiana, CoinGecko, CSS Web Scraper, JustETF e Yahoo Finance, ciascuno con il proprio badge, le proprie impostazioni e il proprio blocco Chiamate">
</div>

Apri **Impostazioni** (icona a forma di ingranaggio nella barra laterale), poi **Plugin**, dopo **Preferenze**; su un
telefono, la scheda con l'icona a forma di pezzo di puzzle. L'icona a forma di libro in cima alla scheda apre questa
guida.

---

## 📋 Cosa elenca la scheda {: #what-is-listed }

La scheda elenca ogni plugin che richiede qualcosa e ogni plugin che chiama un servizio esterno, per il suo blocco
[Chiamate](calls.md).

Ciascuno compare sotto la propria famiglia, ad esempio **Prezzi** per i
[provider di prezzi](../../assets/providers/index.md), **Tassi di cambio** per i
[provider di tassi di cambio](../../fx/providers/index.md) e **Importazione dai broker** per i
[plugin di importazione broker](../../transactions/import/index.md). Una famiglia senza tali plugin viene omessa.

Tra i plugin forniti con LibreFolio:

| Plugin | Cosa richiede |
|---|---|
| **JustETF**, **Borsa Italiana** | Una [preferenza di ricerca](search-preferences.md) personale |
| **CoinGecko** | Una [scheda account](../coingecko-key.md) (chiave API e piano) e alcune sue impostazioni |
| **Banxico**, **BOK** (tassi di cambio) | Una chiave; per Banxico, un token |
| **Generic CSV** (importazione broker) | Un **Formato delle date** personale, l'ordine di giorno, mese e anno nei tuoi file ([Formato delle date](../../transactions/import/generic-csv.md#day-month-order)) |
| **Yahoo Finance**, la maggior parte delle banche centrali | Nulla: solo il loro blocco **Chiamate** |

Un plugin aggiunto alla tua installazione può richiedere altro. Il gruppo **Strumenti** compare solo per uno
[Strumento](../../tools/index.md) con impostazioni proprie, e nessuno ne ha. Quando nessun plugin richiede nulla, la
scheda dice *Nessun plugin installato chiede impostazioni.*

---

## 📚 In questa sezione {: #in-this-section }

| Pagina | Cosa copre |
|---|---|
| 🧾 **[Un plugin, un modulo](form.md){: #form }** | Salva, annulla, i messaggi di un salvataggio rifiutato, [Usa il predefinito](form.md#use-the-default){: #use-the-default } |
| 👥 **[Impostazioni personali e dell'intera istanza](personal-and-instance.md){: #personal-and-instance }** | A chi appartiene ciascuna impostazione e [le impostazioni stabilite dal server](personal-and-instance.md#set-by-the-server){: #set-by-the-server } |
| 🔐 **[Segreti](secrets.md){: #secrets }** | Chiavi API e token: sola scrittura, sostituzione, cancellazione |
| 🚦 **[Configurato o Da configurare](status.md){: #configured }** | Il badge di ciascun plugin e [cosa dice un'impostazione con un problema](status.md#problems){: #problems } |
| 📊 **[Chiamate e relativi limiti](calls.md){: #calls }** | Quante chiamate ha effettuato un plugin e i limiti stabiliti da un amministratore |
| 🛠️ **[Configura, da un asset](configure.md){: #configure }** | Lo stesso modulo, aperto dalla finestra di dialogo dell'asset o da **Cerca online** |
| 🔎 **[Preferenze di ricerca](search-preferences.md){: #search-preferences }** | La valuta di JustETF e la lingua di Borsa Italiana, e [la 👑 nei risultati](search-preferences.md#crown){: #crown } |

---

## 🧭 Il menu {: #menu }

A sinistra della scheda, come in **Impostazioni globali**, un menu sceglie cosa mostra la pagina:

- **Tutti**: ogni plugin una volta, sotto la propria famiglia. Le schede delle impostazioni condivise sono solo
  sotto **Condivise**; un plugin che ne legge una vi rimanda.
- **Da configurare**: solo i plugin a cui manca ancora qualcosa. Compare quando ce n'è uno.
- Una famiglia: **Prezzi**, **Cambi**, **Importazioni** (i plugin di importazione broker), **Strumenti**,
  **Profilo asset** e **Condivise** (una scheda di impostazioni condivisa da più plugin, come
  [l'account CoinGecko](../coingecko-key.md)).

Ogni voce mostra quanti plugin contiene; un punto color ambra contrassegna una famiglia con un plugin da configurare. Su un
telefono il menu è l'elenco **Categoria** sopra la pagina. **Apri**, sulla riga delle impostazioni condivise di un
plugin, mostra la scheda anche quando il menu la nasconde.

### 🔎 Ricerca {: #search }

Il campo **Cerca plugin o impostazioni** mantiene le schede che contengono **ogni parola** che digiti, in uno
qualsiasi dei loro testi: nome e codice, descrizione, e i nomi e le descrizioni delle impostazioni, nella lingua della
pagina.

- Maiuscole e accenti non contano; l'ortografia sì (*gecko*, non *geko*).
- I numeri non vengono mai cercati: un conteggio o un limite non è una parola.

!!! example "Due ricerche"

    *svizzera* trova la **Banca Nazionale Svizzera**, la cui descrizione contiene proprio questa parola. *gecko limite
    giornaliero* trova solo la scheda account **CoinGecko**: il plugin dei prezzi CoinGecko non ha un limite proprio.

I numeri del menu seguono la ricerca, e le sue voci restano, con 0. Quando nulla corrisponde, la pagina lo dice;
all'interno di una famiglia, un link le cerca tutte.

L'indirizzo della pagina conserva la scelta e la ricerca, come in `…/settings/plugins?family=fx&q=swiss`: aggiungilo ai
segnalibri o invialo, e **Indietro** torna alla scelta precedente. Il link della finestra *da configurare* apre la
pagina sul suo plugin.

---

## 🔗 Correlati {: #related }

- 🎛️ **[Preferenze utente](../preferences.md)** — Lingua, valuta di base, tema e guide
- ⚙️ **[Panoramica delle impostazioni](../index.md)** — Ogni scheda delle Impostazioni
- 📡 **[justETF](../../assets/providers/justetf.md)** e 🇮🇹 **[Borsa Italiana](../../assets/providers/borsa-italiana.md)** — I due provider con una preferenza di ricerca
- 🔑 **[Ottenere e impostare la chiave CoinGecko](../coingecko-key.md)** — Un account condiviso: la chiave usata da ogni plugin CoinGecko
- 🛠️ **[Impostazioni dei plugin per gli amministratori](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Le variabili del server, la chiave dell'istanza e la cifratura dei segreti
- 🧩 **[Impostazioni dei plugin per gli sviluppatori](../../../developer/architecture/patterns/plugin_settings/index.md)** — Come un plugin dichiara le proprie impostazioni
