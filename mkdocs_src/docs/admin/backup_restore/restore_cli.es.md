# ⌨️ Restaurar desde la línea de comandos {: #restore-command }

**En el terminal del servidor**, donde se ejecuta LibreFolio: en el contenedor con Docker.

```bash
# 1. Comprueba el archivo sobre una copia, lee el informe y luego escribe "restore" para confirmar
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# 2. Reinicia LibreFolio: su siguiente inicio aplica la restauración
docker compose restart librefolio

# 3. Mira cómo fue
docker compose exec librefolio python dev.py backup pending
```

- 🧪 El paso 1 ejecuta la misma comprobación que `--dry-run`, muestra el mismo informe y luego te pide que escribas `restore`. Todavía no cambia nada: LibreFolio sigue funcionando con sus datos, la restauración espera al siguiente inicio.
- 🖥️ Instalación en el host: `pipenv run ./dev.py backup restore <archive>`, luego detén todo el servidor y [vuelve a iniciarlo](../cli_tools/server.md#start-the-server): nunca un solo worker.
- ⏳ Con LibreFolio de nuevo en marcha, `backup pending` indica `✅ The last restore was applied on …`. Antes del reinicio, `backup pending --cancel` descarta la restauración en espera, junto con su copia comprobada.
- 🤖 En un script, `--yes` confirma sin preguntar.
- 🔐 Copia de seguridad segura (`.lfbk`): `backup restore` pide la contraseña antes de la comprobación, o la lee con `--password-file` o `--password-stdin`, como hace `inspect` ([Comprobar una copia de seguridad](check.md#check)): en un script, una de las dos junto con `--yes`.
- 📖 Más: [Restaurar una copia de seguridad](../cli_backup/restore.md#backup-restore) y [Seguir o cancelar una restauración](../cli_backup/pending.md#backup-pending) en Herramientas de administración de la CLI: copias de seguridad.
