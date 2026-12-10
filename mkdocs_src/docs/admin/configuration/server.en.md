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

## `LOG_LEVEL` {: #log-level }

How much the server writes to the logs: `TRACE`, `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`.

**Default**: `INFO`.

At `DEBUG` or `TRACE`, the web app also writes to the browser's console every failed call to the server, the refused ones included (a `4xx` answer); at the other levels, only the server errors, the calls that got no answer and the answers it cannot read.

## `PREVIEW_CACHE_MAX_MB` {: #preview-cache-max-mb }

Memory, in MB, of the image-preview cache, for each server process.

**Default**: `50`.
