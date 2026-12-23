# ⌨️ Restaurar desde la línea de comandos {: #restore-command }

`backup restore` ejecuta la misma comprobación que la aplicación, muestra el mismo informe y te pide confirmación; tú eliges cuándo reiniciar. Todas las opciones y mensajes: [Restaurar un archivo](../cli_backup/restore.md#backup-restore) y [Seguir el estado de una restauración o cancelarla](../cli_backup/pending.md#backup-pending) en Herramientas de administración CLI: Copias de seguridad.

---

## ♻️ Restaurar un archivo {: #restore-cli-steps }

**En la terminal del servidor**, donde se ejecuta LibreFolio: en el contenedor con Docker.

```bash
# 1. Comprueba el archivo en una copia, lee el informe y luego escribe "restore" para confirmar
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# 2. Reinicia LibreFolio: su próximo arranque aplica la restauración
docker compose restart librefolio

# 3. Comprueba cómo ha ido
docker compose exec librefolio python dev.py backup pending
```

- 🧪 El paso 1 todavía no cambia nada: LibreFolio sigue ejecutándose con sus datos y la restauración espera al siguiente arranque ([El arranque después de una restauración](next_start.md#next-start)).
- 🖥️ Instalación en el host: `pipenv run ./dev.py backup restore <archive>`, luego detén todo el servidor y [vuelve a iniciarlo](../cli_tools/server.md#start-the-server): nunca un único worker de forma aislada.
- ⚠️ Reinicia el contenedor, nunca lo recrees: la copia comprobada espera en la [carpeta de trabajo](../filesystem.md#work-folder), dentro de él. `docker compose down` o un `up -d` que lo recrea pierde la copia, y el arranque registra entonces la restauración como revertida (`stage_missing`).
- ⏰ Reinicia antes de 24 horas: una confirmación más antigua caduca, y el arranque deja los datos como están (`stage_expired`).
- ⏳ Con LibreFolio de nuevo en marcha, `backup pending` indica `✅ The last restore was applied on …`. Antes del reinicio, `backup pending --cancel` descarta la restauración en espera, junto con su copia comprobada.

---

## 🤖 En un script {: #restore-cli-script }

- ✅ `--yes` confirma sin preguntar.
- 🔐 Una copia de seguridad segura (`.lfbk`): `backup restore` pide la contraseña antes de la comprobación, o la lee con `--password-file` o `--password-stdin`, como hace `inspect` ([Comprobar una copia de seguridad](check.md#check-secure)). En un script, usa una de las dos opciones junto con `--yes`.

---

<nav class="lf-step-nav" markdown>
[← 2. Comprobar una copia de seguridad](check.md){ .lf-step-nav__prev }
[Lo que viene a continuación →](index.md#what-follows){ .lf-step-nav__next }
</nav>
