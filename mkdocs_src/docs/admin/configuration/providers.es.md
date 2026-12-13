# 📈 Proveedores de precios e importaciones de brókeres {: #providers-and-imports }

**Pausas de proveedores**, las dos primeras opciones: durante una pausa ninguna solicitud llega al proveedor. Activadas de forma predeterminada. El `Retry-After` de un proveedor aún puede pedir más, hasta un día. Un valor que no se pueda usar en cualquiera de las dos variables no detiene el servidor: el registro contiene un error y se aplican ambos valores predeterminados.

## `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` {: #librefolio-provider-cooldown-base-seconds }

La primera pausa de un proveedor de precios que responde «demasiadas solicitudes» (HTTP 429); cada rechazo consecutivo duplica la siguiente pausa. Un número entero de segundos de `0` a `86400`; `0` desactiva las pausas. Consulta [Pausas de proveedores](../settings/provider_pauses.md#provider-pauses).

**Valor predeterminado**: `60`.

## `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` {: #librefolio-provider-cooldown-max-seconds }

La pausa más larga que alcanza la duplicación: un número entero de segundos de `1` a `86400`, no inferior a la primera pausa mientras las pausas estén activadas. El `Retry-After` de un proveedor aún puede pedir más, hasta un día. Consulta [Cuánto dura una pausa](../settings/provider_pauses.md#provider-pauses-length).

**Valor predeterminado**: `3600`.

## `LIBREFOLIO_PROBE_RATE_LIMIT` {: #librefolio-probe-rate-limit }

Cuántas veces por minuto puede un usuario probar la configuración de un proveedor de precios (**Probar Configuración** en el formulario de activo; **Consultar Proveedor** también cuenta). Un número entero de `0` a `10000`; `0` desactiva el límite.

**Valor predeterminado**: `30`.

Las pruebas pueden llamar al proveedor; superado el límite, el formulario indica al usuario cuándo volver a intentarlo.

`0` solo para una instancia de pruebas (`./dev.py server --test` lo hace): el registro contiene una advertencia en cada arranque. Se lee en cada prueba: un cambio se aplica sin reiniciar. Un valor que no se pueda usar no detiene el servidor: el registro contiene un error y se aplica `30`.

## `LIBREFOLIO_BRIM_PREWARM` {: #librefolio-brim-prewarm }

Opcional. `true` hace que los workers de importación de informes de brókeres estén listos al arrancar, con los plugins de importación cargados. Consulta [Arquitectura de BRIM → Precarga y calentamiento](../../developer/backend/brim/architecture/concurrency.md#parse-pool-warm-up).

**Valor predeterminado**: `false` (`true` en modo de prueba).

La primera importación de bróker tras un arranque es unos 4 segundos más rápida, a cambio de unos 80 MB de memoria desde el inicio y unos 1,4 segundos de CPU en cada arranque; en una máquina pequeña en la nube cuestan más que los segundos que ahorran, así que está desactivada.

Valores válidos: `true` o `false`; `1`/`0`, `yes`/`no` y `on`/`off` también, sin distinguir mayúsculas de minúsculas. Cualquier otro valor no detiene el servidor, a diferencia de las opciones principales: el registro contiene una advertencia al arrancar y la opción permanece desactivada.
