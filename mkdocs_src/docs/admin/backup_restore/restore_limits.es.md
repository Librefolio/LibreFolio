# 📤 Límites de tamaño de una restauración {: #restore-upload-limit }

Un administrador sube el archivo desde [Configuración › Administración › Copia de seguridad](restore_app.md#restore-settings), mediante `PUT /api/v1/backup/restore/upload`, y la instancia lo comprueba sobre una copia, como hace `backup restore --dry-run` en la [línea de comandos](../cli_backup/dry_run.md#backup-restore-dry-run). Dos variables limitan lo grande que puede ser un archivo; ambas están desactivadas por defecto.

| Variable | Qué limita | Desactivada |
| --- | --- | --- |
| `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` | El archivo tal como se envía, comprimido | Sin establecer, vacía o `0` |
| `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` | El archivo una vez descomprimido, a partir de los tamaños que declara su manifiesto | Sin establecer, vacía o `0` |

Un número entero, como `2048`, son esos megabytes, de 1024 × 1024 bytes cada uno.

---

## 📤 Limitar la subida {: #upload-limit }

1. **En `.env`**, o en el entorno del contenedor:

    ```bash
    LIBREFOLIO_BACKUP_MAX_UPLOAD_MB=2048
    ```

2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
3. **En la configuración del proxy** delante de LibreFolio, deja pasar al menos esa cantidad: Nginx con `client_max_body_size`, por defecto solo 1 MB (`client_max_body_size 2048m;` coincide con el ejemplo), y tu CDN, si limita el tamaño de una solicitud.

Configuración › Administración › Copia de seguridad muestra el límite en la tarjeta de restauración (*Archivos de hasta 500 MB.*) y rechaza un archivo mayor antes de enviarlo. La API lo lee en `upload_limit_mb` de `GET /api/v1/backup/restore/status`: `0` sin límite, `null` valor ilegible.

??? info "📡 Qué responde la subida"

    | La subida responde | Código | Cuándo |
    | --- | --- | --- |
    | `413` | `backup_too_large`, con el límite en `limit_mb` | Archivo por encima del límite: antes de escribir nada si la solicitud anuncia su tamaño; de lo contrario, en cuanto la subida supera el límite. No se conserva nada |
    | `413` sin `backup_too_large` | — | Procede del proxy, no de LibreFolio |
    | `503` | `backup_upload_unavailable` | Valor que no es un número entero (`500MB`, `-1`): el servidor no se detiene, pero el registro de inicio ya contiene `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: …` (`check` es `backup.upload_limit`), y cada subida escribe en el registro `The upload limit of a restore cannot be read` |
    | `507` | `backup_no_space` | El disco de la [carpeta de trabajo](../filesystem.md#work-folder) no tiene espacio para el archivo o, durante la comprobación, para su copia descomprimida (cuánto: [Comprobar una copia de seguridad](check.md#compare)); también cuando el disco solo se declara lleno al final del archivo, como puede ocurrir en un sistema de archivos en red o con una cuota. La comprobación tiene un código propio, `no_space`: `507` si ni siquiera puede empezar, rechazo del archivo una vez que se ejecuta |
    | `500` | `backup_upload_failed` | La subida no se puede escribir por otro motivo; el registro contiene la causa |

---

## 📦 Limitar el tamaño descomprimido {: #restore-size-limit }

Un zip puede descomprimirse hasta mucho más que su tamaño, en el disco de la carpeta de trabajo. `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` fija lo máximo a lo que puede descomprimirse, comprobado a partir de los tamaños que declara el manifiesto antes de descomprimir nada:

```bash
LIBREFOLIO_BACKUP_MAX_RESTORE_MB=16384
```

- 🚫 Un archivo por encima del límite se rechaza antes de descomprimir nada: la comprobación falla con el código `unpacked_too_large` y no queda nada de la copia. Un archivo seguro se descifra primero (aproximadamente su tamaño) y luego se mide de la misma forma.
- ⌨️ `backup restore` en la línea de comandos sigue el mismo límite. Un valor que establezcas siempre prevalece, incluido `0`: quien ejecuta el servidor levanta el límite para un comando concreto con `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` delante ([Probar una restauración sobre una copia](../cli_backup/dry_run.md#backup-restore-dry-run)).

??? info "⚠️ Un valor que no es un número entero"

    No detiene el servidor: el registro de inicio ya contiene `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: …` (`check` es `backup.restore_limit`). Luego cada comprobación, `POST /api/v1/backup/restore/stage`, responde `503` con el código `backup_restore_unavailable`; el archivo se conserva y el registro contiene un error.

---

<nav class="lf-step-nav" markdown>
[← 2. Comprobar una copia de seguridad](check.md){ .lf-step-nav__prev }
[Qué hay que tener en cuenta →](index.md#what-follows){ .lf-step-nav__next }
</nav>
