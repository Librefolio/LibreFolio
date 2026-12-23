# ♻️ Ripristinare un archivio {: #backup-restore }

**Dove: dove viene eseguito il server** — terminale del server, cartella di LibreFolio; con Docker [all'interno del container](docker.md#backup-docker). Il ripristino viene registrato per il percorso della directory dei dati: un server che trova la propria directory dei dati sotto un altro percorso non lo applica.

1. **Esegui il comando.**

    ```bash
    # Check the archive on a copy, then restore it at the next start of the server
    pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
    ```

    Risultato: lo stesso controllo su una copia e lo stesso report di [Provare un ripristino su una copia](dry_run.md#backup-restore-dry-run); se l'archivio può essere ripristinato, la domanda:

    ```text
       Type "restore" to restore this archive at the next start of the server:
    ```

2. **Digita `restore`**, in minuscolo; gli spazi attorno non contano. Qualsiasi altra cosa, compresi `Restore` o una riga vuota, termina con `Nothing restored: the copy was removed.` e codice di uscita `1`.

    Risultato, codice di uscita `0`:

    ```text
    ✅ The restore waits for the next start of the server: restart LibreFolio within 24 hours to apply it.
       That start replaces the database and the files, and ends every session: sign in with an administrator of the backup.
       ./dev.py backup pending shows it; ./dev.py backup pending --cancel drops it.
    ```

    Non è ancora cambiato nulla: il server continua a funzionare sui suoi dati, e la copia verificata attende nella [cartella di lavoro](../filesystem.md#work-folder), `jobs/stage-<id>/`, per tutto il tempo necessario, finché la cartella di lavoro la conserva.

3. **Riavvia LibreFolio** quando ti è comodo: ferma l'intero server, poi [avvialo di nuovo](../cli_tools/server.md#start-the-server); con Docker, `docker compose restart librefolio` ([Eseguire il backup con Docker](docker.md#backup-docker)). Se il server è fermo, il suo successivo avvio applica il ripristino.

    Risultato: quell'avvio applica il ripristino prima di leggere qualsiasi dato (sotto).

    !!! warning "Un riavvio che svuota la cartella di lavoro perde la copia"

        Un container ricreato (`docker compose down`, un `up -d` dopo un aggiornamento) o un riavvio con la cartella di lavoro in RAM rimuove la copia verificata: l'avvio lascia i dati come sono e registra il rollback con `stage_missing`. Esegui di nuovo `backup restore`.

---

## ⚙️ Opzioni {: #restore-options }

### `--dry-run` {: #restore-dry-run }

Solo il controllo, e l'istanza resta com'è: [Provare un ripristino su una copia](dry_run.md#backup-restore-dry-run).

**Predefinito**: disattivato, il ripristino vero e proprio.

### `--yes`, `-y` {: #restore-yes }

Conferma senza chiedere. Senza un terminale, ad esempio in uno script, è obbligatorio: altrimenti `❌ No terminal to ask on: add --yes to confirm the restore. Nothing restored: the copy was removed.`, codice di uscita `1`.

**Predefinito**: disattivato: il comando chiede di digitare `restore`.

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
    Checked --> Waiting: restore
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
    - Senza spazio sul disco per esso, il ripristino attende (`no_space`): libera spazio, poi riavvia.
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
- 💽 L'avvio richiede spazio per il backup di sicurezza, al massimo la dimensione del database e dei file; con la cartella di lavoro su un altro disco, anche per i dati ripristinati copiati. La verifica blocca un ripristino che non ci starebbe ([La riserva del disco](../backup_restore/space.md#disk-reserve)).
- 🗃️ Per conservare i dati di prima, fai un backup prima di confermare: il backup di sicurezza viene eliminato una volta concluso il ripristino.
- 🗝️ Il ripristino mantiene la chiave dell'istanza di questa installazione. Il controllo cifra nuovamente con essa i segreti salvati di un archivio di un'altra installazione, quando ne conosce la chiave:
    - l'archivio la contiene: un [archivio sicuro](secure.md#backup-secure), con una chiave generata da LibreFolio;
    - la fornisci con `--instance-key-file` ([La chiave dell'istanza di un'altra installazione](instance_key.md#backup-restore-instance-key)).
- 🔢 Altrimenti non possono essere letti qui: il report li conta, per inserirli di nuovo dopo il ripristino, a meno che tu non rimetta prima la chiave di quell'installazione ([Segreti salvati e la chiave dell'istanza](../configuration_secrets/plugin_settings.md#plugin-secrets)). Vedi «La chiave dell'istanza è solo in un archivio sicuro» in [Verificare un archivio](inspect.md#check-an-archive).
