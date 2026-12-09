# <img src="../../../../../static/cssscraper.png" alt=""> CSS Scraper

Il CSS Scraper legge il prezzo di un asset da qualsiasi pagina web pubblica, usando un selettore CSS che punta al numero. Usalo quando nessun altro provider copre lo strumento. Nell'elenco **Provider** è chiamato **CSS Web Scraper**.

## 🔍 Cosa offre

- ✅ **Prezzo corrente**: letto dalla pagina a ogni sincronizzazione, nella valuta che scegli.
- ❌ **Storico**: nessuno. Ogni sincronizzazione salva il prezzo del giorno, quindi lo storico cresce dal giorno in cui inizi.
- ❌ **Ricerca** e **dettagli**: non disponibili — inserisci tu stesso l'indirizzo della pagina e le impostazioni.

## 🧩 Configuralo

### 1️⃣ Copia il selettore CSS del prezzo

Il selettore indica a LibreFolio quale elemento della pagina contiene il prezzo.

=== "Chrome"

    1. Apri la pagina e fai clic con il tasto destro sul prezzo.
    2. Scegli **Ispeziona** (o premi `F12`): DevTools evidenzia l'elemento del prezzo.
    3. Fai clic con il tasto destro sull'elemento evidenziato, quindi **Copia** → **Copia selettore**.

=== "Firefox"

    1. Apri la pagina e fai clic con il tasto destro sul prezzo.
    2. Scegli **Ispeziona** (o premi `F12`): l'Ispettore evidenzia l'elemento del prezzo.
    3. Fai clic con il tasto destro sull'elemento evidenziato, quindi **Copia** → **Selettore CSS**.

### 2️⃣ Compila le impostazioni del provider

In **Assegnazione provider**, scegli **CSS Web Scraper** e incolla l'indirizzo della pagina in **URL**. Le impostazioni compaiono con queste etichette:

| Impostazione | Obbligatoria | Cosa inserire |
|---|:---:|---|
| **Selettore CSS del prezzo** | ✅ | Il selettore che hai copiato, ad es. `.summary-value strong` |
| **Valuta** | ✅ | La valuta del prezzo, ad es. `EUR` |
| **Formato numerico** | — | `us` per `1,234.56` (predefinito) oppure `eu` per `1.234,56` |
| **Timeout (secondi)** | — | Secondi di attesa per la pagina (predefinito `30`) |
| **User-Agent** | — | Come LibreFolio si presenta al sito (predefinito `LibreFolio/1.0`) |

### 3️⃣ Provalo

Fai clic su **Verifica configurazione**: **Prezzo corrente** deve mostrare il numero che vedi sulla pagina. Il simbolo ⚠️ su **Storico** è previsto, poiché questo provider non ne ha.

!!! example "Un BTP su Borsa Italiana"

    - **URL**: `https://www.borsaitaliana.it/borsa/obbligazioni/mot/btp/scheda/IT0005634800.html?lang=en`
    - **Selettore CSS del prezzo**: `.summary-value strong`
    - **Valuta**: `EUR`
    - **Formato numerico**: `us` — la pagina inglese mostra `100.39`. La pagina italiana (`lang=it`)
      mostra `100,39`, quindi in quel caso usa `eu`.

    Per gli strumenti quotati su Borsa Italiana, il provider [Borsa Italiana](borsa-italiana.md)
    fornisce anche il loro storico.

## 🛠️ Risoluzione dei problemi

**Testa Configurazione** mostra cosa è andato storto:

| Cosa vedi | Cosa fare |
|---|---|
| **Strumento non trovato sul provider.** | Il layout della pagina potrebbe essere cambiato: copia di nuovo il selettore. |
| **La risposta del provider non è stata interpretabile.** | Controlla **Formato numerico**. L'elemento deve contenere solo il numero: spazi, €, $, £, ¥ e % vengono ignorati, le lettere come `EUR` no. |
| **Errore HTTP** o **Richiesta non riuscita** | Controlla l'URL; aumenta **Timeout (secondi)** per un sito lento. L'errore 403 significa che il sito rifiuta le visite automatizzate. |
| **In pausa per troppe richieste fino a …** | Il sito ha rifiutato perché LibreFolio lo ha visitato troppo spesso: LibreFolio non lo contatta fino a quel momento. Gli altri tuoi siti non ne sono influenzati. |
| Un numero errato | Il selettore corrisponde a un altro elemento (LibreFolio usa la prima corrispondenza): rendilo più specifico. |

## ⚠️ Limiti

- LibreFolio legge la pagina così come il sito la invia, senza eseguirne gli script: un prezzo inserito da JavaScript non può essere letto, né possono esserlo le pagine che richiedono un login.
- Quando il sito cambia layout, il selettore potrebbe non corrispondere più: prova di nuovo e copiane uno nuovo.

## 🔗 Correlati

- ✏️ **[Editor dati](../detail/data-editor.md)** — Inserisci o correggi i prezzi manualmente
- 🛠️ **Per gli sviluppatori: [Provider CSS Scraper](../../../developer/backend/assets/provider_cssscraper.md)** — Richiesta, analisi e codici di errore
