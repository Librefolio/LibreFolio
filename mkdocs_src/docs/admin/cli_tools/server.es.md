# 🖥️ Iniciar el servidor {: #start-the-server }

**En el host**, en la terminal del servidor, en la carpeta de LibreFolio. En Docker, el servidor es el proceso principal del contenedor: `docker compose up -d` lo inicia.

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

El servidor responde en el puerto elegido (`PORT` de `.env` o, en su defecto, 6040).

- 🧮 Más workers atienden más solicitudes a la vez: úsalos en cualquier máquina con más de una CPU. `auto` inicia $\max(1,\ 2\,(n-1))$ workers en $n$ CPU.
- ⏳ En el primer arranque, o cuando están desactualizados, el servidor compila la interfaz web y esta documentación: tarda unos minutos. Si la interfaz no se compila, el servidor no arranca.
- 🔑 Un reinicio cierra la sesión de todos, a menos que `JWT_SECRET` esté definido en `.env` ([Configuración](../configuration/index.md)).
- ⏹️ Ctrl+C detiene el servidor de forma limpia: `dev.py` le concede el [presupuesto de apagado](../configuration_security/shutdown.md#shutdown) más 2 segundos (10 segundos por defecto) y después lo termina; un segundo Ctrl+C lo termina de inmediato. Un SIGTERM enviado solo a `dev.py`, por ejemplo por un supervisor de procesos, recibe la misma espera: `dev.py` lo transmite al servidor.

??? note "⚙️ Otras opciones del servidor — rara vez necesarias"

    | Opción | Qué hace |
    | --- | --- |
    | `--host HOST` | Dirección en la que escuchar (por defecto: `HOST` del entorno o de `.env`, o en su defecto `0.0.0.0`) |
    | `--data-dir PATH` | Otro directorio de datos para esta ejecución, en lugar de `LIBREFOLIO_DATA_DIR` |
    | `--no-scheduler` | Arrancar sin las sincronizaciones programadas de precios y tipos de cambio |
    | `--rebuild`, `-r` | Recompilar la interfaz web aunque parezca actualizada |
    | `--debug`, `-d` | Registros `DEBUG`, una compilación de depuración de la interfaz web y las páginas de documentación de la API (`/api/v1/docs`, `/api/v1/redoc`); si no, desactivado |

    Formas cortas: `-w` para `--workers`, `-p` para `--port`, `-f` para `--force`. `--test`, `--coverage` y `--no-reload` son opciones de desarrollo: `pipenv run ./dev.py server --help` las enumera todas.
