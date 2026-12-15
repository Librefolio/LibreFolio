# 💻 Parameters Set by the Tools {: #parameters-set-by-the-tools }

`./dev.py` and Docker Compose set them for you: change them only if you know why.

## `HOST` {: #host }

Address `./dev.py server` listens on; `127.0.0.1` accepts local connections only. Docker Compose always uses `0.0.0.0`.

**Default**: `0.0.0.0`.

## `LIBREFOLIO_LOG_LEVEL` {: #librefolio-log-level }

Replaces `LOG_LEVEL` when set; `./dev.py server --debug` and `./dev.py server --test` set it to `DEBUG`.

**Default**: not set: [`LOG_LEVEL`](server.md#log-level) decides.

## `LIBREFOLIO_API_DOCS` {: #api-docs-debug }

Set to `1` by `./dev.py server --debug`, which turns on the API's documentation pages ([`LIBREFOLIO_API_DOCS`](protections.md#librefolio-api-docs)).

**Default**: `false`.

## `LIBREFOLIO_NO_SCHEDULER` {: #librefolio-no-scheduler }

Any non-empty value, `0` included, turns the scheduled price and FX rate syncs off. Set by `./dev.py server --no-scheduler`.

**Default**: not set: the syncs run.

## `LIBREFOLIO_TEST_MODE` {: #librefolio-test-mode }

`1`, `true`, `on` or `yes`, in any case, spaces around ignored, switches to the test data folder. For LibreFolio's test runs only: `./dev.py server --test` and the test runners set it, `./dev.py server` turns it off.

**Default**: not set: the production data folder.

A server started without `./dev.py` (`uvicorn` directly, a service unit) takes it from its own environment. On an instance in use, outside the test runner, the [startup checks](../configuration_security/startup_checks.md#startup-checks) report it as an error.

## `LIBREFOLIO_TEST_DATA_DIR` {: #librefolio-test-data-dir }

Folder of the test data; it cannot overlap the production one.

**Default**: `./backend/data/test`.
