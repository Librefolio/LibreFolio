# 🚚 Use an Archive on Another Installation {: #use-an-archive-on-another-installation }

[`backup restore`](restore.md#backup-restore) restores an archive on the installation where you run it, with that installation's `secrets/`. To start another installation by hand on the data of an archive instead, with the `secrets/` of the installation that made it, for example when you move LibreFolio:

1. **Installation that receives the data, terminal**: first, check the archive with `backup restore <archive> --dry-run` ([Try a Restore on a Copy](dry_run.md#backup-restore-dry-run)): without changing anything, it tells you whether that LibreFolio takes the archive, which migrations it will apply and which administrators you will sign in with. Then **stop LibreFolio**.
2. **Empty data directory** (`LibreFolio-data/` with Docker Compose): if it holds anything, move it aside first: nothing of the old data may mix with the archive's, not even SQLite's `app.db-wal` and `app.db-shm`. **Unzip the archive** there; a secure archive is decrypted into its zip first ([Decrypt a Secure Archive](secure.md#backup-decrypt)).
3. **`secrets/` in the data directory**: put it back from the copy saved separately. The zip of a secure archive with the key already brings `secrets/instance.key`: give the folder mode `0700` and the file `0600` (`chmod`), otherwise the start log shows a warning.
4. **Start LibreFolio**, the version that made the archive or a newer one: the pending migrations run by themselves at start.

Good to know:

- ⛔ LibreFolio never downgrades a database: an archive of a newer version needs that version or a newer one, and an older one does not start on it. `backup inspect` shows the version that made the archive; `backup restore --dry-run` refuses it with `revision_unknown`.
- 🧹 The `manifest.json` left at the root of the data directory is harmless: you can delete it.
- 👤 With Docker, the container gives the data directory to its user at every start: the owner of the unzipped files does not matter. On a host installation, unzip as the user that runs LibreFolio.
- 🗝️ The key of a secure archive works only where neither `LIBREFOLIO_INSTANCE_KEY` nor `LIBREFOLIO_INSTANCE_KEY_FILE` is set: a key set there wins over `secrets/instance.key`.
- ⛔ Never put it in place of a key already in use: what was saved with that key would become unreadable. An installation with its own key takes the archive with [`backup restore`](restore.md#backup-restore), which re-encrypts the saved secrets.
