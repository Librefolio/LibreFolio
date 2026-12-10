# 📤 El límite de subida de una restauración {: #restore-upload-limit }

Un administrador sube el archivo desde Configuración › Administración › Copia de seguridad ([Restaurar desde Configuración › Administración › Copia de seguridad](restore_app.md#restore-settings)), mediante `PUT /api/v1/backup/restore/upload`, y la instancia lo comprueba sobre una copia, como hace `backup restore --dry-run` en la [línea de comandos](../cli_backup/dry_run.md#backup-restore-dry-run). Dos variables limitan su tamaño máximo.

**`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`** limita el archivo tal como se envía, comprimido:

| Valor | Archivo más grande aceptado |
| --- | --- |
| Sin establecer, o vacío | Sin límite |
| `0` | Sin límite |
| Un número entero, como `2048` | Esos megabytes, de 1024 × 1024 bytes cada uno |

1. **En `.env`**, o en el entorno del contenedor:

    ```bash
    LIBREFOLIO_BACKUP_MAX_UPLOAD_MB=2048
    ```

2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
3. **En la configuración del proxy** delante de LibreFolio, deja pasar al menos esa cantidad: Nginx con `client_max_body_size`, por defecto solo 1 MB (`client_max_body_size 2048m;` coincide con el ejemplo), y tu CDN, si limita el tamaño de una solicitud.

El límite vigente se lee en `upload_limit_mb` de `GET /api/v1/backup/restore/status`: `0` sin límite, `null` valor ilegible. Configuración › Administración › Copia de seguridad lo muestra en la tarjeta de restauración (*Archivos de hasta 500 MB.*) y rechaza un archivo mayor antes de enviarlo.

| La subida responde | Código | Cuándo |
| --- | --- | --- |
| `413` | `backup_too_large`, con el límite en `limit_mb` | Archivo por encima del límite: antes de escribir nada si la solicitud anuncia su tamaño; de lo contrario, en cuanto la subida supera el límite. No se conserva nada |
| `413` sin `backup_too_large` | — | Procede del proxy, no de LibreFolio |
| `503` | `backup_upload_unavailable` | Valor que no es un número entero (`500MB`, `-1`): el servidor no se detiene, pero el registro de inicio ya contiene `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: …` (`check` es `backup.upload_limit`) y cada subida añade al registro un error que nombra la variable: `The upload limit of a restore cannot be read` |
| `507` | `backup_no_space` | El disco del directorio de datos no tiene espacio para el archivo y, durante la comprobación, para su copia descomprimida (cuánto: [Probar una restauración sobre una copia](../cli_backup/dry_run.md#backup-restore-dry-run)); también cuando el disco solo se declara lleno al final del archivo, como puede ocurrir en un sistema de archivos en red o con una cuota. La comprobación tiene un código propio, `no_space`: `507` si ni siquiera puede empezar, rechazo del archivo una vez que se ejecuta |
| `500` | `backup_upload_failed` | La subida no se puede escribir por otro motivo; el registro contiene la causa |

**`LIBREFOLIO_BACKUP_MAX_RESTORE_MB`** limita el tamaño descomprimido, a partir de los tamaños que declara el manifiesto, antes de que la comprobación descomprima nada: un zip puede descomprimirse hasta mucho más que su tamaño, en el disco del directorio de datos.
{: #restore-size-limit }

| Valor | Tamaño descomprimido máximo de un archivo |
| --- | --- |
| Sin establecer, o vacío | Sin límite |
| `0` | Sin límite |
| Un número entero, como `16384` | Esos megabytes, de 1024 × 1024 bytes cada uno |

- Un archivo por encima del límite se rechaza antes de descomprimir nada: la comprobación falla con el código `unpacked_too_large` y no queda nada de la copia. Un archivo seguro se descifra primero (aproximadamente su tamaño) y luego se mide de la misma forma.
- Un valor que establezcas siempre prevalece, incluido `0`. `backup restore` en la línea de comandos sigue el mismo límite; quien ejecuta el servidor lo levanta para un comando concreto con `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` delante ([Probar una restauración sobre una copia](../cli_backup/dry_run.md#backup-restore-dry-run)).
- Un valor que no sea un número entero no detiene el servidor: el registro de inicio ya contiene `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: …` (`check` es `backup.restore_limit`), luego cada comprobación, `POST /api/v1/backup/restore/stage`, responde `503` con el código `backup_restore_unavailable`, el archivo se conserva y el registro contiene un error.
