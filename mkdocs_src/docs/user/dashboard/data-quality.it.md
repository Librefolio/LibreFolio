# 🌡️ Banner di qualità dei dati {: #data-quality-banner }

I tuoi numeri valgono quanto i prezzi e i tassi di cambio che ci stanno dietro. Quando uno di essi manca o è obsoleto alla
data finale, un banner sopra le schede KPI indica quali asset o coppie di valute sono interessati, e i suoi pulsanti risolvono ciò che si può
risolvere da qui.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Banner di qualità dei dati nella dashboard con link per singolo asset: due asset con prezzi obsoleti e una coppia con tassi di cambio mancanti" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💲 Prezzi {: #prices }

### 🕰️ Valorizzato all'ultimo acquisto o all'ultima vendita {: #latest-trade }

Un asset privo di un provider di prezzi (inserito a mano, come un progetto di crowdfunding immobiliare) è valorizzato al prezzo
del suo ultimo acquisto o della sua ultima vendita, a meno che tu non inserisca personalmente un prezzo più recente. È intenzionale: nessun avviso.

Un asset che ha un provider di prezzi ma che alla data finale non ha ancora un prezzo di mercato, a più di due settimane dal tuo
primo acquisto, viene nel frattempo valorizzato allo stesso modo, e il banner lo elenca: per esempio un'obbligazione acquistata
all'emissione, prima della sua prima quotazione.

### 🧾 Valorizzato al costo {: #valued-at-cost }

Una rettifica registra quanto sono costate le quote, mai un prezzo, e lo stesso vale per un trasferimento, con un'eccezione:

- **Un trasferimento verso un asset che non ha ancora nient'altro** — nessun prezzo di mercato, nessun acquisto o vendita, nessuna rettifica, nessuna
  uscita precedente. Il costo che gli hai attribuito vale come suo prezzo, una stima, finché un prezzo o uno scambio reale non lo sostituisce. Il suo valore
  varia con il tasso di cambio di ogni giorno, e il banner lo tratta come un asset valorizzato al suo ultimo acquisto o all'ultima vendita:
  con un provider di prezzi, viene elencato a partire da due settimane dopo l'arrivo del trasferimento.
- **Un asset quotato spostato tra i tuoi broker** mantiene il suo prezzo di mercato.
- **Un asset senza alcun prezzo** (nessun prezzo di mercato, nessun acquisto o vendita e nessun trasferimento di questo tipo, come uno ricevuto
  tramite una rettifica) è valorizzato a quanto ti è costato, quando tale costo è noto, senza plusvalenze o minusvalenze non realizzate. Per un asset
  manuale è intenzionale; con un provider di prezzi, il banner lo elenca come *valorizzato al costo* a partire da due settimane dopo
  che l'hai acquisito per la prima volta, finché non ottiene un prezzo.

### 🔄 Prezzi obsoleti {: #old-prices }

Un asset con un provider di prezzi il cui ultimo prezzo è **più vecchio di una settimana** alla data finale viene elencato. Fai clic su **Sincronizza
prezzi**: l'avviso scompare una volta che i prezzi sono aggiornati. Gli asset manuali non vengono mai segnalati in questo modo, poiché non
c'è nulla da sincronizzare.

---

## 💱 Tassi di cambio {: #rates }

### 🔄 Tassi obsoleti {: #old-rates }

Quando il portafoglio viene valorizzato alla data finale con un tasso il cui ultimo valore memorizzato è **più vecchio di una settimana**, una
riga elenca le coppie, con un unico pulsante **Sincronizza tassi** per tutte. Se il provider non ha ancora un tasso più recente, un avviso
lo segnala invece di un semplice esito positivo, ad esempio *Il provider non ha ancora tassi più recenti per USD → EUR: riprova più tardi*; la
riga scompare una volta che viene memorizzato un tasso più recente.

### 🕳️ Tassi mancanti {: #missing-rates }

Ogni transazione fino alla data finale viene convertita al tasso della propria data, e ciò che possiedi, inclusa la liquidità in un'altra
valuta, viene convertito al tasso di ogni giorno del periodo visualizzato. Quando una coppia con un provider non ha **alcun tasso** per alcune di
quelle date, il banner la elenca con l'intervallo delle date mancanti.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-sync-rates" alt="Il banner di qualità dei dati con il pulsante Sincronizza tassi sopra una riga che indica due coppie e l'intervallo delle loro date mancanti" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Un importo viene convertito con il tasso più recente alla sua data o precedente, per quanto vecchio. Le date mancanti si collocano quindi
*prima* del primo tasso memorizzato della coppia, spesso molto prima del periodo visualizzato: ogni transazione passata contribuisce a totali
quali il P&L totale e il valore di acquisto.

Fai clic su **Sincronizza tassi** per colmarle:

- LibreFolio scarica quell'intervallo con **una settimana in più su ciascun lato** (mai oltre oggi), qualunque periodo
  mostri la dashboard. La settimana extra copre i fine settimana e i giorni festivi: un giorno al bordo dell'intervallo assume il tasso del
  giorno lavorativo precedente.
- Terminato il download, la dashboard si aggiorna e un messaggio riporta il risultato per ciascuna coppia.
- Se le stesse coppie risultano ancora segnalate, il provider non ha tassi per quelle date, tipicamente perché precedono
  l'inizio della sua cronologia. Il messaggio lo indica: inserisci quei tassi a mano nell'[Editor dati](../fx/detail/data-editor.md)
  della coppia.

Le coppie con soli tassi manuali (senza provider) ricevono un avviso dedicato: il relativo pulsante **Vedi FX** apre la pagina della
prima coppia elencata, dove aggiungi i tassi tu stesso.

!!! tip "Compila in una volta sola l'intera cronologia di una coppia"

    Apri la [pagina FX](../fx/index.md), scegli l'intervallo **Tutto** e fai clic su [Sincronizza tutto](../fx/sync.md): LibreFolio scarica tutto ciò che i provider pubblicano per le tue coppie, fino a oggi. Una coppia che aggiungi con un provider lo fa da sola — vedi [Aggiungere una coppia di valute](../fx/add-pair.md).

---

## 🧾 Dati da correggere nelle tue transazioni {: #fix-transactions }

### ❓ Valore di acquisto mancante {: #missing-cost }

Un trasferimento o una rettifica hanno introdotto quote senza un costo di carico. LibreFolio non può sapere quanto siano costate quelle quote, quindi
le conta a zero nel tuo valore di acquisto e mostra il costo medio e il P&L latente di quella posizione come non disponibili
(`—`). Per correggerlo, individua quel trasferimento o quella rettifica tra le tue [transazioni](../transactions/index.md) e attribuisci il relativo
costo di carico.

### 🔤 Codici valuta che non sono codici ISO {: #non-iso-codes }

LibreFolio salva solo codici come `EUR`. Un importo espresso con un numero o un nome come `978` o `EURO` non può essere
convertito, e una riga che lo contiene non può essere salvata di nuovo dopo una modifica finché il suo codice non viene corretto. L'avviso indica
il valore e il codice che rappresenta (`978` è `EUR`) e non offre alcun tasso di cambio da aggiungere, poiché non servirebbe.

- Quando il valore è la tua valuta predefinita, l'avviso ti dice di sceglierla di nuovo in **Impostazioni › Preferenze**.
- Il tuo amministratore può elencare tutti questi valori con `./dev.py db currencies`
  ([Codici valuta che non sono codici ISO](../../admin/cli_tools/currency_codes.md#currency-codes)).

??? info "Dati da una versione precedente"

    Tali codici sono stati salvati così come digitati da una versione precedente di LibreFolio.

---

## ℹ️ Trasferimenti tra broker con quote diverse {: #different-shares }

Il banner li segnala senza chiederti di correggere nulla. Ciascun lato del trasferimento è conteggiato secondo la
[quota di proprietà](../brokers/sharing.md) del rispettivo broker, quindi ciò che esce da un broker e ciò che arriva all'altro differiscono, e LibreFolio
conta quella differenza come una plusvalenza o minusvalenza.

!!! example "Un trasferimento da un broker condiviso"

    Sposti 1.000 € da un broker che possiedi al 50 % a uno che possiedi al 100 %. Nei tuoi totali escono 500 € e arrivano
    1.000 €: la differenza di 500 € conta come plusvalenza.

---

## 🔗 Correlati

- 📊 **[Dashboard](index.md)** — la pagina in cui si trova il banner
- 💱 **[Sincronizzazione FX](../fx/sync.md)** — il download dei tassi di cambio
- 🤝 **[Condivisione broker](../brokers/sharing.md)** — le quote di proprietà
