# 📂 BRIM Files

Every uploaded report is a file on disk with a JSON sidecar beside it. This page covers where the files live, what the
sidecar records, and who may reach a file.

## 📂 File lifecycle {: #file-lifecycle }

```text
backend/data/{prod|test}/broker_reports/
├── .locks/      ← broker_<id>.lock — the cross-process metadata lock
├── uploaded/    ← new files awaiting processing
│   └── broker_<id>/   ← {file_id}.{ext} + {file_id}.json sidecar (same layout under parsed/ and failed/)
├── parsed/      ← successfully parsed files, ready for review/import
└── failed/      ← files that failed parsing or were rejected
```

Each file has a companion `.json` sidecar: status, original filename, errors met. A file keeps its `broker_<id>/` folder
for its whole life; a move changes only the status folder.

### 🗑️ Deleting a broker

A broker's files live outside the ORM cascade, so `delete_files_for_brokers` (`backend/app/services/brim/storage.py`)
runs after the commit that deleted the broker: `DELETE /brokers`, the last owner leaving it, an account deletion.

1. It removes the broker's files.
2. Under the broker's metadata lock, `_remove_broker_storage` removes its empty `uploaded|parsed|failed/broker_<id>/`
   folders and its `.locks/broker_<id>.lock`, unlinked while held.
3. `rmdir` keeps a folder that still holds a file the store did not write, with a warning in the log.

Broker ids are never reused (`AUTOINCREMENT`), so without this the leftovers would pile up. The in-process re-entrant
lock in `_BROKER_LOCKS` stays on purpose: dropping it could hand a second lock for the same key to a thread already
waiting on the first.

## 🗂️ Sidecar fields

| Field | Written by | Meaning |
|-------|------------|---------|
| `status`, `uploaded_at`, `processed_at`, `error_message` | Upload, combine, moves | Where the file is in its lifecycle |
| `error_code`, `error_context` | Move to `failed` | The code of the plugin's refusal and its values, written only when the plugin gave a code |
| `uploaded_by_user_id`, `target_broker_id` | Upload, combine | Who uploaded the file (for a combined file, who combined it) and its broker: they decide [who reaches the file](#file-access) |
| `compatible_plugins`, `plugins_signature` | Upload; re-detection on read | The plugins whose `can_parse` accepted the file, and the app version that detected them (`detection_signature()`). A combined file lists only the plugin that built it and is never detected again |
| `batch_id` | Upload | The upload batch: the files of one wizard session, which a report-set plugin reads as one set |
| `kind` | Combine | `combined` for a file built by a report-set plugin; absent means `original` |
| `derived_from` | Combine | On a combined file: the originals it was built from (`file_id`, `role`, `filename`; `deleted: true` once the original is deleted) |
| `combined_into` | Combine | On an original: the combined files built from it |
| `combine_plugin_code`, `combine_plugin_version`, `combine_summary` | Combine | The plugin version that built a combined file, and its summary |
| `members_key` | Combine | SHA-256 of the sorted member ids: the order-insensitive identity of a set, used to find a reusable combined file |
| `last_parse_result`, `parsed_plugin_code`, `parsed_plugin_version` | Parse | The cached preview; a plugin version bump since then marks it stale (`parse_is_stale`) |
| `parsed_settings_fingerprint` | Parse | The fingerprint of the plugin settings the parse received ([Settings](settings.md#brim-field-contract)) |

A combined file keeps working when one of its originals is deleted, because it carries the values it was built from.
Deleting a combined file removes it from its originals' `combined_into`.

## 🔐 Who reaches a report file {: #file-access }

Every per-file route, `/api/v1/brokers/import/files/{file_id}…`, starts with `get_brim_file_with_access`
(`backend/app/api/v1/brokers/guards.py`). It reads the file's sidecar and lets through only the users of the table
below; the roles are those of [Broker Access Control](../../../architecture/access_control/index.md). The administrator
(`is_superuser`) reaches every file; anyone else gets 403.

| Route | A file of a broker | A file with no broker |
|-------|--------------------|-----------------------|
| `…/preview`, `…/download`, `…/plugin-check` | Any role on that broker (VIEWER+) | Its uploader |
| `POST /files/{file_id}/parse`, `DELETE /files/{file_id}` | EDITOR or OWNER of that broker | Its uploader |

- **On a file of a broker, the role decides alone.** Having uploaded the file grants nothing: an uploader who is a
  VIEWER of its broker reads it but neither parses nor deletes it.
- **The id is checked first** (`is_brim_file_id`). A `file_id` that is not a UUID in the canonical lower-case
  8-4-4-4-12 form an upload writes (`str(uuid.uuid4())`) answers 404 before any lookup.
- **Why so strict.** An upper-case id would still be found on a case-insensitive disk, an id of 300 characters would
  reach the file system's name limit and answer 500, and a file named `<uuid>-1` would be served.
- **The parse checks the broker it imports into.** `POST /files/{file_id}/parse` imports into the `broker_id` of its
  body (`BRIMParseRequest`) and compares duplicates and report-set history against that broker.
- **So the caller must be its EDITOR or OWNER too** (`require_broker_editor`, the check of `/duplicates`,
  `/sets/preview`, `/sets/combine` and `/gap-fix`): otherwise 403, before anything is parsed. The administrator passes.

??? info "A file with no broker"

    A file whose `target_broker_id` is null sits in the root of its status folder (`<status>/{file_id}.{ext}` and its
    `.json`, not under `broker_<id>/`). Only a development build from before uploads required a broker wrote one, and
    its sidecar records no uploader either: such a file is the administrator's alone. Nothing migrates these files.

### 📃 The list

`GET /api/v1/brokers/import/files` gives a regular user the files of the brokers they hold a role on, plus the files
with no broker they uploaded. The administrator gets every file.

- **With `broker_ids`** (intersected with a regular user's brokers) the list holds only those brokers' files, for the
  administrator too. The route drops the files with no broker, which `storage.list_files` keeps.
- **So they come only without the filter**, on the Files page. A broker's *Uploaded Reports* (`broker_ids=<its id>`)
  never lists them, and its bulk delete cannot remove them.
- **Each item** is a `BRIMFileListItem`, a `BRIMFileInfo` plus `can_delete`: what `DELETE /files/{file_id}` would
  answer. True for the administrator, an EDITOR or OWNER of the file's broker, and the uploader of a file with no
  broker; false otherwise, a VIEWER included.

Tests: `./dev.py test api brim`, Category 18 of `backend/test_scripts/test_api/test_brim_api.py`.
