# 🔌 Arricchitori: da dove arrivano i dati {: #enrichers }

Un **arricchitore** è una fonte che legge il profilo di un asset da un sito web o da un registro pubblico. LibreFolio ne include cinque:

| Arricchitore | Tipicamente legge |
|---|---|
| [justETF](../../providers/justetf.md) | ETF ed ETC: descrizione, costo annuo, dimensione del fondo, paesi, settori, struttura del fondo (indice, società di gestione, replica, trattamento dei proventi, domicilio, valuta) |
| [Yahoo Finance](../../providers/yahoo-finance.md) | Azioni: descrizione, settore, ramo, paese, capitalizzazione. Fondi: descrizione, costo annuo, società di gestione, data di lancio, settori |
| [Borsa Italiana](../../providers/borsa-italiana.md) | Obbligazioni: cedole, data di godimento, scadenza, rendimenti, duration modificata, emittente, descrizione, paesi, settori. Per un BTP a cedola crescente (BTP Valore, BTP Più) anche il piano dei suoi tassi, e il premio fedeltà di un BTP che lo prevede, entrambi letti dal testo del payout: se quel testo non è chiaro, restano vuoti e li scrivi tu. Azioni: settore, capitalizzazione e, dalla pagina del profilo della società, descrizione, paese, sito web, fatturato e utile netto dell'ultimo esercizio. Fondi: valuta, data di lancio, commissione di gestione |
| ESMA (FIRDS) | Qualsiasi strumento negoziato su un mercato europeo, dal registro ufficiale dell'Autorità europea degli strumenti finanziari e dei mercati (ESMA): il LEI dell'emittente e la forma giuridica; per un'obbligazione, la scadenza, il tipo di cedola, una cedola fissa e se è garantita da uno Stato; per un fondo, se accumula o distribuisce. Viene dopo le altre fonti e riempie ciò che queste lasciano vuoto |
| [CoinGecko](../../providers/coingecko.md#profile) | Solo criptovalute: descrizione, sito web, data di lancio (il giorno del primo blocco), capitalizzazione, categorie. Richiede la chiave API CoinGecko dell'istanza |

I dati restano delle fonti, alle loro condizioni d'uso: LibreFolio li legge per l'uso personale di chi usa l'istanza.

Un asset può avere più arricchitori, **in ordine**: l'ordine è la loro priorità. Per ogni voce, il primo arricchitore dell'elenco che fornisce un valore si aggiudica la voce; se quella fonte non risponde, la voce passa alla successiva.

```mermaid
flowchart LR
    E["Arricchitori<br/>(in ordine)"] --> R["Lettura settimanale<br/>o Riallinea"]
    R --> P["Profilo<br/>(con la sua storia)"]
    H["Modifica i dati<br/>(a mano)"] --> P
    P --> T["Scheda Profilo"]
```

!!! tip "✍️ Un valore che correggi a mano"

    Ciò che scrivi a mano resta finché una fonte non rilegge quella voce: a quella lettura torna il valore della fonte,
    a meno che non sia uguale al tuo, e le [ultime modifiche](changes.md#latest-changes) lo segnalano. Se una fonte continua a fornire un valore che non vuoi,
    rimuovi quell'arricchitore dall'asset oppure spostane un altro prima.

## 🧩 Scegli gli arricchitori {: #choose-enrichers }

Nel modulo dell'asset ([Crea e modifica](../../create-edit/index.md)), il pulsante **Arricchitori** si trova accanto a **Chiedi al Provider**, con il numero di arricchitori scelti. Apre la finestra **Arricchitori dell'asset**:

- **Arricchitori scelti** — l'elenco, nel suo ordine. Trascina una riga per spostarla (frecce su telefono); **#1** è il primo a essere interrogato. Ogni riga mostra l'identificativo che l'arricchitore legge, cosa compila (costi, paesi, settori, cedole…) e, per un asset già esistente, la sua ultima lettura e com'è andata (*letto il …*, *…: non trovato*, *…: nessuna risposta*).
- Apri una riga (✏️, **Cambia il legame**), usa **Cerca su** per cercare in quella fonte, imposta a mano il **Tipo identificativo** e l'**Identificativo**, quindi usa **Prova il collegamento**: la prova indica cosa ha trovato e cosa compilerebbe. Un arricchitore che legge un solo tipo di identificativo lo mostra come fisso (*ISIN · l'unico che ESMA (FIRDS) legge*): nessuna scelta da fare.
- **Mostra gli altri arricchitori** elenca quelli non presenti nell'elenco, con il motivo (*rimosso da te*, *non copre questo tipo di asset*…); **+** ne aggiunge uno all'elenco.
- **Usa questi arricchitori** riporta l'elenco al modulo dell'asset. Nulla viene salvato finché non salvi l'asset.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="enrichers-window" alt="La finestra Arricchitori dell'asset di un asset senza arricchitori: justETF ed ESMA riconosciuti e scelti, Yahoo Finance trovato solo tramite il ticker e lasciato fuori, e Cerca online aperto con tre quotazioni Yahoo Finance, ciascuna pronta da aggiungere con +" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔎 Riconosciuti all'apertura {: #enrichers-recognize }

Per un asset esistente, l'apertura della finestra avvia da sola il riconoscimento. Non serve un ISIN completo: basta qualsiasi identificativo letto da un arricchitore, e anche la fonte dei prezzi dell'asset (il riquadro in alto la mostra, per esempio *Prezzi · Yahoo Finance · SWDA.MI*). Una riga in alto dice a che punto è (*Ricerca degli arricchitori che conoscono questo asset… 2 su 4 hanno risposto*, poi *2 arricchitori conoscono l'asset: …*). Riaprendo la finestra non viene chiesto di nuovo.

- **Un asset senza arricchitori**: quelli trovati entrano in **Arricchitori scelti** già associati, nell'ordine predefinito, finché non modifichi l'elenco. Nulla viene salvato finché non usi **Usa questi arricchitori** e poi **Salva** nell'asset.
- **Un asset che ha già degli arricchitori** mantiene il suo elenco: gli altri trovati restano in attesa in **Non in elenco**, con il loro nome e **+**.
- **Un ticker da solo** non entra mai automaticamente, perché potrebbe trattarsi di un'altra quotazione: l'arricchitore resta in attesa in **Non in elenco** (*trovato solo con il ticker …: controlla che sia questo*). Il simbolo della fonte dei prezzi dell'asset invece entra.
- **+** compila il legame con ciò che l'asset già ha (ESMA prende l'ISIN dell'asset). La riga si apre solo se l'identificativo manca ancora, oppure se con esso non è stato trovato nulla (*Nulla trovato con …: correggilo o cerca*).

### 🌐 Cerca online {: #enrichers-search-online }

**Cerca online**, in cima alla finestra, cerca l'asset direttamente sulle fonti.

- **Suggerimenti** — il nome dell'asset, l'ISIN e il ticker: un tocco avvia la ricerca. Oppure digita un nome, un ISIN o un ticker nel campo: la ricerca parte dopo una breve pausa, a partire da 2 caratteri.
- Pillole degli **arricchitori** — gli arricchitori non presenti nel tuo elenco che coprono il tipo di asset, ciascuno con un interruttore on/off. Uno senza ricerca propria (ESMA) indica *solo ISIN* e risponde solo quando digiti o scegli un ISIN.
- Una riga indica gli arricchitori già nel tuo elenco, che non vengono cercati (*Uno sbagliato? Rimuovilo con 🗑 e potrà essere cercato di nuovo*).
- Ogni risultato è pronto da aggiungere con **+**: va in fondo a **Arricchitori scelti** e la ricerca resta aperta. Le righe e la pillola di quella fonte spariscono: un arricchitore per fonte.
- Un risultato con un ISIN diverso da quello dell'asset, o da uno già scelto, lo segnala e chiede conferma (**Aggiungi comunque**).
- Aggiungere un risultato che porta un ISIN interroga una volta anche ESMA, con quell'ISIN (*con l'ISIN di …*). Quell'ISIN viene proposto per la colonna ISIN vuota dell'asset come riga suggerita: non ne sovrascrive mai uno, e un ticker non viene mai proposto.

**In fase di creazione**, appena il modulo contiene un **ISIN** completo, LibreFolio **riconosce** da solo quali arricchitori conoscono l'asset: una riga sotto l'intestazione del modulo dice cosa ha trovato (per esempio *2 arricchitori trovati: justETF, Borsa Italiana. Saranno salvati con l'asset.*) con **Controlla o cambia**. Poi chiede loro i dati e compila le voci vuote del profilo del modulo (*I loro dati sono in lettura.*). Senza un ISIN completo (per esempio un simbolo scelto da una ricerca prezzi), aprire la finestra **Arricchitori** interroga una volta, come per un asset esistente.

!!! info "🔒 Disattivato o non configurato"

    L'amministratore può disattivare un arricchitore per l'intera istanza
    (**I provider attivi** in [Configurazione: Account e ricerca asset](../../../../admin/configuration_accounts/index.md)), e alcuni arricchitori hanno bisogno delle loro
    impostazioni prima di poter leggere. Un arricchitore così resta nell'elenco dell'asset, mostrato disattivato e contrassegnato *non attivo su questa
    istanza* o *da configurare*: l'asset conserva il suo legame e il suo profilo, ma non viene letto da quella fonte.
    **Configura**, quando puoi modificarne le impostazioni, le apre sopra la finestra.

## 🕐 Quando viene letto il profilo {: #when-read }

- **Una volta a settimana**, in modo automatico: per impostazione predefinita il **sabato alle 03:00**, per ogni asset attivo con almeno un arricchitore. L'amministratore imposta il giorno e l'ora ([Scheduler dei dati di mercato](../../../../admin/settings/scheduler.md#market-data-scheduler)).
- **Subito dopo un salvataggio** che crea un asset con arricchitori, o che cambia gli arricchitori di un asset, avvenuto dalla pagina dell'asset o dalla pagina Asset. Nel frattempo **Riallinea** nella scheda **Profilo** è occupato, e un avviso dice *Profilo letto dagli arricchitori* quando la lettura termina (oppure quali fonti non hanno risposto).
- **Quando lo richiedi**, con [Riallinea](realign.md) nella barra degli strumenti della scheda **Profilo**.
- **Insieme ai prezzi, nella pagina Asset**: **Sinc. Tutto**, il pulsante **Sincronizza** delle righe selezionate e il pulsante **Sincronizza** di una scheda o di una riga leggono gli arricchitori degli asset che ne hanno, [insieme ai loro prezzi](realign.md#refresh-all).

Nella pagina dell'asset, il pulsante **Sincronizza** della **Panoramica** legge solo i prezzi.

---

## 🔗 Correlati

- 🗂️ **[Classificazione](../classification.md)** — La distribuzione settoriale e geografica in dettaglio
- ➕ **[Crea e modifica](../../create-edit/index.md)** — Il modulo dell'asset, dove si scelgono gli arricchitori
- 🔌 **[Provider](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko e le altre fonti
- 🕐 **[Scheduler dei dati di mercato](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Per gli amministratori: il giorno e l'ora della lettura settimanale
