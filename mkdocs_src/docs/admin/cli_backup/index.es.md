# 💾 Herramientas de administración de la CLI: copias de seguridad

Esta página de la guía de comandos cubre `dev.py backup`: crear, comprobar y restaurar una copia de seguridad, seguir una restauración y trabajar con Docker.

El resto de la guía comienza en [Herramientas de línea de comandos](../cli_tools/index.md).

!!! tip "🖱️ ¿Prefieres botones a comandos?"

    Puedes hacer una copia de seguridad, y restaurarla, desde la aplicación: **Configuración › Administración › Copia de seguridad**. Consulta el [inicio rápido](../backup_restore/index.md#quick-start). La línea de comandos es para lo que la aplicación no hace, como las copias de seguridad programadas.

---

## 💾 Hacer una copia de seguridad de la instancia {: #backup }

`backup create` guarda toda la instancia en un único zip, con el servidor en marcha: la base de datos, los archivos subidos, los informes del bróker y los escenarios de estrés. Para copiar el directorio de datos a mano, consulta [Copia de seguridad](../filesystem.md#backup).

| Tarea | Comando |
| --- | --- |
| Crear una copia de seguridad | `backup create`; con `--encrypt`, un [archivo seguro](secure.md#backup-secure); con `--sealed` o `--recipient`, un [archivo sellado](sealed.md#backup-sealed) para copias de seguridad que se ejecutan solas |
| Comprobar una copia de seguridad y ver qué contiene | `backup inspect` |
| Probar una restauración sobre una copia, sin tocar la instancia | `backup restore --dry-run` |
| Restaurar en el siguiente inicio del servidor | `backup restore` |
| Seguir o cancelar una restauración | `backup pending` |
| Convertir un archivo seguro de nuevo en su zip | `backup decrypt` |
| Generar la clave de un archivo sellado | `backup keygen` |

**Dónde se ejecutan los comandos:**

| Instalación | Dónde | Comando |
| --- | --- | --- |
| Host | Terminal del servidor, carpeta de LibreFolio | `pipenv run ./dev.py backup …` |
| Docker | Terminal del servidor, carpeta de `docker-compose.yml`: el comando se ejecuta dentro del contenedor | `docker compose exec librefolio python dev.py backup …`, con las rutas del contenedor: [Hacer copias de seguridad con Docker](docker.md#backup-docker) |
| Un equipo tuyo | `backup keygen`, y abrir un archivo sellado donde esté la clave privada | [Un archivo sellado](sealed.md#backup-sealed) |

Una ruta relativa (`-o`, copias de seguridad, archivos de contraseña) empieza en la raíz del proyecto, desde dondequiera que ejecutes el comando: prefiere rutas absolutas. `backup --test-db create` hace una copia de seguridad del directorio de datos de prueba: una opción de desarrollo.

---

## 🔗 Relacionado

- 📄 **[Herramientas de línea de comandos](../cli_tools/index.md)** — Iniciar el servidor, gestionar usuarios, mantener la base de datos, …
