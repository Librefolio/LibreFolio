# ✏️ Editor dati

L'editor dati ti permette di correggere e completare a mano i dati di un asset: i suoi prezzi giornalieri e i suoi eventi, come i dividendi. Usalo per correggere un prezzo errato fornito da un provider, aggiungere la cronologia di un asset che ne è privo, colmare una lacuna o registrare un evento che il provider ha omesso.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-editor" alt="Editor dati dell'asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛠️ Modifica prezzi ed eventi

1. In modalità **Prezzi**, clicca su **✏️ Modifica Prezzi ed Eventi** in alto a destra del grafico. L'editor si apre sotto il grafico, con una scheda **Prezzi** e una scheda **Eventi**.
2. Modifica ciò che ti serve:
    - **Aggiungi riga** aggiunge una riga su una data libera: cambia la data se necessario, poi inserisci i valori.
    - Clicca su una cella per modificarla.
    - **Elimina**, nel menu **⋮** di una riga, contrassegna la riga per l'eliminazione. **Ripristina**, nello stesso menu, ripristina una riga eliminata e scarta anche le modifiche di una riga modificata o nuova. Seleziona più righe per eliminarle insieme: la barra in cima alla tabella mostra **Elimina** con il numero di righe contrassegnate (una riga già contrassegnata non viene contata di nuovo).
    - **Importa CSV** carica molte righe in una volta ([sotto](#import-from-csv)).
    - **Esporta** apre una finestra in cui scegli il formato del file e scarica i prezzi dell'asset (nella scheda **Prezzi**) o i suoi eventi (nella scheda **Eventi**) come file di backup.
3. Clicca su **Salva (n)**, dove *n* conta le tue modifiche, oppure su **Annulla** per scartarle. Entrambi chiudono l'editor e riportano in primo piano gli altri pannelli; lo stesso fa ✕, senza salvare.

Finché non salvi, i prezzi nuovi e modificati compaiono sul grafico come una linea viola. Un prezzo salvato al di fuori delle date visualizzate amplia l'intervallo per includerlo.

---

## 💰 Scheda Prezzi

- **Chiusura** è obbligatoria e deve essere maggiore di 0; **Apertura**, **Massimo**, **Minimo** e **Volume** sono facoltativi, pari o superiori a 0, e la gomma in una cella ne cancella il valore. LibreFolio non conserva alcun prezzo negativo: una riga che ne contiene uno, cosa che può capitare solo con un file importato, non viene salvata e viene contata come scartata.
- I prezzi sono nella valuta dell'asset, mostrata accanto alle schede (*Prezzi in USD*).
- Le **righe obsolete** sono giorni privi di un prezzo proprio, riempiti con l'ultimo prezzo noto. Quando ce ne sono, compaiono un conteggio ⚠️ e un interruttore: attivalo per nasconderle.
- **Un prezzo rifiutato dal server viene indicato.** Se il server rifiuta alcuni dei tuoi prezzi, ad esempio una chiusura superiore al **Massimo** della riga o inferiore al suo **Minimo**, salva gli altri. Un avviso indica quindi fino a cinque date rifiutate, ciascuna con il suo motivo, e conta le restanti; resta visibile per 20 secondi, così puoi annotarle e reinserirle. Se rifiuta l'intero salvataggio, per esempio perché una data è successiva a domani, non viene salvato nulla: il messaggio ne spiega il motivo e l'editor resta aperto con le tue modifiche.

---

## 📅 Scheda Eventi

Ogni riga ha un **Tipo** (Dividendo, Interesse, Split, Rettifica prezzo o Scadenza), un **Importo** nella valuta dell'asset (per azione nel caso di un dividendo, il rapporto nel caso di uno split) e **Note** facoltative. Vedi [Eventi dell'asset](events.md) per sapere cosa fa ciascun tipo.

- **Gli eventi provenienti da un provider sono di sola lettura**: una modifica verrebbe sovrascritta alla sua sincronizzazione successiva. Puoi eliminarne uno, ma il provider lo riaggiunge alla sua sincronizzazione successiva; per rimuoverlo definitivamente, cambia le impostazioni del provider dell'asset.
- **Modificare uno dei tuoi eventi cambia quell'evento**, incluso il suo **Tipo**: non viene aggiunto un secondo evento. Una transazione collegata resta collegata e viene letta secondo il nuovo tipo: una **Rettifica** collegata a uno split, per esempio, non conta più come split una volta che l'evento è una Rettifica prezzo.
- **Le modifiche ai tuoi eventi vengono salvate tutte insieme, o per niente.** Eliminazioni, modifiche e nuove righe vanno in un unico passaggio, prima le eliminazioni. Se qualcosa viene rifiutato, nessuna modifica agli eventi viene memorizzata, eliminazioni comprese: *Salvataggio non riuscito: …* ti spiega il motivo, nella tua lingua, e le tue modifiche restano nell'editor perché tu possa correggerle. Le modifiche ai prezzi dello stesso salvataggio vengono comunque memorizzate, poiché i prezzi vengono salvati per primi.

Un salvataggio viene rifiutato, con un messaggio che indica l'evento responsabile, quando:

- **un evento è in una valuta diversa da quella dell'asset**: ciò deriva da una riga CSV, che conserva la valuta con cui è stata scritta ([sotto](#import-from-csv));
- **il nuovo Tipo di un evento è quello che un altro dei tuoi eventi ha in quella data**: scambiare i tipi di due eventi in un unico salvataggio funziona, e funziona anche eliminare quell'altro evento nello stesso salvataggio;
- **elimini un evento a cui è collegata una transazione**: il messaggio indica l'evento e quante transazioni lo utilizzano. Rimuovi prima il collegamento da quelle transazioni;
- **cambi il Tipo di uno split le cui rettifiche collegate non hanno un valore di acquisto**: senza lo split, quelle unità risulterebbero acquistate a un prezzo sconosciuto. Il messaggio conta quelle rettifiche, comprese quelle presso un broker che non puoi vedere; assegna loro prima un valore di acquisto, poi cambia il Tipo;
- **un Importo ha troppe cifre**: un evento conserva al massimo 12 cifre prima della virgola e 15 cifre significative, con tutti i decimali che queste consentono;
- **il rapporto di uno split non è maggiore di 0**: scrivi 2 per uno split 2 a 1, 0,5 per uno split inverso 1 a 2;
- **un Tipo non è uno dei cinque**: anche questo deriva da una riga CSV.

---

## 📥 Importa da CSV {: #import-from-csv }

**Importa CSV** apre una finestra in cui rilasci un file o ne incolli il testo, e ogni riga viene controllata prima che tu la importi. La prima riga deve indicare i nomi delle colonne, in qualsiasi ordine.

=== "Prezzi"

    ```text
    date;currency;close;open;high;low;volume
    2024-01-15;USD;145.50;144.00;146.20;143.80;1500000
    2024-01-16;USD;146.10;;;;
    ```

    `date`, `currency` e `close` sono obbligatori: scrivi la valuta dell'asset.

=== "Eventi"

    ```text
    date;currency;type;amount;notes
    2024-03-15;USD;DIVIDEND;1.25;Q1 payout
    2024-06-01;;SPLIT;2;2:1 split
    ```

    `date`, `type` e `amount` sono obbligatori. `type` è uno tra `DIVIDEND`, `INTEREST`, `SPLIT`, `PRICE_ADJUSTMENT` e `MATURITY_SETTLEMENT`: qualsiasi altro valore viene rifiutato al salvataggio.

    `value` è accettato al posto di `amount`, così un file di eventi esportato da LibreFolio (il backup offerto quando [cambi la valuta di un asset](../create-edit/edit.md)) si può reimportare, ignorando le altre sue colonne. Attenzione a due limiti:

    - **Un evento per data e tipo**: le righe che condividono sia la data sia il tipo vengono tutte escluse come duplicati; un dividendo e uno split nello stesso giorno si importano insieme.
    - **Righe contrassegnate `PROVIDER`**: quando l'asset ha un provider, vengono escluse e l'editor ti dice quante; sincronizza l'asset per caricarle. Quando l'asset non ha un provider, vengono aggiunte come tuoi eventi.

    In quel file, una nota che inizia con `=`, `+`, `-` o `@` ha un apostrofo davanti, così che un foglio di calcolo la mostri come testo invece di eseguirla come formula: l'importazione rimuove quell'apostrofo e la nota torna com'era.

- Le date sono in formato `YYYY-MM-DD` e i decimali possono usare `.` o `,`.
- Un numero con più di 15 cifre significative viene arrotondato a 15, e il contatore sotto la tabella dice quanti prima dell'importazione (*1 valore arrotondato a 15 cifre significative*).
- Le colonne sono separate da `;` o `,`; con `,`, scrivi i decimali con `.`.
- Le altre colonne vengono ignorate, quindi un file di prezzi esportato da LibreFolio si importa così com'è.
- La colonna `currency` non viene mai convertita. Su una riga di prezzo non viene nemmeno controllata: il prezzo viene memorizzato così com'è nella valuta dell'asset. Una riga di evento conserva la propria valuta, e una riga in una valuta diversa da quella dell'asset viene rifiutata al salvataggio; una riga con valuta vuota assume quella dell'asset. Quindi, prima di importare un backup risalente a prima di un cambio di valuta, converti i suoi importi e scrivi la nuova valuta dell'asset.
- Una riga di prezzo aggiorna il prezzo della sua data; una riga di evento aggiorna il tuo evento con la stessa data e lo stesso tipo. Una riga che corrisponde solo a un evento di un provider viene esclusa, poiché un'importazione non li modifica mai; le altre vengono aggiunte. Nulla viene memorizzato finché non clicchi su **Salva**.

---

## 🖱️ Salta alla data dal grafico

Con l'editor aperto, fai doppio clic su un punto del grafico (o, su un telefono, tieni premuto su quel punto) per saltare a quella data: alla scheda **Eventi** quando la data ha un evento, altrimenti a **Prezzi**.

---

## 🔗 Correlati

- 📈 **[Grafico interattivo](chart.md)** — Visualizzazione del grafico con indicatori di eventi
- 📅 **[Eventi dell'asset](events.md)** — Tipi di evento e loro fonti
- 📚 **[Eventi dell'asset (Teoria finanziaria)](../../../financial-theory/instruments/asset-events/index.md)** — Analisi dettagliata dell'impatto per ciascun tipo di evento
- 🔌 **[Provider](../providers/index.md)** — Recupero automatico dei prezzi
- 🛠️ **[Componenti dell'editor dei punti dati](../../../developer/frontend/components/core-ui/data-editor.md)** — Per gli sviluppatori: come l'editor controlla, unisce e salva le righe
