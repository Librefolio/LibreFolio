# 🔏 Un archivio sigillato {: #backup-sealed }

Un archivio sigillato è un `.tar` la cui password è generata da LibreFolio e cifrata per una o due chiavi pubbliche age: solo la chiave privata corrispondente lo apre, il server che lo ha creato non può.

È pensato per backup eseguiti autonomamente, ad esempio ogni notte da cron. Cosa contiene, come conservare e cambiare la chiave: [Backup sigillati](../backup_sealed.md#sealed).

1. **Su un tuo computer, non sul server**: la chiave privata non deve restare sul server.

    ```bash
    # A key pair: the private key into a file of its own (0600, never over a file), the public key printed
    pipenv run ./dev.py backup keygen --identity-file ~/librefolio-backup-key.txt
    ```

    Risultato: la chiave privata nel formato di `age-keygen` (`# created:`, `# public key: age1…`, poi `AGE-SECRET-KEY-1…`), leggibile solo dal suo proprietario, mai sopra un file esistente (`❌ <path> already exists: a key file is never written over`); poi `🔑 Public key, for --recipient or LIBREFOLIO_BACKUP_RECIPIENTS:` e la riga `age1…`.

2. **Terminale del server, cartella di LibreFolio** (Docker: `docker compose exec -T librefolio python dev.py backup create --sealed`).

    ```bash
    # A sealed archive for that public key (twice --recipient while a key is being changed)
    pipenv run ./dev.py backup create --recipient age1…

    # The same, for the keys of LIBREFOLIO_BACKUP_RECIPIENTS
    pipenv run ./dev.py backup create --sealed
    ```

    Risultato: `librefolio-backup-20261015-121500.tar`, con le regole abituali di `-o` e dei nomi; dopo le fasi di un archivio sicuro, `… sealing`, poi `🔏 Sealed for 1 key: only the matching private key opens its password, and this server cannot.`

3. **Dove si trova la chiave privata**: verificalo, ripristinalo o decifralo con `--identity-file`.

    ```bash
    # Check, restore or decrypt it where the private key is
    pipenv run ./dev.py backup inspect librefolio-backup-<date>-<time>.tar --identity-file ~/librefolio-backup-key.txt
    pipenv run ./dev.py backup restore librefolio-backup-<date>-<time>.tar --identity-file ~/librefolio-backup-key.txt --dry-run
    pipenv run ./dev.py backup decrypt librefolio-backup-<date>-<time>.tar --identity-file ~/librefolio-backup-key.txt -o backup.zip
    ```

    Risultato: `🔏 Sealed backup <path>: its password opened with <key file>`, poi il comando prosegue come per un archivio sicuro con la sua password.

---

## ⚙️ Opzioni {: #sealed-options }

### `--recipient age1…` {: #sealed-recipient }

Sigilla per quella chiave; due volte per due chiavi, durante un cambio di chiave.

**Predefinito**: nessuno.

### `--sealed` {: #sealed-sealed }

Sigilla per le chiavi di [`LIBREFOLIO_BACKUP_RECIPIENTS`](../configuration/backup_space.md#librefolio-backup-recipients); senza `--recipient`.

**Predefinito**: disattivato.

### `--identity-file FILE` {: #sealed-identity }

Apre un `.tar` per `inspect`, `restore` e `decrypt`: un file di chiave come lo scrive `age-keygen`, letto prima di qualsiasi cambio di utente, come `--password-file`: un Docker secret funziona.

**Predefinito**: nessuno: un `.tar` senza di essa si ferma con `sealed_backup_needs_key`.

---

## 💡 Da sapere {: #sealed-good-to-know }

- 🔑 **Nessuna password da fornire**: `--sealed` e `--recipient` vanno senza `--encrypt`, `--password-file` e `--password-stdin`, altrimenti il comando si ferma prima che qualsiasi cosa venga scritta. Non richiede un terminale: funziona da cron così com'è.
- 🗝️ **Mai la chiave dell'istanza**, nemmeno una generata da LibreFolio: a differenza di un [archivio sicuro](secure.md#backup-secure), un archivio sigillato lascia fuori `secrets/instance.key`.
- 💽 **Spazio**: la sigillatura scrive il `.tar` accanto al `.lfbk`, quindi la [cartella di lavoro](../filesystem.md#work-folder) richiede di nuovo la dimensione del `.lfbk`, più 64 MB, altrimenti `backup_no_space`.
- 🔓 **Come si apre**: il comando verifica il `.tar` e il suo manifest, apre la password con la chiave, la verifica rispetto a `backup.lfbk`, poi copia `backup.lfbk` in una cartella privata della cartella temporanea di sistema, rimossa alla fine.
- ❌ Un `.tar` senza `--identity-file` si ferma con `sealed_backup_needs_key`; `--identity-file` con qualsiasi altro archivio si ferma con `❌ --identity-file opens a sealed backup (.tar) only: <path> is not one`.
- 🧾 **I rifiuti**, alla fine del messaggio. Ogni messaggio, con cosa fare: [Creare o aprire un backup sigillato](../backup_moving.md#sealed-problems).

    | Codice | Perché |
    | --- | --- |
    | `sealed_identity_invalid` | Il file non contiene una chiave age, o non può essere letto |
    | `sealed_no_identity` | Nessuna chiave del file apre la password |
    | `sealed_tar_invalid` | Non contiene i tre file di un archivio sigillato, in ordine, come file ustar semplici |
    | `sealed_manifest_invalid` | Il suo `manifest.json` non lo descrive |
    | `sealed_password_invalid` | Ciò che la chiave ha aperto non è una password scritta da LibreFolio |
    | `wrong_password` | Come per un archivio sicuro: la password non apre `backup.lfbk` |
    | `envelope_damaged` | Come per un archivio sicuro: `backup.lfbk` è danneggiato |
