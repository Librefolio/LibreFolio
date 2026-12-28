# 🧠 AI Export

AI Export copia i tuoi dati di LibreFolio come testo pronto da incollare, con una domanda mirata se la desideri, così puoi chiedere all'assistente AI che preferisci informazioni sul tuo portafoglio, su un broker, su un asset o su una coppia FX. LibreFolio stesso non contatta mai un servizio AI.

---

## 🎯 A cosa serve

- **Rivedere con cifre reali**: un broker, una posizione, una coppia FX e la tua esposizione ad essa.
- **Pianificare**: investimenti ricorrenti, un ribilanciamento o come le minusvalenze fiscali in scadenza potrebbero compensare le plusvalenze.
- **Gestire il rischio**: se proteggere il tuo portafoglio abbia senso ora e quale linea di gestione del rischio
  si adatta al mercato del momento.
- **Spiegare**: cosa ha determinato la tua performance, con fonti datate.
- **Conservare un'istantanea**: solo i fatti, pronti per la tua domanda.

Ciò che copi è contesto fattuale, non una consulenza di investimento.

---

## 🚀 Come aprirlo

Seleziona **AI Export** (:material-brain:) nella barra degli strumenti di una di queste pagine:

| Pagina | Cosa copre l'esportazione | Guida |
| :--- | :--- | :--- |
| **Dashboard** | Il tuo portafoglio, come lo mostra la Dashboard | [Portafoglio](portfolio.md) |
| Una pagina di dettaglio di un **Broker** | Solo quel broker | [Broker](broker.md) |
| Una pagina di dettaglio di un **Asset** | Quell'asset e, se lo possiedi, la tua posizione | [Asset](asset.md) |
| Una pagina di dettaglio **FX** | Quella coppia FX e la tua esposizione diretta ad essa | [FX](fx.md) |

L'esportazione è datata all'**ultimo giorno dell'intervallo di date della pagina**: sposta quella data per esportare un momento precedente.

---

## 🧭 Scegli cosa esportare

Il pannello si apre su una scelta pronta all'uso: cambia solo ciò che ti serve.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="dialog-dataset" alt="Pannello AI Export"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📤 Passo 1: scegli il tipo di esportazione

Sotto **Tipo di esportazione**:

- **Esporta dati** copia solo i fatti, da conservare come istantanea o per porre la tua domanda.
  Se li incolli da soli, l'AI si limita a confermare di averli ricevuti, nella lingua della tua interfaccia,
  elencando magari gli argomenti principali; poni una domanda nello stesso messaggio e risponde a quella
  domanda.
- **Richiedi analisi** aggiunge un compito mirato, regole per l'AI e come strutturare la risposta.

### 🗂️ Passo 2: scegli un dataset o un'analisi

Apri **Dataset o analisi**: ogni voce ha una descrizione di una riga. Ogni pagina offre un'esportazione
dati generale, uno storico di mercato dettagliato e da due a sei analisi, elencate nelle guide qui sopra.

### 🔍 Passo 3: imposta il livello di dettaglio

Scegli **Compatto**, **Standard** (predefinito) o **Completo**. Tutti e tre coprono gli stessi asset e lo
stesso periodo; differiscono per quanti punti conservano le tabelle dello storico e per quali indicatori
includono:

- **Compatto** raggruppa i prezzi in passi fino a 30 giorni (fino a 84 giorni per gli indicatori più lenti)
  e include solo i principali indicatori tecnici;
- **Standard** raggruppa i prezzi in passi fino a 14 giorni (28 per gli indicatori più lenti) e include
  tutti gli indicatori;
- **Completo** raggruppa i prezzi in passi fino a 7 giorni (14 per gli indicatori più lenti) e include tutti
  gli indicatori. Può essere molto lungo.

### 📅 Passo 4: imposta il periodo AI

Scegli **3M** (predefinito), **6M**, **1A** o **Personalizzato** (giorni, settimane, mesi o anni), con
termine alla data di esportazione. Se LibreFolio dispone di uno storico inferiore, l'esportazione viene
contrassegnata come parziale: non inventa mai prezzi né utilizza quelli futuri.

### ❓ Passo 5: poni la tua domanda (solo analisi)

Con **Richiedi analisi**, il campo **La tua domanda** è facoltativo. Poni la tua domanda ("perché il mio
portafoglio è calato a marzo?"), oppure aggiungi un contesto che l'AI dovrebbe conoscere: un budget mensile,
un'allocazione obiettivo, ciò che ti preoccupa. Il prompt dice all'AI che la tua domanda orienta e restringe
il suo compito, e che non può modificare le regole stabilite dal prompt. Lascialo vuoto e l'analisi risponde
alle proprie domande predefinite.

Il campo non è mostrato con **Esporta dati**: in quel caso, scrivi la tua domanda nella chat quando incolli.

### 📋 Passo 6: copia

Seleziona **Copia AI Export**. Durante **Preparazione dell'esportazione…**, una barra di avanzamento segue
tre passaggi: *Calcolo dei dati sul server…*, *Scrittura del testo…* e *Copia negli appunti…*. Un messaggio
conferma poi la copia con la dimensione stimata.

Il server prepara un'esportazione alla volta: se ne vengono chieste più di una insieme, la tua aspetta il suo
turno. Dopo circa 15 secondi il pannello dice che ci vuole più del solito; la pagina aspetta fino a 90 secondi.
Chiudere il pannello libera il tuo posto.

??? warning "📏 Prompt lungo — quando il testo è lungo"

    Il pannello mostra prima la **Dimensione finale del prompt** con un avviso. Scegli **Usa compatto** per un
    testo più breve (non mostrato con il livello Compatto), oppure **Copia comunque**: con le stesse
    impostazioni, l'esportazione copia poi senza chiedere per un po'.

??? note "📋 Copia il testo pronto — quando il browser non ha copiato"

    Se la finestra di LibreFolio non era attiva quando il testo è stato preparato, il browser rifiuta di
    copiarlo e un messaggio lo segnala. Seleziona **Copia il testo pronto** nel pannello: copia il testo
    già preparato, senza prepararlo di nuovo.

LibreFolio ricorda le tue ultime scelte su ogni pagina per alcuni minuti; la disconnessione le azzera.

### ⚠️ L'avviso di accettazione {: #acceptance-notice }

Alcune analisi chiedono all'AI suggerimenti finanziari: oggi, **Regime di mercato e gestione del rischio**
nella Dashboard. Prima che LibreFolio ne prepari una, un **Avviso** ti chiede di accettare. Indica che il
prompt chiederà all'AI che preferisci suggerimenti finanziari e le fornirà i dati del tuo portafoglio, che
LibreFolio non è un consulente finanziario e non può verificare ciò che l'AI suggerisce, e che usi il prompt
a tua discrezione.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="acceptance-notice" alt="Avviso di accettazione di AI Export"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Accetto, copia l'AI Export** prepara l'esportazione e la copia.
- **Annulla** (o Escape) non prepara nulla e lascia il pannello aperto.
- La tua accettazione non viene memorizzata: l'avviso ricompare a ogni pressione di **Copia AI Export**.
  Ciò che segue la stessa pressione mentre il pannello resta aperto (**Usa compatto**, **Copia comunque**,
  **Copia il testo pronto**) non richiede una nuova accettazione.

---

## 🤖 Incollalo nel tuo assistente AI

Copi testo semplice: un'intestazione breve (cosa è stato esportato, la data, il periodo, la valuta e il
livello di dettaglio) e i tuoi dati in tabelle compatte. **Richiedi analisi** aggiunge il compito e le
modalità di risposta attorno ai dati. Le istruzioni per l'AI sono in inglese, tranne i percorsi e le
etichette di LibreFolio a cui può rimandarti, scritti nella lingua della tua interfaccia; la risposta arriva
nella tua lingua. Ogni esportazione contiene la [nota legale](../settings/about/index.md#legal-notice) di
LibreFolio verso la fine, anch'essa in inglese e senza i suoi link. Segue solo una breve chiusura: con
**Esporta dati**, come rispondere; con **Richiedi analisi**, la riga che chiede all'AI di rispondere nella
lingua dell'interfaccia di LibreFolio e, nelle analisi con risposte brevi, la tua domanda subito prima di essa.

1. Apri una nuova chat in un assistente AI a cui affidi dati finanziari.
2. Incolla il testo e invialo. Con **Richiedi analisi**, il compito è già incluso; con
   **Esporta dati**, aggiungi la tua domanda allo stesso messaggio, oppure invia i dati da soli e chiedi
   una volta che l'AI ha confermato di averli.
3. Rispondi alle domande dell'AI: all'AI viene detto di chiedere solo ciò che cambia il risultato (un budget,
   un obiettivo, la tua situazione fiscale) e di non indovinarlo mai.

### 💬 Risposte brevi, poi domande di approfondimento {: #short-answers }

La maggior parte delle analisi richiede una risposta breve: le sei analisi della Dashboard e, su un broker,
**Performance del broker e driver di mercato** e **Strategie di compensazione delle minusvalenze**. Il
prompt chiede all'AI di:

- rispondere in apertura con da due a quattro frasi, poi spiegare il perché in prosa continua, attorno a ciò
  che determina la risposta anziché tabella per tabella;
- mantenere la risposta entro circa 700 parole al massimo (circa una pagina), con al massimo una tabella,
  solo per confrontare le opzioni;
- quando il compito richiede una decisione, enunciare la sua conclusione e nominare le due alternative più
  ragionevoli, una riga ciascuna;
- porti fino a tre domande, solo quelle la cui risposta cambierebbe la conclusione
  (**Piano di investimento ricorrente** e **Strategie di compensazione delle minusvalenze** possono porne
  fino a cinque);
- terminare con da tre a cinque domande di approfondimento che puoi porre in seguito, una riga ciascuna,
  scelte tra ciò che ha tralasciato; dopo una conclusione in merito a una decisione, una riga dice che è
  un'AI, non un consulente finanziario, e che la decisione è tua.

Per approfondire, poni una di quelle domande di approfondimento nella stessa chat. **Revisione del broker** e
le analisi su Asset e FX mantengono una risposta più lunga in sezioni fisse.

### 📌 Da sapere

- All'AI viene detto che hai già visto le cifre in LibreFolio: non deve ripeterle e deve citarne una soltanto
  come prova a sostegno di una conclusione.
- Con **Esporta dati** e le analisi che rispondono in sezioni fisse, quando i tuoi dati non bastano, all'AI
  viene chiesto di cercare anche sul web le notizie più recenti e di indicare quali conclusioni si basano su
  di esse. Le analisi con risposte brevi richiedono le ricerche web necessarie al loro compito: notizie
  datate, il livello di volatilità di un mercato, le regole fiscali del tuo Paese.
- Le analisi **Performance e driver di mercato**, **Strategie di protezione** e **Regime di mercato e
  gestione del rischio** richiedono un assistente in grado di cercare sul web; in caso contrario, all'AI
  viene chiesto di dichiararlo nella risposta anziché inventare fonti.
- Assistenti AI diversi possono giungere a conclusioni diverse dalla stessa esportazione. Le cifre sono di
  LibreFolio e restano le stesse; il ragionamento e le fonti trovate sono dell'assistente.
- Asset, broker, coppie FX e lotti compaiono come codici brevi (A1, B1, F1, L1) spiegati nel testo; all'AI
  viene chiesto di rispondere con i nomi reali.
- Un'analisi può suggerire un'ulteriore esportazione sotto **Dati aggiuntivi di LibreFolio**, indicando dove
  trovarla. Se l'AI la richiede, copia anche quell'esportazione e incollala nella stessa chat.
- Alcune analisi della Dashboard contengono una sezione **Calcolalo in LibreFolio**: dove trovare lo
  strumento di LibreFolio che trasforma il piano in ordini, o l'analisi da eseguire in seguito. Vedi la
  [guida al Portafoglio](portfolio.md#calculate-it-in-librefolio).

---

## 🔒 Privacy {: #privacy }

- LibreFolio non invia l'esportazione da nessuna parte: la scrive solo nei tuoi appunti.
- Il testo contiene le tue **cifre reali** e i nomi dei tuoi broker e asset, anche quando la modalità
  privacy è attiva.
- Ogni pagina esporta solo il proprio ambito:
    - **Dashboard**: i broker che possiedi con una quota superiore allo 0%, ciascuno alla tua quota,
      ristretti dal filtro broker;
    - **Broker**: solo quel broker, conteggiato per intero, come lo mostra la pagina del broker;
    - **Asset** e **FX**: i broker che possiedi con una quota superiore allo 0%, ciascuno alla tua quota; i
      broker solo condivisi con te sono esclusi.
- **Con un filtro broker** nella Dashboard, l'esportazione contiene solo i dati dei broker selezionati. Il
  prompt si apre comunque nominando ogni broker che possiedi, quelli inclusi e quelli esclusi, e dice all'AI
  che i suoi totali si riferiscono solo a quelli inclusi: il filtro restringe i dati, non nasconde un nome.
- Un assistente in grado di cercare sul web può cercare i nomi dei tuoi strumenti e dei tuoi broker, e la
  regione che deduce dalla tua valuta. Nelle analisi con risposte brevi, il prompt gli chiede di non inserire
  in quelle ricerche le tue quantità, i tuoi importi, la tua liquidità o i tuoi risultati, né alcun dettaglio
  di conto o personale, compresa la tua domanda.
- Rivedi il testo prima di incollarlo ovunque; un promemoria compare dopo ogni copia.

---

## 🛠️ Quando qualcosa va storto

- **AI Export è in grigio**: la pagina è ancora in caricamento oppure, nella Dashboard, non possiedi alcun
  broker con una quota superiore allo 0%.
- *Questa selezione non è applicabile ai dati attuali.*: scegli un'altra analisi.
  **Revisione della posizione** richiede una posizione nell'asset; **Impatto dell'esposizione FX** richiede
  liquidità o una posizione collegata alla coppia.
- *Questa esportazione leggerebbe troppi giorni di prezzi. Scegli un periodo più breve.*: accorcia il periodo
  AI (Passo 4).
- *Non possiedi alcun broker: questa selezione legge le tue posizioni e la tua liquidità, ma le posizioni e
  la liquidità nei broker condivisi con te non sono incluse.*: in una pagina Asset o FX, scegli
  un'esportazione che legge solo i dati di mercato, come lo storico di mercato.
- *L'export ha richiesto troppo tempo: altri export possono essere in corso. Riprova tra un minuto.*: la
  risposta non è arrivata in tempo. Se succede a ogni esportazione, forse un proxy davanti a LibreFolio chiude
  la connessione troppo presto: vedi [Il tuo proxy, passo per passo](../../admin/connection_proxy/per_proxy.md).
- Un messaggio che termina con *Aggiorna e riprova.*: ricarica la pagina.
- *L'accesso agli appunti non è disponibile. Controlla i permessi del browser.*: consenti l'accesso agli
  appunti per LibreFolio nel tuo browser.
- *Il testo è pronto, ma il browser non l'ha copiato…*: seleziona **Copia il testo pronto**.

---

## 🔗 Correlati

- 🛠️ **[Come funziona AI Export](../../developer/architecture/patterns/ai_export_snapshot.md)** — per gli sviluppatori
