# 🩹 Correcciones posteriores a las migraciones {: #post-migration-fixes }

Justo después de las migraciones, cada arranque ejecuta las **correcciones posteriores a las migraciones**: reparaciones que una migración no puede hacer. Normalmente no hay nada que hacer. En el registro (la salida del servidor, guardada también en `logs/`) puede que leas:

| Línea del registro | Significado |
| --- | --- |
| ✅ `Post-migration fixes applied and verified` | Se hizo una reparación. En una base de datos grande, ese arranque es más lento, una vez. |
| ⚠️ `Post-migration fix failed` | La base de datos quedó como estaba y el servidor arrancó con normalidad. La advertencia da el error y la copia de la base de datos que se guarda junto a la original hasta que la elimines (`app.db.pre-autoincrement-20261008T101500Z.bak`). La corrección se vuelve a intentar en el siguiente arranque. |
| 🩺 `Post-migration fixes skipped` | No se pudo hacer la copia, o la base de datos no pasa la comprobación de integridad de SQLite. No cambió nada. |
| 🔗 `Foreign key violations already in the database, left as they are` | La base de datos contiene referencias a filas que ya no existen, enumeradas en la advertencia. Las correcciones las dejan como están y aun así se ejecutan: una corrección solo falla por una referencia rota que ella misma añadiría. |

El archivo vacío `app.db.post-migration.lock`, junto a la base de datos, hace que las ejecuciones se turnen cuando varios workers arrancan a la vez: déjalo donde está.

Las correcciones:

- **`autoincrement`**: el id de cualquier usuario, bróker, activo, transacción, ruta de conversión FX o evento de activo que se elimine nunca se vuelve a asignar. Durante la conversión, elimina las carpetas de informes de los brókeres que ya no existen, para que un bróker nuevo no las herede.
- **`orphan_pair_halves`**, una vez: repara las transferencias que una eliminación de bróker dejó sin su otra mitad en los brókeres restantes.
    - 📈 Valores recibidos del bróker eliminado → posición de apertura al coste de la transferencia, desde la fecha de la transferencia. El capital de ese bróker los cuenta a ese coste, no a su valor de mercado al llegar, así que su ganancia incluye también lo que ganaron antes de la transferencia.

        Sin un coste registrado se quedan sin él y la aplicación informa de una adquisición sin valor de compra: introduce el coste en la transacción.
    - 💶 Transferencias de fondos con el bróker eliminado → depósitos o retiros: el capital y la ganancia no cambian.
    - 📤 Valores enviados **al** bróker eliminado: justo después de las correcciones, en el mismo arranque, cada transferencia se convierte en un ajuste que saca los valores del bróker emisor, sin valor: solo baja la cantidad, y el coste cuenta como una pérdida realizada en ese bróker.

        Una línea de registro por cada una (`Lone transfer leg converted to an ADJUSTMENT-out without a value`). Si la base de datos no pasa la comprobación rápida de SQLite, se quedan como estaban (`Lone transfer legs left as they are: the database failed its quick check`).

        Si falla todo el paso (`Lone transfer legs could not be converted; starting normally`), no se cambia nada y el servidor arranca de todos modos.
- **`event_types`**, una vez: repara los eventos de activo con un tipo que LibreFolio no conoce, como `dividend` o `dividendo` escritos a mano en un CSV. Hasta ahora, un evento así hacía que fallara la carga de toda la lista de eventos del activo, de modo que no se mostraba ninguno.
    - ✅ Un tipo que solo difiere en mayúsculas/minúsculas o en espacios (`dividend`, ` Split `) se corrige.
    - 🗑️ Un evento cuyo tipo sigue siendo desconocido se elimina. Una transacción vinculada se mantiene, sin su evento: vuelve a vincularla al evento correcto si lo necesitas.

??? tip "⌨️ Ejecutar las correcciones a mano — para previsualizarlas o reintentar una que falló"

    **En el host**, en la terminal del servidor, en la carpeta de LibreFolio, **con el servidor detenido** (el script no lo comprueba). En Docker: [Correcciones posteriores a las migraciones con el servidor detenido](../docker_advanced/post_migration.md#post-migration-fixes).

    ```bash
    # Preview: report what would be fixed, change nothing
    pipenv run python -m backend.app.db.post_migration --dry-run

    # Apply the fixes
    pipenv run python -m backend.app.db.post_migration
    ```

    El script imprime cada corrección como `clean` (nada que hacer), `would_apply` (simulación), `applied` o `failed`, con las carpetas de brókeres huérfanas, la copia guardada y cualquier error, y después una línea por cada transferencia de valores enviada a un bróker eliminado (`Lone transfer leg …`); sale con `1` cuando algo falla.

    `--db PATH` y `--data-dir PATH` lo apuntan a otra base de datos o a otro directorio de datos.

    Para ver qué hará `orphan_pair_halves` en tu base de datos, ejecuta `--dry-run` antes del primer arranque de la nueva versión: imprime `Fix orphan_pair_halves: would_apply` cuando hay algo que reparar.

    Una advertencia enumera las transacciones por id, agrupadas por conversión (`TRANSFER->ADJUSTMENT`), con las que se quedarán sin coste y con las transferencias de valores enviadas a un bróker eliminado; estas reciben una línea cada una después de las correcciones (`would become an ADJUSTMENT-out without a value`).

    El script imprime en la consola lo que el servidor escribiría en el registro: la advertencia y, en una ejecución real, una línea por cada transacción modificada (con `LOG_LEVEL` en `INFO`, el valor por defecto). No escribe ningún archivo de registro: guarda su salida si quieres un registro de la reparación.

🔗 Cómo funcionan las correcciones por dentro: [Esquema de la base de datos — Correcciones posteriores a las migraciones](../../developer/architecture/database/post_migration.md#post-migration-fixes).
