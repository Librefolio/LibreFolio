# 🖥️ Server, data and logs {: #server-and-logs }

## `PORT` {: #port }

Port of the web server. With Docker Compose, the port opened on the host: the container always listens on `6040`.

**Default**: `6040`.

## `TEST_PORT` {: #test-port }

Port of the test server (`./dev.py server --test`).

**Default**: `6041`.

## `LIBREFOLIO_DATA_DIR` {: #librefolio-data-dir }

Folder of the database, the uploads, the broker reports and the logs; a relative path starts from the project folder.

**Default**: `./backend/data/prod`.

**`LIBREFOLIO_DATA_DIR` with Docker**: fixed to `/app/backend/data/prod-docker`. To move the data on the host, **in `docker-compose.yml`** change the left side of the `./LibreFolio-data` volume.

## `LIBREFOLIO_WORK_DIR` {: #librefolio-work-dir }

Folder of the files a backup or a restore check needs only while it runs: the copy of the database, the archive being built, an uploaded archive. Set it when the default folder is in RAM or on a disk with too little room for a backup. See [The Work Folder](../filesystem.md#work-folder).

**Default**: `librefolio-<user id>/` in the system's temporary folder (`TMPDIR`, else `/tmp`), such as `/tmp/librefolio-1000/`: each user of the machine has their own.

- 📁 LibreFolio adds a subfolder per instance, eight characters computed from the path of the data directory: two instances on one machine never share one.
- 🔒 An absolute path, never inside the data directory nor a folder that holds it. It must be a real folder (not a link), owned by the user LibreFolio runs as, with permissions `0700`; LibreFolio creates it so when it is missing.
- ⛔ A folder that breaks a rule stops the server at startup. The log names the folder and the variable to change.

!!! warning "🧠 A temporary folder in RAM"

    On many Linux systems `/tmp` is a RAM disk (`tmpfs`): run `findmnt /tmp` to see it. There a large backup fills the memory of the machine. Point `LIBREFOLIO_WORK_DIR` to a folder on disk that LibreFolio's user can create, such as `/home/librefolio/work`, or create it first, owned by that user, with `chmod 700`.

## `LIBREFOLIO_CACHE_DIR` {: #librefolio-cache-dir }

Folder of the copies LibreFolio can download again, such as the fonts of the PDF preview. See [The Cache Folder](../filesystem.md#cache).

**Default**: `librefolio-cache-<user id>/` in the system's temporary folder (`TMPDIR`, else `/tmp`).

The same subfolder per instance and the same rules as [`LIBREFOLIO_WORK_DIR`](#librefolio-work-dir). LibreFolio never empties it.

## `SQLITE_TMPDIR` {: #sqlite-tmpdir }

Folder of the temporary files SQLite writes for large queries. They hold your data, so by default they stay in the data directory. Leave it unset. See [`.sqlite-tmp/`](../filesystem.md#sqlite-tmp).

**Default**: _not set_: `.sqlite-tmp/` in the data directory, emptied at every start.

A folder you set is used as it is: LibreFolio never empties it.

## `LOG_LEVEL` {: #log-level }

How much the server writes to the logs: `TRACE`, `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`.

**Default**: `INFO`.

At `DEBUG` or `TRACE`, the web app also writes to the browser's console every failed call to the server, the refused ones included (a `4xx` answer); at the other levels, only the server errors, the calls that got no answer and the answers it cannot read.

## `PREVIEW_CACHE_MAX_MB` {: #preview-cache-max-mb }

Memory, in MB, of the image-preview cache, for each server process.

**Default**: `50`.

## `LIBREFOLIO_AI_EXPORT_PROCESSES` {: #librefolio-ai-export-processes }

The most processes an [AI Export](../../user/ai-export/index.md) may use to compute the indicators of your assets, the server included. More processes finish sooner, but use more memory and more CPU; `1` leaves everything to the server and uses the least CPU.

**Default**: _not set_: LibreFolio chooses, from the number of assets, the CPUs and the free memory.

- It is a ceiling: with a higher number LibreFolio still uses only what the machine can spare.
- When LibreFolio sees that its CPUs belong to one processor core, even two of them, the server already works alone.
- `2` is the server and one more process at work. From `3`, one more process shares out the work without computing: with `4` you see five of them.
- Text, `0` or a negative number is written in the log at startup and does not count.
