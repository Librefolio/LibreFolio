# 🔏 Sealed Backups (`.tar`) {: #sealed-backups }

A sealed backup is a [secure backup](secure-backups.md#secure-backups) whose password nobody types: LibreFolio draws
it, encrypts it with [age](https://age-encryption.org/) for one or two public keys, and forgets it. It serves the
hosting panel's nightly backup, whose provider must restore an instance without the instance being able to read its
own backups, and the self-hoster's cron. What the administrator sees is
[Sealed Backups](../../../admin/backup_sealed.md#sealed).

The format is shared with the hosting panel's side. `sealed.py`'s docstring names the agreement both sides follow;
where a text and the code differ, the code is what ships. Both sides test against the same vectors
(`backend/test_scripts/fixtures/backup_l3/`).

```mermaid
flowchart LR
    Z[Zip] --> E[.lfbk envelope]
    P[Random password] --> E
    P --> S[password.age]
    R[age1 recipients] --> S
    E --> T[Sealed .tar]
    S --> T
```

---

## 🧰 No Cryptography of Our Own {: #sealed-standard-tools }

- The `.lfbk` inside is the version-1 envelope of a secure backup, unchanged.
- The password is encrypted with age, a published format with a reference implementation in Go (`age`) and one in
  Rust (`rage`). LibreFolio uses `pyrage` 1.4.0, the Python binding of `rage`, pinned in the `Pipfile` and on the
  panel's side alike.
- Only X25519 recipients and identities (`pyrage.x25519`): no SSH keys, no plugins.

So a sealed backup opens with standard tools, `tar` and `age -d`, without LibreFolio. `test_sealed_011_*` check that
`age` decrypts what LibreFolio writes when an `age` binary is on the `PATH`, and skip visibly otherwise.

## 📦 The File {: #sealed-file }

`librefolio-backup-<UTC>.tar` (`FILE_SUFFIX`): a POSIX ustar archive, uncompressed, of exactly three members in this
order (`MEMBERS`):

| # | Member | Content |
|---|--------|---------|
| 1 | `manifest.json` | `build_manifest()`: canonical JSON with exactly nine keys (below). No personal data |
| 2 | `password.age` | `seal_password()`: `pyrage.encrypt()` of the password, binary (not armored) |
| 3 | `backup.lfbk` | The job's envelope, streamed into the tar |

The manifest is canonical JSON (sorted keys, no spaces, UTF-8, no final line break) with:

- `format` `"lfbk-tar"` and `version` `1`;
- `recipients`: the `age1…` strings, in the variable's order;
- `lfbk_sha256` and `lfbk_size`;
- `created_at` (UTC, `…Z`), `librefolio_version`, `db_revision` (string or `null`);
- `password_member` `"password.age"`.

**Small members first.** The first `HEAD_BYTES` (10 240 bytes, one tar record) hold the manifest, the password and the
envelope's 52-byte header. The panel verifies a stored copy (manifest, password, scrypt `check`) with a ranged read,
without downloading it.

**Deterministic.** `write_sealed()` writes through `tarfile` with `USTAR_FORMAT`: members `0600`, uid/gid `0`, empty
owner and group names, `mtime` the job's creation time. The same three members give the same bytes
(`test_sealed_003_write_sealed_rebuilds_the_good_vector_byte_for_byte`).

- The output goes through `_NewFile` (exclusive, `0600`, `<name>.part`, fsynced, renamed).
- `_HashingFile` computes its SHA-256 on the way.

**The password.** `new_password()` is `secrets.token_bytes(32)` in base64url without padding: 43 ASCII characters, so
NFC leaves it unchanged for the envelope's key derivation. One per backup. It lives in the job's thread only, as a
secure backup's does: never in `state.json`, a log, an exception or a `repr`.

## ⚙️ The Job {: #sealed-job }

In `jobs.py`, `start_backup()` and `run_backup()` take a `password` or `recipients`, never both (`_one_protection()`,
`ValueError`). With recipients, `_run()`:

1. draws the password;
2. passes `instance_key=None` to `build_archive()`: a sealed backup never carries the instance key, and never gets the
   `instance_key_unusable` warning;
3. calls `_protect()`, which runs `_encrypt()` as for a secure backup, then `_seal()`.

`_seal()` checks the free space for the envelope's size plus 64 MiB (`backup_no_space`), enters the phase `sealing`,
builds the manifest from the archive's own (`app_version`, `alembic_revision`) and writes the `.tar`.

- The job's file is the `.tar`: `file_name`, `file_size` and `file_sha256` describe it.
- The job records `sealed: true` and `sealed_recipients` (`InstanceBackupJob`); `false` and `[]` otherwise.
- The clear zip is removed before `_seal()` runs, so during `sealing` the job's
  [work folder](../database/data_directory.md#work-folder) holds the envelope and the `.tar`, never the three together.
  The envelope goes with the other work files at the end of the run.

## 🔑 The Recipients {: #sealed-recipients }

`backup_recipients()` (`config/backup.py`) reads `LIBREFOLIO_BACKUP_RECIPIENTS`. Unset or blank is `None`. Otherwise
it takes comma-separated items, stripped, each one `age1…` and parsed by `x25519.Recipient.from_str()`:

- each kept in its canonical form (lower case);
- at most `MAX_RECIPIENTS` (2), no duplicates;
- `BackupConfigError` carries `BACKUP_RECIPIENTS_INVALID`, `BACKUP_RECIPIENTS_TOO_MANY` or
  `BACKUP_RECIPIENTS_DUPLICATE`.

The error message names the item's position, never its value: a private key pasted by mistake must not reach a log.
The variable is not a secret, so it has no `_FILE` form.

**The panel's start.** `backup_requires_recipients()` is true in the `managed` profile only. The panel's start
(`panel.py`, `_recipients()`) reads both at each request:

- a value it cannot use, or none on a managed instance: `503 backup_panel_unavailable`, logging the variable and the
  code, never a clear zip instead;
- unset on any other profile: the panel gets a clear zip.

The configuration check is `backup.recipients` ([Configuration Checks of the Backup](secure-backups-leftovers.md#backup-config-checks)).

## 🔍 The Strict Reader {: #sealed-reader }

`read_sealed()` is LibreFolio's own short ustar reader; `tarfile` is used only to write. `tarfile` reads PAX and GNU
headers, links, folders and long or absolute names, which a backup has no use for. A reader written for exactly this
file refuses them by construction. It never extracts by name: it records each member's offset and size and reads there.

The agreement lets each side choose its reader under the same rules; the panel's is incremental, fed from a stream.

| Part | What is checked |
|------|-----------------|
| Each header (`_header()`) | Magic `ustar\0` and version `00` (GNU's `ustar  \0` is refused), the checksum recomputed, type `0` or NUL only, no `prefix`, an ASCII name, octal numbers |
| The archive (`_members()`) | Exactly three members, names and order equal to `MEMBERS`; then two zero blocks and only zeros to the end of the file (1) |
| The envelope | Its first 52 bytes start with `LFBK` and pass `EnvelopeHeader.from_bytes()`, so its bounds are checked before any derivation |
| The manifest (`_manifest()`) | UTF-8 JSON, one object, duplicate keys refused, exactly the nine keys, each of its type (2) |

1. `manifest.json` and `password.age` are at most 4096 bytes each (`SMALL_MEMBER_MAX`). A member after a single zero
   block, bytes after the end, or anything cut short is refused.
2. An unknown key means a `version` 2. The manifest is read by content, not by bytes: the canonical form is written,
   not required. `lfbk_size` and `lfbk_sha256` must match the third member.

**The opening.**

- `read_identities()` reads a key file as `age-keygen` writes it: comments, blank lines, `AGE-SECRET-KEY-1…` lines.
- `open_password()` decrypts with them and wants exactly 43 base64url characters.
- `check_password()` is `unlock_header()` on the header already read: the scrypt check, without decrypting a chunk.
- `extract_envelope()` copies the third member to a new file.

`SealedError.code` is `sealed_tar_invalid`, `sealed_manifest_invalid`, `sealed_no_identity`, `sealed_password_invalid`
or `sealed_identity_invalid`; the messages hold no path and no secret. `is_sealed()` tells a sealed backup by the
`ustar` magic at offset 257, whatever its name.

## 🗝️ Where It Is Read {: #sealed-where-read }

**The command line** (`scripts/backup_cli.py`):

- `keygen` writes an identity (`identity_file_text()`, `O_CREAT|O_EXCL|O_NOFOLLOW`, `0600`) and prints its recipient.
- `create --recipient`/`--sealed` makes a sealed backup (`_recipients_for()`).
- `inspect`, `restore` and `decrypt` go through `_sealed_first()`. It refuses a sealed file without `--identity-file`
  (`sealed_backup_needs_key`), and `--identity-file` with any other file.
- `_run_sealed()` reads the key file before the switch of user (as `--password-file`), opens and checks the password,
  copies the envelope into a `mkdtemp()` folder removed at the end, and runs the same command on it with that password.

**The app.** The restore check (`staging.py`, `_open_archive()`) recognises the magic and refuses the file with
`sealed_backup_needs_key`: the server has no private key, by design.

## 📂 Sources and Tests {: #sealed-sources }

| Source | What it holds |
|--------|---------------|
| `backend/app/services/platform/instance_backup/sealed.py` | The format: writing (`new_password()`, `seal_password()`, `build_manifest()`, `write_sealed()`), the strict reader (`read_sealed()`), the opening (`read_identities()`, `open_password()`, `check_password()`, `extract_envelope()`) |
| `backend/app/services/platform/instance_backup/jobs.py` | `_protect()`, `_seal()`, the phase `sealing`, the job's `sealed` and `sealed_recipients` |
| `backend/app/config/backup.py` | `backup_recipients()`, `backup_requires_recipients()` |
| `backend/app/services/platform/instance_backup/checks.py` | `check_recipients()` |
| `backend/app/api/v1/backup/panel.py`, `backend/app/api/v1/backup/job_views.py` | The panel's start and its `503`; the download as `application/x-tar` |
| `backend/app/services/platform/instance_backup/staging.py` | `sealed_backup_needs_key` in a check |
| `scripts/backup_cli.py` | `cmd_keygen()`, `_recipients_for()`, `_sealed_first()`, `_run_sealed()` |
| `backend/test_scripts/fixtures/backup_l3/` | The vectors shared with the panel's side: `vectors.json`, two TEST ONLY identities, the good archive, the rotation one and the negatives, made once by `generate_vectors.py` |

Tests:

- `./dev.py test services backup-sealed` (`backend/test_scripts/test_services/test_backup_sealed.py`): every vector,
  the byte-for-byte rebuild, the reader's refusals, the identities, the panel's key derivation, `age`
  interoperability when available;
- `./dev.py test utils backup-cli-sealed` (`test_utilities/test_backup_cli_sealed.py`);
- `./dev.py test api backup-panel` (`test_api/test_backup_panel.py`): the sealed panel job, the `503`;
- `./dev.py test services backup-checks`: `backup.recipients`.
