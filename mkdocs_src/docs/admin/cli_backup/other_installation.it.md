# 🚚 Usare un archivio su un'altra installazione {: #use-an-archive-on-another-installation }

[`backup restore`](restore.md#backup-restore) ripristina un archivio sull'installazione in cui lo esegui, con i `secrets/` di quell'installazione. Per avviare invece a mano un'altra installazione sui dati di un archivio, con i `secrets/` dell'installazione che lo ha creato, ad esempio quando sposti LibreFolio:

1. **Installazione che riceve i dati, terminale**: prima verifica l'archivio con `backup restore <archive> --dry-run` ([Provare un ripristino su una copia](dry_run.md#backup-restore-dry-run)): senza cambiare nulla, ti dice se quel LibreFolio accetta l'archivio, quali migrazioni applicherà e con quali amministratori accederai. Poi **ferma LibreFolio**.
2. **Directory dei dati vuota** (`LibreFolio-data/` con Docker Compose): se contiene qualcosa, spostala prima da parte: nulla dei vecchi dati deve mescolarsi con quelli dell'archivio, nemmeno `app.db-wal` e `app.db-shm` di SQLite. **Estrai l'archivio** lì; un archivio sicuro viene prima decifrato nel suo zip ([Decifrare un archivio sicuro](secure.md#backup-decrypt)).
3. **`secrets/` nella directory dei dati**: rimettilo dalla copia salvata separatamente. Lo zip di un archivio sicuro con la chiave porta già `secrets/instance.key`: assegna alla cartella il modo `0700` e al file `0600` (`chmod`), altrimenti il log di avvio mostra un avviso.
4. **Avvia LibreFolio**, la versione che ha creato l'archivio o una più recente: le migrazioni in attesa vengono eseguite da sole all'avvio.

Da sapere:

- ⛔ LibreFolio non retrocede mai un database: un archivio di una versione più recente richiede quella versione o una più recente, e una versione più vecchia di LibreFolio non si avvia su di esso. `backup inspect` mostra la versione che ha creato l'archivio; `backup restore --dry-run` lo rifiuta con `revision_unknown`.
- 🧹 Il `manifest.json` lasciato nella radice della directory dei dati è innocuo: puoi eliminarlo.
- 👤 Con Docker, il container assegna la directory dei dati al suo utente a ogni avvio: il proprietario dei file estratti non importa. Su un'installazione host, estrai come l'utente che esegue LibreFolio.
- 🗝️ La chiave di un archivio sicuro funziona solo dove non sono impostate né `LIBREFOLIO_INSTANCE_KEY` né `LIBREFOLIO_INSTANCE_KEY_FILE`: una chiave impostata lì prevale su `secrets/instance.key`.
- ⛔ Non metterla mai al posto di una chiave già in uso: ciò che è stato salvato con quella chiave diventerebbe illeggibile. Un'installazione con una propria chiave accetta l'archivio con [`backup restore`](restore.md#backup-restore), che cifra nuovamente i segreti salvati.
