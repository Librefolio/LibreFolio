# 💾 Backup e spazio {: #backup-and-space }

Tutte e quattro sono lette solo dall'ambiente.

## `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` {: #librefolio-backup-max-upload-mb }

Lascialo non impostato. Dimensione massima, in megabyte, di un archivio che un amministratore può caricare per verificarlo in vista di un ripristino; `0` significa nessun limite. Vedi [Il limite di caricamento di un ripristino](../backup_restore/restore_limits.md#restore-upload-limit).

**Predefinito**: _non impostato_: nessun limite.

**`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`** con un valore che non è un numero intero: il server non si arresta; i caricamenti rispondono `503` e nel log compare un errore, già dall'avvio ([Controlli all'avvio](../configuration_security/startup_checks.md#startup-checks)) e poi ogni volta che il limite viene letto.

## `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` {: #librefolio-backup-max-restore-mb }

Lascialo non impostato. Dimensione massima, in megabyte, a cui un archivio può essere decompresso durante la verifica per un ripristino, secondo le dimensioni dichiarate dal suo manifest; `0` significa nessun limite.

**Predefinito**: _non impostato_: nessun limite.

Un valore impostato da te prevale sempre, `0` incluso; anche `backup restore` da riga di comando lo rispetta. Un archivio oltre il limite è rifiutato prima di decomprimere qualsiasi cosa (`unpacked_too_large`).

**Un valore che non è un numero intero** non arresta il server:

- i controlli di un ripristino rispondono `503` (`backup_restore_unavailable`);
- nel log compare un errore già dall'avvio ([Controlli all'avvio](../configuration_security/startup_checks.md#startup-checks)), poi a ogni controllo;
- la scheda **Sicurezza** di Impostazioni › Amministrazione lo segnala (`backup.restore_limit`).

## `LIBREFOLIO_BACKUP_RECIPIENTS` {: #librefolio-backup-recipients }

Una o due chiavi pubbliche age (`age1…`), separate da virgole: `backup create --sealed` crea allora un backup [sigillato](../backup_sealed.md#sealed). Non è un segreto.

**Predefinito**: _non impostato_.

Le chiavi come le stampano `backup keygen` o `age-keygen`; due solo mentre si cambia una chiave. Il backup sigillato è un `.tar` che aprono solo le chiavi private corrispondenti, mai la chiave dell'istanza.

Un valore inutilizzabile (una chiave non `age1…`, più di due, la stessa due volte) non arresta il server: nel log compare un errore e la scheda **Sicurezza** di Impostazioni › Amministrazione lo segnala (`backup.recipients`).

## `LIBREFOLIO_STORAGE_LIMIT_MB` {: #librefolio-storage-limit-mb }

Lascialo non impostato su un'installazione propria: il limite si imposta nella barra dello spazio della pagina **File**. Spazio che l'istanza può occupare, in megabyte; `0` significa nessun limite. Vedi [La barra dello spazio](../backup_restore/space.md#space-used).

**Predefinito**: _non impostato_.

- **Impostata**: prevale sull'impostazione **Spazio totale di LibreFolio (MB)**, qualunque valore un amministratore abbia salvato, e la blocca: il campo nella barra dello spazio è disattivato (in grigio) e il salvataggio viene rifiutato.
- **Non impostata**: decide l'impostazione, `0` finché un amministratore non salva un altro valore.
- **Non un numero intero**: viene ignorato e vale l'impostazione.

Oltre il limite, LibreFolio rifiuta un file caricato, un report del broker, un backup avviato a mano e un ripristino che porterebbe i dati oltre; non elimina nulla. L'amministratore non può alzarlo da qui: il messaggio chiede di farlo a chi ospita l'istanza.

Sotto il limite, o senza limite, le stesse aggiunte, tranne un backup, vengono rifiutate quando il disco resterebbe con meno di 64 MB liberi: [La riserva del disco](../backup_restore/space.md#disk-reserve).
