# ⌨️ Make a Backup from the Command Line {: #command-line }

`backup create` writes the same archive as the app, from a terminal on the server: the way for scripts and backups on a schedule. Every option, warning and error: [Back Up the Instance](../cli_backup/index.md#backup) and [Back Up with Docker](../cli_backup/docker.md#backup-docker) in CLI Admin Tools: Backups.

---

## ⬇️ Make It {: #make-it }

**In the server's terminal**, from the folder with `docker-compose.yml` (Docker) or from the LibreFolio folder (host installation):

```bash
# Docker: the archive appears in its own folder of ./LibreFolio-data/backups/ on the host
docker compose exec librefolio python dev.py backup create

# Host installation: the archive goes into its own folder of backups/ in the data directory
pipenv run ./dev.py backup create
```

The command prints the path of the archive and its `SHA-256:`.

- 🗃️ Without `--output`, the archive stays on the server, in a folder of its own inside `backups/` ([Backups on the Server](kept.md#kept-backups)).
- 📁 `--output` (`-o`) copies the archive into another folder that already exists, or under a name of your own; nothing stays in `backups/`. With Docker the path is inside the container: use a folder mounted from the host.
- 🔒 Only the owner of the archive can read it (`0600`): with Docker, the container's user.

---

## 🔐 A Secure Backup {: #secure-cli }

`--encrypt` makes a [secure backup](secure.md#secure), `librefolio-backup-<date>-<time>.lfbk`, and asks the password twice at the terminal:

```bash
docker compose exec librefolio python dev.py backup create --encrypt
```

Without a terminal, give the password in one of two ways; either one makes the backup secure by itself, with or without `--encrypt`:

| Option | Where the password comes from |
| --- | --- |
| `--password-file FILE` | A file with the password alone, such as a Docker secret; the line breaks at its end do not count |
| `--password-stdin` | One line of the standard input, from a pipe; at a terminal, the command asks it without showing it |

- 🙈 There is no `--password`: every user of the server reads the commands that run (`ps`), and the shell keeps them in its history.
- 📏 The password follows the rules of Settings › Administration › Backup: at least 12 characters, an uppercase letter, a lowercase letter, a digit and a symbol. Otherwise the command stops before writing anything: `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: min_length, digit)`.
- 🤖 Without a terminal (cron, script), `--encrypt` alone stops: `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`.

---

## 🐳 The Password as a Docker Secret {: #docker-secret }

1. **Next to `docker-compose.yml`**, write the password alone in a file, such as `backup_password.txt`, never in `LibreFolio-data/` (whoever had the data would have the password too). Then `chmod 600 backup_password.txt`, and keep a copy of the password elsewhere: lost, it cannot be recovered.
2. **In `docker-compose.yml`**, add the marked lines and leave the rest of the service as it is. If the file already has `secrets:` lists, such as for `JWT_SECRET_FILE` («Secrets in Files» in [Environment Variables](../configuration/index.md)), add the lines to them.

    ```yaml
    services:
      librefolio:
        secrets:                              # added
          - backup_password                   # added
    secrets:                                  # added
      backup_password:                        # added
        file: ./backup_password.txt           # added
    ```

    Run `docker compose up -d`: the container is recreated with the secret.

3. **In the server's terminal**, make the backup with the path of the secret in the container:

    ```bash
    docker compose exec librefolio python dev.py backup create --password-file /run/secrets/backup_password
    ```

---

<nav class="lf-step-nav" markdown>
[← Overview](index.md){ .lf-step-nav__prev }
[2. Check a Backup →](check.md){ .lf-step-nav__next }
</nav>
