# 🧠 AI Export del broker

Esporta un broker, con le sue posizioni, liquidità, costi e lotti, per chiedere a un'AI una revisione, una spiegazione della sua performance o idee sulle tue minusvalenze fiscali. Le opzioni e le modalità di incollaggio sono nella [Panoramica di AI Export](index.md).

---

## 📍 Dove trovarlo

Nella pagina di dettaglio di un broker, seleziona **AI Export** nella barra degli strumenti, accanto a **Aggiorna**: funziona da qualsiasi scheda. Si apre inizialmente su **Revisione del broker**.

L'esportazione riguarda **solo quel broker**, nella valuta mostrata dalla pagina, con l'ultimo giorno dell'intervallo di date della pagina come data di esportazione. Puoi esportare qualsiasi broker che riesci ad aprire, incluso uno condiviso con te.

Il broker viene conteggiato **per intero**, come lo mostra la sua pagina: su un broker di cui sei comproprietario, gli importi, le posizioni e i lotti sono dell'intero broker, non della tua quota. Il tuo ruolo e la tua quota sono nei dati, e all'AI viene indicato di applicare la tua quota solo quando serve la tua parte. L'[Esportazione della dashboard](portfolio.md) conta invece la tua quota.

---

## 📤 Dati esportati

| Scelta | Cosa ottieni |
| :--- | :--- |
| **Panoramica e storico del broker** | Posizioni, liquidità, concentrazione, performance, flussi, costi, un riepilogo FIFO economico, un contesto di mercato compatto per asset e drawdown |
| **Storico degli asset del broker** | Prezzi dettagliati, rendimenti, indicatori, stati ed eventi per gli asset detenuti presso questo broker, con copertura |

---

## 🎯 Analisi

| Analisi | Cosa fa l'AI |
| :--- | :--- |
| **Revisione del broker** | Esamina posizioni, liquidità, concentrazione, performance, costi e il riepilogo FIFO economico, con contesto di mercato, in sezioni fisse |
| **Performance del broker e fattori di mercato** | Spiega cosa ha determinato il risultato del broker nel periodo, con notizie datate che verifica sul web per i movimenti che contano: usa un'AI che sappia cercare sul web |
| **Strategie di compensazione delle minusvalenze** | Mostra che cosa rappresentano i lotti FIFO di questo broker rispetto alle tue minusvalenze fiscali, chiede ciò di cui ha bisogno, poi confronta le strade possibili |

**Performance del broker e fattori di mercato** e **Strategie di compensazione delle minusvalenze** rispondono nel formato breve descritto nella [panoramica](index.md#short-answers): prima la risposta, in circa una pagina, poi alcune domande di approfondimento che vale la pena porre.

??? note "🧾 Strategie di compensazione delle minusvalenze — prima chiede, poi confronta"

    Le tue minusvalenze fiscali provengono da te, mai dai dati: una minusvalenza realizzata in
    LibreFolio potrebbe essere già stata utilizzata, potrebbe essere scaduta o potrebbe non
    contare ai fini fiscali. All'AI viene detto di non indovinare il tuo paese o il tuo regime
    fiscale dalla tua valuta, dai tuoi broker o dalla tua lingua.

    - **Senza le tue minusvalenze fiscali**, la prima risposta è breve: cosa mostrano i lotti di
      questo broker, una mappa delle posizioni che contano e fino a cinque domande: il tuo paese
      di residenza fiscale e il tuo regime fiscale; ogni minusvalenza ancora utilizzabile, con
      importo, scadenza e broker; cosa vuoi ottenere da esse; posizioni che non devono essere
      vendute; vendite già pianificate quest'anno.
    - **Con esse**, cerca sul web le norme del tuo paese che determinano la risposta, ciascuna
      con fonte e data, e confronta le strade possibili: lasciare scadere le minusvalenze,
      realizzare plusvalenze per utilizzarle, oppure realizzare minusvalenze di proposito quando
      è il tuo obiettivo.

    Questa esportazione riguarda solo questo broker: i tuoi lotti, plusvalenze e minusvalenze
    presso altri broker non sono inclusi. L'AI lo dichiara e chiede se le tue minusvalenze si
    trovano presso questo broker, poiché in molti regimi una minusvalenza può essere compensata
    con una plusvalenza solo presso lo stesso intermediario.

    **Qui i trasferimenti sembrano operazioni.** Un lotto proveniente da un altro broker si apre
    il giorno del trasferimento, e uno che è uscito viene chiuso al valore di quel giorno. L'AI ne
    è avvertita: quando i dati mostrano trasferimenti, segnala che alcune date di apertura e
    alcuni risultati realizzati potrebbero derivare da trasferimenti e ti chiede quali.

    I lotti FIFO sono il calcolo economico di LibreFolio, non la tua posizione fiscale legale:
    l'AI definisce una posizione come candidata, mai come deducibile, e ti invita a confermare le
    regole con il tuo broker o un consulente.

---

## 🔗 Correlati

- 🧠 **[Panoramica di AI Export](index.md)** — opzioni, incollaggio e privacy
- 🏦 **[Broker](../brokers/index.md)** — la pagina di dettaglio del broker e le sue schede
