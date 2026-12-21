# 🛠️ Herramientas de línea de comandos

`dev.py` ejecuta las tareas de administración: iniciar el servidor, gestionar usuarios e invitaciones, mantener la base de datos, hacer copias de seguridad de la instancia. Cada página indica **dónde** ejecutar el comando y cuándo es necesario detener el servidor.

!!! tip "Dónde ejecutar los comandos"

    | Instalación | Dónde | Forma del comando |
    | --- | --- | --- |
    | **En el host** | Terminal en el servidor, en la carpeta de LibreFolio (la raíz del proyecto), entorno de Pipenv | `pipenv run ./dev.py <command>` — o `./dev.py <command>` tras `pipenv shell` |
    | **Docker, servidor en ejecución** | Terminal en el host, en la carpeta de `docker-compose.yml` | `docker compose exec librefolio python dev.py <command>` |
    | **Docker, servidor detenido** | La misma terminal | `docker compose stop librefolio`, después `docker compose run --rm librefolio python dev.py <command>` (contenedor puntual), después `docker compose start librefolio` |

    - En el contenedor no existe `pipenv run`: la imagen instala las dependencias de forma global.
    - `docker compose exec` inicia el comando como root, y `dev.py` cambia después por sí solo al usuario del servidor, de modo que los archivos que crea siguen siendo escribibles por el servidor; `LIBREFOLIO_ALLOW_ROOT=1` mantiene root ([detalles](../docker_advanced/commands.md#docker-exec)).
    - Los comandos `user`, `db current`, `db check`, `db currencies`, `backup create`, `backup inspect`, `backup restore`, `backup decrypt` y `backup pending` funcionan en la imagen ([Copias de seguridad con Docker](../cli_backup/docker.md#backup-docker)). `db upgrade` y `db downgrade` necesitan el servidor detenido, así que se usa la tercera forma ([Aplicar migraciones](database.md#apply-migrations)). Los comandos de desarrollo como `test` no forman parte de la imagen.

!!! info "📚 Esta guía está repartida en varias páginas"

    | Página | Comandos |
    | --- | --- |
    | [Iniciar el servidor](server.md) | `server` y sus opciones |
    | [Mantener la base de datos](database.md) | `db upgrade`, `db current`, `db check`, `db currencies`, `user init-settings`, `db create-clean` |
    | [Usuarios desde la línea de comandos](../users/command_line/index.md) | `user …`: cuentas, invitaciones, enlaces de restablecimiento |
    | [Herramientas de administración de la CLI: Copias de seguridad](../cli_backup/index.md) | `backup …` |

    Lo que puede detener una actualización: [Dos cuentas con la misma dirección de email](email_case_conflict.md),
    [Correcciones posteriores a las migraciones](post_migration_fixes.md), [Códigos de divisa que no son códigos ISO](currency_codes.md).

---

## 📋 Árbol completo de comandos {: #full-command-tree }

```bash
# Every command, by category
pipenv run ./dev.py --help

# The options of one command
pipenv run ./dev.py server --help
```

??? info "👩‍💻 Comandos de desarrollo y documentación"

    - **Frontend**: `pipenv run ./dev.py front build`, `front dev`, `front check` — [Desarrollo del frontend](../../developer/frontend/index.md)
    - **Pruebas**: `pipenv run ./dev.py test all` — [Recorrido por las pruebas](../../developer/test-walkthrough/index.md)
    - **Cliente de la API**: `pipenv run ./dev.py api sync` — [Resumen de la API](../../developer/api/overview.md)
    - **i18n**: `pipenv run ./dev.py i18n audit` — [Internacionalización](../../developer/frontend/i18n/index.md)
    - **Documentación**: `pipenv run ./dev.py mkdocs deploy` publica esta documentación en GitHub Pages; `pipenv run ./dev.py mkdocs gallery` regenera las capturas de pantalla con Playwright en un servidor de pruebas (`--no-populate` conserva los datos de prueba actuales).

    El conjunto completo de herramientas para desarrolladores: [Guía del flujo de trabajo de desarrollo](../../developer/dev_workflow.md).

---

## 🔗 Relacionado {: #related }

- 📄 **[Herramientas de administración de la CLI: Copias de seguridad](../cli_backup/index.md)** — Hacer copias de seguridad de la instancia
