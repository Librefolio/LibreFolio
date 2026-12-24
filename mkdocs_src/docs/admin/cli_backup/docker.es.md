# 🐳 Hacer copias de seguridad con Docker {: #backup-docker }

**Dónde: terminal del servidor, carpeta de `docker-compose.yml`.** El comando se ejecuta dentro del contenedor, donde el directorio de datos es `/app/backend/data/prod-docker`.

```bash
# Escribe un archivo: en el host aparece en su propia carpeta de ./LibreFolio-data/backups/
docker compose exec librefolio python dev.py backup create

# Compruébalo, con su ruta dentro del contenedor
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Prueba a restaurarlo en una copia: la instancia queda como está
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip --dry-run

# Restáuralo: la misma comprobación y luego escribe "restore" para confirmar. LibreFolio se reinicia y lo aplica
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Mira cómo fue la última restauración, siempre que lo necesites
docker compose exec librefolio python dev.py backup pending
```

Resultado: como en el host; la copia de seguridad de `backup create` está en una carpeta propia, como `/app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/`, que es `./LibreFolio-data/backups/` en el host.

- 👤 `docker compose exec` se ejecuta como root: el comando cambia al propietario del directorio de datos, `backup decrypt` incluido, y lo que escribe pertenece al usuario del servidor.
- 🛑 Si no puede cambiar, se detiene y te pide que lo ejecutes como ese usuario: `docker compose exec --user <uid>:<gid> librefolio python dev.py backup create`, con los números del mensaje.
- 📂 `-o` y las copias de seguridad de `inspect` y `restore` son rutas dentro del contenedor. Un archivo que está en el host: cópialo primero a `LibreFolio-data/`, por ejemplo a `LibreFolio-data/backups/`.
- 💾 Una copia de seguridad que escribir fuera de `LibreFolio-data/backups/`: una carpeta montada desde el host, escribible por el usuario del servidor; en cualquier otro lugar se queda dentro del contenedor y se pierde cuando el contenedor se recrea.
- 🔑 `restore` y `decrypt` leen la copia de seguridad como el usuario del servidor: una escrita por `backup create` está bien; una que hayas copiado debe ser legible por ese usuario, de lo contrario `archive_unreadable`. Con la imagen oficial, `sudo chown 1000:1000 <archive>` en el host.
- ⌨️ `docker compose exec` da al comando un terminal donde preguntar. Sin uno, por ejemplo `docker compose exec -T` en un script, añade `--yes`.
- 🔐 [Archivo seguro](secure.md#backup-secure): `--encrypt` pide la contraseña en ese terminal. Con `-T`, por ejemplo desde cron, usa `--password-file` y un secreto de Docker, como `/run/secrets/backup_password`: [el ejemplo](../backup_restore/create_cli.md#command-line) en Copia de seguridad, restauración y traslado de la instancia muestra las líneas que hay que añadir a `docker-compose.yml`.
- 🔓 El zip de `backup decrypt` pertenece al usuario del servidor: dale un `-o` en el que ese usuario pueda escribir, en `LibreFolio-data/backups/` o en una carpeta montada desde el host. Por ejemplo:

    ```bash
    docker compose exec librefolio python dev.py backup decrypt /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.lfbk -o /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500.zip
    ```

- 🔏 [Archivo sellado](sealed.md#backup-sealed), sin terminal: `docker compose exec -T librefolio python dev.py backup create --sealed` lee `LIBREFOLIO_BACKUP_RECIPIENTS` del entorno del contenedor, que `env_file: .env` rellena; tras un cambio de `.env`, `docker compose up -d` recrea el contenedor.
- 🗝️ Para abrir uno en el contenedor, da a `--identity-file` una ruta dentro de él; mejor, ábrelo en tu equipo, donde está la clave privada ([Abrir una copia de seguridad sellada](../backup_sealed.md#sealed-open)).
- 🔁 Después de un primer inicio que falla con los datos restaurados, el contenedor se reinicia solo (`restart: unless-stopped`, en ambos archivos compose que distribuye LibreFolio), y ese inicio devuelve los datos a su estado anterior, desde la copia de seguridad previa.
- ♻️ Una restauración en espera del próximo inicio conserva su copia comprobada dentro del contenedor: aplícala con `docker compose restart librefolio`, nunca con `docker compose down` ni con un `up -d` que recree el contenedor.
- 🔒 En el host, las copias de seguridad pertenecen al usuario del contenedor, y solo ese usuario las lee: con otro usuario del host, cópialas con `sudo cp -a`.
- 💻 Desde una copia del código fuente, `./dev.py docker exec backup create` hace lo mismo.
