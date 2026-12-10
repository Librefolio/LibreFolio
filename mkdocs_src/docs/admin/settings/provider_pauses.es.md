# ⏸️ Pausas de los proveedores {: #provider-pauses }

Cuando un proveedor de precios o tipos de cambio (Yahoo Finance, el Banco Central Europeo…) responde «demasiadas solicitudes» (HTTP 429), LibreFolio lo pausa: hasta que termina la pausa, ninguna solicitud llega a él, ni desde el [planificador de datos de mercado](scheduler.md#market-data-scheduler) ni desde un usuario. Una pausa se aplica a todos los usuarios y a todas las tareas del servidor.

Las pausas están activadas de forma predeterminada. `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS=0` las desactiva.

**Dónde:** **en el archivo `.env`** (o en el entorno del contenedor). Estos son los valores predeterminados:

```env
LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS=60
LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS=3600
```

| Variable | Valor predeterminado | Qué hace |
| --- | --- | --- |
| `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` | `60` | La primera pausa, en segundos, que se duplica con cada rechazo consecutivo: un número entero de `0` a `86400` (un día). `0` desactiva las pausas. |
| `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` | `3600` | La pausa más larga que alcanza la duplicación, en segundos: un número entero de `1` a `86400`, no inferior a la primera pausa mientras las pausas están activadas. El `Retry-After` de un proveedor aún puede pedir más, hasta un día. |

Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

- Un valor que LibreFolio no puede usar no detiene el servidor: el log contiene un error ([En el log](#provider-pauses-log)) y se aplican ambos valores predeterminados, 60 y 3600: las pausas siguen activadas.
- Con las pausas desactivadas, cada solicitud vuelve a ir al proveedor; el planificador sigue contando una solicitud rechazada como aplazada ([más abajo](#provider-pauses-effects)).

---

## ⏱️ Cuánto dura una pausa {: #provider-pauses-length }

- **El primer rechazo** pausa el proveedor durante `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS`, 60 segundos de forma predeterminada.
- **Cada rechazo consecutivo** duplica la pausa, hasta `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS`. Con los valores predeterminados: 2 minutos, luego 4, 8, 16 y 32, y después una hora en cada rechazo adicional. Las solicitudes rechazadas a la vez cuentan como un solo rechazo.
- **Un `Retry-After`**, cuando el proveedor lo envía, es la pausa mínima que aplica LibreFolio: se respeta incluso más allá de la pausa más larga, hasta un día.
- **Un extra aleatorio** de hasta un 10 % se añade a cada pausa, nunca más allá de un día.
- **Cuando termina una pausa**, se deja pasar una solicitud para probar el proveedor; las demás siguen contando como en pausa hasta que haya un resultado, como máximo un minuto. Una respuesta termina la serie: el siguiente rechazo empieza de nuevo desde la primera pausa. Lo mismo ocurre con un rechazo que llega, desde el final de la pausa anterior, después de un intervalo mayor que la pausa más larga.
- **Una pausa se aplica a todo el proveedor**, excepto con el CSS Scraper: un sitio que rechaza pausa solo las páginas de ese sitio; los demás sitios se siguen leyendo.

---

## 👀 Quién espera y qué ves {: #provider-pauses-effects }

| Dónde | Durante una pausa |
| --- | --- |
| 🕐 [Planificador de datos de mercado](scheduler.md#market-data-scheduler) | Los activos y pares FX de un proveedor en pausa se **aplazan**: ni se actualizan ni fallan, y su tarea es **Parcial**. La tarea se ejecuta de nuevo cuando termina la primera de esas pausas, o a su hora habitual si esta llega antes. Cómo lo muestran **Estado del planificador** y el **Log de ejecución del planificador**: [Leer el log del planificador](scheduler.md#read-the-scheduler-log). |
| 💰 Precios en vivo, en la lista de activos y en la página de un activo | Se mantiene el último precio guardado, sin ningún mensaje nuevo. Cuando todos los activos sobre los que pregunta la página tienen su proveedor en pausa, la página vuelve a preguntar por sí misma únicamente cuando termina la primera de esas pausas; mientras un proveedor siga respondiendo, la actualización continúa y LibreFolio no llama a los que están en pausa. Después de una actualización que falla, la siguiente espera el doble, y así hasta diez minutos, hasta que una vuelva a funcionar. |
| 🔌 **Probar configuración**, en el diálogo del activo | ⚠️ *En pausa por demasiadas solicitudes hasta …*, con la hora en que termina la pausa; la prueba se supera igualmente. Consulta [Conectar un proveedor de precios](../../user/assets/create-edit/index.md). |
| 🔎 Búsqueda de activos | Un proveedor en pausa no devuelve resultados hasta que termina su pausa; los demás responden como de costumbre. |
| 💱 Tipos de cambio | Un proveedor en pausa cuenta como una ruta que ha fallado: un par FX con otra ruta obtiene su tipo allí, como cuando un banco central no responde ([Configuración del proveedor](../../user/fx/detail/provider.md)). De lo contrario, el planificador aplaza el par, igual que hace con un activo. |

---

## 💤 En memoria {: #provider-pauses-memory }

- **Cada proceso del servidor mantiene sus propias pausas en memoria.** Un reinicio las olvida, incluido un despliegue. Con varios procesos del servidor (`--workers N`), cada uno aprende una pausa a partir de un rechazo propio; la imagen de Docker ejecuta uno.

---

## 📋 En el log {: #provider-pauses-log }

| Nivel | El log dice | Cuándo |
| --- | --- | --- |
| ⚠️ `warning` | `Provider refused for too many requests: paused`, con `domain` (`asset` o `fx`), `provider`, `scope` (el sitio, con el CSS Scraper), `wait_s`, los segundos de pausa por delante, y `retry_after`, la espera que pidió el proveedor, si la hay | Un proveedor rechazó una solicitud |
| ℹ️ `info` | `Provider answering again after a pause`, con `refusals`, los rechazos consecutivos anteriores | La primera respuesta después de una pausa |
| ❌ `error` | `Provider pause settings cannot be used: the defaults apply`, con `variable`, `code` (`PROVIDER_COOLDOWN_BASE_INVALID` o `PROVIDER_COOLDOWN_MAX_INVALID`) y `reason` | Una de las dos variables tiene un valor que no se puede usar: una vez por proceso del servidor, la primera vez que LibreFolio está a punto de llamar a un proveedor |

En el nivel `DEBUG`, `Provider call skipped: paused after too many requests`, con `wait_s`, marca cada solicitud que una pausa impidió enviar. Las líneas del planificador, `Scheduler: current-price refresh` y `Scheduler: history sync`, indican los elementos aplazados en `deferred`, con `retry_at`.
