---
title: "Instance key"
category: entity
type: module
tags: [backend, security, encryption, backup, restore, configuration]
related:
  - entities/hosting-panel-routes
  - decisions/restore-in-place-with-safety-backup
  - decisions/attempt-limits-by-the-date-in-one-file
  - problems/secret-file-checked-then-reopened
  - features/F-073
---

# Instance key

## Role

One secret per installation. Every encryption or signing key of LibreFolio is derived from it, each for one purpose, so no
two uses share a key and no caller handles the secret itself.

## Location

`backend/app/services/platform/instance_key.py`. The key comes from the first of:

1. `LIBREFOLIO_INSTANCE_KEY`;
2. the file named by `LIBREFOLIO_INSTANCE_KEY_FILE`;
3. `secrets/instance.key` in the data directory, generated on first use.

## Key interfaces

- `derive_key(purpose)` — HKDF-SHA256, one key per purpose: the secrets of the plugin settings, the signature of the icons, the
  address probe, the keys of the attempt counts, the check value below.
- `derive_key_from(key, purpose)` — the same from another instance's key, for a backup being restored.
- `instance_key_state()` — `ok` or `mismatch`, computed at every call.

## Design notes

- **A bad key file is an error, never replaced.** An empty or short file stops the use: a new key would make unreadable all
  that the old one encrypted. A missing file looks like a first use, so `secrets/` has to travel with the data.
- **A valid key that is the wrong one** lets the instance start. A check value beside the key (`secrets/instance.key.check`, an
  HMAC that reveals nothing) tells it: with `mismatch` the instance goes on serving, and only the hosting panel's backups and
  wake-up stop, since backups made with the wrong key would push the good ones out.
- **A deliberate change** is accepted by one start with `LIBREFOLIO_INSTANCE_KEY_ACCEPT=1`.
- **A restore keeps the instance's own key.** `secrets/` is in no clear backup and is never replaced. When the archive brings its
  key (a secure backup, if LibreFolio generated the key) or the administrator gives it (`--instance-key-file`), the plugin secrets are encrypted again with the
  key of the instance, on the checked copy. Otherwise they stay saved but unreadable: a wrong value is never used.
- **The plugin secrets the key cannot read** are counted at the start and shown among the security checks; only those of the
  instance, not those of the users.

## History

| Date | Change |
|---|---|
| 1.3 | Key, derivation, check value |
| 1.4 | The command line reads a key given with `--instance-key-file` on one open ([[problems/secret-file-checked-then-reopened]]) |
| 1.5 | The attempt counts and the icons derive a key from it |

## Source files

| Role | Path |
|------|------|
| Key and derivation | `backend/app/services/platform/instance_key.py` |
| Check value | `backend/app/services/platform/instance_key_check.py` |
| Plugin secrets the key cannot read | `backend/app/services/platform/plugin_secrets_check.py`, `backend/app/services/plugin_settings/crypto.py` |
| Tests | `backend/test_scripts/test_services/test_instance_key.py`, `backend/test_scripts/test_services/test_instance_key_check.py` |
| Admin guide | `mkdocs_src/docs/admin/configuration_secrets/instance_key.en.md`, `mkdocs_src/docs/admin/backup_restore/instance_key.en.md` |
