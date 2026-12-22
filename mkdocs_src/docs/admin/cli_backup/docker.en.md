# 🐳 Back Up with Docker {: #backup-docker }

**Where: terminal of the server, folder of `docker-compose.yml`.** The command runs inside the container, where the data directory is `/app/backend/data/prod-docker`.

```bash
# Write an archive: on the host, it appears in its own folder of ./LibreFolio-data/backups/
docker compose exec librefolio python dev.py backup create

# Check it, with its path inside the container
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Try a restore of it on a copy: the instance stays as it is
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip --dry-run

# Restore it: the same check, then type "restore" to confirm
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Restart the container: its start applies the restore
docker compose restart librefolio

# Then see how it went
docker compose exec librefolio python dev.py backup pending
```

Result: as on the host; the archive of `backup create` is in a folder of its own, such as `/app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/`, that is `./LibreFolio-data/backups/` on the host.

- 👤 `docker compose exec` runs as root: the command switches to the owner of the data directory, `backup decrypt` included, and what it writes belongs to the server's user.
- 🛑 If it cannot switch, it stops and asks you to run it as that user: `docker compose exec --user <uid>:<gid> librefolio python dev.py backup create`, with the numbers from the message.
- 📂 `-o` and the archives of `inspect` and `restore` are paths inside the container. An archive that is on the host: copy it into `LibreFolio-data/` first, for example into `LibreFolio-data/backups/`.
- 💾 An archive to write outside `LibreFolio-data/backups/`: a folder mounted from the host, writable by the server's user; anywhere else it stays inside the container and is lost when the container is recreated.
- 🔑 `restore` and `decrypt` read the archive as the server's user: one written by `backup create` is fine, one you copied must be readable by that user, otherwise `archive_unreadable`. With the official image, `sudo chown 1000:1000 <archive>` on the host.
- ⌨️ `docker compose exec` gives the command a terminal to ask on. Without one, for example `docker compose exec -T` in a script, add `--yes`.
- 🔐 [Secure archive](secure.md#backup-secure): `--encrypt` asks the password on that terminal. With `-T`, for example from cron, use `--password-file` and a Docker secret, such as `/run/secrets/backup_password`: [the example](../backup_restore/create_cli.md#command-line) in Backup, Restore and Moving Your Instance shows the lines to add to `docker-compose.yml`.
- 🔓 The zip of `backup decrypt` belongs to the server's user: give it an `-o` that user can write, in `LibreFolio-data/backups/` or in a folder mounted from the host. For example:

    ```bash
    docker compose exec librefolio python dev.py backup decrypt /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.lfbk -o /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500.zip
    ```

- 🔏 [Sealed archive](sealed.md#backup-sealed), without a terminal: `docker compose exec -T librefolio python dev.py backup create --sealed` reads `LIBREFOLIO_BACKUP_RECIPIENTS` from the container's environment, which `env_file: .env` fills; after a change of `.env`, `docker compose up -d` recreates the container.
- 🗝️ To open one in the container, give `--identity-file` a path inside it; better, open it on your computer, where the private key is ([Open a Sealed Backup](../backup_sealed.md#sealed-open)).
- 🔁 After a first start that fails on the restored data, the container restarts by itself (`restart: unless-stopped`, in both compose files LibreFolio ships), and that start puts the data back as it was, from the safety backup.
- ♻️ A restore waiting for the next start keeps its checked copy inside the container: apply it with `docker compose restart librefolio`, never with `docker compose down` or an `up -d` that recreates the container.
- 🔒 On the host, the archives belong to the container's user, and only that user reads them: with another host user, copy them with `sudo cp -a`.
- 💻 From a source checkout, `./dev.py docker exec backup create` does the same.
