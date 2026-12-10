# 💸 Transazioni

Le transazioni sono tutti i movimenti del tuo portafoglio: acquisti, vendite, dividendi, commissioni, trasferimenti e liquidità in entrata o in uscita. LibreFolio calcola da esse le tue posizioni, la performance e i costi, quindi un registro completo mantiene corretti tutti i valori.

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="list" alt="Elenco transazioni">
</div>

La pagina **Transazioni** elenca le transazioni di tutti i broker a cui hai accesso, dalla più recente alla più vecchia. Ogni broker mostra le proprie transazioni anche nella sua [scheda Transazioni](../brokers/import.md).

---

## 🔎 Trovare e aprire una transazione

- **Ordina** — clicca l'intestazione di una colonna.
- **Filtra** — apri il filtro di una colonna (data, tipo, asset, broker, tag, descrizione…). Nel filtro data, digita una data solo in **Da** per vedere le transazioni da quel giorno in poi, oppure solo in **A** per quelle fino a quel giorno; i due estremi di un intervallo devono essere giorni diversi. I tuoi filtri vengono mantenuti nell'indirizzo della pagina, così un segnalibro riapre la stessa vista.
- **Apri** — fai doppio clic su una riga per vederla in sola lettura; la matita passa alla modifica.
- **Prezzo unitario** — una colonna accanto all'importo mostra il prezzo per unità implicito in un'operazione (l'importo diviso per la quantità, secondo la base di quotazione dell'asset); è in sola lettura e vuota per una riga priva di quantità e importo, e per le gambe di una coppia collegata. Nascondila dal menu delle colonne se non ti serve. L'editor bulk ha la stessa colonna.

Senza filtri né ordinamento, le due righe di una coppia collegata (un trasferimento o un cambio valuta) restano una accanto all'altra, e l'icona del collegamento salta alla riga partner.

---

## ➕ Aggiungere o importare transazioni

- **Aggiungi transazione** apre il [workspace bulk](bulk-workspace.md) su un modulo **Nuova transazione**: compilalo ([Modulo transazione](form.md)), clicca **Applica**, poi **Salva tutto**.
- **Importa** apre il workspace bulk con la **Procedura guidata di importazione**, che legge i file esportati dal tuo broker — vedi [Importa dal broker](import/index.md).

---

## ✏️ Modificare, clonare o eliminare transazioni

- **Una riga** — fai clic con il tasto destro, oppure usa le azioni della riga: **Visualizza**, **Modifica**, **Clona**, **Dividi coppia** o **Elimina**. Vedi solo le azioni che il tuo ruolo su quel broker consente.
- **Più righe** — selezionale, poi scegli **Modifica**, **Clona** o **Elimina** nella barra di selezione. **Modifica** ed **Elimina** escludono le righe dei broker in cui sei solo un visualizzatore.

Ognuna di queste apre il workspace bulk, e nulla cambia prima di **Salva tutto**. Modificare o eliminare un lato di una coppia collegata porta con sé il suo partner.

**Clona** mantiene la data originale: è così che registri di nuovo una riga storica, per esempio con un altro tipo. Clonare una transazione con spese collegate copia anche le spese, collegate alla copia; clonare una spesa da sola dà una copia libera, non collegata a niente, e la sua transazione non si clona. Se togli dal lotto la copia di una transazione, se ne vanno con lei le copie delle sue spese che non hai cambiato. Finché la copia e le sue spese sono tutte nuove, hanno lo stesso broker e lo stesso asset: correggi l'asset della copia, o di una sua spesa, e le altre la seguono, ognuna con la sua data.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="Workspace bulk con una riga di transazione clonata">
</div>

---

## 🔗 Collegare o scollegare una coppia {: #link-pairs }

Alcune operazioni consistono in due transazioni collegate — vedi [Transazioni abbinate](form.md#composite-transactions).

- **Collega** — seleziona due righe singole che vanno insieme e clicca **🔗 Promuovi coppia**. Due **Rettifiche** diventano un **Trasferimento asset**; un **Prelievo** e un **Deposito** diventano un **Cambio valuta** (stesso broker, due valute) oppure un **Giroconto** (due broker, stessa valuta e stesso importo). Se le righe hanno una descrizione diversa o tag diversi, scegli cosa mantenere; ogni riga mantiene la propria data. Una descrizione può contenere al massimo 500 caratteri: la finestra li conta e tiene **Conferma promozione** disabilitato finché la descrizione non rientra.
- **Scollega** — **Dividi coppia** su una riga collegata la riporta a due righe singole. Un **Trasferimento asset** diventa due **Rettifiche**: quella in entrata mantiene il proprio costo, quella in uscita preleva le unità senza attribuire loro un valore: sul suo broker le unità escono solo per la quantità, e il loro costo conta come una perdita realizzata (vedi [Rettifiche in uscita](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments)).

Entrambe le operazioni chiedono conferma, poi salvano subito, senza passare dal workspace bulk.

---

## 🔁 Ricollegare gli eventi {: #relink-events }

Trova i dividendi, gli interessi e le rettifiche che hanno perso il loro evento e ricollegali: [Ricollegare gli eventi](relink-events.md).

---

## 🧰 Il workspace bulk {: #bulk-workspace }

Prepara molte modifiche in una griglia di righe bozza e salvale insieme: [Il workspace bulk](bulk-workspace.md).

---

## 🧭 Guide contestuali

La pagina Transazioni, il modulo **Aggiungi transazione**, il workspace bulk e la [Procedura guidata di importazione](import/how-to/index.md#guided-first-import) hanno ciascuno una breve guida. Una guida parte solo quando la sua schermata è pronta e non modifica mai una bozza né preme un pulsante al posto tuo; nel workspace bulk mostra un avviso alla volta, chiuso con **Ho capito**.

Puoi ripetere qualsiasi guida da [Impostazioni → Preferenze → Primo utilizzo e guide](../settings/preferences.md#onboarding-and-guides).

---

## 🔗 Correlati

* 📝 **[Modulo transazione](form.md)** — campi e tipi di transazione
* 📥 **[Importa dal broker](import/index.md)** — il flusso di importazione BRIM
* 📖 **[Tipi di transazione](../../financial-theory/instruments/transaction-types/index.md)** — la teoria finanziaria dietro ogni tipo
