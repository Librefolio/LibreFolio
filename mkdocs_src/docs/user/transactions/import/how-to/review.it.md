# 📦 Passaggio 4: Revisione {: #review }

Ogni riga da importare in un'unica griglia — stato, data, tipo, titolo, broker, quantità, liquidità e tag,
più il file quando ne importi diversi.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-bulk-staging" alt="Griglia Rivedi e importa" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🗂️ Abbina ciascun titolo

Il pannello **Risolvi asset** sopra la griglia elenca i titoli dei tuoi file. Abbina ciascuno:

- Cerca **In questa importazione** e **Nell'archivio** (la tua libreria) da un unico campo. Le corrispondenze probabili
  vengono per prime, con un badge di affidabilità (da **Esatta** a **Bassa**); una corrispondenza unica è già selezionata.
- **Crea “…”** apre il modulo del nuovo asset, compilato con il nome e i codici del report.
- ✏️ **Ispeziona / modifica** apre l'asset scelto; **Unisci** compare quando due dei tuoi asset corrispondono.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution" alt="Pannello di risoluzione degli asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Se il codice del report differisce da quello dell'asset o del provider dei prezzi, LibreFolio chiede quale sia
quello principale. Il codice del provider, quello con i prezzi, è preselezionato; gli altri restano come
alternative. Una nota ambra su un nuovo asset, come una possibile scadenza, è solo un suggerimento.

## 🚦 Leggi i badge di stato

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-duplicate" alt="Badge di rilevamento dei duplicati" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Badge | Significato | Selezionato inizialmente? |
| :--- | :--- | :--- |
| **✓ Unico** | Non è salvato nulla di simile | ✅ |
| **ℹ Possibile duplicato** | Una transazione salvata ha lo stesso tipo, data, quantità e importo, ma un'altra descrizione | ✅ — controllala |
| **⚠ Probabile duplicato** | Una transazione salvata corrisponde, descrizione inclusa | ⬜ |
| **⧉ Duplicato nel lotto** | Copia esatta di un'altra riga di questa importazione, o del workspace bulk | ⬜ |
| **≈ Possibile duplicato nel lotto** | Lo stesso, con un'altra descrizione | ✅ — controllala |
| **✗ Non risolto** | Il suo titolo non è ancora abbinato | ✅ — abbinalo o deselezionalo |
| **⛔ Prima dell'apertura** | Datata prima della data di apertura del broker | Non può essere importata |
| **⏮ Già in LibreFolio** | Set di report: più vecchia della cronologia in possesso di LibreFolio; nascosta dietro un contatore | Non può essere importata |

Fai clic su un badge di duplicato per confrontare la riga con la sua gemella; un banner spiega perché le righe sono deselezionate. Una
conversione di valuta è un'unica riga, importata per intero.

Una commissione o un'imposta che il report lega a un'operazione, a un dividendo o a un interesse è una
[spesa collegata](../../form.md), mostrata come nella tabella Transazioni: **↳** prima del tipo e il chip
**N spese** dopo il tipo della riga a cui appartiene. Punta il tipo di una spesa, oppure toccalo, per vedere a quale riga
appartiene. Ogni spesa sta subito sotto la sua riga finché non ordini una colonna. I segni mostrano ciò che l'importazione
terrà: deseleziona una riga e le sue spese perdono il **↳**, perché arriveranno come righe a sé.

## ⛔ Righe precedenti alla data di apertura del broker {: #opening-date }

Le righe datate prima della data di apertura del broker non possono essere importate (il giorno di apertura stesso va bene). Se
la data è sbagliata, il banner offre **Imposta apertura a ‹data›** — la data della riga più vecchia — e
**Modifica data broker**; le righe vengono quindi ricontrollate.

## 📥 Importa le righe

**Importa N transazioni** si attiva una volta che almeno una riga è selezionata e ogni riga selezionata ha il proprio
titolo abbinato. Prima viene eseguito un ultimo controllo dei duplicati: i duplicati modificati tra i file ti riportano a
**Duplicati**, e una selezione modificata ti mantiene qui con un messaggio — controlla le selezioni e fai clic
di nuovo.

??? info "⚖️ Allinea con la banca — dopo la Revisione, solo per un set di report come Danske Bank"

    Per un set di report come [Danske Bank](../danske-bank/align-with-the-bank.md), LibreFolio
    confronta ciò che conterrà con i saldi e le posizioni della banca. Le schede mostrano ciascun punto —
    **Punto di partenza**, **Dopo la lacuna**, **Controllo di fine periodo** — sopra le correzioni proposte,
    tutte selezionate. Deseleziona quelle che non vuoi e fai clic su **Continua**; se il confronto non è riuscito, continua
    senza di esse.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Allinea con la banca: le schede Punto di partenza, Dopo la lacuna e Controllo di fine periodo sopra le correzioni proposte contrassegnate gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

## 💾 Salva nel workspace bulk {: #save }

Le righe arrivano nel workspace bulk non ancora salvate. Controllale o modificale, quindi fai clic su **Salva tutto**: attende
le righe elencate in rosso e chiede prima di salvare i valori elencati in ambra che non hai verificato (**Salva comunque**). Una riga la cui quantità ha più di 10 cifre decimali, il cui importo in liquidità
ha più di 6 cifre decimali, o il cui costo di carico per unità ha più di 12 cifre decimali, viene rifiutata in **Salva tutto**, con il
valore massimo nel messaggio (*Quantità: Al massimo 10 cifre decimali*): LibreFolio non arrotonda mai questi valori.
Le date delle transazioni possono risalire fino all'anno 1 e arrivare fino a domani. Una riga datata prima del 1900 è contrassegnata in ambra nella revisione (una nota sopra la tabella ne conta il numero) e il workspace bulk chiede una volta di confermarle, poiché una data del genere è di solito un errore di battitura; una volta confermata, viene salvata come qualsiasi altra. Una riga datata dopo domani viene rifiutata in **Salva tutto**, con l'ultimo giorno consentito nel messaggio (*Data: Non successiva al 2026-10-18* quando oggi è il 17 ottobre 2026).

Una riga che introduce unità — una **Rettifica** che aggiunge unità, o il lato ricevente di un
**Trasferimento asset** — mantiene in **Manuale** il costo scritto nel report, anche 0. Se il report
non ne fornisce alcuno, parte in **Auto** (💡 nella colonna **Sovrascrittura del costo di carico**): **Salva tutto** la salva
al [costo medio](../../form.md#cost-basis) delle unità già possedute, a meno che tu non la passi a
**Manuale**. Se non c'è nulla da mediare, la riga viene rifiutata: scegli **Manuale** e digita il suo
costo, 0 per un regalo.

Fanno eccezione le righe il cui costo mancante è segnalato dall'importatore: una posizione aggiunta da
**Allinea con la banca**, una nuova riga di una [scissione](../danske-bank/index.md#demergers) di Danske Bank, una
riga `ADJUSTMENT` di un file [CSV generico](../generic-csv.md) che aggiunge unità senza un costo. Sono elencate in rosso,
e il loro modulo si apre in **Manuale** con il costo vuoto: digitalo a mano, anche se è 0 — scegliere
**Auto** non le rimuove dall'elenco.

Un **Premio** per cui il file non dà un valore (lo staking di Bitvavo o CoinTracking, una riga `reward` di un CSV generico) è
elencato in rosso allo stesso modo: attende il valore di una unità nel giorno in cui è stato ricevuto. **Riempi dallo storico
prezzi**, nel banner blu sopra la griglia, li riempie tutti insieme con la chiusura dell'asset di quel giorno, nella valuta del
prezzo, e dice quanti ne ha riempiti, quanti non avevano un prezzo quel giorno e quanti appartengono a un asset senza prezzi
salvati. Questi restano in rosso da compilare; un valore già scritto non viene mai sostituito, e ogni valore riempito può
comunque essere modificato. Vedi [Premio](../../../../financial-theory/instruments/transaction-types/reward.md#the-value-on-receipt).

Quando le righe arrivano, e dopo **⚡ Convalida ora** o un **Salva tutto** rifiutato, la griglia passa alla
pagina della prima riga il cui [costo **Auto** è stato rifiutato](../../form.md#cost-basis), e la evidenzia:
la più vecchia per data, poiché correggerla può far passare le righe successive dello stesso asset presso quel broker.
Il controllo automatico eseguito durante la modifica non fa questo.

---

Torna a [Come importare le transazioni](index.md)
