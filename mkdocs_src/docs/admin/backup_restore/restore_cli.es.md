# ⌨️ Restaurar desde la línea de comandos {: #restore-command }

`backup restore` ejecuta la misma comprobación que la aplicación, muestra el mismo informe y te pide confirmación. Después LibreFolio se reinicia para aplicar la restauración, y el comando dice cómo terminó. Todas las opciones y mensajes: [Restaurar un archivo](../cli_backup/restore.md#backup-restore) y [Seguir el estado de una restauración o cancelarla](../cli_backup/pending.md#backup-pending) en Herramientas de administración CLI: Copias de seguridad.

---

## ♻️ Restaurar un archivo {: #restore-cli-steps }

**En la terminal del servidor**, donde se ejecuta LibreFolio: en el contenedor con Docker.

```bash
# Comprueba el archivo en una copia, lee el informe y luego escribe "restore": LibreFolio se reinicia y aplica la restauración
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

- 🧪 Hasta que escribas `restore`, nada cambia: LibreFolio sigue ejecutándose con sus datos.
- 🧹 Si la copia de seguridad previa puede necesitar el espacio de copias de seguridad conservadas en el servidor, el comando las enumera y te pide antes que escribas `delete` ([`--allow-removing-backups`](../cli_backup/restore.md#restore-allow)).
- 🛑 Después todos se quedan parados mientras dura el reinicio, y vuelven a iniciar sesión ([El inicio tras una restauración](next_start.md#next-start)).
- 🏁 El comando espera el desenlace, cinco minutos como máximo: `✅ The restore was applied`, o por qué no se aplicó ([Cómo termina](../cli_backup/restore.md#restore-outcomes)). `backup pending` lo vuelve a decir siempre que lo necesites.
- 🖥️ Instalación en el host: `pipenv run ./dev.py backup restore <archive>`.
- ⏹️ Con LibreFolio detenido, la restauración espera a su siguiente arranque, 24 horas como máximo: después, el arranque deja los datos como están (`stage_expired`). Mientras tanto, `backup pending --cancel` la descarta.
- ⚠️ Nunca recrees el contenedor mientras una restauración espera: la copia comprobada está en la [carpeta de trabajo](../filesystem.md#work-folder), dentro de él. `docker compose down` o un `up -d` que lo recrea pierde la copia, y el arranque registra la restauración como revertida (`stage_missing`).

---

## 🤖 En un script {: #restore-cli-script }

- ✅ `--yes` confirma sin preguntar: LibreFolio se reinicia enseguida, para todos. El [código de salida](../cli_backup/restore.md#restore-outcomes) dice cómo terminó.
- 🧹 `--yes` por sí sola nunca permite eliminar copias de seguridad: cuando la copia de seguridad previa necesita seguro su espacio, no se restaura nada; cuando solo podría necesitarlo, la restauración sigue y queda en espera si el espacio no basta. Añade [`--allow-removing-backups`](../cli_backup/restore.md#restore-allow) para permitirlo.
- 🔐 Una copia de seguridad segura (`.lfbk`): `backup restore` pide la contraseña antes de la comprobación, o la lee con `--password-file` o `--password-stdin`, como hace `inspect` ([Comprobar una copia de seguridad](check.md#check-secure)). En un script, usa una de las dos opciones junto con `--yes`.

---

<nav class="lf-step-nav" markdown>
[← 2. Comprobar una copia de seguridad](check.md){ .lf-step-nav__prev }
[Lo que viene a continuación →](index.md#what-follows){ .lf-step-nav__next }
</nav>
