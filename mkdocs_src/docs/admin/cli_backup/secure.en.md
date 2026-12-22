# 🔐 A Secure Archive {: #backup-secure }

**Where: terminal of the server, LibreFolio folder** (Docker, from cron: `-T` and a secret, [Back Up with Docker](docker.md#backup-docker)).

```bash
# The password is asked twice at the terminal
pipenv run ./dev.py backup create --encrypt

# The password read from a file that holds it alone (with Docker, a secret: /run/secrets/…)
pipenv run ./dev.py backup create --password-file ~/.librefolio-backup-password

# The password read from the standard input, such as from a password manager
pass show librefolio/backup | pipenv run ./dev.py backup create --password-stdin
```

Result: `librefolio-backup-20261015-121500.lfbk`, the zip that `backup create` writes without a password, encrypted with yours.

```mermaid
flowchart LR
    Z["The zip of<br/>backup create"] --> E["Encrypted with<br/>your password"]
    E --> L[".lfbk"]
    L -- backup decrypt --> Z2["The zip again"]
    L -- backup restore --> R["Restored as it is"]
```

The password is the only way from a `.lfbk` back to its zip: a lost password cannot be recovered.

Only that password opens it, and LibreFolio does not recover a lost password: the command ends like a normal backup, with the reminder `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.` What it protects and what it does not: [Secure Backups](../backup_restore/secure.md#secure).

---

## 🔑 Where the Password Comes From {: #secure-password }

Never from the command line, which every user of the server reads (`ps`) and the shell keeps in its history. There is no `--password`, and the password options have no abbreviated form.

### `--encrypt` {: #secure-encrypt }

The password is typed at the terminal, twice.

**Default**: off: without one of these three options, `backup create` writes a zip.

### `--password-file FILE` {: #secure-password-file }

The text of the file, without the byte order mark at its start and the line breaks at its end, as for [Secrets in Files](../configuration_secrets/secrets.md#secret-files): a file with the password alone, such as a Docker secret.

**Default**: off. A relative path starts at the project root.

### `--password-stdin` {: #secure-password-stdin }

One line of the standard input, without its line break, such as from a pipe.

**Default**: off. At the terminal it is asked as without the option, hidden, twice for `create`: typed there as a line it would show.

`--password-file` and `--password-stdin` exclude each other, and either one makes the archive secure without `--encrypt`.

---

## 💡 Good to Know {: #secure-good-to-know }

- 📄 **A file the command can trust.** The file of `--password-file`, like that of `--instance-key-file` ([The Instance Key of Another Installation](instance_key.md#backup-restore-instance-key)), must be a regular file.
    - A FIFO, a folder or a device is refused at once, without reading it: `❌ password file: <path> is not a regular file (password_unreadable)`.
    - As root, for example with `docker compose exec`, a path that goes through a link inside the data directory is refused too, because LibreFolio's user could point it to a file only root reads: `❌ password file: <path> goes through a link inside the data directory: give the file itself, from outside it (password_unreadable)`.
    - A link elsewhere is followed, as Kubernetes secrets are; Docker and Compose secrets are plain files.
    - For `--instance-key-file`, the same lines start with `instance key file:` and end with `(instance_key_unreadable)`.
- 📏 **The rules**: as for an account password, at least 12 characters with an uppercase letter, a lowercase letter, a digit and a symbol (classes counted in Unicode as for the accounts), at most 1024. Checked before the backup starts: a password that breaks one writes nothing.
- 🗝️ **The instance key**: `secrets/instance.key` is in the archive when LibreFolio generated the key and can use it; never a key from `LIBREFOLIO_INSTANCE_KEY` or `LIBREFOLIO_INSTANCE_KEY_FILE`.
- ⚠️ A generated key that cannot be used (damaged, out of reach, over 4096 bytes, more than a restore reads back) is left out with `⚠️ The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`; the archive is written all the same.
- 💽 **Space**: the encryption (`… encrypting`, after the usual phases) writes the `.lfbk` beside the zip in the [work folder](../filesystem.md#work-folder): the zip's size is needed there again, plus 64 MB, otherwise `❌ Backup failed (backup_no_space): not enough free space`.
- 🧹 The zip is removed once encrypted, or if the backup fails. After an abrupt interruption (power cut, `kill -9`), the next start of LibreFolio ends that backup as interrupted and empties its work folder, zip and copy of the database included.

??? note "❌ Password errors — what the messages mean"

    Nothing is written, exit code `1`.

    - `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`: `--encrypt` without a terminal to ask on, for example in cron. Empty password typed at the terminal: `❌ No password was typed (password_required)`; empty line through a pipe with `--password-stdin`: `❌ The standard input carried no password (password_required)`.
    - `❌ The two passwords differ (password_mismatch)`.
    - `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: <rules>)`: the codes of the rules broken, in this order: `min_length`, `uppercase`, `lowercase`, `digit`, `special`.
    - `❌ The password is longer than 1024 characters (password_too_long)`.
    - `❌ password file: <path> does not exist (password_unreadable)`, or `cannot be read (…)`, `is empty or blank`, `is not UTF-8 text`, `is larger than 65536 bytes, too large for a secret`, `is not a regular file`, `goes through a link inside the data directory: give the file itself, from outside it` («A file the command can trust» above).

    Both password options together, or an option that does not exist such as `--password`, stop the command before it starts, with the usage line and exit code `2`.

## 🔓 Decrypt a Secure Archive {: #backup-decrypt }

**Where: any installation**, server running or stopped; it needs no data directory. Docker: [inside the container](docker.md#backup-docker), with `-o` where the server's user can write.

```bash
# The zip inside a secure archive, to use it by hand
pipenv run ./dev.py backup decrypt /mnt/nas/librefolio/librefolio-backup-20261015-121500.lfbk -o /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
```

Result: the zip held in the [secure archive](#backup-secure), the one `backup create` writes without a password, with `secrets/instance.key` if the secure archive holds the key.

- ✅ It ends with `✅ Decrypted: <path> (<size>)` and `🔒 It holds every user's data in clear: keep it private, and remove it once used.`; with the instance key, a last line: `🔑 It also holds the instance key: with it, every saved provider key can be read.`
- ♻️ `inspect` and `restore` take that zip as any other, and its key still re-encrypts the saved secrets. To restore a secure archive it is not needed: `backup restore` takes the `.lfbk` as it is.
- 🔒 The zip holds every user's data in clear, and only its owner reads it (`0600`): the user who ran the command, or the server's user when the command switched to it.
- 👤 Where there is a data directory and you run it as root, for example with `docker compose exec`, it reads `--password-file` first as root (a root Docker secret works), then switches to the owner of the data directory, as the other commands do.
- 📂 So the zip belongs to the server's user, and `-o` must be writable by that user ([Back Up with Docker](docker.md#backup-docker)). If it cannot switch, it stops before reading the archive or asking the password: `❌ cannot switch to the owner of <path> (<uid>:<gid>): <reason>. Run the command as that user.`
- ❌ It exits with `1` when:
    - it cannot read the file, such as one only root reads once switched to the server's user: `❌ Cannot read <path>: <reason> (archive_unreadable)`, before the password;
    - the file is not a secure archive: `❌ <path> is not a secure backup: a plain .zip needs no decrypting (not_an_envelope)`;
    - the password does not open it (`wrong_password`), it is damaged (`envelope_damaged`: nothing is left at `-o`) or it comes from a newer LibreFolio (`envelope_unsupported`);
    - it cannot write at `-o`: `❌ Cannot write <path>: <reason>`, once the password is given; nothing is left there.

### `-o`, `--output FILE` {: #decrypt-output }

The zip's file, which must not exist yet. An existing one is refused before the password, `❌ <path> already exists: choose another name`, nothing written.

**Default**: none, the option is required. A relative path starts at the project root, as with `create`.

### `--password-file FILE`, `--password-stdin` {: #decrypt-password }

The password, from a file or from the standard input ([Where the Password Comes From](#secure-password)).

**Default**: asked once at the terminal.

### `--identity-file FILE` {: #decrypt-identity }

The private key of a [sealed archive](sealed.md#backup-sealed).

**Default**: none.
