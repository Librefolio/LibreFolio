# 🤖 Per gli script: --json e --recover {: #backup-pending-json }

Uno script, o una macchina che raggiunge il server via `ssh`, legge lo stato con `--json` e agisce con `--recover CHOICE`: nulla viene chiesto al terminale, e i codici di uscita sono fissi. Solo `new_owner` chiede, a meno che ci sia `--yes`.

**La riga JSON.** Con `--json`, `backup pending` scrive esattamente una riga su stdout: un oggetto JSON, poi un carattere di nuova riga, senza colore. Tutto il resto, comprese le righe di log di LibreFolio, va su stderr. Esce con `0` ogni volta che la riga viene stampata: uno stato illeggibile è uno stato, non un errore.

| Chiave | Valore |
| --- | --- |
| `state` | `none`, `pending`, `in_progress`, `committed`, `rolled_back` o `unreadable` |
| `reason` | La motivazione del rollback di uno stato `rolled_back` (`first_start_failed`, `swap_interrupted`, `swap_failed`, `stage_missing`, `stage_expired`, `allowed_backups_not_enough`), `owner_assignment` per uno stato `committed` il cui account del proprietario è fallito, oppure `io`, `not_a_file`, `invalid` per uno `unreadable`; `null` altrimenti |
| `waiting` | Perché un avvio non ha applicato un ripristino in attesa: `backup_running`, `other_data_directory`, `server_running`, `instance_blocked`, `no_space` (nessuno spazio per il backup di sicurezza), o `null` |
| `backup_created_at` | Quando è stato creato il backup del ripristino, come `2026-10-23T03:00:12Z` (UTC); `null` senza stato, o con uno illeggibile |
| `safety_copy` | `{"present": true, "at": "<date>Z"}` finché è conservato il backup di sicurezza proprio di questo ripristino, `at` è quando è stato fatto; altrimenti `{"present": false, "at": null}`. Con `unreadable`, `false` significa che non si sa: leggi `newest_safety_backup` |
| `choices` | Le parole che `--recover` accetta ora, nella tabella sotto |
| `space` | Con `"waiting":"no_space"`, ciò che serve adesso al ripristino, nella tabella sotto; `null` altrimenti, e quando non si può misurare |
| `newest_safety_backup` | Il backup di sicurezza più recente in `backups/`, di qualsiasi ripristino e con qualsiasi `state`: `{"present": true, "at": "<date>Z"}`, oppure `{"present": false, "at": null}` quando non ce n'è nessuno. `"present": null` significa che non si sa: qualcosa in `backups/` non si è potuto leggere, e nel resto non ce n'è nessuno |
| `previous_moves_data` | Se `--recover previous` sposta dati: sempre `false` |
| `owner_refusal` | Su un'istanza gestita, perché il proprietario non ha un account dopo un ripristino completato, nella tabella qui sotto; `null` negli altri casi, e quando non si sa |
| `owner_changed` | Se un comando ha dato il posto del proprietario a un account diverso da quello scelto al ripristino, mentre il ripristino aspettava il proprietario o con `new_owner`: `true` o `false`; `null` quando non si sa. Non significa che il proprietario abbia l'account: per quello, `reason` e `owner_refusal` sono entrambi `null` |

**`space`.** Un oggetto con tre chiavi: `remedy`, nella tabella sotto; `missing_bytes`, quanto liberare perché il prossimo avvio applichi il ripristino senza altri permessi, `0` con `restart`; `backups`, quanti backup conservati il permesso consente al ripristino di eliminare, o gli consentirebbe.

| `remedy` | Cosa significa | Cosa fare |
| --- | --- | --- |
| `allow_removing_backups` | Eliminare backup conservati farebbe spazio, e nessuno lo ha consentito | `backup pending --allow-removing-backups`, oppure libera spazio e riavvia |
| `free_space` | Nemmeno quello basterebbe | Libera `missing_bytes`, poi riavvia |
| `restart` | Ora c'è spazio, oppure ciò che può essere rimosso basta | Riavvia LibreFolio |

Dopo un `--recover`, la riga descrive lo stato **dopo** di esso e aggiunge `recover`, `{"choice": "<word>", "done": true}` o `false`, e, con un codice di uscita diverso da `0`, `error`, la parola della tabella dei codici di uscita.

**`owner_refusal`.** Una parola sola. Con `no_account` LibreFolio serve; con ogni altra non serve dati finché il proprietario non ha un account.

| `owner_refusal` | Cosa significa | Cosa fare |
| --- | --- | --- |
| `email_taken` | Un altro account ha l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`, o lo ha come nome utente | [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) con quell'account, oppure libera l'indirizzo con [`user set-email`](../users/command_line/set_email.md#set-email), poi `--recover owner` |
| `user_not_found` | L'account scelto al ripristino non c'è più | Ciò che offre `choices`. `owner`: prende il suo posto l'account che ha l'indirizzo del proprietario. `new_owner`: non ce l'ha nessuno, quindi crea [un account per il proprietario](pending.md#pending-new-owner), oppure usa [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) con un altro |
| `not_managed` | L'istanza non ha più il profilo `managed` | Imposta di nuovo `LIBREFOLIO_PROFILE=managed`, poi `--recover owner` |
| `owner_email_not_set` | `LIBREFOLIO_ADMIN_EMAIL` non è impostata | Impostala, poi `--recover owner` |
| `pending` | Il prossimo avvio assegna l'account | Riavvia LibreFolio |
| `no_account` | Ora nessuno è registrato come proprietario | `new_owner` quando `choices` lo offre, oppure [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) |
| `unknown` | Un rifiuto che questa versione non sa nominare | `backup pending` ne mostra il codice |

**`owner_link`.** Un `--recover owner` o `new_owner` che dà un account al proprietario aggiunge anche questa chiave, con codice di uscita `0`:

- `sent`: il link per scegliere la password è stato inviato per email;
- `not_sent`: non è stato possibile inviare alcuna email. Ripara l'email, poi invia un nuovo link con [`user owner-link`](../users/command_line/owner_link.md#owner-link).

La chiave è assente quando l'account viene impostato al prossimo avvio, e quando il recupero fallisce.

| `state` | Cosa significa | `choices` |
| --- | --- | --- |
| `none` | Nessun ripristino confermato, o l'ultimo annullato | nessuna |
| `pending` | Un ripristino attende il prossimo avvio | `cancel` |
| `in_progress` | Un avvio lo sta applicando, o lo ha applicato e non è ancora completato | nessuna |
| `committed` | L'ultimo ripristino è completato | nessuna, oppure `owner` quando l'assegnazione dell'account del proprietario è fallita (`reason` è allora `owner_assignment`). `new_owner`, sempre da solo, quando nessuno può essere preso per il proprietario: dopo un errore di questo tipo, oppure con `owner_refusal` `no_account` e `reason` `null` |
| `rolled_back` | L'ultimo ripristino è stato annullato, con la sua `reason` | nessuna |
| `unreadable` | Lo stato non può essere letto: [Uno stato del ripristino illeggibile](pending.md#backup-pending-unreadable) | `previous` |

**Un secondo ripristino, confermato mentre il proprietario del primo non ha un account.** Un'istanza chiusa per il suo proprietario resta chiusa finché il secondo non è completato, e `choices` contiene solo `cancel`: annullalo per dare prima un account al proprietario.

Una volta annullato, da te o da un avvio, la riga torna quella del primo ripristino, mai `rolled_back`, salvo che un disco pieno abbia impedito di scriverla: allora resta `rolled_back` fino all'avvio successivo. `backup pending` senza `--json` dice anche perché un avvio lo ha annullato.

Nel frattempo, un'istanza chiusa per il proprietario del primo resta chiusa finché non ha il suo account, qualunque cosa dica questa riga: `GET /api/v1/system/instance` risponde con `restore_interrupted_reason` `owner_assignment`.

```json
{"state":"unreadable","reason":"invalid","waiting":null,"backup_created_at":null,"safety_copy":{"present":false,"at":null},"choices":["previous"],"space":null,"newest_safety_backup":{"present":true,"at":"2026-10-22T21:41:12Z"},"previous_moves_data":false,"owner_refusal":null,"owner_changed":null}
{"state":"pending","reason":null,"waiting":"server_running","backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["cancel"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":null,"owner_changed":false}
{"state":"pending","reason":null,"waiting":"no_space","backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["cancel"],"space":{"remedy":"allow_removing_backups","missing_bytes":220623667,"backups":4},"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":null,"owner_changed":false}
{"state":"committed","reason":"owner_assignment","waiting":null,"backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["owner"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":"email_taken","owner_changed":false}
{"state":"committed","reason":"owner_assignment","waiting":null,"backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["new_owner"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":"user_not_found","owner_changed":false}
```

La riga non contiene mai un nome utente, un'email, un percorso o un identificatore: chi ha confermato, la directory dei dati e la copia verificata non vi compaiono.

**I codici di uscita.** Gli stessi con o senza `--json`:

- `--recover previous` mette da parte lo stato quando non può essere letto, con LibreFolio fermo: nessun dato si sposta;
- `--recover cancel` annulla il ripristino in attesa, con la sua copia verificata;
- `--recover owner`, dopo un ripristino completato il cui account del proprietario è fallito, cancella l'errore e riprova subito quando nessun server serve la directory dei dati (altrimenti al successivo avvio), ed esce con `5` se fallisce di nuovo (`owner_assignment_failed`). Se l'account scelto al ripristino non c'è più, prende quello che ha l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`;
- `--recover new_owner --yes` crea subito [un account per il proprietario](pending.md#pending-new-owner), che un server sia in esecuzione o no, e non dice il nome di nessuno. Un'istanza chiusa torna a servire quando la riavvii.

| Uscita | Quando | `error` nella riga |
| --- | --- | --- |
| `0` | Fatto: lo stato è stato messo da parte, il ripristino in attesa è stato annullato, oppure il proprietario ha un account (o lo riceve al successivo avvio) | nessuno |
| `2` | Un errore di utilizzo: `--recover` senza scelta, `--recover` con `--cancel`, o `--json` con `--cancel` (usa `--recover cancel`) o con `--allow-removing-backups`; `new_owner` senza `--yes`, con `--json` o senza terminale; `--yes` senza `new_owner` | nessuno: la riga non viene scritta, nulla viene letto |
| `3` | Nulla da recuperare: nessuno stato del ripristino, o la scelta era già stata fatta | `nothing_to_recover` |
| `4` | La scelta non è valida in questo stato, ad esempio `previous` mentre lo stato può essere letto, `cancel` mentre non può, o una parola che non è una scelta: nulla cambia | `choice_not_valid` |
| `5` | È fallito: LibreFolio è in esecuzione su questa directory dei dati (`restore_in_use`), una versione precedente ha lasciato dati in `.restore/previous/`, e nulla è stato toccato (`restore_apply_failed`: [cosa fare](../configuration_security/shutdown.md#exit-78)), il ripristino non può essere annullato (`failed`), un altro processo sta impostando l'account del proprietario (`restore_in_use`), oppure l'account del proprietario è stato rifiutato (`owner_assignment_failed`): nulla viene dichiarato fatto. Con una directory dei dati mancante, anche `5`, ma nessuna riga: stdout vuoto, stderr dice perché | `restore_in_use`, `restore_apply_failed`, `owner_assignment_failed` o `failed` |

Eseguita di nuovo, una scelta non cambia nulla: il secondo `--recover previous` non trova alcuno stato illeggibile, non cambia nulla ed esce con `3`; lo stesso per un secondo `--recover cancel`. Uno script può ripetere `previous` o `cancel` finché non legge `0` o `3`.

Quando il ripristino annullato era confermato sopra uno il cui proprietario non ha un account, un secondo `cancel` esce con `4`: la riga dice `committed`, e nulla è più in attesa.

Un secondo `owner` o `new_owner` esce con `4`: due esecuzioni non creano mai due account. Dopo una interrotta, leggi di nuovo la riga e fai ciò che dice `choices`. Il proprietario ha il suo account quando `reason` e `owner_refusal` sono entrambi `null`.

Uno script che legge lo stato e recupera, su un server dove LibreFolio è fermo:

```bash
state=$(pipenv run ./dev.py backup pending --json 2>/dev/null)

if [ "$(echo "$state" | jq -r '.choices | index("previous") != null')" = "true" ]; then
    pipenv run ./dev.py backup pending --recover previous --json 2>/dev/null
    case $? in
        0|3) echo "the state was set aside" ;;
        5)   echo "failed: stop LibreFolio, read the log" >&2; exit 1 ;;
    esac
fi
```
