# 🔍 Verificare un archivio {: #check-an-archive }

**Dove: qualsiasi installazione**, con il server in esecuzione o fermo; non serve una directory dei dati, tranne che per un archivio sicuro (sotto). Docker: [all'interno del container](docker.md#backup-docker), con il percorso del container.

```bash
# Check every entry against the manifest, and show what the archive holds
pipenv run ./dev.py backup inspect /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip

# Faster: compare the entry names with the manifest, without reading the entries
pipenv run ./dev.py backup inspect /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --no-verify
```

Risultato: il report dell'archivio, e `✅ Every entry matches the manifest` una volta confrontati dimensione e SHA-256 di ogni voce con il manifest.

- 📋 Il report: chi ha creato l'archivio e quando (`Made by LibreFolio <version> (cli) on <date> UTC`), la revisione della migrazione del database, la sua dimensione e il controllo di integrità, righe e tabelle, numero e dimensione dei file, se la chiave dell'istanza è inclusa.
- 🔐 Un archivio sicuro, riconosciuto dai suoi primi byte qualunque sia il suo nome, chiede prima la password, una volta. Il report aggiunge `Secure backup: decrypted with its password`.
    - Viene decifrato (`🔓 Decrypting <path>`) in una cartella privata `inspect-…` della [cartella di lavoro](../filesystem.md#work-folder), fuori dalla directory dei dati, rimossa alla fine anche se il comando fallisce: serve la directory dei dati, e nella cartella di lavoro lo spazio per l'archivio decifrato, circa la dimensione del `.lfbk`.
    - Una cartella lasciata da un `inspect` interrotto bruscamente (interruzione di corrente, `kill -9`) viene rimossa dal successivo `inspect`, o dal successivo avvio di LibreFolio, una volta che ha un'ora: una più giovane potrebbe essere di un altro `inspect`, ancora in esecuzione.
    - Password errata: `❌ The password does not open this backup (wrong_password)`; `password_required`, `envelope_damaged` e `envelope_unsupported` sono tra i [rifiuti di un controllo di ripristino](dry_run.md#dry-run-refusals).
- ❌ Esce con `1` quando mancano voci, differiscono dal manifest o non sono in esso (le prime cinque di ciascun tipo).
- ❌ Esce con `1` anche quando il file non è un archivio leggibile: il messaggio termina con un codice, come `archive_unreadable` (non è uno zip, o è troncato), `manifest_missing`, `manifest_unknown_format` (non è un backup di LibreFolio) o `manifest_newer_format` (creato da un LibreFolio più recente: verificalo con quella versione o una più recente).

---

## ⚙️ Opzioni {: #inspect-options }

### `--no-verify` {: #inspect-no-verify }

Confronta solo i nomi delle voci, senza leggerle: `ℹ️ The entry names match the manifest; their contents were not read (--no-verify)`.

**Predefinito**: disattivato: dimensione e SHA-256 di ogni voce vengono confrontati con il manifest.

### `--password-file FILE`, `--password-stdin` {: #inspect-password }

La password di un archivio sicuro, dalle stesse fonti di `create` ([Da dove arriva la password](secure.md#secure-password)); un `.zip` le ignora.

**Predefinito**: chiesta al terminale.

### `--identity-file FILE` {: #inspect-identity }

La chiave privata di un [archivio sigillato](sealed.md#backup-sealed).

**Predefinito**: nessuno.

---

## 🗂️ Cosa contiene l'archivio {: #what-the-archive-holds }

L'archivio ha la struttura della directory dei dati e contiene solo:

| Voce | Cos'è |
| --- | --- |
| `manifest.json` | La descrizione dell'archivio, sotto |
| `sqlite/app.db` | La copia del database |
| `custom-uploads/` | I file caricati nell'app |
| `broker_reports/` | I report dei broker |
| `scenario_catalog/` | I tuoi scenari di stress, se ne hai aggiunti |
| `secrets/instance.key` | Solo in un [archivio sicuro](secure.md#backup-secure), quando LibreFolio ha generato la chiave dell'istanza: il suo testo, fuori dall'elenco dei file del manifest. Un ripristino lo legge per cifrare nuovamente i segreti salvati, e non lo estrae mai |

Tutto il resto resta fuori:

- `secrets/` (ma `secrets/instance.key` in un archivio sicuro), `logs/`, `scheduler_state.json`, la cartella `backups/` e il marcatore `.librefolio-production-data`;
- i file di lavoro di SQLite accanto al database: `app.db-wal`, `app.db-shm`, `app.db.migrate.lock`, `app.db.post-migration.lock` e le copie `.bak` delle [correzioni post-migrazione](../cli_tools/post_migration_fixes.md#post-migration-fixes). La copia del database contiene già ciò che era in attesa in `app.db-wal`;
- i collegamenti simbolici e i file speciali, mai seguiti né archiviati.

!!! warning "🔑 La chiave dell'istanza è solo in un archivio sicuro"

    Un archivio in chiaro lascia fuori `secrets/`, con la [chiave dell'istanza](../configuration_secrets/instance_key.md#instance-key). Eseguine il backup separatamente ([Struttura del file system → Cosa sottoporre a backup](../filesystem.md#what-to-back-up)) e conserva la copia riservata quanto gli archivi.

    Prima di avviare LibreFolio sui dati di un archivio in chiaro, rimetti `secrets/` insieme ad essi: senza la sua chiave, ciò che LibreFolio ha cifrato non può più essere letto.

    Un [archivio sicuro](secure.md#backup-secure) contiene la chiave generata da LibreFolio, mai una da `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE`: conserva quella dove l'hai impostata. Con una copia della chiave, un ripristino su un'altra installazione legge comunque i segreti salvati di un archivio in chiaro: [La chiave dell'istanza di un'altra installazione](instance_key.md#backup-restore-instance-key).

??? info "📋 `manifest.json` — cosa registra"

    - il formato, `librefolio-backup`, e la sua versione;
    - la versione di LibreFolio che ha creato l'archivio, come (`cli` per questo comando, `ui` per l'interfaccia web) e quando, in UTC;
    - il database: la revisione della migrazione (Alembic), il risultato del controllo di integrità di SQLite, il numero di violazioni delle chiavi esterne, le righe di ogni tabella e i totali di controllo del registro, la liquidità di ogni broker in ciascuna valuta e la quantità di ogni posizione (un archivio creato prima di questi dati non ne ha);
    - ogni voce, il database per primo, con percorso, dimensione e SHA-256;
    - se l'archivio contiene la chiave dell'istanza, e lo SHA-256 di quella voce: solo un archivio sicuro la contiene.
