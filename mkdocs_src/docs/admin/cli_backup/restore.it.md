# ♻️ Ripristinare un archivio {: #backup-restore }

**Dove: dove viene eseguito il server** — terminale del server, cartella di LibreFolio; con Docker [all'interno del container](docker.md#backup-docker). Il ripristino viene registrato per il percorso della directory dei dati: un server che trova la propria directory dei dati sotto un altro percorso non lo applica.

1. **Esegui il comando.**

    ```bash
    # Verifica l'archivio su una copia, poi riavvia LibreFolio per ripristinarlo
    pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
    ```

    Risultato: lo stesso controllo su una copia e lo stesso report di [Provare un ripristino su una copia](dry_run.md#backup-restore-dry-run); se l'archivio può essere ripristinato, la domanda:

    ```text
       Type "restore" to restore this archive now (LibreFolio, if it runs, restarts for everybody):
    ```

2. **Digita `restore`**, in minuscolo; gli spazi attorno non contano. Qualsiasi altra cosa, compresi `Restore` o una riga vuota, termina con `Nothing restored: the copy was removed.` e codice di uscita `1`. Quando i backup conservati sul server possono essere eliminati, il comando chiede prima [la parola `delete`](#restore-allow).

    Risultato: LibreFolio si riavvia e applica il ripristino, e il comando attende l'esito, al massimo cinque minuti.

    ```text
    ✅ The restore is confirmed: LibreFolio restarts now to apply it, and every session ends.
       … waiting for the server to stop
       … the server is starting again
    ✅ The restore was applied
       Sign in with an administrator of the backup.
    ```

3. **Accedi** con un amministratore del backup.

!!! warning "Tutti restano fermi per il tempo del riavvio"

    Dalla conferma alla fine del ripristino nessuno può usare LibreFolio, e ciò che è stato inserito dopo il backup viene sostituito. Scegli il momento prima di digitare `restore`, o prima di pianificare uno script con `--yes`.

---

## 🏁 Come va a finire {: #restore-outcomes }

L'ultimo messaggio dice com'è finito il ripristino, e il codice di uscita lo dice a uno script:

| Il comando dice | Codice di uscita | Cosa fare |
| --- | --- | --- |
| `✅ The restore was applied` | `0` | Accedi con un amministratore del backup |
| `⚠️ The restore was rolled back …`, con il motivo | `1` | I dati sono come prima: [i motivi](pending.md#backup-pending) |
| `⚠️ The restore cancelled itself …`, `(allowed_backups_not_enough)` | `1` | I backup che hai consentito di eliminare non bastavano, o uno non si è potuto eliminare: fai quello che dice il comando, poi ripristina di nuovo |
| `❌ The start that applied the restore did not complete, and nothing started LibreFolio again` | `1` | Avvia LibreFolio: quell'avvio rimette i dati di prima |
| `⚠️ The restore was cancelled meanwhile` | `1` | Niente: un amministratore l'ha annullato, e i dati restano come sono |
| `❌ Nothing restarted: the server does not see the checked copy (copy_missing)`, o `knows this data directory by another path (other_data_directory)` | `1` | Nulla si è riavviato. Esegui il comando dove gira il server, nello stesso container |
| `✅ The restore waits for the next start of the server, which is not running` | `0` | Avvia LibreFolio entro 24 ore |
| `⚠️ The server stopped and nothing started it again` | `6` | Avvia LibreFolio entro 24 ore |
| `⚠️ The server did not answer`, o `could not be asked to restart` | `6` | Riavvia l'intero server entro 24 ore |
| `⏳ A restore waits for the next start of the server`, con un motivo | `6` | L'avvio non ha potuto applicarlo: [perché attende](pending.md#backup-pending) |
| `⚠️ The hosting provider blocked this instance`, `(instance_blocked)` | `0` | Nulla si è riavviato: il ripristino attende finché l'istanza non viene sbloccata |
| `⏳ Not applied yet` o `⏳ Still being applied`, dopo cinque minuti | `6` | Seguilo con `backup pending` |

In uno script, `6` significa confermato ma non ancora applicato: non ripristinare di nuovo, guarda `backup pending --json`. Se LibreFolio è fermo o bloccato quando confermi, il codice è `0`.

Finché un avvio non lo applica, un ripristino non cambia nulla: la copia verificata attende nella [cartella di lavoro](../filesystem.md#work-folder), `jobs/stage-<id>/`, e `backup pending --cancel` lo annulla. Per riavviare l'intero server da te: `docker compose restart librefolio`, oppure fermalo e [avvialo di nuovo](../cli_tools/server.md#start-the-server).

!!! warning "Un riavvio che svuota la cartella di lavoro perde la copia"

    Un container ricreato (`docker compose down`, un `up -d` dopo un aggiornamento) o un riavvio con la cartella di lavoro in RAM rimuove la copia verificata: l'avvio lascia i dati come sono e registra il rollback con `stage_missing`. Esegui di nuovo `backup restore`.

??? info "Amministratori che entrano solo con il provider"

    Non hanno una password: dopo il ripristino entrano dal [provider](../configuration_accounts/sso.md#sso), se questo LibreFolio usa lo stesso del backup. Altrimenti crea un link per uno di loro sul server, con [`user reset-link`](../users/command_line/reset_link.md#reset-link).

??? info "Il proprietario di un'istanza gestita"

    La password di allora e i collegamenti al [provider](../configuration_accounts/sso.md#sso) dell'account del proprietario non valgono più. Il proprietario sceglie una password nuova dal link inviato all'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`. Se l'email non è partita, invia un link nuovo con [`user owner-link`](../users/command_line/owner_link.md#owner-link).

    Per tenere la password di allora, il proprietario ripristina [dall'app](../backup_restore/restore_app.md#restore-owner) e la scrive lì.

---

## ⚙️ Opzioni {: #restore-options }

### `--dry-run` {: #restore-dry-run }

Solo il controllo, e l'istanza resta com'è: [Provare un ripristino su una copia](dry_run.md#backup-restore-dry-run).

**Predefinito**: disattivato, il ripristino vero e proprio.

### `--yes`, `-y` {: #restore-yes }

Conferma senza chiedere, e LibreFolio si riavvia subito, anche in uno script. Senza un terminale, ad esempio in uno script, è obbligatorio: altrimenti `❌ No terminal to ask on: add --yes to confirm the restore. Nothing restored: the copy was removed.`, codice di uscita `1`.

Non consente di eliminare backup: per quello serve l'opzione qui sotto.

**Predefinito**: disattivato: il comando chiede di digitare `restore`.

### `--allow-removing-backups` {: #restore-allow }

Consente al ripristino di eliminare backup conservati sul server, se il suo backup di sicurezza ha bisogno del loro spazio. Conta solo quando il controllo rileva che il loro spazio potrebbe servire. Senza l'opzione, il comando li elenca e chiede:

```text
⚠️  These 2 backups may be deleted (77.0 MB)
   Before it restores, LibreFolio makes a safety backup of the data of now: it may need their room.

   In /app/backend/data/prod-docker/backups:
     • 2026-10-15 09:41 UTC   46.0 MB   librefolio-backup-20261015-094100-ui-8c1f2a90
     • 2026-10-08 22:00 UTC   31.0 MB   librefolio-backup-20261008-220000-cli-41d7be03

👉 Do you need any of them? Copy them elsewhere before you answer.

   Type "delete" to allow it, or press Enter to stop here:
```

Qualsiasi cosa diversa da `delete` non ripristina nulla e non elimina nulla, codice di uscita `1`.

`--yes` senza questa opzione non elimina mai un backup. Quando lo spazio di sicuro non basta, stampa lo stesso elenco e non ripristina nulla, codice di uscita `1`. Quando potrebbe non bastare, lo dice e il ripristino va avanti: se poi lo spazio non basta, resta in attesa.

Vengono rimossi solo quanti ne servono, prima quelli con il database danneggiato, poi dal più vecchio: [Quando il backup di sicurezza non ha spazio](../backup_restore/next_start.md#safety-room).

**Predefinito**: disattivato: il comando chiede di digitare `delete`.

### `--password-file FILE`, `--password-stdin` {: #restore-password }

La password di un [archivio sicuro](secure.md#secure-password), obbligatoria senza un terminale.

**Predefinito**: chiesta al terminale.

### `--instance-key-file FILE` {: #restore-instance-key }

La chiave dell'istanza di un'altra installazione: [La chiave di un'altra installazione](instance_key.md#backup-restore-instance-key).

**Predefinito**: nessuno.

### `--identity-file FILE` {: #restore-identity }

La chiave privata di un [archivio sigillato](sealed.md#backup-sealed).

**Predefinito**: nessuno.

---

## 🔄 Cosa fa quell'avvio {: #restore-next-start }

```mermaid
stateDiagram-v2
    state "Ripristinato indietro" as RolledBack
    [*] --> Checked: backup restore
    Checked --> [*]: not confirmed, copy removed
    Checked --> Waiting: restore, LibreFolio si riavvia
    Waiting --> [*]: backup pending --cancel
    Waiting --> Replaced: avvio dell'intero server, dopo il suo backup di sicurezza
    Replaced --> Completed: il primo avvio si completa
    Replaced --> RolledBack: il primo avvio fallisce
    RolledBack --> [*]: data as before
    Completed --> [*]
```

Finché il primo avvio sui dati ripristinati non si completa, i dati di prima attendono in un backup di sicurezza, fatto dall'avvio prima di rimuovere qualunque cosa: per questo un avvio fallito può sempre tornare indietro.

1. 🛑 **Solo un avvio dell'intero server.** Ogni processo del server mantiene un lock sulla directory dei dati dall'inizio del suo avvio fino all'uscita. Un avvio che la trova occupata da un altro processo lascia il ripristino in attesa (`server_running`): riavvia l'intero server, mai un solo worker.
    - L'altro processo è un worker che uvicorn avvia di nuovo accanto ai suoi fratelli, con `--workers`, o un secondo server sulla stessa directory.
    - Un avvio che trova il ripristino applicato da un altro server ancora in esecuzione, o da un altro avvio, si ferma invece di servire dati il cui ripristino non è completato.
2. 🛟 **Il backup di sicurezza.** Un backup dei dati così come sono, in `backups/` (**Prima di un ripristino** nell'elenco, `pre-restore` nel nome della sua cartella), senza password, riletto e verificato prima che venga rimossa qualunque cosa.
    - Senza spazio sul disco per esso, i vecchi backup possono essere rimossi, compresi quelli che hai consentito di eliminare; altrimenti il ripristino attende (`no_space`): [Quando il backup di sicurezza non ha spazio](../backup_restore/next_start.md#safety-room).
    - Una directory dei dati che non ha mai contenuto dati non ha nulla da proteggere, e non ne riceve.
3. 🔀 **I dati sostituiti.** Le cartelle `sqlite/`, `custom-uploads/`, `broker_reports/` e `scenario_catalog/` dell'istanza vengono rimosse una a una e sostituite da quelle della copia: una rinomina quando la copia è sullo stesso disco, altrimenti una copia scritta e sincronizzata su disco prima, poi rinominata.
4. 🔒 **Cosa resta.** `secrets/`, `logs/`, `scheduler_state.json` e `backups/` non vengono toccati: l'istanza mantiene la sua [chiave dell'istanza](../configuration_secrets/instance_key.md#instance-key), i suoi log e i suoi archivi.
5. ✅ **Il primo avvio deve completarsi.** Prosegue, sui dati ripristinati, già alla revisione di questo LibreFolio. Una volta completato, prima di rispondere a chiunque, termina ogni sessione, revoca i collegamenti monouso del backup ed elimina il backup di sicurezza e la copia: il ripristino è completato.
6. ↩️ **Altrimenti, si torna come prima.** Se quel primo avvio fallisce (una migrazione, un file danneggiato) o viene interrotto, il successivo avvio rimette da solo i dati dal backup di sicurezza, lo elimina e registra il rollback con la motivazione ([Seguire o annullare un ripristino](pending.md#backup-pending)). Con Docker il container si riavvia da solo; se nulla riavvia il server, avvialo tu.

---

## 🔑 Dopo il ripristino {: #restore-after }

- 🔑 Tutti devono accedere di nuovo, su ogni dispositivo, con un account del backup e la password di allora. Il report del controllo indica i nomi degli amministratori del backup.
- 🔗 Nessun collegamento inviato prima del ripristino funziona più (inviti, reimpostazioni della password, verifiche email), nemmeno quelli ancora nel backup: inviane di nuovi.
- 📧 Un account che il backup conteneva in attesa della verifica email perde il suo collegamento e smette di attendere: la pagina di accesso non gliene invia un altro e risponde che l'account è disabilitato. Un tale account non ha mai effettuato l'accesso: non contiene dati.
- 👤 Un amministratore lo attiva in [Utenti e inviti](../users/accounts.md#actions), con l'indirizzo che resta non verificato, oppure lo elimina ([Eliminare un account](../users/delete.md#delete)), così che il suo proprietario si registri di nuovo e riceva un nuovo collegamento.
- 🆘 Se nessuno ricorda la password di allora di un amministratore, chi gestisce il server crea un collegamento di reimpostazione con [`user reset-link`](../users/command_line/reset_link.md#reset-link), oppure imposta una nuova password con `user reset`. Una volta entrato, un amministratore invia i collegamenti di reimpostazione agli altri da [Utenti e inviti](../users/reset_links.md#reset-links).

---

## 💡 Da sapere {: #restore-good-to-know }

- 🚦 Un ripristino alla volta: mentre uno attende o viene applicato, `backup restore` si ferma prima del controllo con `❌ A restore already waits for the next start: ./dev.py backup pending --cancel drops it (restore_already_pending)`, codice di uscita `1`. `--dry-run` funziona comunque.
- ❓ Si ferma anche lì quando non riesce a leggere lo stato del ripristino, perché non può dire se uno è in attesa: `❌ The state of the restore cannot be read: <reason> (restore_state_unreadable)`, codice di uscita `1`, nulla verificato.
- ❌ Se la conferma viene rifiutata, il comando stampa una riga con un codice, rimuove la copia ed esce con `1`: `restore_stage_outdated` (LibreFolio aggiornato tra il controllo e la conferma), `restore_stage_expired` (domanda in attesa da più di 24 ore), `restore_already_pending` (nel frattempo è stato confermato un altro ripristino). Esegui di nuovo il comando; dopo `restore_stage_outdated`, verifica di nuovo l'archivio.
- 🔗 Mantieni le quattro cartelle come cartelle reali della directory dei dati, né collegamenti né montate separatamente, con soli file di LibreFolio. Una cartella che è un collegamento, un collegamento al suo interno, o un file in `sqlite/` che non è del database stesso non può entrare nel backup di sicurezza: l'avvio lascia i dati come sono e registra il rollback con `swap_failed`.
- ⌛ `Ctrl+C` mentre il comando attende non annulla nulla, e il comando esce con `130`. Se LibreFolio si sta già riavviando, il ripristino prosegue, e `backup pending` dice com'è finito; altrimenti nulla si riavvia, e il ripristino attende il prossimo avvio.
- 💽 L'avvio richiede spazio per il backup di sicurezza, al massimo la dimensione del database e dei file; con la cartella di lavoro su un altro disco, anche per i dati ripristinati copiati. La verifica blocca un ripristino che non ci starebbe ([La riserva del disco](../backup_restore/space.md#disk-reserve)).
- 🗃️ Per conservare i dati di prima, fai un backup prima di confermare: il backup di sicurezza viene eliminato una volta concluso il ripristino.
- 🗝️ Il ripristino mantiene la chiave dell'istanza di questa installazione. Il controllo cifra nuovamente con essa i segreti salvati di un archivio di un'altra installazione, quando ne conosce la chiave:
    - l'archivio la contiene: un [archivio sicuro](secure.md#backup-secure), con una chiave generata da LibreFolio;
    - la fornisci con `--instance-key-file` ([La chiave dell'istanza di un'altra installazione](instance_key.md#backup-restore-instance-key)).
- 🔢 Altrimenti non possono essere letti qui: il report li conta, per inserirli di nuovo dopo il ripristino, a meno che tu non rimetta prima la chiave di quell'installazione ([Segreti salvati e la chiave dell'istanza](../configuration_secrets/plugin_settings.md#plugin-secrets)). Vedi «La chiave dell'istanza è solo in un archivio sicuro» in [Verificare un archivio](inspect.md#check-an-archive).
