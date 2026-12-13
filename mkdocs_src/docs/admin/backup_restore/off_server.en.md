# 🗄️ Copies off the Server {: #keep-copies }

`backups/` is in the data directory, on the same disk: a backup there does not survive the loss of the disk. An archive downloaded from Settings is already off the server; from the command line, write the archives to another disk, a NAS or off-site, on a schedule.

---

## 🌙 Every Night with cron {: #cron }

**In the `crontab` of the user that runs LibreFolio** (`crontab -e`), every night at 03:30:

=== "Host installation"

    `--output` writes the archive straight to the NAS:

    ```text
    30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /mnt/nas/librefolio/
    ```

=== "Docker"

    Add `-T`: cron gives the command no terminal. The archive lands in a folder of its own in `LibreFolio-data/backups/`, where the [automatic clean-up](kept.md#backup-cleanup), once set, keeps the disk from filling up: copy it elsewhere with your usual tool.

    ```text
    30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create
    ```

**[Secure](secure.md#secure) archives**: add `--password-file` with a file that holds the password, since cron has no terminal to ask on. With Docker, the secret of [The Password as a Docker Secret](create_cli.md#docker-secret):

```text
30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create --password-file /run/secrets/backup_password
```

- 📁 The folder of `--output` must exist when the command runs: mount the NAS first. A path that is not an existing folder becomes the name of the archive.
- 🔢 The command prints what it did and exits with `1` when the archive is not where you asked: keep the output, or have cron mail it to you.
- 🧭 cron has a short `PATH`: if it does not find `pipenv` or `docker`, write the full path (`command -v pipenv` prints it).
- 🗑️ LibreFolio deletes none of these archives: remove the old ones yourself. Keep several, and the last one made before each update.
- 🔑 Keep a copy of `.env` too, as private as the archives: no archive holds it. And a copy of `secrets/`, unless your archives are secure: a clear or [sealed](../backup_sealed.md#sealed) one leaves the instance key out ([The Instance Key](instance_key.md#instance-key)).
- 🔏 Nightly archives that the server itself cannot open, without a password file on its disk: [Every Night with cron](../backup_sealed.md#sealed-cron), in Sealed Backups.

---

## 🧰 Backups with restic or Backrest {: #restic }

LibreFolio writes the archive; a backup tool takes it off-site and keeps a history of it. [restic](https://restic.net/) copies a folder, encrypted, to S3, Backblaze B2, SFTP and more, and forgets the old copies by a rule of yours. [Backrest](https://github.com/garethgeorge/backrest) is a web interface for restic, with its own scheduler; both only read the folder of the archives.

Nightly recipe, host installation. **In a private file** (`chmod 600`), restic's variables:

```bash
# /etc/librefolio-restic.env: where the copies go, and the file with restic's password
RESTIC_REPOSITORY=sftp:backup@nas.example:/srv/restic/librefolio
RESTIC_PASSWORD_FILE=/root/.restic-librefolio-password
```

**In the `crontab`**:

```text
30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /var/backups/librefolio/ && . /etc/librefolio-restic.env && restic backup /var/backups/librefolio/ && restic forget --keep-daily 7 --keep-weekly 4 --prune && find /var/backups/librefolio/ -name 'librefolio-backup-*' -mtime +2 -delete
```

The line makes the archive, sends the folder, keeps seven daily and four weekly copies in the repository and removes the local archives older than two days.

- 🐳 **With Docker**, make the archive with the Docker line of [Every Night with cron](#cron) and give restic the host folder `LibreFolio-data/backups/`.
- 🖥️ **With Backrest**, add a plan on that folder, with its schedule and retention, and leave `backup create` in cron.
- 🔐 **restic's password is a key to all your data**: whoever holds it reads every copy. Keep it as private as the password of a [secure backup](secure.md#secure), with a copy elsewhere: lost, the repository cannot be read any more.
- 🔑 **No public key.** restic uses its password to write as well as to read: the server that sends the copies can also read them. If that is a problem, send [sealed backups](../backup_sealed.md#sealed-cron) (`--sealed`), which only your private key opens. [Secure backups](secure.md#secure) (`--password-file`) work too, but their password sits in a file on the same server.
- 📦 **Little to deduplicate.** Every archive is compressed, a secure one is encrypted: restic stores each archive almost whole. Plan the repository's space for the copies you keep.
- 🧪 **Try a restore before you need one.** `restic restore latest --target /tmp/librefolio-check`, then check the archive with [`backup restore --dry-run`](check.md#check).
