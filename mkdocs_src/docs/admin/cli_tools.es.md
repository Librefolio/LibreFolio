# 🛠️ Herramientas de línea de comandos

`dev.py` ejecuta las tareas de administración: iniciar el servidor, gestionar usuarios e invitaciones, mantener la base de datos, hacer copias de seguridad de la instancia. Cada sección indica **dónde** ejecutar el comando y cuándo es necesario detener el servidor.

!!! tip "Dónde ejecutar los comandos"

    | Instalación | Dónde | Forma del comando |
    | --- | --- | --- |
    | **En el host** | Terminal en el servidor, en la carpeta de LibreFolio (la raíz del proyecto), entorno de Pipenv | `pipenv run ./dev.py <command>` — o `./dev.py <command>` tras `pipenv shell` |
    | **Docker, servidor en ejecución** | Terminal en el host, en la carpeta de `docker-compose.yml` | `docker compose exec librefolio python dev.py <command>` |
    | **Docker, servidor detenido** | La misma terminal | `docker compose stop librefolio`, después `docker compose run --rm librefolio python dev.py <command>` (contenedor puntual), después `docker compose start librefolio` |

    - En el contenedor no existe `pipenv run`: la imagen instala las dependencias de forma global.
    - `docker compose exec` ejecuta el comando como root. Desde una copia del código fuente, `./dev.py docker exec <command>` lo ejecuta como el usuario del servidor ([detalles](docker_advanced.md#docker-exec)).
    - Los comandos `user`, `db current`, `db check`, `db currencies`, `backup create`, `backup inspect`, `backup restore`, `backup decrypt` y `backup pending` funcionan en la imagen ([Copias de seguridad con Docker](cli_backup/docker.md#backup-docker)). `db upgrade` y `db downgrade` necesitan el servidor detenido, así que se usa la tercera forma ([Aplicar migraciones](#apply-migrations)). Los comandos de desarrollo como `test` no forman parte de la imagen.

!!! info "📚 Esta guía está repartida en varias páginas"

    Además de esta página: [Herramientas de administración de la CLI: Copias de seguridad](cli_backup/index.md), [Usuarios desde la línea de comandos](users/command_line.md).

---

## 🖥️ Iniciar el servidor {: #start-the-server }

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
- 🔑 Un reinicio cierra la sesión de todos, a menos que `JWT_SECRET` esté definido en `.env` ([Configuración](configuration/index.md)).
- ⏹️ Ctrl+C detiene el servidor de forma limpia: `dev.py` le concede el [presupuesto de apagado](configuration_security/shutdown.md#shutdown) más 2 segundos (10 segundos por defecto) y después lo termina; un segundo Ctrl+C lo termina de inmediato. Un SIGTERM enviado solo a `dev.py`, por ejemplo por un supervisor de procesos, recibe la misma espera: `dev.py` lo transmite al servidor.

??? note "⚙️ Otras opciones del servidor — rara vez necesarias"

    | Opción | Qué hace |
    | --- | --- |
    | `--host HOST` | Dirección en la que escuchar (por defecto: `HOST` del entorno o de `.env`, o en su defecto `0.0.0.0`) |
    | `--data-dir PATH` | Otro directorio de datos para esta ejecución, en lugar de `LIBREFOLIO_DATA_DIR` |
    | `--no-scheduler` | Arrancar sin las sincronizaciones programadas de precios y tipos de cambio |
    | `--rebuild`, `-r` | Recompilar la interfaz web aunque parezca actualizada |
    | `--debug`, `-d` | Registros `DEBUG`, una compilación de depuración de la interfaz web y las páginas de documentación de la API (`/api/v1/docs`, `/api/v1/redoc`); si no, desactivado |

    Formas cortas: `-w` para `--workers`, `-p` para `--port`, `-f` para `--force`. `--test`, `--coverage` y `--no-reload` son opciones de desarrollo: `pipenv run ./dev.py server --help` las enumera todas.

---

## 🗄️ Mantener la base de datos

### ⬆️ Aplicar migraciones {: #apply-migrations }

Cada arranque del servidor aplica por sí mismo las migraciones pendientes: rara vez necesitarás hacerlo a mano.

**En el host**, en la terminal del servidor, en la carpeta de LibreFolio, **con el servidor detenido**: `db upgrade` se niega a ejecutarse mientras el servidor responda en el puerto configurado. `db current`, `db check` y `db currencies` no cambian nada y también se ejecutan con el servidor en marcha.

```bash
# Apply pending migrations
pipenv run ./dev.py db upgrade

# Show the migration the database is at
pipenv run ./dev.py db current

# Look for missing CHECK constraints: changes nothing, exits with 1 if any
pipenv run ./dev.py db check

# Check the file for damage, as a restore checks an archive (integrity, foreign keys,
# text that is not UTF-8, migration): read-only, exits with 1 if anything is found
pipenv run ./dev.py db check --integrity

# List the currency codes that are not ISO codes: changes nothing, exits with 1 if any
pipenv run ./dev.py db currencies

# Upgrade and check another database file, such as a copy
pipenv run ./dev.py db upgrade /path/to/copy/app.db
pipenv run ./dev.py db check /path/to/copy/app.db
```

`db upgrade` lleva la base de datos a la última migración; `db current` muestra en la que está.

- 📄 Sin una ruta, los comandos usan la base de datos configurada. Una ruta nombra otro archivo SQLite: una relativa parte de la raíz del proyecto, sea cual sea la carpeta desde la que ejecutes el comando. El archivo debe existir, salvo para `db upgrade`, que lo crea (incluida la carpeta) y lo pone al día.
- 🐳 **En Docker**, la ruta está dentro del contenedor: `LibreFolio-data/` es `/app/backend/data/prod-docker`, y la base de datos es `sqlite/app.db` dentro de ella. `db current`, `db check` y `db currencies`: con el servidor en ejecución, `docker compose exec librefolio python dev.py db current <path>`. `db upgrade` y `db downgrade`: con el servidor detenido (`docker compose stop librefolio`), luego un contenedor puntual, `docker compose run --rm librefolio python dev.py db upgrade <path>` ([detalles](docker_advanced.md#docker-exec)).

### 🔤 Dos cuentas con la misma dirección de email {: #email-case-conflict }

Una dirección de email pertenece a una sola cuenta, sean cuales sean sus mayúsculas. Si la base de datos de una versión anterior tiene dos cuentas con direcciones que solo difieren en mayúsculas (`Anna@example.com` y `anna@example.com`), la actualización se detiene en la migración que comprueba esto y el servidor no arranca. Las migraciones anteriores quedan aplicadas, no se cambia ninguna cuenta y el siguiente arranque continúa desde ahí. El registro (o la salida de `db upgrade`) nombra las cuentas por id y nombre de usuario, nunca por dirección; un `;` separa un grupo del siguiente:

```text
Email addresses must be unique regardless of case (release 1.3), and these accounts share one apart from upper and lower case: #3 'anna', #8 'anna_work'. Give all but one account of each group another address with …
```

LibreFolio nunca fusiona dos cuentas: da otra dirección a todas las cuentas de cada grupo menos a una y luego vuelve a iniciar LibreFolio.

=== "En el host"

    En la terminal del servidor, en la carpeta de LibreFolio:

    ```bash
    pipenv run ./dev.py user set-email <username> <new_email>
    ```

=== "Docker"

    En la carpeta de `docker-compose.yml`. El servidor es el proceso principal del contenedor, así que el contenedor no se mantiene en marcha y `docker compose exec` no sirve: usa un contenedor puntual.

    ```bash
    docker compose stop librefolio
    docker compose run --rm librefolio python dev.py user set-email <username> <new_email>
    docker compose start librefolio
    ```

### 🩹 Correcciones posteriores a las migraciones {: #post-migration-fixes }

Justo después de las migraciones, cada arranque ejecuta las **correcciones posteriores a las migraciones**: reparaciones que una migración no puede hacer. Normalmente no hay nada que hacer. En el registro (la salida del servidor, guardada también en `logs/`) puede que leas:

| Línea del registro | Significado |
| --- | --- |
| ✅ `Post-migration fixes applied and verified` | Se hizo una reparación. En una base de datos grande, ese arranque es más lento, una vez. |
| ⚠️ `Post-migration fix failed` | La base de datos quedó como estaba y el servidor arrancó con normalidad. La advertencia da el error y la copia de la base de datos que se guarda junto a la original hasta que la elimines (`app.db.pre-autoincrement-20261008T101500Z.bak`). La corrección se vuelve a intentar en el siguiente arranque. |
| 🩺 `Post-migration fixes skipped` | No se pudo hacer la copia, o la base de datos no pasa la comprobación de integridad de SQLite. No cambió nada. |
| 🔗 `Foreign key violations already in the database, left as they are` | La base de datos contiene referencias a filas que ya no existen, enumeradas en la advertencia. Las correcciones las dejan como están y aun así se ejecutan: una corrección solo falla por una referencia rota que ella misma añadiría. |

El archivo vacío `app.db.post-migration.lock`, junto a la base de datos, hace que las ejecuciones se turnen cuando varios workers arrancan a la vez: déjalo donde está.

Las correcciones:

- **`autoincrement`**: el id de cualquier usuario, bróker, activo, transacción, ruta de conversión FX o evento de activo que se elimine nunca se vuelve a asignar. Durante la conversión, elimina las carpetas de informes de los brókeres que ya no existen, para que un bróker nuevo no las herede.
- **`orphan_pair_halves`**, una vez: repara las transferencias que una eliminación de bróker dejó sin su otra mitad en los brókeres restantes.
    - 📈 Valores recibidos del bróker eliminado → posición de apertura al coste de la transferencia, desde la fecha de la transferencia. El capital de ese bróker los cuenta a ese coste, no a su valor de mercado al llegar, así que su ganancia incluye también lo que ganaron antes de la transferencia. Sin un coste registrado se quedan sin él y la aplicación informa de una adquisición sin valor de compra: introduce el coste en la transacción.
    - 💶 Transferencias de fondos con el bróker eliminado → depósitos o retiros: el capital y la ganancia no cambian.
    - 📤 Valores enviados **al** bróker eliminado: justo después de las correcciones, en el mismo arranque, cada transferencia se convierte en un ajuste que saca los valores del bróker emisor, sin valor: solo baja la cantidad, y el coste cuenta como una pérdida realizada en ese bróker. Una línea de registro por cada una (`Lone transfer leg converted to an ADJUSTMENT-out without a value`). Si la base de datos no pasa la comprobación rápida de SQLite, se quedan como estaban (`Lone transfer legs left as they are: the database failed its quick check`). Si falla todo el paso (`Lone transfer legs could not be converted; starting normally`), no se cambia nada y el servidor arranca de todos modos.
- **`event_types`**, una vez: repara los eventos de activo con un tipo que LibreFolio no conoce, como `dividend` o `dividendo` escritos a mano en un CSV. Hasta ahora, un evento así hacía que fallara la carga de toda la lista de eventos del activo, de modo que no se mostraba ninguno.
    - ✅ Un tipo que solo difiere en mayúsculas/minúsculas o en espacios (`dividend`, ` Split `) se corrige.
    - 🗑️ Un evento cuyo tipo sigue siendo desconocido se elimina. Una transacción vinculada se mantiene, sin su evento: vuelve a vincularla al evento correcto si lo necesitas.

??? tip "⌨️ Ejecutar las correcciones a mano — para previsualizarlas o reintentar una que falló"

    **En el host**, en la terminal del servidor, en la carpeta de LibreFolio, **con el servidor detenido** (el script no lo comprueba). En Docker: [Correcciones posteriores a las migraciones con el servidor detenido](docker_advanced.md#post-migration-fixes).

    ```bash
    # Preview: report what would be fixed, change nothing
    pipenv run python -m backend.app.db.post_migration --dry-run

    # Apply the fixes
    pipenv run python -m backend.app.db.post_migration
    ```

    El script imprime cada corrección como `clean` (nada que hacer), `would_apply` (simulación), `applied` o `failed`, con las carpetas de brókeres huérfanas, la copia guardada y cualquier error, y después una línea por cada transferencia de valores enviada a un bróker eliminado (`Lone transfer leg …`); sale con `1` cuando algo falla. `--db PATH` y `--data-dir PATH` lo apuntan a otra base de datos o a otro directorio de datos.

    Para ver qué hará `orphan_pair_halves` en tu base de datos, ejecuta `--dry-run` antes del primer arranque de la nueva versión: imprime `Fix orphan_pair_halves: would_apply` cuando hay algo que reparar, y una advertencia enumera las transacciones por id, agrupadas por conversión (`TRANSFER->ADJUSTMENT`), con las que se quedarán sin coste y con las transferencias de valores enviadas a un bróker eliminado; estas reciben una línea cada una después de las correcciones (`would become an ADJUSTMENT-out without a value`). El script imprime en la consola lo que el servidor escribiría en el registro: la advertencia y, en una ejecución real, una línea por cada transacción modificada (con `LOG_LEVEL` en `INFO`, el valor por defecto). No escribe ningún archivo de registro: guarda su salida si quieres un registro de la reparación.

🔗 Cómo funcionan las correcciones por dentro: [Esquema de la base de datos — Correcciones posteriores a las migraciones](../developer/architecture/database/post_migration.md#post-migration-fixes).

### 💱 Códigos de divisa que no son códigos ISO {: #currency-codes }

LibreFolio guarda una divisa solo como código alfabético ISO 4217 (`EUR`, `USD`). Una base de datos de una versión anterior también puede contener un nombre o un código numérico, guardado tal como se escribió: `Euro`, `978`. Ese valor todavía se lee, pero una edición que vuelva a guardar su fila se rechaza hasta que se corrija el código, y sus importes no se suman con los del código ISO: `978` y `EUR` forman dos saldos. Una copia de seguridad restaurada puede volver a introducir esos valores.

Poco después de cada arranque, el registro avisa cuando la base de datos contiene alguno; LibreFolio no los cambia por sí mismo:

```text
Stored currency codes that are not ISO 4217 codes: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them)
```

**En el host** o **en Docker con el servidor en ejecución** (`docker compose exec librefolio python dev.py db currencies`):

```bash
# Where each value is stored, how many rows hold it, and the ISO code it stands for
pipenv run ./dev.py db currencies

# Another database file, such as a copy
pipenv run ./dev.py db currencies /path/to/copy/app.db
```

El comando enumera los valores sin cambiar nada.

- 🔎 Cada línea indica el lugar (`transactions.currency`, `assets.currency`, los pasos de una ruta FX, la configuración de un proveedor, la divisa base de un usuario…), el valor, cuántas filas lo contienen y el código ISO que representa: `978` es `EUR`, `US DOLLAR` es `USD`.
- ➖ Un guion: ningún código único. Un nombre que comparten dos divisas (`Bolívar Soberano`: `VED` o `VES`), un valor que no es una divisa, o un código que cuenta céntimos en lugar de unidades (`GBX`, `ZAC`, `ILA`): ninguno debe renombrarse sin más.
- 🔤 Un código en minúsculas o con espacios (`eur`) también aparece en la lista: la divisa correcta, pero en una forma que las comparaciones exactas no detectan.
- 🧱 Un valor guardado como bytes sin procesar o como texto que no es UTF-8 válido, algo que solo contiene una base de datos dañada o hecha a mano, aparece en la notación de SQLite (`X'455552'`) con un guion: nunca es un código.
- 🚦 Salida `0` cuando todos los códigos son ISO, `1` cuando enumera alguno, `2` cuando no puede leer la base de datos.

### 🔧 Añadir la configuración global que falta

**En el host** o **en Docker con el servidor en ejecución**:

```bash
pipenv run ./dev.py user init-settings
```

Añade la [Configuración global](settings/index.md) que falte con sus valores por defecto, como hace cada arranque, pero sin iniciar el servidor; nunca cambia un valor ya establecido.

### 🧹 Restablecer la base de datos

**En el host**, en la terminal del servidor, en la carpeta de LibreFolio, **con el servidor detenido**:

```bash
pipenv run ./dev.py db create-clean
```

!!! warning "Se perderán todos los datos"

    `db create-clean` elimina la base de datos y crea una vacía. Como `db upgrade`, se niega a ejecutarse mientras el servidor está en marcha. Los archivos subidos y los informes del bróker permanecen en el disco: [Inicialización y restablecimiento de la base de datos](host_installation.md#database-reset).

---

## 📋 Árbol completo de comandos

```bash
# Every command, by category
pipenv run ./dev.py --help

# The options of one command
pipenv run ./dev.py server --help
```

??? info "👩‍💻 Comandos de desarrollo y documentación"

    - **Frontend**: `pipenv run ./dev.py front build`, `front dev`, `front check` — [Desarrollo del frontend](../developer/frontend/index.md)
    - **Pruebas**: `pipenv run ./dev.py test all` — [Recorrido por las pruebas](../developer/test-walkthrough/index.md)
    - **Cliente de la API**: `pipenv run ./dev.py api sync` — [Resumen de la API](../developer/api/overview.md)
    - **i18n**: `pipenv run ./dev.py i18n audit` — [Internacionalización](../developer/frontend/i18n/index.md)
    - **Documentación**: `pipenv run ./dev.py mkdocs deploy` publica esta documentación en GitHub Pages; `pipenv run ./dev.py mkdocs gallery` regenera las capturas de pantalla con Playwright en un servidor de pruebas (`--no-populate` conserva los datos de prueba actuales).

    El conjunto completo de herramientas para desarrolladores: [Guía del flujo de trabajo de desarrollo](../developer/dev_workflow.md).

---

## 🔗 Relacionado

- 📄 **[Herramientas de administración de la CLI: Copias de seguridad](cli_backup/index.md)** — Hacer copias de seguridad de la instancia
