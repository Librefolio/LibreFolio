# 💾 Herramientas de administración de la CLI: copias de seguridad

`dev.py backup` crea, comprueba y restaura los archivos de la instancia desde un terminal: una página por cada comando de abajo. El resto de la guía de comandos comienza en [Herramientas de línea de comandos](../cli_tools/index.md).

!!! tip "🖱️ ¿Prefieres botones a comandos?"

    Puedes hacer una copia de seguridad, y restaurarla, desde la aplicación: **Configuración › Administración › Copia de seguridad**. Consulta el [inicio rápido](../backup_restore/index.md#quick-start). La línea de comandos es para lo que la aplicación no hace, como las copias de seguridad programadas.

---

## 💾 Hacer una copia de seguridad de la instancia {: #backup }

`backup create` guarda toda la instancia en un único zip, con el servidor en marcha: la base de datos, los archivos subidos, los informes del bróker y los escenarios de estrés. Para copiar el directorio de datos a mano, consulta [Copia de seguridad](../filesystem.md#backup).

| Tarea | Comando | Página |
| --- | --- | --- |
| Crear una copia de seguridad | `backup create` | [Crear una copia de seguridad](create.md#create-an-archive) |
| Cifrarla con una contraseña, o convertirla de nuevo en su zip | `backup create --encrypt`, `backup decrypt` | [Un archivo seguro](secure.md#backup-secure) |
| Sellarla para una clave tuya, para copias que se ejecutan solas | `backup keygen`, `backup create --sealed` | [Un archivo sellado](sealed.md#backup-sealed) |
| Comprobar una copia de seguridad y ver qué contiene | `backup inspect` | [Comprobar una copia de seguridad](inspect.md#check-an-archive) |
| Probar una restauración sobre una copia, sin tocar la instancia | `backup restore --dry-run` | [Probar una restauración sobre una copia](dry_run.md#backup-restore-dry-run) |
| Restaurar: LibreFolio se reinicia para aplicarla | `backup restore` | [Restaurar una copia de seguridad](restore.md#backup-restore) |
| Restaurar con la clave de instancia de otra instalación | `backup restore --instance-key-file` | [La clave de otra instalación](instance_key.md#backup-restore-instance-key) |
| Seguir o cancelar una restauración | `backup pending` | [Seguir o cancelar una restauración](pending.md#backup-pending) |
| Leer el estado de una restauración desde un script | `backup pending --json`, `--recover` | [El estado de la restauración para scripts](pending_scripts.md#backup-pending-json) |
| Arrancar a mano otra instalación sobre una copia | — | [Usar una copia de seguridad en otra parte](other_installation.md#use-an-archive-on-another-installation) |

---

## 📍 Dónde se ejecutan los comandos {: #where }

| Instalación | Dónde | Comando |
| --- | --- | --- |
| Host | Terminal del servidor, carpeta de LibreFolio | `pipenv run ./dev.py backup …` |
| Docker | Terminal del servidor, carpeta de `docker-compose.yml`: el comando se ejecuta dentro del contenedor | `docker compose exec librefolio python dev.py backup …`, con las rutas del contenedor: [Hacer copias de seguridad con Docker](docker.md#backup-docker) |
| Un equipo tuyo | `backup keygen`, y abrir un archivo sellado donde esté la clave privada | [Un archivo sellado](sealed.md#backup-sealed) |

- 📁 Una ruta relativa (`-o`, copias de seguridad, archivos de contraseña) empieza en la raíz del proyecto, desde dondequiera que ejecutes el comando: prefiere rutas absolutas.
- 🧪 `backup --test-db create` hace una copia de seguridad del directorio de datos de prueba: una opción de desarrollo.

---

## 🔗 Relacionado

- 📄 **[Herramientas de línea de comandos](../cli_tools/index.md)** — Iniciar el servidor, gestionar usuarios, mantener la base de datos, …
- 💾 **[Copia de seguridad, restauración y traslado de tu instancia](../backup_restore/index.md)** — Las mismas copias desde la aplicación, y qué hacer con ellas
