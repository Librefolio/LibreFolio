# 🚚 Usar una copia de seguridad en otra instalación {: #use-an-archive-on-another-installation }

[`backup restore`](restore.md#backup-restore) restaura una copia de seguridad en la instalación donde lo ejecutas, con el `secrets/` de esa instalación. Para iniciar a mano otra instalación con los datos de una copia de seguridad, con el `secrets/` de la instalación que la hizo, por ejemplo cuando trasladas LibreFolio:

1. **Instalación que recibe los datos, terminal**: primero, comprueba la copia de seguridad con `backup restore <archive> --dry-run` ([Probar una restauración sobre una copia](dry_run.md#backup-restore-dry-run)): sin cambiar nada, te dice si ese LibreFolio acepta la copia de seguridad, qué migraciones aplicará y con qué administradores iniciarás sesión. Luego **detén LibreFolio**.
2. **Directorio de datos vacío** (`LibreFolio-data/` con Docker Compose): si contiene algo, muévelo a otro sitio primero: nada de los datos antiguos debe mezclarse con los de la copia de seguridad, ni siquiera `app.db-wal` y `app.db-shm` de SQLite. **Descomprime la copia de seguridad** allí; un archivo seguro se descifra primero en su zip ([Descifrar un archivo seguro](secure.md#backup-decrypt)).
3. **`secrets/` en el directorio de datos**: vuelve a ponerlo desde la copia guardada por separado. El zip de un archivo seguro con la clave ya trae `secrets/instance.key`: da a la carpeta el modo `0700` y al archivo `0600` (`chmod`), de lo contrario el registro de inicio muestra una advertencia.
4. **Inicia LibreFolio**, la versión que hizo la copia de seguridad o una más reciente: las migraciones pendientes se ejecutan solas al iniciar.

Conviene saber:

- ⛔ LibreFolio nunca degrada una base de datos: una copia de seguridad de una versión más reciente necesita esa versión o una más reciente, y una más antigua no arranca con ella. `backup inspect` muestra la versión que hizo la copia de seguridad; `backup restore --dry-run` la rechaza con `revision_unknown`.
- 🧹 El `manifest.json` que queda en la raíz del directorio de datos es inofensivo: puedes eliminarlo.
- 👤 Con Docker, el contenedor da el directorio de datos a su usuario en cada inicio: el propietario de los archivos descomprimidos no importa. En una instalación en host, descomprime como el usuario que ejecuta LibreFolio.
- 🗝️ La clave de un archivo seguro solo funciona donde no estén definidas `LIBREFOLIO_INSTANCE_KEY` ni `LIBREFOLIO_INSTANCE_KEY_FILE`: una clave definida allí gana sobre `secrets/instance.key`.
- ⛔ Nunca la pongas en lugar de una clave ya en uso: lo que se guardó con esa clave se volvería ilegible. Una instalación con su propia clave toma la copia de seguridad con [`backup restore`](restore.md#backup-restore), que vuelve a cifrar los secretos guardados.
