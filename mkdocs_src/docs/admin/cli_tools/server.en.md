# 🖥️ Start the Server {: #start-the-server }

**On the host**, in the server's terminal, LibreFolio folder. In Docker the server is the container's main process: `docker compose up -d` starts it.

```bash
# Standard start, one worker
pipenv run ./dev.py server

# Size the workers to the CPUs (`auto` and `0` do the same)
pipenv run ./dev.py server --workers auto

# Or set the number of workers
pipenv run ./dev.py server --workers 4

# Listen on another port (default: PORT from .env, else 6040)
pipenv run ./dev.py server --port 8080

# Kill whatever already holds the port, then start
pipenv run ./dev.py server --force
```

The server answers on the chosen port (`PORT` from `.env`, else 6040).

- ⏳ At the first start, or when they are out of date, the server builds the web interface and this documentation: it takes a few minutes. If the interface does not build, the server does not start.
- 🔑 A restart signs everybody out, unless `JWT_SECRET` is set in `.env` ([Configuration](../configuration/index.md)).
- ⏹️ Ctrl+C stops the server cleanly: `dev.py` gives it the [shutdown budget](../configuration_security/shutdown.md#shutdown) plus 2 seconds (10 seconds by default), then ends it; a second Ctrl+C ends it at once. A SIGTERM sent to `dev.py` alone, by a process supervisor for example, gets the same wait: `dev.py` passes it on to the server.

---

## ⚙️ Options {: #server-options }

### `--workers N`, `-w` {: #server-workers }

More workers serve more requests at once: use them on any machine with more than one CPU. `auto` (or `0`) starts $\max(1,\ 2\,(n-1))$ workers on $n$ CPUs.

**Default**: `1`.

### `--port PORT`, `-p` {: #server-port }

The port the server listens on.

**Default**: `PORT` from `.env`, else `6040` ([`PORT`](../configuration/server.md#port)).

### `--force`, `-f` {: #server-force }

Kills whatever already holds the port, then starts.

**Default**: off.

### `--host HOST` {: #server-host }

The address to listen on.

**Default**: `HOST` from the environment or `.env`, else `0.0.0.0`.

### `--data-dir PATH` {: #server-data-dir }

Another data directory, for this run only.

**Default**: [`LIBREFOLIO_DATA_DIR`](../configuration/server.md#librefolio-data-dir).

### `--no-scheduler` {: #server-no-scheduler }

Starts without the scheduled price and FX rate syncs.

**Default**: off: the syncs run.

### `--rebuild`, `-r` {: #server-rebuild }

Rebuilds the web interface even when it looks up to date.

**Default**: off.

### `--debug`, `-d` {: #server-debug }

`DEBUG` logs, a debug build of the web interface and the API documentation pages (`/api/v1/docs`, `/api/v1/redoc`).

**Default**: off.

`--test`, `--coverage` and `--no-reload` are development options: `pipenv run ./dev.py server --help` lists them all.
