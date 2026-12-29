# 🎛️ Preferenze utente

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="user-preferences" alt="La scheda Preferenze: Visualizzazione, Valuta, Aspetto e Primo utilizzo a sinistra, poi Lingua, Valuta predefinita, Tema, Forma delle linee e la scheda Primo utilizzo e guide">
</div>

La scheda **Preferenze** controlla **l'aspetto e il comportamento dell'app per te** — le modifiche valgono solo per il tuo account. La tua identità (nome utente, email, avatar, password) si trova invece nella scheda **[Profilo](profile/index.md)**.

## ⚙️ Le impostazioni {: #settings }

Scegli una categoria nella barra laterale — sul telefono, nel menu **Categoria** — per mostrare solo le sue impostazioni;
**Tutte le impostazioni** mostra tutto.

Ogni impostazione parte da un valore predefinito scelto dal tuo amministratore per l'intera istanza; una modifica si applica una volta che la
**salvi**.

### 🌍 `Lingua` {: #language }

La lingua dell'interfaccia: 🇬🇧 English, 🇮🇹 Italiano, 🇫🇷 Français o 🇪🇸 Español, nella categoria **Visualizzazione**. Si applica non appena la salvi e determina anche il modo in cui vengono scritti numeri e date.

**Predefinito**: la lingua predefinita dell'istanza, l'inglese a meno che il tuo amministratore non l'abbia cambiata
([Lingua predefinita](../../admin/settings/what_each_setting.md#setting-default-language)).

!!! info "🌍 Numeri e date seguono la lingua dell'interfaccia"

    Gli importi, le percentuali e le date vengono scritti come li scrive la lingua dell'interfaccia: per esempio `14.788,01` e
    `12 ott 2026` in italiano, `14 788,01` e `12 oct. 2026` in francese, `14.788,01` e `12 oct 2026` in spagnolo.

    Il tuo browser aggiunge solo la sua regione, e solo quando usa la stessa lingua. In inglese, un browser impostato su inglese statunitense scrive `14,788.01` e `Oct 12, 2026`; un browser in un'altra lingua riceve il formato britannico, `14,788.01` e `12 Oct 2026`.

### 💰 `Valuta predefinita` {: #default-currency }

La tua valuta di base, nella categoria **Valuta**. La Dashboard, la pagina Broker e la pagina di ogni broker, e la scheda **Correlazione** della pagina Asset si aprono in essa, e anche l'AI Export di una coppia di valute la usa; una valuta scelta nella Dashboard resta per la sessione. Viene inoltre proposta quando crei qualcosa di nuovo: un asset, il primo saldo di cassa di un nuovo broker, un piano PAC. Questo menu elenca tutte le valute.

**Predefinito**: la valuta predefinita dell'istanza, EUR a meno che il tuo amministratore non l'abbia cambiata
([Valuta predefinita](../../admin/settings/what_each_setting.md#setting-default-currency)).

### 🎨 `Tema` {: #theme }

☀️ Chiaro, 🌙 Scuro o 🖥️ Auto (segue il tuo sistema operativo), nella categoria **Aspetto**. Viene conservato con il tuo account, quindi ti segue su ogni browser e dispositivo. Il pulsante sole/luna nell'intestazione cambia comunque solo questo browser.

**Predefinito**: il tema predefinito dell'istanza, Auto a meno che il tuo amministratore non l'abbia cambiato
([Tema predefinito](../../admin/settings/what_each_setting.md#setting-default-theme)). Finché non ne scegli uno, accanto compare un badge **Globale**; il pulsante **↺** accanto a un tema scelto da te riporta a quel valore predefinito una volta che **salvi**.

### 📈 `Forma delle linee` {: #line-shape }

La forma di ogni linea dei grafici: segmenti, gradini o una curva morbida. Un singolo grafico può avere una forma propria nelle sue impostazioni del grafico. Come appaiono le forme: **[Grafici della Dashboard](../dashboard/charts/growth.md#line-shape)**.

**Predefinito**: la forma predefinita delle linee dell'istanza, segmenti a meno che il tuo amministratore non l'abbia cambiata
([Forma predefinita delle linee dei grafici](../../admin/settings/what_each_setting.md#setting-default-chart-line-shape)). Finché non ne scegli una, accanto compare un badge **Globale**; **↺** riporta a quel valore predefinito una volta salvata.

!!! tip "Menu delle valute nella Dashboard e nelle pagine degli asset"

    I menu delle valute della **Dashboard** e della pagina di un asset sono più corti di quello della **Valuta predefinita**: offrono solo le valute delle tue coppie FX, e **Crea forex…** in fondo all'elenco aggiunge una coppia mancante. Vedi **[Dashboard](../dashboard/index.md)**.

## 💾 Salvataggio, Annulla, Ripristina

Ogni campo mantiene il proprio stato:

- Modifica un campo e compaiono **Salva** e **Annulla**; l'intestazione offre **Salva tutto** e **Annulla tutto**
  per ogni campo modificato.
- Quando un valore salvato differisce dal **predefinito dell'istanza** (impostato dal tuo amministratore in
  [Impostazioni globali](../../admin/settings/index.md)), compare un pulsante color ambra **Ripristina predefinito**: rimette
  il valore predefinito nel campo, pronto per essere salvato. **Ripristina tutti ai valori predefiniti** lo fa per ogni
  campo.

---

## 🧭 Primo utilizzo e guide {: #onboarding-and-guides }

La categoria **Primo utilizzo** elenca tutte le guide, raggruppate per il punto in cui compaiono. Ognuna mostra il proprio
stato — **In sospeso**, **Completata** o **Saltata** — e la versione che hai visto.
**Nuova versione da visualizzare** significa che sono in attesa contenuti aggiornati: la guida riparte la prossima volta che
la raggiungi.

| Gruppo | Guide |
|---|---|
| **Configurazione** | Configurazione iniziale |
| **Tour principale** | Tour rapido |
| **Transazioni** | Panoramica transazioni, Guida all'aggiunta di transazioni, Panoramica workspace bulk, Guida all'importazione |
| **Broker** | Panoramica broker, Guida ai broker, Guida ai dettagli del broker |
| **FX** | Panoramica FX, Guida FX, Guida ai dettagli della coppia FX |
| **Asset** | Panoramica asset, Guida agli asset, Guida ai dettagli dell'asset |
| **Strumenti** | Pagina Strumenti |

### 🔁 Ripeti una guida

- **Configurazione iniziale** e **Tour rapido** — **Ripeti** le avvia subito.
- Qualsiasi altra guida — **Ripeti alla prossima attivazione** la prepara: parte la prossima volta che apri la sua
  pagina, il suo modulo, la procedura guidata o l'area di lavoro. **Annulla attivazione** la revoca.
- **Ripeti tutto** prepara tutte le guide e apre prima la pagina di benvenuto.

Una ripetizione non modifica mai lo stato salvato e le guide non fanno mai clic né salvano al posto tuo. Un'eccezione: in
una ripetizione della configurazione iniziale, **Continua** salva la lingua, la valuta e l'immagine che hai scelto (**Esci dal tour**
esce senza salvare).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="onboarding-replay" alt="La categoria Primo utilizzo delle Preferenze: Primo utilizzo e guide con Ripeti tutto; Configurazione e Tour principale aperti, ciascuna guida con il suo badge Completata, Visto v1 · attuale v1 e Ripeti; le altre aree chiuse con i relativi conteggi">
</div>

??? info "🧩 Guida all'importazione e Panoramica workspace bulk — guide con passaggi"

    Espandi la riga di una delle due guide per vedere ogni passaggio con il suo stato. Un passaggio facoltativo dell'importazione
    (**Unifica le identità degli asset**, **Risolvi le righe segnalate**, **Scegli tra i duplicati**, **Allinea con la banca**) resta **In sospeso**
    finché un'importazione non ne ha bisogno per la prima volta.

    In queste due guide, **✕** salta solo il passaggio corrente: il successivo parte quando la procedura guidata o
    il workspace bulk lo raggiunge. In una ripetizione, **✕** rimuove il passaggio dalla ripetizione senza modificarne
    lo stato salvato.

??? note "💾 Dove viene conservata una ripetizione — solo in questo browser"

    Una ripetizione viene conservata in questo browser, per il tuo account: una lasciata a metà sopravvive a un ricaricamento,
    alla chiusura del browser o alla disconnessione e riconnessione. Non è condivisa con altri account,
    browser o dispositivi.

    Termina quando la completi o ne esci, quando la annulli qui, oppure quando un aggiornamento porta una
    versione più recente della guida — e in tal caso si chiude anche nelle altre schede che hai aperto.

Se non è possibile caricare l'elenco delle guide, questa sezione mostra un proprio pulsante **Riprova**.

---

## 🙈 Modalità privacy {: #privacy-mode }

La modalità privacy nasconde quanto possiedi mentre qualcun altro può vedere il tuo schermo — un collega che passa,
uno schermo condiviso, un proiettore. Non è un campo di questa scheda: è il **pulsante dell'occhio** nell'intestazione
della pagina, in alto a destra accanto ai pulsanti del tema e della lingua.

- :material-eye-outline: **Nascondi importi** — gli importi sono visibili; fai clic per nasconderli.
- :material-eye-off-outline: **Mostra importi** — la modalità privacy è attiva; fai clic per mostrare di nuovo gli importi.

La modifica si applica subito alla pagina in cui ti trovi, senza ricaricarla, e la modalità privacy resta attiva mentre
passi da una pagina all'altra e dopo un ricaricamento, finché non la disattivi. Da non confondere con l'icona a forma di occhio
di una **barra degli strumenti della tabella**, che mostra o nasconde le colonne della tabella.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="La Dashboard con la modalità privacy attiva: il pulsante dell'occhio barrato nell'intestazione, gli importi delle schede KPI e dei Saldi di cassa mostrati come ••• con segno e valuta, le percentuali ancora leggibili e l'asse della Crescita del portafoglio mascherato">
</div>

### 🔒 Cosa viene nascosto

La modalità privacy sostituisce il **numero** di un importo con `•••`. La valuta resta sempre, e così il segno,
quindi un guadagno si legge ancora come un guadagno e una perdita come una perdita:

| Normalmente | Con la modalità privacy |
|---|---|
| `1,234.56 € 🇪🇺 EUR` | `••• € 🇪🇺 EUR` |
| `-1,234.56 € 🇪🇺 EUR` | `-••• € 🇪🇺 EUR` |
| `€1,234.56` o `1234,56 €` | `€•••` o `••• €` |
| `—` (nessun valore) | `—` |

`•••` è sempre lo stesso gruppo di tre punti — spariscono anche la **K** e la **M** di una cifra abbreviata — quindi
non rivela mai l'ordine di grandezza. Copre:

- **Dashboard**, **Broker** e i **pannelli di rischio** — i loro importi: le schede KPI, i Saldi di cassa,
  i tooltip dell'allocazione, le schede dei broker e la pagina di dettaglio del broker.
- **[Posizioni](../dashboard/positions/index.md)** e
  **[Analisi dei lotti FIFO](../dashboard/positions/lots.md)** — ogni importo tranne i
  prezzi per unità, nelle tabelle, nella modale di dettaglio del lotto e nei grafici, e le quantità possedute
  (la colonna **Qty** di Portafoglio, le quantità dei lotti). Un lotto parzialmente chiuso mostra la sua quota aperta, per
  esempio `••• (60%)`.
- **Transazioni** — l'importo in contanti di ogni transazione.
- **[Allocatore PAC](../tools/pac-allocator/result.md)** — ogni importo e
  quantità del risultato, e i limiti di acquisto di una route.

### 👀 Cosa resta visibile

I numeri che non indicano **quanto possiedi** restano leggibili, così puoi continuare a lavorare:

- la **valuta** di ogni importo nascosto, le **percentuali** (rendimenti, pesi, quote di allocazione,
  rendimento sul costo) e i **tassi di cambio**;
- i **prezzi per unità** — i prezzi di mercato, le colonne **Prezzo** e **Costo medio** di Posizioni, i
  prezzi dei lotti e le linee dei prezzi del grafico PMC / Prezzo di mercato;
- **conteggi, date e nomi**, e gli **eventi dell'asset** come un dividendo o uno split, che descrivono
  l'asset anziché il tuo portafoglio;
- le **quantità nell'elenco Transazioni** — una scelta deliberata, anche se una quantità moltiplicata
  per il prezzo pubblico lascia intuire la dimensione di un'operazione;
- i numeri dentro i **campi di modifica**, per esempio mentre aggiungi o modifichi una transazione: un campo che
  non riesci a leggere è un campo che non puoi modificare.

### 🌐 Dove viene conservata l'impostazione

La modalità privacy appartiene a **questo browser**, non al tuo account: riguarda lo schermo che qualcuno potrebbe
guardare.

- È disattivata finché non la attivi. La disconnessione o il cambio di account la lasciano com'è, e non ti segue
  su un altro browser o dispositivo.
- Le altre schede di LibreFolio già aperte in questo browser recepiscono la modifica quando le ricarichi.
- Se il browser blocca l'archiviazione del sito, la modalità privacy funziona comunque in questa scheda, ma potrebbe
  risultare di nuovo disattivata dopo un ricaricamento.

!!! warning "Cosa non copre la modalità privacy"

    - **[AI Export](../ai-export/index.md)** copia i dati reali negli appunti anche mentre
      la modalità privacy è attiva. Controlla il testo prima di condividerlo.
    - **Download e file esportati** contengono i dati reali.
    - Nasconde ciò che è **disegnato sullo schermo**. I dati raggiungono comunque il tuo browser, quindi non è
      una protezione contro chi può usare il tuo dispositivo o i suoi strumenti per sviluppatori.
    - Alcune cifre si possono comunque **dedurre**: il segno distingue un guadagno da una perdita e, quando possiedi
      una singola unità di un asset, il suo prezzo visibile è il suo valore.

---

## 🔗 Correlati

- 👤 **[Profilo](profile/index.md)** — Nome utente, email, avatar, password, eliminazione account
- ⚙️ **[Panoramica impostazioni](index.md)** — Riepilogo delle impostazioni generali
- ℹ️ **[Informazioni](about/index.md)** — Informazioni sulla versione, plugin e changelog
- 🛡️ **[Impostazioni globali](../../admin/settings/index.md)** — Opzioni amministratore e scheduler
- 🛠️ **[Componenti delle impostazioni](../../developer/frontend/components/features/settings/index.md)** — Come sono costruite questa scheda e la sua lista Primo utilizzo (per gli sviluppatori)
