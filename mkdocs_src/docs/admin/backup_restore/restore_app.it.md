# 🖱️ Ripristino da Impostazioni › Amministrazione › Backup {: #restore-settings }

La scheda **Ripristina un archivio**, sotto **Backup dell'istanza**, rimette un backup al posto dei dati di ogni utente. Il server controlla prima l'archivio su una copia, ti mostra un report e non cambia nulla finché non confermi: se pensi che potresti voler recuperare i dati di oggi, [fai prima un backup](create_app.md#settings-backup).

---

## ♻️ Ripristina un archivio {: #restore-steps }

1. **Scegli l'archivio.** Fai clic su **Scegli un archivio…** e seleziona un `.zip` o un `.lfbk` protetto creato da LibreFolio, qui o altrove. Si apre la finestra **Ripristina un archivio** e i passaggi successivi proseguono al suo interno. Un `.zip` va al server subito, con una barra di avanzamento: **Interrompi l'invio** ferma il trasferimento e non viene conservato nulla.
2. **Digita la password**, per un backup protetto: la finestra la chiede prima di inviare qualsiasi cosa. Compila il campo **Password del backup** e fai clic su **Controlla il backup**. Una password errata risponde *Password sbagliata, oppure il file è stato modificato: riscrivi la password.*; l'archivio resta sul server e il tentativo successivo non lo invia di nuovo. **Annulla** scarta il file.
3. **Lascia che venga controllato.** Il server controlla l'archivio su una copia, come fa `backup restore --dry-run` ([Controlla un backup](check.md#check)), fase per fase. **Interrompi il controllo** lo scarta; un controllo ancora in corso viene scartato non appena termina.
4. **Leggi il report**, nella finestra **Cosa farebbe questo ripristino** ([di seguito](#what-the-report-says)). Chiudere la finestra, durante il controllo o dopo, conserva il controllo per dopo.
5. **Digita la parola.** La finestra mostra una parola reale, scelta a caso, da 6 a 10 lettere nella lingua dell'interfaccia: digitala a mano, poiché il campo rifiuta il testo incollato e trascinato. Per un archivio che non può essere ripristinato non compaiono né la parola né **Ripristina e riavvia**: solo il pulsante per scartarlo.
6. **Ripristina e riavvia.** LibreFolio si ferma subito, per tutti, e una finestra copre la pagina: **LibreFolio si sta riavviando**. Qualunque processo che supervisiona LibreFolio lo avvia di nuovo, e quell'avvio applica il ripristino ([L'avvio dopo un ripristino](next_start.md#next-start)).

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
- 🔑 **Verifica una password prima di ripristinare**: scegli un amministratore in **Amministratore del backup**, digita **La sua password** e fai clic su **Verifica**. La password viene confrontata solo con il backup: mai memorizzata, scritta nel log o restituita.
- 🚫 **Avvisi e blocchi**: gli avvisi lasciano proseguire il ripristino; un backup senza un amministratore attivo, o un ripristino che supererebbe il [limite di spazio](space.md#past-the-limit), lo vietano. Un tale controllo restituisce subito il suo spazio, e il report resta sullo schermo finché non lo chiudi.
- ⏰ **Per quanto tempo** viene conservato l'archivio caricato: 24 ore dopo il controllo.

Sotto il report: **Scarta questo archivio** scarta il controllo e la sua copia, nulla viene ripristinato. **Ci penso dopo** chiude la finestra e conserva il controllo: la scheda mostra *Un ripristino attende la tua decisione fino a …*, con **Riprendi**, che riapre lo stesso report, e **Scarta**, da qualsiasi scheda o dispositivo di un amministratore.

---

## 🏁 Com'è andata

Quando LibreFolio risponde di nuovo, la pagina mostra l'esito.

<div class="lf-screenshot-carousel" data-carousel="restore-outcome" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="restore-rolled-back" data-title="Il ripristino non è riuscito" alt="La finestra che copre la pagina dopo un ripristino annullato, con il motivo e il pulsante Torna al backup">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="restore-last-result" data-title="L'ultimo risultato sulla scheda del ripristino" alt="La scheda Ripristina un archivio con l'ultimo risultato: i dati sono come prima, con quando e perché">
</div>

| Esito | Cosa vedi | Cosa fare |
| --- | --- | --- |
| ✅ **Ha funzionato** | La pagina di accesso, senza messaggi: ogni sessione è terminata | Accedi con un amministratore del backup, con la password che aveva quando è stato creato il backup |
| ↩️ **Non è andato a buon fine** | **Il ripristino non è riuscito**, con il motivo. *I dati sono come prima: …* significa annullato; *LibreFolio si è riavviato, ma il ripristino non è stato applicato.* significa che un avvio lo ha lasciato in attesa | **Torna al backup**, poi [Cosa dice Impostazioni › Amministrazione › Backup](../backup_moving.md#restore-settings-problems) |
| ⏳ **Richiede molto tempo** | Dopo un minuto: *LibreFolio non è ancora tornato …* oppure, se non si è mai fermato, *LibreFolio non si è fermato …*, con **Torna al backup** | Avvia o riavvia LibreFolio tu stesso: il ripristino viene applicato a quell'avvio ([Cosa dice Impostazioni › Amministrazione › Backup](../backup_moving.md#restore-settings-problems)) |

??? info "🎟️ Come fa la pagina a conoscere l'esito"

    La pagina legge l'esito con un ticket monouso ricevuto dalla richiesta di riavvio, valido un'ora e conservato solo nella memoria della scheda: non serve alcuna sessione.

    Senza il ticket (pagina ricaricata, più di un'ora di attesa, riavvio dalla riga di comando) la pagina si basa sulla sua sessione. Senza `JWT_SECRET`, che disconnette tutti a ogni avvio ([Mantieni gli utenti connessi dopo un riavvio](../index.md#session-persistence)), va alla pagina di accesso qualunque sia l'esito; una volta entrato, **Impostazioni › Amministrazione › Backup** dice se il ripristino è andato a buon fine.

    **Torna al backup** passa dalla pagina di accesso se il riavvio ha terminato la tua sessione, o dalla pagina di blocco su un'istanza bloccata nel frattempo.

---

## ⏳ Un ripristino in attesa

Un ripristino confermato e non ancora applicato prende il posto di **Scegli un archivio…**: uno confermato dalla riga di comando, o qui quando LibreFolio non si è fermato o un avvio lo ha lasciato in attesa. La scheda dice **Un ripristino attende il prossimo avvio di LibreFolio**, con il backup, chi lo ha confermato (`cli` dalla riga di comando), quando e il motivo se un avvio lo ha lasciato in attesa.

| Pulsante | Cosa fa |
| --- | --- |
| **Riavvia ora e ripristina** | Ferma LibreFolio, come fa **Ripristina e riavvia**; la pagina lo attende allo stesso modo |
| **Annulla il ripristino** | Lo scarta con la sua copia controllata, come fa `backup pending --cancel`: i dati restano come sono |

Mentre un avvio applica il ripristino, la scheda dice *Un avvio di LibreFolio sta applicando il ripristino.*

---

## 💡 Da sapere {: #restore-app-notes }

- 👑 **Un controllo alla volta**, ovunque sia iniziato: qui, in un'altra scheda o sulla riga di comando (*Un altro archivio è in controllo: riprova quando finisce.*).
- 🔄 **Ricaricare la pagina continua a seguire** il controllo e il report, e qualsiasi altra scheda o dispositivo di un amministratore li riprende dalla scheda Backup. Dopo 24 ore la conferma risponde *Il controllo è troppo vecchio: controlla di nuovo l'archivio.*
- 📏 **Limiti di dimensione.** Se l'installazione limita la dimensione degli archivi, la scheda lo dice (*Archivi fino a 500 MB.*) e rifiuta un file più grande prima di inviare qualsiasi cosa: [Limiti di dimensione del ripristino](restore_limits.md#restore-upload-limit).
- 💽 **Spazio sul disco** per l'archivio, la sua copia durante il controllo e, per un backup protetto, l'archivio decifrato: quanto, in [Controlla un backup](check.md#compare). Sia l'archivio sia la sua copia decompressa contano ai fini del [limite di spazio](space.md#space-used) finché il ripristino non termina o viene abbandonato.
- 🔑 **La password** di un backup protetto va al server solo con la richiesta che avvia il controllo, che la prova subito: mai memorizzata, scritta nel log o restituita. Il campo si svuota non appena la invii.
- ❌ **Un rifiuto** dell'upload, del controllo o della conferma, o un server che non risponde, viene mostrato sulla scheda con il motivo. **Riprova** legge di nuovo lo stato del ripristino; per inviare di nuovo un archivio, **Scegli un archivio…** ([Il controllo rifiuta l'archivio](../backup_moving.md#check-refused)).
- 🖥️ **Nulla riavvia LibreFolio**, ad esempio un'installazione host avviata a mano: [avvia il server](../cli_tools/server.md#start-the-server) tu stesso una volta che si è fermato; la pagina lo attende ([Chi avvia di nuovo LibreFolio](next_start.md#supervisors)).

---

<nav class="lf-step-nav" markdown>
[← 2. Controlla un backup](check.md){ .lf-step-nav__prev }
[Cosa segue →](index.md#what-follows){ .lf-step-nav__next }
</nav>
