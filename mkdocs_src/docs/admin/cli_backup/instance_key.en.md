# 🗝️ The Instance Key of Another Installation {: #backup-restore-instance-key }

**Where: terminal of the server, LibreFolio folder**, with the key file outside the data directory (Docker: a secret only root reads, [Back Up with Docker](docker.md#backup-docker)).

```bash
# A clear archive of another installation, with the instance key of that installation
pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --instance-key-file ~/old-instance.key
```

Result: the check re-encrypts on the copy the saved plugin secrets (such as the API key of a data source) with this instance's key, which stays as it is.

It is needed because a clear archive leaves the instance key out, and so does a secure archive whose key came from the environment: its saved secrets open only with the key of the installation that made it. It works with or without `--dry-run`.

- 📁 The report says `Instance key: not included; given with --instance-key-file`, then `Saved provider keys: <n> re-encrypted with this instance's key`.
- 📄 **The file**: a copy of the old installation's `secrets/instance.key`, the file of its `LIBREFOLIO_INSTANCE_KEY_FILE` as it is, or the value of its `LIBREFOLIO_INSTANCE_KEY` written into a file as it was in the variable, spaces included.
- ✂️ Only a byte order mark at its start and the line breaks at its end are dropped, as for `--password-file`: a key that worked as a variable works the same in the file.
- 🔑 Read first, as the user who started the command, before the switch to the owner of the data directory, like `--password-file`: with `docker compose exec` a Docker secret only root reads works. Same rule as `--password-file`, «A file the command can trust» in [A Secure Archive](secure.md#backup-secure): keep it outside the data directory.
- 🙈 The key is never printed. Only the command line takes it: the web interface does not, and a restore from Settings › Administration › Backup counts those secrets as unreadable.
- ℹ️ An archive with its own key is restored with that one, whatever the file holds: `ℹ️ The archive carries its own instance key: --instance-key-file is not used`.
- ⚠️ A key that reads no saved secret is not the key of the installation that made the backup: `⚠️ The key given with --instance-key-file reads none of the saved provider keys: it is not the key of the instance this backup came from`, before the line that counts them.
- ⚠️ If this instance's key cannot be used, or there is none and the check cannot create it (`secrets/` not writable), nothing is re-encrypted, whatever the key given: `⚠️ This instance's own key cannot be used, so nothing was re-encrypted with the key given: <problem>`.
    - `<problem>` is the start log's `The instance key cannot be used: …` (see [Startup Checks](../configuration_security/startup_checks.md#startup-checks)), or, without a key, `<path>: there is no instance key yet, and it could not be created`.
- ♻️ The secrets already under this instance's key, as in an archive of this same instance, stay as they are.
- ❌ It exits with `1`, before checking anything, when the file does not give the key: `❌ instance key file: <path> does not exist (instance_key_unreadable)`. In place of `does not exist`, the message can say:
    - `cannot be read (…)`, `is empty or blank`, `is not UTF-8 text`, `is not a regular file`;
    - `is larger than 65536 bytes, too large for a secret`;
    - `goes through a link inside the data directory: give the file itself, from outside it`.
- ❌ A key shorter than 32 characters stops it before the copy is made: `❌ The instance key given is too short: an instance key has at least 32 characters (instance_key_invalid)`.
