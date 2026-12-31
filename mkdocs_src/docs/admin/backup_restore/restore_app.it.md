# 🖱️ Ripristino da Impostazioni › Amministrazione › Backup {: #restore-settings }

La scheda **Ripristina un archivio**, sotto **Backup dell'istanza**, rimette un backup al posto dei dati di ogni utente. Il server controlla prima l'archivio su una copia, ti mostra un report e non cambia nulla finché non confermi: se pensi che potresti voler recuperare i dati di oggi, [fai prima un backup](create_app.md#settings-backup).

---

## ♻️ Ripristina un archivio {: #restore-steps }

1. **Scegli l'archivio.** Fai clic su **Scegli un archivio…** e seleziona un `.zip` o un `.lfbk` protetto creato da LibreFolio, qui o altrove. Si apre la finestra **Ripristina un archivio** e i passaggi successivi proseguono al suo interno. Un `.zip` va al server subito, con una barra di avanzamento: **Interrompi l'invio** ferma il trasferimento e non viene conservato nulla.
2. **Digita la password**, per un backup protetto: la finestra la chiede prima di inviare qualsiasi cosa. Compila il campo **Password del backup** e fai clic su **Controlla il backup**. Una password errata risponde *Password sbagliata, oppure il file è stato modificato: riscrivi la password.*; l'archivio resta sul server e il tentativo successivo non lo invia di nuovo. **Annulla** scarta il file.
3. **Lascia che venga controllato.** Il server controlla l'archivio su una copia, come fa `backup restore --dry-run` ([Controlla un backup](check.md#check)), fase per fase. **Interrompi il controllo** lo scarta; un controllo ancora in corso viene scartato non appena termina.
4. **Leggi il report**, nella finestra **Cosa farebbe questo ripristino** ([di seguito](#what-the-report-says)). Chiudere la finestra, durante il controllo o dopo, conserva il controllo per dopo.
5. **Digita la parola.** La finestra mostra una parola reale, scelta a caso, da 6 a 10 lettere nella lingua dell'interfaccia: digitala a mano, poiché il campo rifiuta il testo incollato e trascinato. Sopra di essa, quando ci sono dati da proteggere, la finestra indica lo spazio massimo che il backup di sicurezza dell'avvio occupa. Per un archivio che non può essere ripristinato non compaiono né la parola né **Ripristina e riavvia**: solo il pulsante per scartarlo. Se la finestra elenca backup da eliminare, [spunta anche la casella](#allow-removing).
6. **Ripristina e riavvia.** Su un'istanza gestita una finestra chiede prima [chi è il proprietario](#restore-owner). LibreFolio si riavvia subito, per tutti, e una finestra copre la pagina: **LibreFolio si sta riavviando**. Quell'avvio fa il backup di sicurezza, poi applica il ripristino ([L'avvio dopo un ripristino](next_start.md#next-start)).

!!! tip "🗃️ Ripristina un backup che il server conserva"

    **Ripristina**, su una riga di [Backup sul server](kept.md#kept-backups) (qui o in **File › Backup**), apre la finestra **Ripristina un backup**: il server prende quel backup come archivio, senza download né upload, e i passaggi proseguono dalla password. Un backup sigillato di un pannello di hosting si apre solo con la chiave privata dei suoi destinatari: non viene ripristinato qui.

!!! info "🔤 Perché una parola da digitare"

    La parola protegge da un clic affrettato, non da un amministratore: l'API e la riga di comando ne fanno a meno.

---

## 📋 Cosa dice il report {: #what-the-report-says }

Il controllo viene eseguito su una copia e non cambia nulla: la finestra mostra cosa farebbe il ripristino, parte per parte.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-report" alt="La finestra Cosa farebbe questo ripristino: l'archivio, il database, i totali del ledger, gli amministratori del backup e la parola da digitare"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🏷️ **L'archivio**: chi l'ha creato, con quale versione di LibreFolio e quando.
- 🗄️ **Il database**: alla versione di questo LibreFolio, o portato a essa sulla copia, con le migrazioni elencate e le correzioni applicate alla copia.
- 📦 **La dimensione**: i file e la loro dimensione, la dimensione del database, le tabelle le cui righe sono state modificate dall'aggiornamento e una barra di ciò che contiene il backup.
- 🗝️ **Le chiavi**: se il backup porta con sé la chiave dell'istanza da cui proviene (in ogni caso, questo LibreFolio mantiene la propria) e quante chiavi salvate dei provider di dati vengono ri-cifrate o devono essere inserite di nuovo ([La chiave dell'istanza](instance_key.md#instance-key)).
- 🧮 **I totali del ledger**: gli stessi di quando è stato creato il backup, diversi sulle righe elencate ([come leggerli](../backup_moving.md#check-refused)), non registrati, registrati da un'altra versione del metodo o illeggibili.
- 👑 **Gli amministratori del backup**: dopo il ripristino accedi con uno di loro, con la password di allora; ogni sessione attualmente aperta termina, e gli inviti e i link inviati in precedenza scadono.
    - 🗝️ Su un'istanza gestita il proprietario fa eccezione: lo [scegli quando confermi](#restore-owner).
- 🔑 **Verifica una password prima di ripristinare**: scegli un amministratore in **Amministratore del backup**, digita **La sua password** e fai clic su **Verifica**. La password viene confrontata solo con il backup: mai memorizzata, scritta nel log o restituita. Su un'istanza gestita il report non ha questo riquadro: chi diventa il proprietario, e con quale password, si decide [quando confermi](#restore-owner).
    - 🪪 Un amministratore che entra solo con il [provider](../configuration_accounts/sso.md#sso) non ha una password da provare. Dopo il ripristino entra allo stesso modo, se questo LibreFolio usa lo stesso provider: altrimenti [crea un link sul server](../users/command_line/reset_link.md#reset-link).
- 🚫 **Avvisi e blocchi**: gli avvisi lasciano proseguire il ripristino; un backup senza un amministratore attivo, o un ripristino che supererebbe il [limite di spazio](space.md#past-the-limit), lo vietano. Un tale controllo restituisce subito il suo spazio, e il report resta sullo schermo finché non lo chiudi.
- ⏰ **Per quanto tempo** viene conservato l'archivio caricato: 24 ore dopo il controllo.

Sotto il report: **Scarta questo archivio** scarta il controllo e la sua copia, nulla viene ripristinato. **Ci penso dopo** chiude la finestra e conserva il controllo: la scheda mostra *Un ripristino attende la tua decisione fino a …*, con **Riprendi**, che riapre lo stesso report, e **Scarta**, da qualsiasi scheda o dispositivo di un amministratore.

### 🗝️ Il proprietario di un'istanza gestita {: #restore-owner }

Su un'istanza gestita, **Ripristina e riavvia** apre la finestra **Chi è il titolare di questa istanza?**. Scegli l'account del backup che diventa del proprietario, poi fai clic su **Conferma e ripristina**. L'account prende l'indirizzo email del proprietario; se uno lo ha già, è l'unica scelta.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-owner" alt="La finestra Chi è il titolare di questa istanza?: tre amministratori del backup con i loro indirizzi email, il primo scelto, il campo della sua password, il link Non ho questa password e la nota su che cosa farà il ripristino"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Nella finestra | Dopo il ripristino |
| --- | --- |
| Scrivi la sua password, quella che aveva nel backup | Il proprietario entra con quella. Un'email all'indirizzo del proprietario dice che è stato ripristinato un backup |
| Fai clic su **Non ho questa password** | La password di allora smette di funzionare: il proprietario ne sceglie una nuova dal link inviato al suo indirizzo |

- 👤 **Solo il proprietario attuale può scrivere la password.** Per ogni altro amministratore, e per un account che entra solo con il [provider](../configuration_accounts/sso.md#sso), il link è l'unico modo.
- ❌ **Una password sbagliata non conferma nulla**: scrivila di nuovo, oppure usa il link. Dopo dieci sbagliate in quindici minuti la finestra ti fa aspettare.
- 🪪 **I collegamenti dell'account al provider vengono tolti**, in entrambi i casi.
- ✉️ **Se il link non è arrivato**, chi ospita l'istanza [ne invia uno nuovo](../users/command_line/owner_link.md#owner-link).

### 🧹 Quando i backup possono essere eliminati {: #allow-removing }

Se al server può mancare lo spazio per il backup di sicurezza, un riquadro giallo sopra la parola elenca i backup conservati sul server che il ripristino può eliminare.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-allow" alt="La fine della finestra di ripristino: un riquadro giallo con due backup che possono essere eliminati, ognuno con la dimensione e il pulsante Scarica, la casella da spuntare e la parola da digitare"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. **Scarica** quelli che ti servono, dalla loro riga.
2. Spunta **Ho capito: i backup elencati possono essere cancellati**. **Ripristina e riavvia** richiede sia la spunta sia la parola.

Quando la finestra dice che lo spazio dovrebbe bastare, la spunta è facoltativa. Senza, non viene eliminato nessun backup e, se lo spazio non basta, il ripristino resta in attesa.

Il ripristino elimina solo quanti ne servono, prima quelli con il database danneggiato, poi dal più vecchio ([Quando il backup di sicurezza non ha spazio](next_start.md#safety-room)).

---

## 🏁 Com'è andata

Quando LibreFolio risponde di nuovo, la pagina mostra l'esito.

<div class="lf-screenshot-carousel" data-carousel="restore-outcome" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="restore-rolled-back" data-title="Il ripristino non è riuscito" alt="La finestra che copre la pagina dopo un ripristino annullato, con il motivo e il pulsante Torna al backup">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="restore-last-result" data-title="L'ultimo risultato sulla scheda del ripristino" alt="La scheda Ripristina un archivio con l'ultimo risultato: i dati sono come prima, con quando e perché">
</div>

| Esito | Cosa vedi | Cosa fare |
| --- | --- | --- |
| ✅ **Ha funzionato** | La pagina di accesso, senza messaggi: ogni sessione è terminata | Accedi con un amministratore del backup, con la password che aveva quando è stato creato il backup. Il proprietario di un'istanza gestita: [come hai scelto](#restore-owner) |
| ↩️ **Non è andato a buon fine** | **Il ripristino non è riuscito**, con il motivo. *I dati sono come prima: …* significa annullato, *… rimessi dal backup di sicurezza fatto prima del ripristino* quando i dati sono tornati da lì | **Torna al backup**, poi [Cosa dice Impostazioni › Amministrazione › Backup](../backup_moving.md#restore-settings-problems) |
| ⏳ **Attende ancora** | **Il ripristino aspetta ancora**, con *LibreFolio si è riavviato, ma il ripristino non è stato applicato.* e il motivo: quell'avvio lo ha lasciato in attesa | **Torna al backup**: la scheda dice che cosa serve ([Un ripristino in attesa](#a-restore-waiting)) |
| ⏳ **Richiede molto tempo** | Dopo un minuto: *LibreFolio non è ancora tornato …* oppure, se non si è mai fermato, *LibreFolio non si è fermato …*, con **Torna al backup** | Avvia o riavvia LibreFolio tu stesso: il ripristino viene applicato a quell'avvio ([Cosa dice Impostazioni › Amministrazione › Backup](../backup_moving.md#restore-settings-problems)) |

??? info "🎟️ Come fa la pagina a conoscere l'esito"

    La pagina legge l'esito con un ticket monouso ricevuto dalla richiesta di riavvio, valido un'ora e conservato solo nella memoria della scheda: non serve alcuna sessione.

    Senza il ticket (pagina ricaricata, più di un'ora di attesa, riavvio dalla riga di comando) la pagina si basa sulla sua sessione. Senza `JWT_SECRET`, che disconnette tutti a ogni avvio ([Mantieni gli utenti connessi dopo un riavvio](../index.md#session-persistence)), va alla pagina di accesso qualunque sia l'esito; una volta entrato, **Impostazioni › Amministrazione › Backup** dice se il ripristino è andato a buon fine.

    **Torna al backup** passa dalla pagina di accesso se il riavvio ha terminato la tua sessione, o dalla pagina di blocco su un'istanza bloccata nel frattempo.

---

## ⏳ Un ripristino in attesa {: #a-restore-waiting }

Un ripristino confermato e non ancora applicato prende il posto di **Scegli un archivio…**: uno confermato dalla riga di comando, o qui quando LibreFolio non si è fermato o un avvio lo ha lasciato in attesa. La scheda dice **Un ripristino attende il prossimo avvio di LibreFolio**, con il backup, chi lo ha confermato (`cli` dalla riga di comando), quando e il motivo se un avvio lo ha lasciato in attesa.

Attende al massimo 24 ore dalla conferma, e solo nello stesso container: dopo, oppure in un container ricreato nel frattempo, nessun avvio lo applica e i dati restano come sono ([L'avvio dopo un ripristino](next_start.md#next-start)).

| Pulsante | Cosa fa |
| --- | --- |
| **Riavvia ora e ripristina** | Riavvia LibreFolio, come fa **Ripristina e riavvia**; la pagina lo attende allo stesso modo |
| **Annulla il ripristino** | Lo scarta con la sua copia controllata, come fa `backup pending --cancel`: i dati restano come sono |

Mentre un avvio applica il ripristino, la scheda dice *Un avvio di LibreFolio sta applicando il ripristino.*

### 🧹 Quando non c'era spazio {: #restore-waiting-room }

Un avvio senza spazio per il [backup di sicurezza](next_start.md#safety-room) lascia il ripristino in attesa. La scheda dice allora che cosa serve adesso:

| La scheda | Cosa fare |
| --- | --- |
| Elenca i backup conservati che andrebbero eliminati, con una casella da spuntare | Scarica quelli che ti servono, spunta la casella, poi **Riavvia ora e ripristina**: resta spento finché non lo fai. Oppure libera in un altro modo lo spazio indicato |
| Elenca gli stessi backup, con il permesso già dato | **Riavvia ora e ripristina** |
| Indica lo spazio da liberare | Liberalo sul disco dei dati, poi riavvia |
| Dice che adesso c'è posto | **Riavvia ora e ripristina** |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-waiting" alt="La scheda Ripristina un archivio con un ripristino che attende spazio: un riquadro giallo con due backup che andrebbero eliminati, ognuno con la dimensione e il pulsante Scarica, la casella da spuntare e il pulsante di riavvio ancora spento"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💡 Da sapere {: #restore-app-notes }

- 👑 **Un controllo alla volta**, ovunque sia iniziato: qui, in un'altra scheda o sulla riga di comando (*Un altro archivio è in controllo: riprova quando finisce.*).
- 🔄 **Ricaricare la pagina continua a seguire** il controllo e il report, e qualsiasi altra scheda o dispositivo di un amministratore li riprende dalla scheda Backup. Dopo 24 ore la conferma risponde *Il controllo è troppo vecchio: controlla di nuovo l'archivio.*
- ⏻ **Un riavvio di LibreFolio scarta un controllo non ancora confermato**, con la sua copia: controlla di nuovo l'archivio. Un ripristino confermato conserva la sua copia fino al suo avvio.
- 📏 **Limiti di dimensione.** Se l'installazione limita la dimensione degli archivi, la scheda lo dice (*Archivi fino a 500 MB.*) e rifiuta un file più grande prima di inviare qualsiasi cosa: [Limiti di dimensione del ripristino](restore_limits.md#restore-upload-limit).
- 💽 **Spazio sul disco** della [cartella di lavoro](../filesystem.md#work-folder) per l'archivio, la sua copia durante il controllo e, per un backup protetto, l'archivio decifrato: quanto, in [Controlla un backup](check.md#compare). Un controllo che si ferma per mancanza di spazio dice quanto liberare lì. Il controllo blocca anche un ripristino il cui avvio non troverebbe spazio per il suo backup di sicurezza ([L'avvio dopo un ripristino](next_start.md#what-changes)).
- 🔑 **La password** di un backup protetto va al server solo con la richiesta che avvia il controllo, che la prova subito: mai memorizzata, scritta nel log o restituita. Il campo si svuota non appena la invii.
- ❌ **Un rifiuto** dell'upload, del controllo o della conferma, o un server che non risponde, viene mostrato sulla scheda con il motivo. **Riprova** legge di nuovo lo stato del ripristino; per inviare di nuovo un archivio, **Scegli un archivio…** ([Il controllo rifiuta l'archivio](../backup_moving.md#check-refused)).
- 🖥️ **Un server avviato direttamente con uvicorn** si limita a fermarsi: [avvia il server](../cli_tools/server.md#start-the-server) tu stesso una volta che si è fermato; la pagina lo attende ([Chi avvia di nuovo LibreFolio](next_start.md#supervisors)).

---

<nav class="lf-step-nav" markdown>
[← 2. Controlla un backup](check.md){ .lf-step-nav__prev }
[Cosa segue →](index.md#what-follows){ .lf-step-nav__next }
</nav>
