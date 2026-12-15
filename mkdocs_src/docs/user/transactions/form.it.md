# 📝 Modulo transazione

Il modulo transazione aggiunge o modifica una transazione — o una coppia collegata — nel [workspace bulk](index.md#bulk-workspace). Mostra inoltre una transazione in sola lettura quando fai doppio clic su di essa in un elenco. Compaiono solo i campi necessari al tipo scelto.

<div class="lf-screenshot-carousel" data-carousel="transactions" data-carousel-interval="3000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title='<img src="/LibreFolio/static/icons/transactions/buy.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> ACQUISTO' alt="Acquisto">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-sell" data-title='<img src="/LibreFolio/static/icons/transactions/sell.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> VENDITA' alt="Vendita">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-dividend" data-title='<img src="/LibreFolio/static/icons/transactions/dividend.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DIVIDENDO' alt="Dividendo">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-interest" data-title='<img src="/LibreFolio/static/icons/transactions/interest.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> INTERESSE' alt="Interesse">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-deposit" data-title='<img src="/LibreFolio/static/icons/transactions/deposit.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DEPOSITO' alt="Deposito">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-withdrawal" data-title='<img src="/LibreFolio/static/icons/transactions/withdrawal.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> PRELIEVO' alt="Prelievo">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fee" data-title='<img src="/LibreFolio/static/icons/transactions/fee.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> COMMISSIONE' alt="Commissione">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-tax" data-title='<img src="/LibreFolio/static/icons/transactions/tax.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> IMPOSTA' alt="Imposta">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-adjustment" data-title='<img src="/LibreFolio/static/icons/transactions/adjustment.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> RETTIFICA' alt="Rettifica">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TRASFERIMENTO' alt="Trasferimento asset">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fxconversion" data-title='<img src="/LibreFolio/static/icons/transactions/fx-conversion.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> CONVERSIONE FX' alt="Conversione FX">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-cash-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/cash-transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> GIROCONTO' alt="Giroconto">
</div>

---

## ✍️ Compila il modulo

1. Scegli il **Tipo**, poi il **Broker** se non è già impostato.
2. Compila la sezione **Obbligatori**: la **Data**, l'**Asset** e la sua quantità quando il tipo ne prevede una, e l'importo in denaro.
3. Apri **Opzionali** per i **Tag**, una **Descrizione** o, per dividendi, interessi e rettifiche, un **Evento collegato**.
4. Fai clic su **Applica** per inserire la riga nel workspace; **Salva tutto** nel workspace la salva.

Alcune regole rendono l'inserimento rapido:

- **Gli importi sono totali** — l'importo che salvi è il totale pagato o ricevuto, mai il prezzo per azione (*Importo totale (non per azione)*). In un acquisto o in una vendita puoi digitare invece il prezzo unitario: vedi [Totale o prezzo unitario](#unit-price).
- **Digita numeri positivi** — il modulo aggiunge il segno meno dove escono denaro o unità: il pagamento di un acquisto, le unità di una vendita, un prelievo, una commissione, un'imposta. Solo la quantità di una **Rettifica** accetta un segno: positiva aggiunge unità, negativa le rimuove.
- **Controlli durante la compilazione** — una volta compilati i campi obbligatori, il modulo verifica l'inserimento rispetto al tuo registro e alle altre righe del workspace ed elenca eventuali problemi in alto. Un valore che non riesce a leggere, o con il segno sbagliato, diventa rosso e **Applica** resta in attesa: vedi [Valida ora](#validate-now).
- **Broker o asset mancanti?** — **Crea nuovo** nell'elenco dei broker, o **Nuovo asset** nell'elenco degli asset, crea l'elemento senza uscire dal modulo.
- **Evento mancante?** — **+ Nuovo evento** nel campo **Evento collegato** crea l'evento dell'asset e lo collega. Se l'asset ha già un evento di quel tipo in quella data, la finestra mostra quello, che non viene mai sovrascritto: usalo, oppure modificalo se lo hai inserito manualmente ([Nuovo evento da una transazione](../assets/detail/events.md#new-event)).

??? info "📅 Date che il modulo rifiuta o mette in dubbio"

    - Una data che non riesce a leggere, o una nel futuro, resta sullo schermo in rosso; la data precedente non viene usata al suo posto.
    - Le date delle transazioni possono risalire fino all'anno 1 e arrivare fino a domani, ma il modulo stesso si ferma a oggi. Una data successiva a domani viene rifiutata con un messaggio come *Data: Non successiva al 2026-10-18*, quando oggi è il 17 ottobre 2026.
    - Una data precedente al 1900 è quasi sempre un errore di battitura: un banner ambra lo chiede e **Applica** resta in attesa finché non premi **Sì, la data è giusta**. Se cambi la data, lo chiede di nuovo; una volta confermata, la data viene salvata come qualsiasi altra.

<div id="cost-basis"></div>

??? info "💰 Costo di carico delle unità in entrata — per Rettifiche e Trasferimenti asset"

    Quando una **Rettifica** aggiunge unità, o sul lato ricevente di un **Trasferimento asset**, il modulo chiede quanto costano quelle unità:

    - **Auto** — LibreFolio lo calcola come [prezzo medio di carico (PMC)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md); premi **⚡ Valida ora** per vederlo.
    - **Manuale** — lo digiti tu.

    Una **Rettifica** che rimuove unità non chiede alcun costo: non ha valore. Le unità vengono solo rimosse dalla quantità, e il loro costo viene conteggiato come minusvalenza realizzata. Per registrare una vendita, usa una **Vendita**.

    - **Auto** calcola la media presso il broker mittente di un trasferimento, o presso il broker della rettifica stessa. Se quel broker non detiene alcuna unità dell'asset in quel giorno, o solo unità il cui costo è sconosciuto, non c'è nulla da mediare: **Auto** viene rifiutato e non viene salvato nulla. Scegli invece **Manuale**.
    - **Manuale** non può restare vuoto né negativo: la riga viene segnalata e non viene salvato nulla finché non digiti 0 o più, o passi a **Auto**. Vale anche quando modifichi una transazione salvata: ha bisogno di un costo di carico.
    - **0** è il costo delle nuove azioni di uno split azionario. Le unità a 0 contano come gratuite, non come sconosciute: una successiva media **Auto** presso il loro broker le conta a 0.
    - **Una donazione**: digita 0, o quanto il donatore ha pagato per quelle unità. Il costo del donatore mantiene più vicini ai valori reali il prezzo medio di carico e la plusvalenza su cui potresti essere tassato.
    - Se manca un tasso di cambio, il link **Sincronizza tassi FX** lo recupera.

---

## 🧮 Totale o prezzo unitario {: #unit-price }

Su un **Acquisto** o una **Vendita**, e su qualsiasi altro tipo singolo che abbia sia una quantità sia un importo in denaro, **Totale** e **Prezzo unitario** accanto al campo dell'importo dicono come leggere il numero che hai digitato. Il modulo calcola l'altro sotto il campo; ciò che viene salvato è sempre il **totale**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-unit-price" alt="Il modulo di un Acquisto con quantità 12 e Prezzo unitario attivo: il campo dell'importo contiene 83,4 e la riga sotto dice = 1.000,80 in totale" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! example "Quando il totale del broker è diverso"

    Hai acquistato 12 azioni a 83,40: **Prezzo unitario** legge *= 1.000,80 in totale*. Il tuo broker ha effettivamente addebitato 1.000,90: premi **Totale** e digita *1.000,90*; sotto leggi *= 83,408333333333 per unità*. L'importo salvato è *1.000,90*.

- Passando da un pulsante all'altro, il numero che hai scritto resta e viene letto nell'altro modo.
- L'asset e la quantità devono essere compilati; senza di essi non viene calcolato nulla.
- Un'obbligazione quotata per 100 funziona nel modo in cui si legge la sua quotazione (*= 98,55 per 100 unità*): la quantità viene divisa per il *prezzo per N unità* dell'asset.
- Una transazione salvata si apre su **Totale**, con il prezzo unitario calcolato sotto; i pulsanti compaiono solo mentre puoi modificare.
- I tipi senza una quantità o un importo, i trasferimenti e i cambi non hanno pulsanti, e nemmeno la griglia del [workspace bulk](bulk-workspace.md).

??? info "🔢 Come il modulo calcola e arrotonda"

    Il modulo calcola subito, sulle cifre esatte che hai digitato, senza errori di arrotondamento dei numeri in virgola mobile. Gli importi mantengono 6 decimali e i prezzi unitari 12; in caso di parità si arrotonda alla cifra pari (*half-even*). Un valore troppo lungo viene segnalato in rosso. Il prezzo unitario è nella valuta dell'importo.

---

## ⚡ Valida ora {: #validate-now }

**⚡ Valida ora** è sempre cliccabile, anche su un modulo appena aperto, e funziona allo stesso modo per una transazione singola, una coppia di trasferimento e un cambio valuta. Esamina il modulo in due passaggi, prima che qualsiasi cosa lasci il tuo computer:

1. **Campi obbligatori** — la data, il broker, l'asset e la sua quantità quando il tipo ne prevede una, e l'importo in denaro. Per una coppia controlla anche l'altro lato: il broker ricevente e la seconda data, e per un cambio valuta entrambi gli importi ed entrambe le valute.
2. **Ciò che hai digitato** — una data che non può essere letta, una quantità o un importo che non è un numero valido o ha troppe cifre, un segno errato (come una quantità negativa in un acquisto), oppure la stessa valuta o lo stesso broker su entrambi i lati.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-validate-now" alt="Un nuovo modulo di transazione dopo Valida ora: la data illeggibile abc e la quantità 0 in rosso, e il contatore 2 campi da correggere accanto al pulsante" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Un valore **mancante** riceve un contorno rosso, uno **scritto male** è rosso sul campo, e il focus va al primo, contando dall'alto. Ogni segnalazione scompare non appena correggi il suo campo.

Finché il contatore non si azzera, non viene inviato nulla al server, *valido* non compare e **Applica** resta disabilitato. Poi la pressione successiva interroga il server, che mostra *valido* o i problemi che trova nel tuo registro e nelle altre righe del workspace.

---

## 📎 Spese collegate {: #linked-charges }

Una **Commissione** o un'**Imposta** può essere collegata alla transazione per cui è stata pagata. Il modulo di un Acquisto, una Vendita, un Dividendo, un Interesse, un Deposito, un Prelievo o un Premio elenca le sue spese in **Spese collegate**, con **+ Commissione** e **+ Imposta**; il modulo di una Commissione o di un'Imposta mostra **Collegamento**.

Come usare entrambi: [Spese collegate nel modulo](linked-charges/form.md).

---

## 🏷️ Tipi di transazione

La [guida alla teoria finanziaria](../../financial-theory/instruments/transaction-types/index.md) spiega in profondità ogni tipo.

### 🧾 Transazioni singole

| Tipo | Cosa registra | Teoria |
|------|-----------------|--------|
| ![](../../static/icons/transactions/buy.png){: width="24" style="vertical-align: middle;" } **Acquisto** | Unità di un asset acquistate e totale pagato | [📖 Leggi](../../financial-theory/instruments/transaction-types/buy-sell.md) |
| ![](../../static/icons/transactions/sell.png){: width="24" style="vertical-align: middle;" } **Vendita** | Unità di un asset vendute e totale ricevuto | [📖 Leggi](../../financial-theory/instruments/transaction-types/buy-sell.md) |
| ![](../../static/icons/transactions/dividend.png){: width="24" style="vertical-align: middle;" } **Dividendo** | Liquidità pagata da un asset che possiedi | [📖 Leggi](../../financial-theory/instruments/transaction-types/dividend-interest.md) |
| ![](../../static/icons/transactions/interest.png){: width="24" style="vertical-align: middle;" } **Interesse** | Interessi ricevuti, con o senza un asset | [📖 Leggi](../../financial-theory/instruments/transaction-types/dividend-interest.md) |
| ![](../../static/icons/transactions/deposit.png){: width="24" style="vertical-align: middle;" } **Deposito** | Liquidità che versi sul broker | [📖 Leggi](../../financial-theory/instruments/transaction-types/deposit-withdrawal.md) |
| ![](../../static/icons/transactions/withdrawal.png){: width="24" style="vertical-align: middle;" } **Prelievo** | Liquidità che prelevi dal broker | [📖 Leggi](../../financial-theory/instruments/transaction-types/deposit-withdrawal.md) |
| ![](../../static/icons/transactions/fee.png){: width="24" style="vertical-align: middle;" } **Commissione** | Una commissione o un altro costo, eventualmente associati a un asset | [📖 Leggi](../../financial-theory/instruments/transaction-types/fee.md) |
| ![](../../static/icons/transactions/tax.png){: width="24" style="vertical-align: middle;" } **Imposta** | Un'imposta pagata, facoltativamente collegata a un asset | [📖 Leggi](../../financial-theory/instruments/transaction-types/fee.md) |
| ![](../../static/icons/transactions/adjustment.png){: width="24" style="vertical-align: middle;" } **Rettifica** | Unità aggiunte o rimosse senza movimenti di liquidità: uno split, una donazione, una posizione aperta altrove | [📖 Leggi](../../financial-theory/instruments/transaction-types/adjustment.md) |
| ![](../../static/icons/transactions/reward.png){: width="24" style="vertical-align: middle;" } **Premio** | Unità ricevute in natura — staking, un airdrop, un'azione gratuita — con il loro valore nel giorno in cui sono arrivate, che conta come reddito. Il modulo suggerisce quel valore dalla storia dei prezzi dell'asset (la chiusura di quel giorno, per unità); cambialo se la piattaforma ne mostra un altro | [📖 Leggi](../../financial-theory/instruments/transaction-types/reward.md) |

### 🔗 Transazioni abbinate {: #composite-transactions }

Un'operazione abbinata viene registrata come due transazioni collegate, che il modulo mostra come una sola, con un lato **Da** e un lato **A**. Ogni lato ha la propria data, e la freccia **Inverti lati** inverte la direzione. In un cambio valuta le due date di solito coincidono: differiscono quando il broker accredita la nuova valuta in un altro giorno.

| Tipo | Cosa registra | Teoria |
|------|-----------------|--------|
| ![](../../static/icons/transactions/transfer.png){: width="24" style="vertical-align: middle;" } **Trasferimento asset** | Unità di un asset spostate tra due tuoi broker | [📖 Leggi](../../financial-theory/instruments/transaction-types/transfer.md) |
| ![](../../static/icons/transactions/cash-transfer.png){: width="24" style="vertical-align: middle;" } **Giroconto** | Liquidità spostata tra due tuoi broker, in un'unica valuta | [📖 Leggi](../../financial-theory/instruments/transaction-types/cash-transfer.md) |
| ![](../../static/icons/transactions/fx-conversion.png){: width="24" style="vertical-align: middle;" } **Cambio valuta** | Una valuta convertita in un'altra, all'interno di un unico broker | [📖 Leggi](../../financial-theory/instruments/transaction-types/fx-conversion.md) |

Un trasferimento richiede due broker diversi, un cambio richiede due valute diverse. Due righe singole possono anche essere collegate in una coppia in un secondo momento, e una coppia può essere separata di nuovo — vedi [Collega o scollega una coppia](index.md#link-pairs).

---

## 🔗 Voci correlate

- 📋 **[Transazioni](index.md)** — l'elenco, i filtri e il workspace bulk
- 📎 **[Spese collegate](linked-charges/index.md)** — cosa sono, nel modulo, nell'elenco e nel workspace
- 📥 **[Importa dal broker](import/index.md)** — salta l'inserimento manuale con un'importazione BRIM
