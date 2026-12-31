# ⏳ Seguire o annullare un ripristino {: #backup-pending }

**Dove: terminale del server, cartella di LibreFolio** (Docker: [all'interno del container](docker.md#backup-docker)); `--recover previous` solo con LibreFolio fermo.

```bash
# The restore waiting for the next start, or the last one
pipenv run ./dev.py backup pending

# Drop the restore waiting, and its checked copy (the same as --recover cancel)
pipenv run ./dev.py backup pending --cancel

# Let the restore waiting delete the kept backups it needs, and restart LibreFolio
pipenv run ./dev.py backup pending --allow-removing-backups

# When the state of the restore cannot be read: set it aside (LibreFolio stopped)
pipenv run ./dev.py backup pending --recover previous

# On a managed instance, when nobody can be taken for the owner: create their account
pipenv run ./dev.py backup pending --recover new_owner

# For a script: the state as one JSON line, and the same actions with fixed exit codes
pipenv run ./dev.py backup pending --json
pipenv run ./dev.py backup pending --recover cancel --json
```

Risultato: senza opzioni, `backup pending` non cambia nulla ed esce con `0`, tranne quando non riesce a leggere lo stato del ripristino ([Uno stato del ripristino illeggibile](#backup-pending-unreadable)). Mostra una di queste righe:

| Stampa | Cosa significa |
| --- | --- |
| `ℹ️ No restore waits for the next start` | Nessun ripristino confermato, o l'ultimo annullato |
| `⏳ A restore waits for the next start of the server`, poi `backup made by LibreFolio <version> on <date> UTC; confirmed by <who> on <date> UTC` | Confermato, non ancora applicato. `<who>` è `cli` per questo comando, altrimenti il nome utente dell'amministratore che lo ha confermato |
| `⏳ A restore is being applied by the server` | Un avvio lo ha applicato e non è ancora completato. Se quel processo è terminato in modo anomalo, il successivo riporta i dati indietro |
| `⛔ A restore made by an earlier version stopped half way, and this version does not start on it` | Avvia una volta la versione che usavi prima, poi aggiorna di nuovo ([stato di uscita 78](../configuration_security/shutdown.md#exit-78)) |
| `✅ The last restore was applied on <date> UTC: backup made by LibreFolio <version> on <date> UTC` | Completato |
| `⚠️ The last restore was rolled back on <date> UTC, the data is as it was before: <reason> (<code>)` | Annullato, per la motivazione nella tabella sotto |
| `   The data of before was put back from the safety backup the start made before the restore` | Sotto la riga precedente, quando i dati sono tornati dal backup di sicurezza |
| `✅ The restore before it was applied on <date> UTC: backup made by LibreFolio <version> on <date> UTC` | Su un'istanza gestita, sotto un ripristino annullato: quello di prima torna a essere l'ultimo, perché il titolare non aveva ancora un account. Segue la riga sull'account del titolare |
| `⚠️ LibreFolio serves no data meanwhile: the owner has no account in the data of now` | Su un'istanza gestita, sotto un ripristino confermato mentre il titolare non aveva un account: intanto l'istanza resta chiusa. Le righe sotto dicono cosa fare |
| `⚠️ The last restore cancelled itself: the data is as it was, and no backup was deleted (allowed_backups_not_enough)` | I backup che hai consentito di eliminare non bastavano: le righe sotto dicono quanto spazio liberare prima di ripristinare di nuovo |
| `⚠️ The last restore cancelled itself: the data is as it was (allowed_backups_not_enough)`, con un elenco | I backup dell'elenco non si sono potuti eliminare, ad esempio per i loro permessi: eliminali tu, o libera lo spazio che le righe indicano, poi ripristina di nuovo |

Quando un avvio ha trovato un ripristino in attesa senza applicarlo, una riga in più ne dice il motivo, e il ripristino continua ad attendere, fino a 24 ore dalla conferma:

- `⚠️ At the last start a backup was running: the next start applies it (backup_running)`: all'avvio era in corso un backup, ad esempio un `backup create` dalla riga di comando.
- `⚠️ It was confirmed for another data directory (<path>): this one does not apply it (other_data_directory)`: il server ha trovato la propria directory dei dati sotto un percorso diverso da quello della conferma, ad esempio una copia della directory dei dati. Annullalo con `--cancel`, poi esegui `backup restore` dove viene eseguito il server.
- `⚠️ At the last start another server process was serving the data directory: restart the whole server to apply it (server_running)`: un worker è stato riavviato mentre gli altri servivano (`--workers`), oppure un altro server sulla stessa directory dei dati. Riavvia l'intero server.
- `⚠️ The hosting provider blocked this instance: the restore waits until it is unblocked (instance_blocked)`: l'istanza è bloccata dal suo provider di hosting. La riga compare anche quando il blocco viene rilevato dal comando stesso, non solo all'ultimo avvio.
- Una riga che termina con `(no_space)`: il disco non aveva spazio per il [backup di sicurezza](restore.md#restore-next-start). Il comando lo misura di nuovo e dice cosa fare adesso: [Nessuno spazio per il backup di sicurezza](#pending-no-space).
- Su un'istanza gestita, dopo un ripristino l'account del titolare ha la sua riga:
    - `✉️ The owner's account is set: a link to choose its password went to the owner's address`.
    - `🔑 The owner's account is set: it kept the password of the backup, checked when the restore was confirmed`: il titolare [l'ha scritta nell'app](../backup_restore/restore_app.md#restore-owner).
    - `🔑 The owner's account kept its password and its open sessions (restore from the hosting panel)`.
    - `⏳ The owner's account is set at the next start of the server`: i dati sono ripristinati, l'account non è ancora impostato, ad esempio dopo `--recover owner` mentre il server è in funzione. Riavvia il server.
    - Quando l'email del link non è potuta partire, `⚠️ The owner's account is set, but no email could be sent`: ripara l'email, poi esegui [`user owner-link`](../users/command_line/owner_link.md#owner-link).
    - Quando è fallito, `❌ The owner's account could not be set (<cause>)`: `backup pending --recover owner` riprova, con l'account che ha l'indirizzo del titolare se quello scelto non c'è più; [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) dà invece l'istanza a un altro account.
    - Quando nessun account può essere preso per il titolare, `backup pending` lo dice e nomina due comandi: [Un account per il titolare](#pending-new-owner).
    - Quando non se ne può nemmeno creare uno, per esempio perché `LIBREFOLIO_ADMIN_EMAIL` non è impostata, `⚠️ No owner was assigned at the restore` dice di nominarne uno con `./dev.py user reassign-owner <username>`.

| Codice | `<reason>` | Cosa fare |
| --- | --- | --- |
| `first_start_failed` | `the first start after it did not complete` | Il log di quell'avvio ne indica la causa |
| `swap_interrupted` | `the start that applied it was interrupted` | Nulla: un avvio si è fermato mentre sostituiva i dati, e il successivo li ha rimessi dal backup di sicurezza |
| `swap_failed` | `its safety backup could not be made, or its folders could not be put in place` | Il backup di sicurezza non ha potuto essere creato, oppure una cartella non è stata messa al suo posto. Rendi le quattro cartelle cartelle reali della directory dei dati, né collegamenti né mount separati, con soli file di LibreFolio; il log di quell'avvio contiene la causa |
| `stage_missing` | `its checked copy was gone` | La copia nella [cartella di lavoro](../filesystem.md#work-folder) è stata rimossa o modificata, per esempio da un container ricreato: verifica di nuovo l'archivio |
| `stage_expired` | `it expired 24 hours after its confirmation, before any start applied it, and the data was not touched` | Esegui di nuovo `backup restore` |

`allowed_backups_not_enough` ha righe proprie, nella tabella sopra.

Un rollback rimuove anche i dati ripristinati, la copia e il backup di sicurezza: per riprovare, esegui di nuovo `backup restore`. Se anche il ritorno ai dati precedenti fallisce (disco, permessi, un backup di sicurezza cambiato sul disco), LibreFolio non si avvia: il log contiene `The data could not be put back from the safety backup, and LibreFolio does not start on it`, e ogni avvio riprova.

---

## 💽 Nessuno spazio per il backup di sicurezza {: #pending-no-space }

| Stampa | Cosa fare |
| --- | --- |
| `⚠️ No room for the safety backup, unless these 4 backups are deleted (no_space)`, con il loro elenco | Copia altrove quelli che ti servono, poi esegui `backup pending --allow-removing-backups`. Oppure libera in altro modo lo spazio che indica, e riavvia LibreFolio |
| `⚠️ No room for the safety backup: 210.4 MB are missing (no_space)` | Nemmeno eliminare i backup basterebbe: libera quello spazio sul disco dei dati, poi riavvia LibreFolio |
| `⚠️ The next start may delete these 4 backups, as allowed (no_space)`, con il loro elenco | Riavvia LibreFolio |
| `⚠️ The backups you allowed are no longer enough: 210.4 MB are missing (no_space)` | Libera quello spazio prima di riavviare: altrimenti il ripristino si annulla da solo |
| `ℹ️ There is room for the safety backup now; at the last start there was not (no_space)` | Riavvia LibreFolio |

---

## ⚙️ Opzioni {: #pending-options }

### `--allow-removing-backups` {: #pending-allow }

Consente al ripristino in attesa di eliminare i backup che `backup pending` elenca, se il suo backup di sicurezza ha bisogno del loro spazio, poi riavvia subito LibreFolio, per tutti. Non chiede nulla: leggi prima l'elenco.

- Il comando segue il ripristino fino alla fine, con i [codici di uscita di `backup restore`](restore.md#restore-outcomes).
- Quando non può consentire nulla, dice perché ed esce con `1`; nulla si riavvia. È il caso di un ripristino confermato da un pannello di hosting (`backups_not_removable`), o di backup che non basterebbero (`no_space`).
- Quando il ripristino non ha bisogno di nessuno di essi, non viene consentito nulla: codice di uscita `0`, e riavvii tu LibreFolio.

**Predefinito**: disattivato.

### `--cancel` {: #pending-cancel }

Annulla il ripristino in attesa, con la sua copia: [sotto](#backup-pending-unreadable).

**Predefinito**: disattivato: il comando mostra solo lo stato.

### `--json` {: #pending-json }

Lo stato come una riga JSON, per gli script: [Per gli script](pending_scripts.md#backup-pending-json).

**Predefinito**: disattivato: righe per una persona.

### `--recover CHOICE` {: #pending-recover }

`previous`, `cancel`, `owner` o `new_owner`, con codici di uscita fissi: [Per gli script](pending_scripts.md#backup-pending-json).

**Predefinito**: nessuno.

### `--yes` {: #pending-yes }

Solo con `--recover new_owner`: crea l'account senza chiedere. Serve con `--json`, e dove non c'è un terminale su cui chiedere.

**Predefinito**: disattivata: il comando mostra l'account e chiede.

---

## 👤 Un account per il titolare {: #pending-new-owner }

Su un'istanza gestita, un backup ripristinato può non avere nessuno da prendere per il titolare: l'account scelto al ripristino non c'è più, e nessun altro ha l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`. `backup pending` nomina allora due comandi:

- [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner), quando uno degli account è del titolare con un altro indirizzo: conserva i suoi portafogli;
- `backup pending --recover new_owner`, altrimenti: crea un account senza portafogli.

1. Esegui `pipenv run ./dev.py backup pending --recover new_owner`. Mostra il nome utente e l'indirizzo dell'account, e non cambia ancora nulla.
2. Controlla l'indirizzo: chi legge quella casella diventa amministratore e può raggiungere ogni portafoglio di questa istanza.
3. Scrivi `create`. Ogni altra risposta non cambia nulla.
4. Se LibreFolio era chiuso, riavvialo subito: solo allora il link si apre.
5. Il titolare apre il link nell'email e sceglie una password. Il link funziona per 30 minuti.

Il nome utente è quello di `LIBREFOLIO_ADMIN_USERNAME`, con un numero in fondo quando è già preso. Gli altri account, le loro sessioni e i loro portafogli restano come sono. `LIBREFOLIO_MAX_USERS` conta il nuovo account, ma non lo impedisce: oltre il limite, il titolare [sceglie chi mantiene l'accesso](../configuration_accounts/user_limit.md#user-limit-over).

!!! warning "Non si annulla"

    Da qui in poi il ripristino non può essere annullato: il nuovo account se ne va solo con un altro ripristino.

??? info "Il link è scaduto, o non è mai arrivato"

    Il titolare usa **Password dimenticata?** nella pagina di accesso. Oppure [`user owner-link`](../users/command_line/owner_link.md#owner-link) invia un link che funziona per 7 giorni.

---

## 🧩 Uno stato del ripristino illeggibile {: #backup-pending-unreadable }

```mermaid
flowchart LR
    U["Stato illeggibile"] --> Q{"motivo"}
    Q -- io --> P["Restituisci .restore/<br/>all'utente di LibreFolio"]
    P --> A["di nuovo<br/>backup pending"]
    Q -- not_a_file<br/>invalid --> S["Ferma LibreFolio"]
    S --> R["--recover previous"]
    R --> N["Avvia LibreFolio,<br/>o ripristina di nuovo"]
```

Un problema di permessi si risolve sul posto: il ripristino può essere ancora a posto. Qualsiasi altra cosa significa che LibreFolio non può fidarsi dello stato, quindi lo metti da parte.

Lo stato del ripristino, `.restore/restore.json`, può diventare illeggibile: proprietario o permessi cambiati, un errore del disco, un collegamento o una cartella al suo posto, contenuto che LibreFolio non ha scritto. Un ripristino potrebbe essersi fermato a metà, e LibreFolio non sa quali dati contiene. `backup pending` lo dice, con cosa fare, ed esce con `1`.

**`io`: il file system lo rifiuta.** Il comando indica il file, il suo proprietario e il proprietario che deve avere, e stampa il comando che restituisce `.restore/`:

```text
❌ The state of the restore cannot be read (restore_state_unreadable: io)
   Why: Permission denied.
   A restore may have stopped half way: LibreFolio serves no data until you choose.

   This file belongs to root; it must belong to librefolio:
      /app/backend/data/prod-docker/.restore/restore.json

👉 Give .restore/ back to the user that runs LibreFolio, as root:
      chown -R librefolio /app/backend/data/prod-docker/.restore && chmod -R u+rwX /app/backend/data/prod-docker/.restore
   Then look again:
      ./dev.py backup pending
   If nothing changes, the disk may be failing: read the system's log
```

Poi avvia di nuovo LibreFolio: un ripristino che attendeva viene applicato.

**`not_a_file`, `invalid`: lo stato è danneggiato.** Mettilo da parte:

```text
❌ The state of the restore cannot be read (restore_state_unreadable: invalid)
   Why: it holds no state this LibreFolio reads.
   A restore may have stopped half way: LibreFolio serves no data until you choose.

   Nothing is removed while the state cannot be read:
     • checked copies: 1

👉 Stop LibreFolio, then set the state aside (no data moves):
      ./dev.py backup pending --recover previous
   Then start LibreFolio as it was, or restore another backup
```

Finché lo stato non può essere letto, nessuna copia verificata viene rimossa, né dalla pulizia del server né da Impostazioni › Amministrazione › Backup, e nessun ripristino può essere confermato.

**`--recover previous`**, con LibreFolio fermo, mette solo da parte lo stato: nessun dato si sposta. LibreFolio torna poi a servire i dati, e un altro ripristino può essere confermato.

!!! warning "Un ripristino che si è fermato mentre sostituiva i dati"

    Le cartelle possono allora essere in parte quelle del backup e in parte quelle di prima. I dati di prima sono nel backup di sicurezza, **Prima di un ripristino** nei [backup sul server](../backup_restore/kept.md#kept-backups) (`pre-restore` nel nome della sua cartella), e `backup pending` ne indica la cartella. Dopo `--recover previous`, ripristinalo con `backup restore` prima di avviare LibreFolio. Nel frattempo non viene mai eliminato.

- 🔍 Lo stato illeggibile viene conservato come `.restore/restore.json.unreadable-<date>` per uno sguardo, e mai più letto.
- ▶️ Poi avvia LibreFolio sui dati così come sono, oppure ripristina di nuovo un backup con `backup restore`.
- ⛔ Con LibreFolio in esecuzione si ferma con `(restore_in_use)`, codice di uscita `5`; senza stato di ripristino, con `(restore_nothing_to_recover)`, codice di uscita `3`; con uno stato leggibile, con `(choice_not_valid)`, codice di uscita `4` ([Per gli script](pending_scripts.md#backup-pending-json)).
- 🕰️ Con dati che una versione precedente ha lasciato in `.restore/previous/`, non tocca nulla e si ferma con `(restore_apply_failed)`, codice di uscita `5`: eseguilo con [la versione che usavi prima](../configuration_security/shutdown.md#exit-78).
- 🔁 Eseguito due volte, la seconda esecuzione non cambia nulla.

**`--cancel`**, come `--recover cancel` ma con i codici di uscita sotto, annulla il ripristino in attesa con la sua copia verificata, chiunque lo abbia confermato:

| Esito | Stampa | Uscita |
| --- | --- | --- |
| Annullato | `✅ The restore waiting for the next start was dropped, with its copy: the data stays as it is` | `0` |
| Annullato, copia non rimossa (permessi, disco) | `✅ The restore waiting for the next start was dropped: the data stays as it is` e `⚠️ Its checked copy could not be removed: it goes when its check expires` | `0` |
| Non annullabile, per un errore del file system precedente (il lock, o la rimozione dello stato) | `❌ The restore could not be cancelled: <reason>. It still waits for the next start (restore_cancel_failed)` | `1` |
| Stato illeggibile | La riga `restore_state_unreadable` di `backup pending` | `1` |
| Nessun ripristino in attesa, o uno già in applicazione | `❌ No restore waits for the next start: nothing to cancel (restore_not_pending)` | `1` |

Quando la copia non viene rimossa, LibreFolio riprova al suo primo avvio una volta che il controllo ha 24 ore. In caso di errore, il log sopra contiene `The copy of a cancelled restore could not be removed: it goes when its check expires`; una copia lasciata senza errore, ad esempio una con una cartella di sola lettura, non ne ha.
