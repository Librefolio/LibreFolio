# 💾 Copias de seguridad y espacio {: #backup-and-space }

Las cuatro se leen solo del entorno.

## `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` {: #librefolio-backup-max-upload-mb }

Déjala sin establecer. El mayor tamaño, en megabytes, de un archivo que un administrador puede subir para comprobarlo con vistas a una restauración; `0` significa sin límite. Consulta [El límite de subida de una restauración](../backup_restore/restore_limits.md#restore-upload-limit).

**Valor predeterminado**: _sin establecer_: sin límite.

**`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`** con un valor que no sea un número entero: el servidor no se detiene; las subidas responden `503` y el registro contiene un error, ya desde el inicio ([Comprobaciones de arranque](../configuration_security/startup_checks.md#startup-checks)) y luego cada vez que se lee el límite.

## `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` {: #librefolio-backup-max-restore-mb }

Déjala sin establecer. El mayor tamaño, en megabytes, al que un archivo puede descomprimirse mientras se comprueba para una restauración, según los tamaños que declara su manifiesto; `0` significa sin límite.

**Valor predeterminado**: _sin establecer_: sin límite.

Un valor que establezcas siempre prevalece, `0` incluido; `backup restore` en la línea de comandos también lo respeta. Un archivo que supere el límite se rechaza antes de descomprimir nada (`unpacked_too_large`).

**Un valor que no sea un número entero** no detiene el servidor:

- las comprobaciones de una restauración responden `503` (`backup_restore_unavailable`);
- el registro contiene un error ya desde el inicio ([Comprobaciones de arranque](../configuration_security/startup_checks.md#startup-checks)), luego en cada comprobación;
- la pestaña **Seguridad** de Configuración › Administración lo notifica (`backup.restore_limit`).

## `LIBREFOLIO_BACKUP_RECIPIENTS` {: #librefolio-backup-recipients }

Una o dos claves públicas de age (`age1…`), separadas por comas: `backup create --sealed` crea entonces una copia de seguridad [sellada](../backup_sealed.md#sealed). No es un secreto.

**Valor predeterminado**: _sin establecer_.

Las claves tal como las imprimen `backup keygen` o `age-keygen`; dos solo mientras se cambia una clave. La copia sellada es un `.tar` que solo abren las claves privadas correspondientes, nunca la clave de instancia.

Un valor que no se pueda usar (una clave que no sea `age1…`, más de dos, la misma dos veces) no detiene el servidor: el registro contiene un error y la pestaña **Seguridad** de Configuración › Administración lo notifica (`backup.recipients`).

## `LIBREFOLIO_STORAGE_LIMIT_MB` {: #librefolio-storage-limit-mb }

Déjala sin establecer en una instalación propia: el límite se establece en la barra de espacio de la página **Archivos**. El espacio que puede ocupar la instancia, en megabytes; `0` significa sin límite. Consulta [La barra de espacio](../backup_restore/space.md#space-used).

**Valor predeterminado**: _sin establecer_.

- **Establecida**: prevalece sobre la opción **Espacio total de LibreFolio (MB)**, sea cual sea el valor que un administrador haya guardado, y la bloquea: el campo de la barra de espacio aparece desactivado (en gris) y se rechaza el guardado.
- **Sin establecer**: decide la opción, `0` hasta que un administrador guarde otro valor.
- **No es un número entero**: se ignora y se aplica la opción.

Más allá del límite, LibreFolio rechaza un archivo subido, un informe de bróker, una copia de seguridad iniciada a mano y una restauración que llevaría los datos más allá; no elimina nada. El administrador no puede subirlo desde aquí: el mensaje pide hacerlo a quien aloja la instancia.

Por debajo del límite, o sin límite, las mismas incorporaciones, salvo una copia de seguridad, se rechazan cuando el disco se quedaría con menos de 64 MB libres: [La reserva del disco](../backup_restore/space.md#disk-reserve).
