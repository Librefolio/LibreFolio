---
title: "Download my data: a ZIP of files the app can import again, not a backup"
category: decision
status: resolved
date: 2026-12-22
tags: [privacy, export, csv, zip, streaming, brokers, generic-csv, settings, release-1.5]
related:
  - features/F-117
  - domains/brokers
  - decisions/backups-kept-in-backups-folder
  - decisions/broker-list-visibility-non-members
  - sources/release-1-5-privacy
---

# Decision: each user downloads their own data, as files that can be read and imported again

## Context

A person must be able to take their data away without asking anyone. A backup does not answer: it is the
administrator's, holds everybody's data, and only LibreFolio can open it.

## Decision

- One button in the settings, one ZIP: a README first, in the user's language, then
  - `account/` — JSON files to read (a secret appears only as «set» or «not set»);
  - `brokers/<broker>/transactions.csv` in the columns of the **Generic CSV** import plugin, plus the original report
    files for the brokers the user owns;
  - `assets/<asset>/` with prices and events, `fx/<pair>/rates.csv`, and the uploaded files;
  - `MISSING.txt` when something could not be read.
- **Every file can be imported again one by one**, by the import that already exists for it. There is deliberately no
  «import this ZIP» button: it is a copy of one's data, not a way to restore an instance.
- **Which brokers:** all those the user can at least view. A transfer between two brokers becomes two halves
  (adjustments, or a withdrawal and a deposit), because the other broker may not be in the file.
- **No user parameter**, not even for an administrator: the route exports only whoever asks.
- **Written while it is sent.** No temporary file and no job: the archive's index is written last, so a download that
  breaks halfway is never a valid ZIP. One at a time, and one every five minutes after a success.

**Rejected:** a background job with a file to collect (a copy of private data left on the disk, for a gain only with
very large uploads); an archive mostly of JSON to read (the first design: nothing in it could go back into the app); a command for the administrator (they can already
reset a password).

## Consequences

- The export drove the import: the Generic CSV plugin learned currency conversions (two linked rows), tags, the cost
  basis and an asset written in three columns, so that what goes out can come back in.
- The limit of one at a time is per server process.

## Source files

| Role | Path |
|------|------|
| Archive, account files, transactions, streaming ZIP | `backend/app/services/my_data/export.py`, `backend/app/services/my_data/account.py`, `backend/app/services/my_data/transactions_csv.py`, `backend/app/services/my_data/zip_stream.py` |
| Limits, file names, README | `backend/app/services/my_data/limits.py`, `backend/app/services/my_data/names.py`, `backend/app/services/my_data/readme.py` |
| Panel in the settings | `frontend/src/lib/features/settings/PersonalDataExport.svelte` |
| Tests | `backend/test_scripts/test_services/test_my_data_export.py`, `backend/test_scripts/test_services/test_my_data_transactions.py`, `backend/test_scripts/test_api/test_my_data_api.py` |
