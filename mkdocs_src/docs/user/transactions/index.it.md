# 💸 Transazioni

Le transazioni rappresentano ogni movimento del tuo portafoglio: acquisti, vendite, dividendi, commissioni, trasferimenti e liquidità in entrata o in uscita.
LibreFolio calcola posizioni, performance e costi a partire da esse, quindi un registro completo mantiene corretti tutti i valori.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list"
         alt="La pagina Transazioni: Ricollega eventi, Importa e Aggiungi transazione sopra l'elenco, una riga per transazione con data, tipo, quantità, liquidità, prezzo unitario, collegamenti e asset, e le pagine in fondo">
</div>

La pagina **Transazioni** elenca le transazioni di tutti i broker a cui hai accesso, in ordine dalla più recente. Ogni broker le mostra anche nella propria [scheda Transazioni](../brokers/import.md).

---

## 🔎 Trovare e aprire una transazione

- **Ordina**: fai clic sull'intestazione di una colonna.
- **Filtra**: apri il filtro di una colonna (data, tipo, asset, broker, tag, descrizione…). I filtri vengono mantenuti
  nell'indirizzo della pagina, quindi un segnalibro riapre la stessa vista.
- **Apri**: fai doppio clic su una riga (su un telefono, tieni premuto e scegli **Visualizza**) per vederla in sola lettura; la matita
  passa alla modifica.

Nel filtro data, una data in **Dal** mostra solo le transazioni da quel giorno in poi, e una data in **Al** solo quelle
fino a quel giorno. I due estremi di un intervallo devono essere giorni diversi.

La colonna **Prezzo unitario**, accanto all'importo, mostra il prezzo per unità implicito in un'operazione: l'importo diviso per la
quantità, secondo la base di quotazione dell'asset. È in sola lettura e vuota per i lati di una coppia collegata o per una riga priva di
quantità e importo.

Senza filtri o ordinamento, le due righe di una coppia collegata (un trasferimento o un cambio valuta) restano l'una accanto all'altra,
e l'icona di collegamento salta alla riga associata.

---

## ➕ Aggiungere o importare transazioni

- **Aggiungi transazione** apre il [workspace bulk](bulk-workspace.md) su un modulo **Nuova transazione**: compilalo
  ([Modulo transazione](form.md)), fai clic su **Applica**, poi su **Salva tutto**.
- **Importa** apre il workspace bulk con la **Procedura guidata di importazione**, che legge i file esportati dal tuo broker.

<div class="lf-screenshot-carousel" data-carousel="transactions-add" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title="Acquisto"
         alt="Il modulo Nuova transazione per un Acquisto">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="transactions" data-name="form-modal-dividend" data-title="Dividendo"
         alt="Il modulo Nuova transazione per un Dividendo">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="transactions" data-name="form-modal-transfer" data-title="Trasferimento asset"
         alt="Il modulo Nuova transazione per un Trasferimento asset">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-step1" data-title="Importa"
         alt="Importa transazioni al passaggio Caricamento: l'area di rilascio per i report del broker e Avanti: Seleziona file">
</div>

→ **[Modulo transazione](form.md)** · **[Importazione dal broker](import/index.md)**

---

## ✏️ Modificare, clonare o eliminare transazioni

- **Una riga**: fai clic con il pulsante destro su di essa (su un telefono, tieni premuto), oppure usa le azioni della riga: **Visualizza**, **Modifica**, **Clona**,
  **Scollega coppia** o **Elimina**. Lo stesso menu apre la guida del tipo di transazione, seleziona la riga e copia
  la cella o la riga.
- **Più righe**: selezionale, poi scegli **Modifica**, **Clona** o **Elimina** nella barra di selezione sopra la tabella.
  Quando scorri verso il basso, la barra si sposta in fondo, sopra le pagine.

Vedi solo le azioni consentite dal tuo ruolo su quel broker. Ogni azione indica su quante righe interviene: **Modifica** ed
**Elimina** escludono le righe dei broker in cui sei solo un Visualizzatore.

Ognuna di queste azioni apre il workspace bulk e nulla cambia prima di **Salva tutto**. Modificare o eliminare un lato di una
coppia collegata coinvolge anche l'altro. Eliminare una transazione con spese collegate chiede prima cosa farne:
vedi [Spese collegate](#linked-charges).

**Clona** mantiene la data originale: è il modo per registrare di nuovo una riga storica, ad esempio con un altro tipo. Clonare una
transazione copia anche le sue spese collegate ([Clona](linked-charges/list.md#clone)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="Workspace bulk con una riga di transazione clonata">
</div>

### 📋 Copiare righe

Seleziona le righe e apri **Copia** nella barra di selezione: **Copia N righe** o **Copia N righe con intestazione**. Copia ogni
riga selezionata, anche quelle in altre pagine, come testo per un foglio di calcolo, con i valori così come li mostra lo schermo, tranne
i numeri: la tabella li mostra corti (gli importi con i decimali della loro valuta, gli altri numeri con 2, e le
prime 2 cifre significative di un numero più piccolo: 0,026 per 0,02600996), e **Copia** copia ogni cifra.

Su un telefono **Copia** è nella barra in fondo, e anche il menu di una riga selezionata la offre.

---

## 🔗 Collegare o scollegare una coppia {: #link-pairs }

Alcune operazioni consistono in due transazioni collegate: vedi [Transazioni abbinate](form.md#composite-transactions). Entrambe le azioni
chiedono conferma, poi salvano subito, senza il workspace bulk.

- **Collega**: seleziona due righe singole che vanno insieme e fai clic su **🔗 Promuovi coppia**. Due **Rettifiche** diventano un
  **Trasferimento asset** (stesso asset, due broker, quantità opposte); un **Prelievo** e un **Deposito** diventano un **Cambio valuta** (stesso broker, due valute)
  oppure un **Giroconto** (due broker, stessa valuta e stesso importo).
- **Scollega**: **Scollega coppia** su una riga collegata la riporta a due righe singole.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="promote-merge-modal" alt="La finestra di dialogo Promuovi a Giroconto: le descrizioni delle due righe affiancate, il testo combinato sotto con il conteggio su 500 e i pulsanti Tutto a sinistra, Combina e Tutto a destra" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Dove le due righe differiscono, la finestra di dialogo chiede cosa mantenere; ogni riga mantiene la propria data. **Conferma promozione** attende
che la descrizione rientri in 500 caratteri.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="action-modal" alt="La finestra di dialogo Scollegare questa coppia?: la coppia Trasferimento asset prima, e le due Rettifiche in cui si trasforma dopo, con le loro date, quantità, broker, tag e descrizioni" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le due metà di un **Trasferimento asset** diviso non hanno lo stesso peso. La **Rettifica** ricevente mantiene il proprio costo; quella
mittente preleva le unità senza un valore, quindi il loro costo viene conteggiato come minusvalenza realizzata sul suo broker (vedi
[Rettifiche in uscita](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments)).

---

## 📎 Spese collegate {: #linked-charges }

Una **Commissione** o un'**Imposta** può essere collegata alla transazione per cui è stata pagata. Nell'elenco le spese di una transazione sono raggruppate sotto
di essa, dietro il badge **N spese**; la barra di selezione li collega, scollega ed elimina.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open"
         alt="L'elenco Transazioni con le spese di un Acquisto aperte sotto: il badge 2 spese dopo il tipo e, sotto, la Commissione e l'Imposta, ciascuna contrassegnata con ↳">
</div>

→ **[Spese collegate](linked-charges/index.md)** · i gesti dell'elenco: **[Nell'elenco e nel workspace bulk](linked-charges/list.md)**

---

## 🔁 Ricollegare eventi {: #relink-events }

Trova i dividendi, i pagamenti di interessi e le rettifiche che hanno perso il proprio evento e ricollegali.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="relink-events-modal"
         alt="La finestra Ricollega eventi con i suoi tre gruppi, Con un evento, Senza un evento e Più eventi: ogni riga contiene la transazione, la sua data e il movimento, l'evento trovato e l'azione">
</div>

→ **[Ricollega eventi](relink-events.md)**

---

## 🧰 Il workspace bulk {: #bulk-workspace }

Prepara molte modifiche in una griglia di righe in bozza e salvale insieme.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-todo-banner"
         alt="Workspace bulk con il banner ambra dei campi da verificare aperto, una voce per riga con il relativo motivo, sopra le righe importate">
</div>

→ **[Il workspace bulk](bulk-workspace.md)**

---

## 🧭 Guide contestuali

La pagina Transazioni, il modulo **Aggiungi transazione**, il workspace bulk e la
[Procedura guidata di importazione](import/how-to/index.md#guided-first-import) hanno tutte una breve guida. Una guida si avvia solo quando la sua schermata è
pronta e non modifica mai una bozza né preme un pulsante al posto tuo. Nel workspace bulk mostra un avviso alla volta, da chiudere
con **Capito**.

Puoi ripetere qualsiasi guida da [Impostazioni → Preferenze → Primo utilizzo e guide](../settings/preferences.md#onboarding-and-guides).

---

## 🔗 Correlati

* 📝 **[Modulo transazione](form.md)** — campi e tipi di transazione
* 📥 **[Importazione dal broker](import/index.md)** — il flusso di importazione BRIM
* 📖 **[Tipi di transazione](../../financial-theory/instruments/transaction-types/index.md)** — la teoria finanziaria alla base di ciascun tipo
