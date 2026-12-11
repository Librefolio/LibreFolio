# 🗝️ La chiave dell'istanza di un'altra installazione {: #backup-restore-instance-key }

**Dove: terminale del server, cartella di LibreFolio**, con il file della chiave fuori dalla directory dei dati (Docker: un Docker secret che solo root legge, [Eseguire il backup con Docker](docker.md#backup-docker)).

```bash
# A clear archive of another installation, with the instance key of that installation
pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --instance-key-file ~/old-instance.key
```

Risultato: il controllo cifra nuovamente sulla copia i segreti salvati dei plugin (come la chiave API di un'origine dati) con la chiave di questa istanza, che resta com'è.

È necessario perché un archivio in chiaro lascia fuori la chiave dell'istanza, e così fa un archivio sicuro la cui chiave proveniva dall'ambiente: i suoi segreti salvati si aprono solo con la chiave dell'installazione che lo ha creato. Funziona con o senza `--dry-run`.

- 📁 Il report dice `Instance key: not included; given with --instance-key-file`, poi `Saved provider keys: <n> re-encrypted with this instance's key`.
- 📄 **Il file**: una copia del `secrets/instance.key` della vecchia installazione, il file del suo `LIBREFOLIO_INSTANCE_KEY_FILE` così com'è, oppure il valore del suo `LIBREFOLIO_INSTANCE_KEY` scritto in un file così come era nella variabile, spazi inclusi.
- ✂️ Vengono eliminati solo un byte order mark iniziale e le interruzioni di riga finali, come per `--password-file`: una chiave che funzionava come variabile funziona allo stesso modo nel file.
- 🔑 Letto prima, come l'utente che ha avviato il comando, prima del passaggio al proprietario della directory dei dati, come `--password-file`: con `docker compose exec` funziona un Docker secret che solo root legge. Stessa regola di `--password-file`, «Un file di cui il comando può fidarsi» in [Un archivio sicuro](secure.md#backup-secure): tienilo fuori dalla directory dei dati.
- 🙈 La chiave non viene mai stampata. Solo la riga di comando la accetta: l'interfaccia web no, e un ripristino da Impostazioni › Amministrazione › Backup conta quei segreti come illeggibili.
- ℹ️ Un archivio con la propria chiave viene ripristinato con quella, qualunque cosa contenga il file: `ℹ️ The archive carries its own instance key: --instance-key-file is not used`.
- ⚠️ Una chiave che non legge alcun segreto salvato non è la chiave dell'installazione che ha creato il backup: `⚠️ The key given with --instance-key-file reads none of the saved provider keys: it is not the key of the instance this backup came from`, prima della riga che li conta.
- ⚠️ Se la chiave di questa istanza non può essere usata, oppure non ce n'è e il controllo non riesce a crearla (`secrets/` non scrivibile), nulla viene cifrato nuovamente, qualunque sia la chiave fornita: `⚠️ This instance's own key cannot be used, so nothing was re-encrypted with the key given: <problem>`.
    - `<problem>` è il `The instance key cannot be used: …` del log di avvio (vedi [Controlli all'avvio](../configuration_security/startup_checks.md#startup-checks)) o, senza chiave, `<path>: there is no instance key yet, and it could not be created`.
- ♻️ I segreti già sotto la chiave di questa istanza, come in un archivio di questa stessa istanza, restano come sono.
- ❌ Esce con `1`, prima di verificare qualsiasi cosa, quando il file non fornisce la chiave: `❌ instance key file: <path> does not exist (instance_key_unreadable)`. Al posto di `does not exist`, il messaggio può dire:
    - `cannot be read (…)`, `is empty or blank`, `is not UTF-8 text`, `is not a regular file`;
    - `is larger than 65536 bytes, too large for a secret`;
    - `goes through a link inside the data directory: give the file itself, from outside it`.
- ❌ Una chiave più corta di 32 caratteri lo ferma prima che la copia venga creata: `❌ The instance key given is too short: an instance key has at least 32 characters (instance_key_invalid)`.
