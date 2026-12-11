# 🧩 Impostazioni dei plugin

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins" alt="Impostazioni dei plugin">
</div>

La scheda **Plugin** contiene ciò che chiedono le fonti di prezzi e tassi di cambio: la chiave API di una
fonte di dati a pagamento, una regione o una preferenza personale. Apri **Impostazioni** (icona a ingranaggio nella barra laterale),
poi la scheda **Plugin**, dopo **Preferenze** (su un telefono, la scheda con l'icona del pezzo di puzzle).
Ogni utente ce l'ha; ciò che puoi modificare lì dipende da
[di chi è l'impostazione](personal-and-instance.md#personal-and-instance). L'icona del libro in cima apre questa pagina.

Sono elencati i plugin che richiedono qualcosa e lo stesso vale per ogni plugin che chiama un servizio esterno,
per il suo blocco [Chiamate](calls.md#calls): sotto **Prezzi** per i
[provider di prezzi](../../assets/providers/index.md), **Tassi di cambio** per i
[provider di tassi di cambio](../../fx/providers/index.md) e **Importazioni** per i
[plugin di importazione del broker](../../transactions/import/index.md), ciascuna intestazione compare dopo l'icona della sua famiglia (un grafico
a colonne per i prezzi, monete per i tassi di cambio); un'intestazione che non contiene un plugin di questo tipo viene omessa.

Dei
plugin forniti con LibreFolio, **JustETF** e **Borsa Italiana** hanno ciascuno una preferenza di ricerca personale
(vedi [Preferenze di ricerca](search-preferences.md#search-preferences)); altri plugin richiedono altre cose: **CoinGecko** ha una scheda account (chiave API e piano) e
alcune impostazioni proprie, mentre i provider di tassi di cambio **Banxico** e **BOK** necessitano ciascuno di una chiave
(un token per Banxico). Il plugin di importazione **CSV generico** ha un **Formato delle date** personale, l'ordine di giorno, mese
e anno nei tuoi file ([Formato della data](../../transactions/import/generic-csv.md#day-month-order)). Gli altri che chiamano un servizio esterno, come **Yahoo Finance** e la maggior parte
delle banche centrali che forniscono tassi di cambio, mostrano solo il loro blocco **Chiamate**. Un plugin aggiunto
alla tua installazione può richiedere altro. La scheda ha anche un gruppo **Strumenti**, per gli [Strumenti](../../tools/index.md) che hanno impostazioni proprie; nessuno di essi le ha ancora, quindi oggi non lo vedrai. Quando nessun plugin richiede nulla, la scheda dice *Nessun plugin installato
richiede impostazioni.*

---

## 📚 In questa sezione {: #in-this-section }

- **[🧾 Un plugin, un modulo](form.md){: #form }** — [↩️ Ritorno al valore predefinito](form.md#use-the-default){: #use-the-default }
- **[👥 Impostazioni personali e dell'intera istanza](personal-and-instance.md){: #personal-and-instance }** — [🔒 Impostata dal server](personal-and-instance.md#set-by-the-server){: #set-by-the-server }
- **[🔐 Segreti](secrets.md){: #secrets }**
- **[🚦 Configurato o da configurare](status.md){: #configured }** — [⚠️ Quando un'impostazione ha un problema](status.md#problems){: #problems }
- **[📊 Le chiamate e i loro limiti](calls.md){: #calls }**
- **[🛠️ Configurare, da un asset](configure.md){: #configure }**
- **[🔎 Preferenze di ricerca: JustETF e Borsa Italiana](search-preferences.md){: #search-preferences }** — [👑 La corona nei risultati JustETF](search-preferences.md#crown){: #crown }

---

## 🧭 Il menu {: #menu }

A sinistra della scheda, come in **Impostazioni globali**, un menu sceglie cosa mostra la pagina:

- **Tutti**, ogni plugin una volta, sotto la sua famiglia (le schede delle impostazioni condivise non sono ripetute qui: sono sotto **Condivise**, e un plugin che ne legge una vi rimanda);
- **Da configurare**, solo i plugin a cui manca ancora qualcosa (compare quando ce n'è uno);
- una famiglia: **Prezzi**, **Tassi FX**, **Importazioni** (i plugin di importazione del broker, con l'icona Transazioni), **Strumenti**,
  **Profilo dell'asset** e **Condivise** (una scheda di impostazioni condivisa da più plugin, come
  l'[account CoinGecko](../coingecko-key.md)).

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

---

## 🔗 Correlati

- 🎛️ **[Preferenze utente](../preferences.md)** — Lingua, valuta di base, tema e guide
- ⚙️ **[Panoramica delle impostazioni](../index.md)** — Ogni scheda delle Impostazioni
- 📡 **[justETF](../../assets/providers/justetf.md)** e 🇮🇹 **[Borsa Italiana](../../assets/providers/borsa-italiana.md)** — I due provider con una preferenza di ricerca
- 🔑 **[Ottenere e impostare la chiave CoinGecko](../coingecko-key.md)** — Un account condiviso: la chiave che ogni plugin CoinGecko usa
- 🛠️ **[Impostazioni dei plugin per gli amministratori](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Le variabili del server, la chiave dell'istanza e la cifratura dei segreti
- 🧩 **[Impostazioni dei plugin per gli sviluppatori](../../../developer/architecture/patterns/plugin_settings/index.md)** — Come un plugin dichiara le sue impostazioni
