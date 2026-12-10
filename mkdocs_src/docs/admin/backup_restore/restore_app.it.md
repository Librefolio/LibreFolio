# 🖱️ Ripristino da Impostazioni › Amministrazione › Backup {: #restore-settings }

1. **Scegli l'archivio.** In **Impostazioni › Amministrazione › Backup**, sotto **Esegui il backup dell'istanza**, la scheda **Ripristina un archivio** ti ricorda che un ripristino sostituisce i dati di ogni utente: se potresti volerli indietro, [crea prima un backup](create_app.md#settings-backup). **Scegli un archivio…** → un `.zip` o un `.lfbk` protetto creato da LibreFolio, qui o altrove. Si apre la finestra **Ripristina un archivio** e i passaggi successivi proseguono lì: un `.zip` va subito sul server, con una barra di avanzamento: **Interrompi invio** lo ferma, nulla viene conservato.

    **Oppure prendi un backup conservato dal server**: **Ripristina** sulla sua riga nell'elenco dei [backup conservati sul server](kept.md#kept-backups), qui o in **File › Backup**, apre la finestra **Ripristina un backup**, senza ulteriore conferma: il server prende quel backup come archivio, senza download né caricamento, e i passaggi successivi, report incluso, avvengono in quella finestra. Chiudila, o scegli **Deciderò più tardi** nel report: la verifica resta in attesa sulla scheda **Ripristina un archivio**, con **Riprendi** e **Abbandona**. Un backup sigillato di un pannello di hosting si apre solo con la chiave privata dei suoi destinatari: non viene ripristinato qui.

2. **Digita la password**, per un backup protetto: la finestra la chiede prima di inviare qualsiasi cosa (*Un backup protetto: digita la password con cui è stato creato.*). Compila **Password del backup** e fai clic su **Verifica il backup**: l'archivio viene inviato e la password accompagna la richiesta che avvia la verifica, che la prova subito. Password errata → *Password errata, o il file è stato modificato: digita di nuovo la password.*; l'archivio resta sul server e il tentativo successivo non lo invia di nuovo. **Annulla** dimentica il file.
3. **Lascia che venga verificato.** Il server verifica l'archivio su una copia, come fa `backup restore --dry-run` ([Verificare un backup](check.md#check)): *Decifratura del backup* (solo protetto), *Verifica dell'archivio*, *Estrazione su una copia*, *Aggiornamento del database della copia*, *Verifica della copia*. Nulla cambia finché non confermi. **Interrompi la verifica** la abbandona (una verifica ancora in corso viene abbandonata non appena termina).
4. **Leggi il report**, nella finestra **Cosa farebbe questo ripristino**: chiuderla conserva la verifica per dopo, come fa **Deciderò più tardi**. Chiudere la finestra durante la verifica la conserva ugualmente: la verifica prosegue e **Riprendi** la segue di nuovo. Cosa dice: qui sotto.
5. **Digita la parola.** La finestra mostra una parola reale, scelta a caso, di 6-10 lettere nella lingua dell'interfaccia. Digitala a mano nel campo sottostante: il campo rifiuta testo incollato e trascinato. La parola protegge da un clic affrettato, non da un amministratore: l'API e la riga di comando ne fanno a meno. Per un archivio che non può essere ripristinato, non appaiono né la parola né **Ripristina e riavvia**: solo il pulsante che lo abbandona.
6. **Ripristina e riavvia.** Conferma il ripristino e arresta subito LibreFolio, per tutti. Una finestra copre la pagina, **LibreFolio si sta riavviando**: *Il suo avvio applica il ripristino. Questa pagina attende che torni.* LibreFolio non si riavvia da solo: lo fa ciò che lo supervisiona ([Chi riavvia LibreFolio](next_start.md#supervisors)), e quell'avvio applica il ripristino ([Cosa fa l'avvio successivo](next_start.md#next-start)).

## 📋 Cosa dice il report

- chi ha creato l'archivio, con quale versione di LibreFolio e quando;
- il database: alla versione di questo LibreFolio, o portato a essa sulla copia, con le migrazioni elencate e le correzioni applicate alla copia;
- i file e la loro dimensione, la dimensione del database e le tabelle le cui righe sono state modificate dall'aggiornamento; e una barra di ciò che contiene il backup: il database, i file caricati, i report del broker e gli altri file;
- se il backup contiene la chiave dell'istanza da cui proviene: in ogni caso, questo LibreFolio mantiene la propria;
- le chiavi salvate dei provider di dati: quante ricifrate con la chiave di questo LibreFolio (*2 chiavi salvate di provider di dati sono ricifrate con la chiave di questa istanza.*) e quante illeggibili, da inserire di nuovo dopo il ripristino (*1 chiave salvata di un provider di dati non può essere letta con la chiave di questa istanza: inseriscila di nuovo dopo il ripristino.*) ([Cosa comporta](index.md#what-follows));
- i totali del registro: uguali a quelli di quando è stato creato il backup, diversi sulle righe elencate ([come leggerli](../backup_moving.md#check-refused)), non registrati, registrati da un'altra versione del metodo o illeggibili;
- gli amministratori del backup, con *Dopo il ripristino accedi con uno di loro, con la password di allora; ogni sessione aperta ora termina.*
- *Gli inviti e i link inviati prima del ripristino saranno scaduti: inviali di nuovo se necessario.*
- ogni amministratore con l'immagine del suo account nel backup, e **Verifica una password prima di ripristinare**: scegline uno in **Amministratore del backup**, digita **La sua password** e fai clic su **Verifica**. Risposta: *Con questa password accederai dopo il ripristino.*, oppure *Non è la sua password.* La password viene confrontata solo con il backup: mai memorizzata, scritta nel log o restituita;
- gli avvisi, che consentono di proseguire, e i blocchi, che vietano il ripristino: un backup senza un amministratore attivo e un ripristino che supererebbe il [limite di spazio](space.md#space-used), con la dimensione a cui aumentarlo; una verifica di questo tipo restituisce subito il suo spazio e il report resta sullo schermo finché non lo chiudi;
- fino a quando viene conservato l'archivio caricato: 24 ore dopo la verifica.

Sotto il report: **Abbandona questo archivio** abbandona la verifica e la sua copia, nulla viene ripristinato. **Deciderò più tardi** chiude la finestra e conserva la verifica: la scheda **Ripristina un archivio** mostra *Un ripristino attende la tua decisione fino a …*, con **Riprendi**, che riapre lo stesso report, e **Abbandona**, da qualsiasi scheda o dispositivo di un amministratore.

## 🏁 Com'è andata

Quando LibreFolio risponde di nuovo, la pagina mostra l'esito:

| Esito | Cosa vedi | Cosa fare |
| --- | --- | --- |
| ✅ **Ha funzionato** | La pagina di accesso, senza messaggi: ogni sessione è terminata. Un ripristino riuscito non lascia righe sulla scheda | Accedi con un amministratore del backup, con la password che aveva quando il backup è stato creato: la prima pagina mostra i dati ripristinati |
| ↩️ **Non è andato a buon fine** | **Il ripristino non è andato a buon fine**, con il motivo. *I dati sono come prima: …* = ripristinato lo stato precedente, la scheda dice quando e perché. *LibreFolio è stato riavviato, ma il ripristino non è stato applicato.* = un avvio lo ha lasciato in attesa, per il motivo che segue | **Torna a Backup** torna alla scheda (dopo la pagina di accesso se il riavvio ha terminato la tua sessione, o alla pagina di blocco su un'istanza bloccata nel frattempo). Poi [Cosa dice Impostazioni › Amministrazione › Backup](../backup_moving.md#restore-settings-problems) |
| ⏳ **Sta richiedendo molto tempo** | Dopo un minuto senza il server: *LibreFolio non è ancora tornato. Se nulla lo riavvia da solo, avvialo tu: il ripristino viene applicato a quell'avvio.* Se LibreFolio non si arresta affatto, dopo un minuto: *LibreFolio non si è arrestato. Se non si riavvia da solo, riavvialo tu: il ripristino viene applicato a quell'avvio.*, con **Torna a Backup** | [Cosa dice Impostazioni › Amministrazione › Backup](../backup_moving.md#restore-settings-problems) |

La pagina legge l'esito con un ticket monouso ricevuto dalla richiesta di riavvio, valido un'ora e conservato solo nella memoria della scheda: non serve alcuna sessione. Senza il ticket (pagina ricaricata, più di un'ora di attesa, riavvio dalla riga di comando invece che da qui) la pagina si basa sulla sua sessione: senza `JWT_SECRET`, che disconnette tutti a ogni avvio ([Mantenere gli utenti connessi dopo un riavvio](../index.md#session-persistence)), va alla pagina di accesso qualunque sia l'esito, e **Impostazioni › Amministrazione › Backup** dice, una volta entrato, se il ripristino è andato a buon fine.

## ⏳ Un ripristino in attesa

Un ripristino confermato e non ancora applicato prende il posto di **Scegli un archivio…**: uno confermato dalla riga di comando, o qui quando LibreFolio non si è arrestato o un avvio lo ha lasciato in attesa. La scheda dice **Un ripristino attende il prossimo avvio di LibreFolio**, con il backup, chi lo ha confermato (`cli` dalla riga di comando) e quando, il motivo se un avvio lo ha lasciato in attesa, e *Riavviare arresta LibreFolio per tutti; il suo avvio successivo applica il ripristino e termina ogni sessione.*

| Pulsante | Cosa fa |
| --- | --- |
| **Riavvia ora e ripristina** | Arresta LibreFolio, come fa **Ripristina e riavvia**; la pagina lo attende allo stesso modo |
| **Annulla il ripristino** | Lo abbandona con la sua copia verificata, come fa `backup pending --cancel`: i dati restano come sono |

Mentre un avvio applica il ripristino, la scheda dice *Un avvio di LibreFolio sta applicando il ripristino.*

Buono a sapersi:

- 👑 Solo gli amministratori hanno la scheda. Un ripristino alla volta: viene verificato un archivio alla volta, ovunque sia iniziata la verifica, qui, in un'altra scheda o sulla riga di comando (*Un altro archivio è in fase di verifica: riprova quando termina.*).
- 📏 Se l'installazione limita la dimensione degli archivi (`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`, nessuno per impostazione predefinita), la scheda lo indica (*Archivi fino a 500 MB.*) e rifiuta un file più grande prima di inviare qualsiasi cosa: [Il limite di caricamento di un ripristino](restore_limits.md#restore-upload-limit).
- 💽 Il disco della directory dei dati ha bisogno di spazio per l'archivio, per la sua copia durante la verifica e, per un backup protetto, per l'archivio decifrato: quanto, in [Verificare un backup](check.md#check).
- 📦 Durante la verifica, l'archivio occupa sul server la sua dimensione, che la scheda indica durante il caricamento, più la sua versione estratta; entrambe contano ai fini del limite di spazio finché il ripristino non termina o viene abbandonato.
- 🔑 La password di un backup protetto va al server solo con la richiesta che avvia la verifica, che la prova subito: mai memorizzata, scritta nel log o restituita. Il campo si svuota non appena la invii.
- 🔄 Un ricaricamento della pagina continua a seguire la verifica e il report, e qualsiasi altra scheda o dispositivo di un amministratore la riprende dalla scheda Backup. L'archivio caricato viene conservato 24 ore: dopo, la conferma risponde *La verifica è troppo vecchia: verifica di nuovo l'archivio.*
- 🚪 Il ripristino termina ogni sessione, tutti accedono di nuovo con un account del backup e i link inviati prima smettono di funzionare: [Cosa fa l'avvio successivo](next_start.md#next-start).
- ❌ Un caricamento, una verifica o una conferma rifiutati, o un server che non risponde, vengono mostrati sulla scheda con il motivo. **Riprova** rilegge lo stato del ripristino; per inviare di nuovo un archivio, **Scegli un archivio…**. La verifica rifiuta gli stessi archivi della riga di comando: [La verifica rifiuta l'archivio](../backup_moving.md#check-refused).
- 🖥️ Se nulla riavvia LibreFolio, come un'installazione host avviata a mano, [avvia il server](../cli_tools/server.md#start-the-server) tu stesso una volta che si è arrestato: la pagina lo attende.
