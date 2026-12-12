# 🗄️ Mantener copias fuera del servidor {: #keep-copies }

`backups/` está en el directorio de datos, en el mismo disco: una copia de seguridad allí no sobrevive a la pérdida del disco. Un archivo descargado desde Configuración ya está fuera del servidor; desde la línea de comandos, escribe los archivos en otro disco, un NAS o fuera de las instalaciones, de forma programada.

---

## 🌙 Cada noche con cron {: #cron }

**En el `crontab` del usuario que ejecuta LibreFolio** (`crontab -e`), todas las noches a las 03:30:

=== "Instalación en el host"

    `--output` escribe el archivo directamente en el NAS:

    ```text
    30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /mnt/nas/librefolio/
    ```

=== "Docker"

    Añade `-T`: cron no da terminal al comando. El archivo acaba en una carpeta propia en `LibreFolio-data/backups/`, donde la [limpieza automática](kept.md#backup-cleanup), una vez configurada, evita que el disco se llene: cópialo a otro lugar con tu herramienta habitual.

    ```text
    30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create
    ```

**Archivos [seguros](secure.md#secure)**: añade `--password-file` con un archivo que contenga la contraseña, ya que cron no tiene terminal donde pedirla. Con Docker, el secreto de [La contraseña como secreto de Docker](create_cli.md#docker-secret):

```text
30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create --password-file /run/secrets/backup_password
```

- 📁 La carpeta de `--output` debe existir cuando se ejecuta el comando: monta el NAS primero. Una ruta que no sea una carpeta existente se convierte en el nombre del archivo.
- 🔢 El comando imprime lo que hizo y sale con `1` cuando el archivo no está donde pediste: guarda la salida o haz que cron te la envíe por correo.
- 🧭 cron tiene un `PATH` corto: si no encuentra `pipenv` o `docker`, escribe la ruta completa (`command -v pipenv` la imprime).
- 🗑️ LibreFolio no elimina ninguno de estos archivos: borra los antiguos tú mismo. Conserva varios, y el último creado antes de cada actualización.
- 🔑 Guarda también una copia de `.env`, tan privada como los archivos: ningún archivo la contiene. Y una copia de `secrets/`, a menos que tus archivos sean seguros: uno sin cifrar o [sellado](../backup_sealed.md#sealed) deja fuera la clave de instancia ([La clave de instancia](instance_key.md#instance-key)).
- 🔏 Archivos nocturnos que el propio servidor no puede abrir, sin un archivo de contraseña en su disco: [Cada noche con cron](../backup_sealed.md#sealed-cron), en Copias de seguridad selladas.

---

## 🧰 Copias de seguridad con restic o Backrest {: #restic }

LibreFolio escribe el archivo; una herramienta de copias de seguridad lo lleva fuera de las instalaciones y guarda un historial. [restic](https://restic.net/) copia una carpeta, cifrada, a S3, Backblaze B2, SFTP y más, y olvida las copias antiguas según una regla tuya. [Backrest](https://github.com/garethgeorge/backrest) es una interfaz web para restic, con su propio planificador; ambas solo leen la carpeta de los archivos.

Receta nocturna, instalación en el host. **En un archivo privado** (`chmod 600`), las variables de restic:

```bash
# /etc/librefolio-restic.env: where the copies go, and the file with restic's password
RESTIC_REPOSITORY=sftp:backup@nas.example:/srv/restic/librefolio
RESTIC_PASSWORD_FILE=/root/.restic-librefolio-password
```

**En el `crontab`**:

```text
30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /var/backups/librefolio/ && . /etc/librefolio-restic.env && restic backup /var/backups/librefolio/ && restic forget --keep-daily 7 --keep-weekly 4 --prune && find /var/backups/librefolio/ -name 'librefolio-backup-*' -mtime +2 -delete
```

La línea crea el archivo, envía la carpeta, conserva siete copias diarias y cuatro semanales en el repositorio y elimina los archivos locales con más de dos días.

- 🐳 **Con Docker**, crea el archivo con la línea de Docker de [Cada noche con cron](#cron) y pasa a restic la carpeta del host `LibreFolio-data/backups/`.
- 🖥️ **Con Backrest**, añade un plan sobre esa carpeta, con su programación y retención, y deja `backup create` en cron.
- 🔐 **La contraseña de restic es una llave a todos tus datos**: quien la tenga lee todas las copias. Tan privada como la contraseña de una [copia de seguridad segura](secure.md#secure), con una copia en otro lugar: si se pierde, el repositorio ya no se puede leer.
- 🔑 **No hay clave pública.** restic usa su contraseña tanto para escribir como para leer: el servidor que envía las copias también puede leerlas. Si eso es un problema, envía [copias de seguridad selladas](../backup_sealed.md#sealed-cron) (`--sealed`), que solo tu clave privada abre. Las [copias de seguridad seguras](secure.md#secure) (`--password-file`) también funcionan, pero su contraseña está en un archivo del mismo servidor.
- 📦 **Poco que deduplicar.** Cada archivo está comprimido, y uno seguro está cifrado: restic almacena cada archivo casi entero. Calcula el espacio del repositorio para las copias que conserves.
- 🧪 **Prueba una restauración antes de necesitarla.** `restic restore latest --target /tmp/librefolio-check`, y luego comprueba el archivo con [`backup restore --dry-run`](check.md#check).
