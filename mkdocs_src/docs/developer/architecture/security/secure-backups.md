# 🔐 Secure Backups (`.lfbk`) {: #secure-backups }

A secure backup is the zip of a clear backup, encrypted with a password its maker chooses. The envelope, `.lfbk`, is
LibreFolio's own, built from standard pieces of `cryptography`: scrypt and AES-256-GCM. A password-protected zip is
not used: only some tools open it (7-Zip, Keka), and its key derivation is weak.

- **Without a password** the backup is the plain zip.
- **The hosting panel's routes never take a password.** They hand out a plain zip or, with
  `LIBREFOLIO_BACKUP_RECIPIENTS`, a [sealed backup](sealed-backups.md#sealed-backups): an `.lfbk` whose random
  password is encrypted for the provider's key.
- **Where.** The format is `backend/app/services/platform/instance_backup/envelope.py`; what the administrator sees is
  [Secure Backups](../../../admin/backup_restore/secure.md#secure).

```mermaid
flowchart LR
    PW[Password, NFC] -->|scrypt + salt| D[48 derived bytes]
    D -->|bytes 0–31| K[AES-256 key]
    D -->|bytes 32–47| C[Check value]
    Z[Clear zip: data, manifest, instance key entry] --> S[1 MiB chunks]
    K --> S
    H[52-byte header: salt, cost, check value] -->|associated data| S
    C --> H
    H --> F[.lfbk file]
    S --> F
```

---

## 📦 The Envelope Format {: #lfbk-envelope }

**The header** is 52 bytes, big-endian (`struct` format `>4sBBBBB16s16sI7s`), and is the associated data of every
chunk.

| Bytes | Field | Written | Accepted when read |
|-------|-------|---------|--------------------|
| 0–3 | Magic | `LFBK` (`MAGIC`) | Only `LFBK`, and 52 bytes at least: otherwise `envelope_damaged` |
| 4 | Format version | `1` (`FORMAT_VERSION`) | `1`: otherwise `envelope_unsupported` |
| 5 | KDF id | `1`, scrypt (`KDF_SCRYPT`) | `1`: otherwise `envelope_unsupported` |
| 6 | log2(n) | `15` (`LOG2_N`) | 14 to 16 |
| 7 | r | `8` (`R`) | 1 to 8 |
| 8 | p | `1` (`P`) | 1 to 2 |
| 9–24 | Salt | 16 random bytes | Any |
| 25–40 | Check value | Bytes 32–47 of the derivation | Compared in constant time |
| 41–44 | Chunk size (u32) | `1 << 20`, 1 MiB (`CHUNK_SIZE`) | 64 KiB to 16 MiB |
| 45–51 | Nonce prefix | 7 random bytes | Any |

- **Bounds before any derivation.** `EnvelopeHeader.from_bytes()`, behind `read_header()` and `unlock()`, checks the
  header before scrypt runs: a cost or a chunk size out of bounds is `envelope_unsupported`. A hostile or newer header
  never makes a reader spend more than 64 MiB (128 · r · 2^log2(n), twice what is written) or work for minutes.
- **Refused fast.** A header that asks `log2(n) = 30` is refused in milliseconds. `encrypt_file()` checks the header
  it writes against the same bounds.
- **The key.** `Scrypt(salt, length=48, n=2**log2_n, r, p)` of `cryptography`, on
  `unicodedata.normalize("NFC", password).encode("utf-8")`: a composed and a decomposed accent give one key (NFC, not
  NFKC). Bytes 0–31 are the AES-256 key, bytes 32–47 the check value.
- **A wrong password is told at once.** The check value is kept in the header and compared with
  `hmac.compare_digest()` before any chunk is read (`wrong_password`). A changed salt, cost or check value reads as
  `wrong_password` too, by design.
- **The cost.** The written cost takes 32 MiB and about a tenth of a second, once per backup and once per check, so a
  small machine's memory is enough.

**The chunks** (STREAM):

- The archive is cut into chunks of `chunk_size` bytes, at least one. The last one holds the rest, and is empty only
  for an empty file; a size that is a multiple of the chunk size ends on a full chunk.
- Each chunk is sealed with `AESGCM(key).encrypt(nonce, chunk, header)` and written in order after the header, the
  chunk followed by its 16-byte tag.
- The 12-byte nonce is the prefix (7 bytes), the chunk's counter (u32, big-endian, from 0) and a flag: `0x01` on the
  last chunk, `0x00` on the others.

**Every tampering makes a tag fail** (`envelope_damaged`):

- a changed byte or tag;
- two chunks swapped; a chunk dropped, repeated, or appended after the last;
- a file cut at or inside a chunk (the chunk now last was not sealed as last, or is shorter than a tag);
- a chunk size or a nonce prefix changed in the header.

`decrypt_file()` also compares the first 52 bytes of the file with the header `unlock()` read, so a file replaced in
between is refused before its first chunk.

**The files.**

- `encrypt_file()` and `decrypt_file()` stream with constant memory. They write through `<name>.part` in the output's
  folder (`_NewFile`): created exclusively (`O_CREAT | O_EXCL | O_NOFOLLOW`), mode `0600`, fsynced, renamed onto the
  final name, the folder fsynced.
- An output that already exists is `FileExistsError`, and nothing is written. On any failure the `.part` is removed
  and the output does not exist.
- The salt and the prefix come from `secrets.token_bytes()`, so two encryptions of one archive differ. The `salt`,
  `nonce_prefix` and `log2_n` keywords of `encrypt_file()` are for tests.
- `encrypt_file()` returns the envelope's size and SHA-256 (`EncryptedFile`).

**The codes.** `EnvelopeError.code` is `wrong_password`, `envelope_damaged` or `envelope_unsupported`; the messages
hold no path and no secret.

## 🚀 Starting a Backup {: #backup-start }

`job_views.start_job()` serves `POST /backup/instance` and the hosting panel's `POST /backup/panel/jobs` alike.
`jobs.start_backup()` creates the job's folder and its first state before the thread runs.

**A hosting panel's backup is temporary.** A backup that ends `done` is kept, moved to `backups/<kept name>/` among the
owner's backups, except two: the command line's with `--output` (`keep=False`) and every backup of an origin of
`jobs.TEMPORARY_ORIGINS`, the hosting panel's. Such a job keeps its state in `backups/.jobs/<id>/` and its archive in
its [work folder](../database/data_directory.md#work-folder), `<work>/jobs/backup-<id>/`, never on the data directory:

- the panel follows, downloads and deletes it by its id as before (`DELETE` answers `204`, or `404`
  `backup_job_not_found` once it is gone);
- it is never in `GET /backup/instance/jobs` and never counts in the clean-up of the kept backups, so it neither stays
  as «the latest backup» nor pushes the owner's backups out;
- its archive counts neither in the space used nor against `LIBREFOLIO_STORAGE_LIMIT_MB` (`storage_usage.py` measures
  the data directory), and any start of the server removes it with the rest of the work folder;
- `JOB_RETENTION` (one hour) after its end it expires, and the first of these removes it: a read of the job, the next
  start of a backup, the startup sweep, or the scheduler's run, which calls `jobs.remove_expired_jobs()` every
  `TICK_SECONDS` (60 s). While the instance is awake a panel's job nobody deleted is gone about a minute after its hour;
  an instance that sleeps removes it at its first run after waking up.

| Case | Answer |
|------|--------|
| A full disk or quota while the folder or state is created (`jobs.out_of_space()`) | `507` `backup_no_space`, `Not enough free space to start the backup`; a warning in the log, `Instance backup could not start: not enough free space` |
| Another backup is running | `409` `backup_busy` |
| Any other failure | `500` `backup_folder_unusable` or `backup_failed` |

**Who sees the running backup.** The `backup_busy` detail names it, `job_id` and `origin`, to a caller that can read
it: the Backup tab always, the hosting panel only for a backup of its own.

**How it is found.** A run records its job id in the lock it holds (`backups/.jobs/.lock`, its content) once its
first state is written. A refused start reads it back, never through a link, and names the job only while its state
says it runs.

**What the Backup tab follows** (`backupJob.svelte.ts`):

- **A clear start** follows a backup of its own kind (`ui`) whose start answer was lost, and offers it only if it ends
  clear. It keeps that adoption across a reload (`librefolio.backup.adopted`).
- **The tab's own backup** (started there) is followed as its own, never adopted: its end is offered whatever its mode.
- **A secure start never follows one.** A job records no user, so nothing tells whether that backup carries this
  password.
- **A backup of the command line or of the panel** is never followed.

**What the tab shows.** The card says only that another backup runs, or follows its own; it never shows the job's id
or origin. The tab writes them to the browser console with the state, `running`: one `console.warn` per refused start,
whatever the log level. None of the three is personal data.

### 💽 The Copy of the Database {: #backup-database-copy }

`build_archive()` archives a copy, never the live file. `_copy_of_database()` (`archive.py`) makes it with
`snapshot_database()` (`VACUUM INTO`) and describes it.

- **Up to three copies** (`_COPY_ATTEMPTS`). One that fails `PRAGMA integrity_check` is deleted and made again: a memory
  or disk error may spoil one copy of a sound database. Each failure logs a warning with its `attempt`. After the third,
  the archive holds that copy, with the warning `database_integrity`, and the instance
  [does not keep it](../database/data_directory.md#work-folder).
- **Not tried again**: broken references, which are the database's own, and a copy SQLite cannot make, which ends the
  backup as `backup_failed`.
- **The room.** The build starts when the copy fits with 64 MiB to spare, and `BackupNoSpaceError` stops it as soon as
  less than that is left while it writes the zip: the real size decides. `required_space()`, twice the database plus the
  files, is only what `space_needed` tells a hosting panel to ask for.
- **The cost.** On a 463 MB database a copy with its checks takes about 10 s, and three about 31 s. It runs in the
  backup's own thread, and another thread never waited more than 9 ms.

## 🔒 Creating a Secure Backup {: #secure-backup-creation }

The work of `jobs._run()`, when a password is given:

1. `build_archive()` writes the zip as for a clear backup, from [its copy of the database](#backup-database-copy), in
   the job's work folder `<work>/jobs/backup-<id>/` (`0700`, the zip `0600`), with the [instance key entry](#backup-instance-key-entry) when there is one to carry.
2. `_encrypt()` checks the free space for the envelope: the zip's size plus 64 MiB, or `backup_no_space`.
3. It reports the phase `encrypting` (`done_bytes` of `total_bytes`, the zip's bytes) and writes
   `librefolio-backup-<UTC>.lfbk` beside the zip.
4. The job records `encrypted: true` and the envelope's name, size and SHA-256 (`InstanceBackupJob`).
5. `_end_run()` removes the clear zip with the other work files, on success as on failure; a kept backup's `.lfbk`
   has moved to `backups/.jobs/<id>/` first (`_place_on_volume()`).

A run killed outright (a power cut, `kill -9`) removes nothing: the next read of its job, or the next start, ends it
and removes them ([What a Run Killed Outright Leaves](secure-backups-leftovers.md#backup-leftovers)).

## 🔑 The Password's Life {: #backup-password }

The password reaches only the code that needs it, and is never stored, logged or echoed.

**In the API.**

- `InstanceBackupRequest.password` (`POST /backup/instance`) and `RestoreStageRequest.password`
  (`POST /backup/restore/stage`) are `SecretStr | None`, `max_length=1024`, in models with `extra="forbid"`. No body,
  `{}` or `{"password": null}` is a clear backup.
- Both routers use `NoInputEchoRoute` (`backend/app/api/no_echo.py`, also used by the plugin settings router). A 422
  keeps `type`, `loc`, `msg` and `ctx`, and drops `input`: for a missing field that is the whole body, the password
  beside it included.

**At the creation.**

- `POST /backup/instance` checks `archive_password_problems()` first. A password that misses a rule answers `400` with
  `{"code": "password_too_weak", "message": …, "rules": […]}` in `detail`, `rules` being the codes missed, in the rules'
  order; no job starts.
- `GET /backup/instance/options` (administrators; allowed on a [blocked instance](instance-block.md#instance-block))
  gives those rules ([Password Rules](passwords.md#password-rules)).
- The password goes to the job's thread as an argument (`start_backup(password=…)`, `run_backup(password=…)` for the
  command line), never into `state.json`, the log or an exception message.

**At the restore.**

- `restore_jobs.start_check()` takes the lock of the checks. For an upload that `is_envelope()` it then works
  synchronously: `read_header()` first, so an envelope that cannot be opened asks for no password; then
  `PasswordRequiredError` without a password, or the `EnvelopeError` of `unlock()`.
- In those cases the lock is released, no check state is written and the upload is kept: a second `POST` with the
  right password needs no new upload.
- The route answers `400` `password_required`, `400` `wrong_password`, `400` `envelope_damaged` (a header cut short)
  or `409` `envelope_unsupported`.
- Otherwise the thread receives the `EnvelopeKey`, never the password. It holds the header and an `AESGCM` object; its
  `repr()` shows the version and the cost, never the key.
- A zip ignores a password. `PUT /backup/restore/upload` answers `kind`: `envelope` when the stored file starts with
  `LFBK`, `zip` otherwise.

**In the command line** (`scripts/backup_cli.py`).

- The password comes from `--password-file`, from `--password-stdin` (one line, when the standard input is not a
  terminal) or from `getpass` at a terminal (twice for `create`), never from an argument.
- `read_secret_file()` reads the file's text without a leading byte order mark and its trailing line breaks; a blank
  file is refused.
- At a terminal, `--password-stdin` takes the `getpass` path too (`_password()`): a line read there would show the
  password as it is typed, and `create` would not ask it twice.
- The subparsers of `create`, `inspect`, `restore` and `decrypt` set `allow_abbrev=False`, so `--password` is refused
  instead of being taken for one of the two options.

**Secret files read as root.** Started as root (`docker compose exec`), the commands that work on a data directory
switch to its owner (`_drop_root_privileges()`; for `decrypt`, `_decrypt_as_owner()`). They read `--password-file`
and `--instance-key-file` before the switch (`_password()`, `_instance_key_from_file()`), so a Docker secret only root
can read works.

Root then opens a path the server's user may have prepared. So the commands read it through
`read_secret_file(path, label, regular_only=True, no_links_under=<data directory>)` (`_read_secret()`):

- **One open.** `O_RDONLY|O_NONBLOCK`; the check and the read go through that descriptor, so a file swapped after the
  check is never read.
- **A regular file only.** `fstat` must find one: a FIFO, a folder or a device is refused at once,
  `<label>: <path> is not a regular file`, never waited on nor read.
- **No link inside the data directory, as root.** That user owns every folder there. The path is walked one component
  at a time, each opened with `O_NOFOLLOW` from the descriptor of the one before (`dir_fd`), so a link anywhere below
  the root, a dangling one included, is caught and its target never opened.
- **The refusal** reads
  `<label>: <path> goes through a link inside the data directory: give the file itself, from outside it`.
- **Which data directory.** The one `_decrypt_as_owner()` reads, `--test-db` included; the data directory itself may be
  a link, and a setting the command cannot use skips this check.
- **Links elsewhere are followed**, as Kubernetes mounts its secrets (`/etc/secret/pw` → `..data/pw`); Docker and
  Compose secrets are plain files. Not root, there is no privilege to borrow, and no link check.
- **The codes.** Both refusals keep the codes of an unreadable file, `password_unreadable` and
  `instance_key_unreadable`. Both options are off by default, so the startup readers (`env_secret()`, the generated
  key) are not affected.

**In the app.**

- The Backup tab empties its password fields as soon as a password is submitted (`BackupDownloadCard.svelte`,
  `RestoreFlowSteps.svelte`).
- The fields of a new secure backup and of a restore are `PasswordInput` with `neverSaved`: a plain text input drawn
  masked by CSS, `autocomplete="off"`, with the ignore attributes of the password managers. Browsers and managers, which
  look for `type="password"`, never offer to save it or fill in the account's password.
- For another try after a wrong password, `restoreFlow.svelte.ts` keeps the file and the id of its upload (state
  `password`), never the password.

## 🗝️ The Instance Key Entry {: #backup-instance-key-entry }

A secure backup can carry the instance key, `secrets/instance.key` (`INSTANCE_KEY_ENTRY` in `paths.py`), so the plugin
secrets it holds can be read on another instance.

**Written** only by a backup with a password, and only when `exportable_instance_key()` (`secure.py`) gives the key:

- `instance_key_status()` reports the source `generated` without a `problem`;
- the key `read_secret_file()` reads from the file fits an archive (`_fits_an_archive()`): at least
  `INSTANCE_KEY_MIN_LENGTH` characters and at most `INSTANCE_KEY_MAX_BYTES` (4096) bytes in UTF-8, as every restore
  reads no more (`read_instance_key()`).

A configured key (`LIBREFOLIO_INSTANCE_KEY`, its `_FILE`), no key yet, or a generated key that cannot be used gives no
entry. The last one adds the job's warning `instance_key_unusable` (`generated_key_unusable()`): the key status names a
problem, the file cannot be read, or the key is longer than that bound (the instance key's own check, a minimum
length, lets it through). The backup completes; neither function creates the key file, and neither raises.

**Announced** by the manifest, outside `manifest.files`: `instance_key: {included: true, sha256: <hex of the entry>}`
(`ManifestInstanceKey`, whose validator wants `sha256` exactly when `included`). The entry holds the key's text, UTF-8.

**Read** in any archive whose manifest announces it: a decrypted envelope, or the plain zip `backup decrypt` writes
out of one. Refusing it in a zip would refuse LibreFolio's own output; the rule that matters is the writing.
`_check_key_entry()` and `_archive_instance_key()` in `staging.py` refuse a wrong entry, and `check_archive()`, behind
`backup inspect`, expects it the same way:

| Entry | Code |
|-------|------|
| Present without the announcement | `unexpected_entry` |
| Announced and missing | `missing_entry` |
| Another SHA-256, more than 4096 bytes (`INSTANCE_KEY_MAX_BYTES`), or not UTF-8 | `checksum_mismatch` |
| A folder or a link | `not_a_file` |
| Encrypted | `encrypted_entry` |
| Another compression | `unsupported_entry` |

**Never unpacked.** The check reads it into memory (`read_instance_key()` in `archive.py`) before the unpacking;
`secrets/` is never part of the copy, and the restore never touches the live `secrets/`
([The Replacement](backup-restore-apply.md#backup-restore-swap)).

## 🔓 Checking an Envelope {: #envelope-check }

**In the app** (`staging.py`), `_decrypt()` comes first, in the phase `decrypting` (`done_bytes` of `total_bytes`,
over the envelope):

1. Free space for the envelope's size plus 64 MiB, or `no_space`.
2. `decrypt_file()` into `<work>/jobs/check-<stage id>/archive.zip` (`check_work_dir()`, `STAGE_DECRYPTED_ARCHIVE`,
   `0600` in a `0700` folder of the [work folder](../database/data_directory.md#work-folder)), through
   `archive.zip.part`. The free space of step 1 is measured there.
3. The checks of a zip follow on that archive, which is removed once unpacked; `stage_archive()` removes its folder
   when the check ends, whatever its end, still under the lock of the checks.

- A check killed outright leaves the archive, or its `.part`, until the next start
  ([What a Run Killed Outright Leaves](secure-backups-leftovers.md#backup-leftovers)).
- A chunk that fails ends the check `failed` with `envelope_damaged`, and nothing of the stage is left.
  `stage_archive(…, key=None)` on an envelope is `password_required`.
- `RestoreErrorCode` holds only these two codes of the envelope: `wrong_password` and `envelope_unsupported` are
  synchronous answers of `POST /backup/restore/stage`, never the end of a check.

**On the command line.**

- `inspect` decrypts into a folder `mkdtemp(prefix="inspect-")` of `<work>/jobs/` (made private by
  `ensure_work_subdir()`) and removes it at the end.
- A killed `inspect` leaves its folder. Before making its own, `inspect` removes the `inspect-*` folders older than an
  hour (`remove_stale_decrypt_folders()` in `leftovers.py`); a younger one may be another `inspect`'s, still running.
  Every start applies the same rule (`sweep_work_folder()`).
- `restore` decrypts through `stage_archive()`.
- `decrypt FILE -o OUT` writes `OUT` through `_NewFile`. Before it asks the password, it refuses an `OUT` that exists
  and a `FILE` that is not an envelope (`not_an_envelope`).
- Once `OUT` is written, it reads the zip's manifest; when the key is announced it adds
  `🔑 It also holds the instance key: with it, every saved provider key can be read.` (`_carries_instance_key()`). A
  manifest it cannot read adds nothing, and the command still exits with `0`.

**The secrets of the copy** (`_plugin_secrets()`, after the upgrade and the post-migration fixes). It calls the
functions of `backend/app/services/plugin_settings/crypto.py` on a `sqlite3` connection to the copy's database:

1. `count_unreadable_secrets()` with a random subkey counts every stored secret. With none, nothing more happens, and
   this instance's key is neither read nor generated.
2. `settings_subkey()` gives this instance's subkey; on `InstanceKeyError`, every secret counts as unreadable, and the
   check goes on.
3. With the archive's key, once `derive_key_from()` accepts it (`_archive_subkey()`):
   `rekey_plugin_secrets(conn, old_subkey, new_subkey)`, committed.
4. Without it: `count_unreadable_secrets(conn, settings_subkey())`.

**The rekey, row by row.** A row under the old key is decrypted with its own context and encrypted again with a fresh
nonce. A row already under this instance's key is left alone; any other stays as it is, counted unreadable. The rows
rewritten decrypt with this instance's subkey, and their `key_id` is its own.

**The report** (`StagingReport`, `RestoreStageReport`) carries `encrypted`, `secrets_rekeyed` and
`secrets_unreadable` `{system, user}` (`RestoreSecretCounts`) beside `instance_key_included`. A backup without the
plugin settings tables gives zeros. The command line prints them; the report window of the Backup tab shows
`restore-report-secrets-rekeyed` and `restore-report-secrets-unreadable`, with `data-count`, when they are not zero.

!!! example "A restore onto another instance"

    A backup from instance A holds 10 plugin secrets and carries A's key. Restored on instance B, the check re-encrypts
    the 10 rows with B's key: the report shows `secrets_rekeyed: 10`. The same backup without the key entry shows
    `secrets_unreadable` `{system: 4, user: 6}` instead: B's key cannot read those 10 rows.

## 📂 Sources and Tests {: #secure-backups-sources }

| Source | What it holds |
|--------|---------------|
| `backend/app/services/platform/instance_backup/envelope.py` | The format: the header, the key, the chunks; `is_envelope()`, `read_header()`, `unlock()`, `encrypt_file()`, `decrypt_file()` |
| `backend/app/services/platform/instance_backup/secure.py` | The password's rules (`archive_password_rules()`, `archive_password_problems()`) and the key a backup may carry (`exportable_instance_key()`, `generated_key_unusable()`) |
| `backend/app/services/platform/instance_backup/jobs.py` | The creation: the key, the phase `encrypting`, the clear zip removed |
| `backend/app/services/platform/instance_backup/archive.py`, `manifest.py`, `paths.py` | The key entry written, checked and read (`read_instance_key()`, `check_archive()`); `ManifestInstanceKey`; `INSTANCE_KEY_ENTRY`, `STAGE_DECRYPTED_ARCHIVE` |
| `backend/app/services/platform/instance_backup/staging.py` | The check of an envelope (`_decrypt()`), the key entry, the secrets of the copy (`_plugin_secrets()`) |
| `backend/app/services/platform/instance_backup/restore_jobs.py` | The password tried in the request, the upload kept, `kind` |
| `backend/app/services/platform/instance_backup/leftovers.py` | What a run killed outright leaves in clear, removed at every start ([Backup Leftovers](secure-backups-leftovers.md#backup-leftovers)) |
| `backend/app/api/v1/backup/instance.py`, `backend/app/api/v1/backup/restore.py`, `backend/app/schemas/backup.py` | The routes and their models |
| `backend/app/api/no_echo.py` | `NoInputEchoRoute` |
| `scripts/backup_cli.py` | `create --encrypt`, `--password-file`, `--password-stdin`, `decrypt` |
| `frontend/src/lib/features/backup/` | `BackupDownloadCard.svelte` (the choice, the password typed twice), `RestoreCard.svelte`, `RestoreFlowSteps.svelte` and `restoreFlow.svelte.ts` (the state `password`), `RestoreReportModal.svelte`, `backupApi.ts` (`isEnvelopeFile()`) |

| Command | File | What it covers |
|---------|------|----------------|
| `./dev.py test services backup-envelope` | `backend/test_scripts/test_services/test_backup_envelope.py` | The header at its offsets, known answers built with `cryptography`, the bounds refused before any derivation, every tampering, NFC, no overwrite, `0600` |
| `./dev.py test services backup-secure-rules` | `test_backup_secure_rules.py` | The password's rules, the key a backup may carry |
| `./dev.py test services backup-secure` | `test_backup_secure.py` | The creation, the check of an envelope, the key entry, the secrets re-encrypted or counted |
| `./dev.py test api backup-secure` | `test_api/test_backup_secure_api.py` | The routes |
| `./dev.py test api no-echo-route` | `test_api/test_no_echo_route.py` | `NoInputEchoRoute` |
| `./dev.py test utils backup-cli-secure` | `test_utilities/test_backup_cli_secure.py` | The command line |
| `./dev.py test front-utility core-unit` | `backupApi.test.ts`, `backupJob.test.ts`, `restoreFlow.test.ts`, `restoreI18n.test.ts` | The app's logic |
| `./dev.py test front-utility component-unit` | `BackupDownloadCard.test.ts`, `RestoreCard.test.ts`, `RestoreReportModal.test.ts`, `PasswordStrength.test.ts` | The app's components |

## 🔗 Related {: #secure-backups-related }

- 🧹 **[Backup Leftovers and Configuration Checks](secure-backups-leftovers.md#secure-backups-upkeep)** — what a run
  killed outright leaves in clear and how every start removes it; the startup checks of the backup's configuration
