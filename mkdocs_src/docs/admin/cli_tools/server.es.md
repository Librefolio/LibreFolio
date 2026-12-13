# 🖥️ Iniciar el servidor {: #start-the-server }

**En el host**, en la terminal del servidor, en la carpeta de LibreFolio. En Docker, el servidor es el proceso principal del contenedor: `docker compose up -d` lo inicia.

```bash
# Inicio estándar, un worker
pipenv run ./dev.py server

# Dimensiona los workers según las CPU (`auto` y `0` hacen lo mismo)
pipenv run ./dev.py server --workers auto

# O fija el número de workers
pipenv run ./dev.py server --workers 4

# Escucha en otro puerto (por defecto: PORT de .env, o 6040)
pipenv run ./dev.py server --port 8080

# Termina lo que ya ocupe el puerto y luego arranca
pipenv run ./dev.py server --force
```

El servidor responde en el puerto elegido (`PORT` de `.env` o, en su defecto, 6040).

- ⏳ En el primer arranque, o cuando están desactualizados, el servidor compila la interfaz web y esta documentación: tarda unos minutos. Si la interfaz no se compila, el servidor no arranca.
- 🔑 Un reinicio cierra la sesión de todos, a menos que `JWT_SECRET` esté definido en `.env` ([Configuración](../configuration/index.md)).
- ⏹️ Ctrl+C detiene el servidor de forma limpia: `dev.py` le concede el [presupuesto de apagado](../configuration_security/shutdown.md#shutdown) más 2 segundos (10 segundos por defecto) y después lo termina; un segundo Ctrl+C lo termina de inmediato. Un SIGTERM enviado solo a `dev.py`, por ejemplo por un supervisor de procesos, recibe la misma espera: `dev.py` lo transmite al servidor.

---

## ⚙️ Opciones {: #server-options }

### `--workers N`, `-w` {: #server-workers }

Más workers atienden más solicitudes a la vez: úsalos en cualquier máquina con más de una CPU. `auto` (o `0`) inicia $\max(1,\ 2\,(n-1))$ workers en $n$ CPU.

**Por defecto**: `1`

### `--port PORT`, `-p` {: #server-port }

El puerto en el que escucha el servidor.

**Por defecto**: `PORT` de `.env`, o en su defecto `6040` ([`PORT`](../configuration/server.md#port))

### `--force`, `-f` {: #server-force }

Termina lo que ya ocupe el puerto y luego arranca.

**Por defecto**: no

### `--host HOST` {: #server-host }

La dirección en la que escuchar.

**Por defecto**: `HOST` del entorno o de `.env`, o en su defecto `0.0.0.0`

### `--data-dir PATH` {: #server-data-dir }

Otro directorio de datos, solo para esta ejecución.

**Por defecto**: [`LIBREFOLIO_DATA_DIR`](../configuration/server.md#librefolio-data-dir)

### `--no-scheduler` {: #server-no-scheduler }

Arranca sin las sincronizaciones programadas de precios y tipos de cambio.

**Por defecto**: no: las sincronizaciones se ejecutan

### `--rebuild`, `-r` {: #server-rebuild }

Recompila la interfaz web aunque parezca actualizada.

**Por defecto**: no

### `--debug`, `-d` {: #server-debug }

Registros `DEBUG`, una compilación de depuración de la interfaz web y las páginas de documentación de la API (`/api/v1/docs`, `/api/v1/redoc`).

**Por defecto**: no

`--test`, `--coverage` y `--no-reload` son opciones de desarrollo: `pipenv run ./dev.py server --help` las enumera todas.
