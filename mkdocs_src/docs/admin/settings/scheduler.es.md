# 🕐 Planificador de datos de mercado {: #market-data-scheduler }

El planificador actualiza precios, tipos de cambio y perfiles de activos por sí solo, incluso cuando nadie tiene la sesión iniciada:

- 💰 **Actualización del precio actual** — cada pocos minutos, el último precio de cada activo que esté activo y tenga un proveedor de precios.
- 📊 **Sincronización del historial** — en los días y a las horas que elijas, los precios diarios de esos activos y los tipos de cada par FX con proveedor, durante al menos el **Horizonte de retrospectiva**, para rellenar los huecos.

    Si el último precio o tipo guardado es más antiguo, retrocede hasta ese día, como máximo un año; un activo sin ningún precio guardado recibe solo el horizonte: el planificador nunca descarga un historial completo. Los pares FX que solo tienen tipos manuales se omiten.
- 🪪 **Lectura del perfil de los activos** — una vez a la semana, de forma predeterminada los sábados a las `03:00`, el [perfil](../../user/assets/detail/profile/index.md) de cada activo que esté activo con al menos un enriquecedor: descripción, países, sectores, costes, cupones… Los perfiles cambian pocas veces: una vez a la semana es suficiente. A una fuente que rechaza por demasiadas solicitudes se le pregunta una vez más, después de su pausa.

Si el servidor está apagado o suspendido a la hora de la sincronización, la sincronización omitida se ejecuta en cuanto el servidor vuelve, sin esperar a la siguiente hora. Un servidor apagado durante semanas rellena todo su hueco. Una lectura de perfil omitida en los últimos siete días también se ejecuta en cuanto el servidor vuelve.

---

## ⚙️ Configurar la planificación {: #configure-the-schedule }

**Dónde:** **Configuración global › Tarea de actualización › Configuración de la planificación › Configurar…**, con la pestaña desbloqueada. El diálogo tiene su propio botón **Guardar**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <img class="gallery-img" data-category="settings" data-name="scheduler-config" alt="El diálogo Configuración de la planificación: el reloj UTC del servidor, la zona horaria, el intervalo de actualización, las horas y los días de sincronización y el horizonte de retrospectiva" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Campo | Valor predeterminado | Qué establece |
|---|---|---|
| **Zona horaria** | `UTC` | La zona horaria de las horas y los días siguientes; junto a ella, el reloj UTC del servidor. Antes del primer guardado de la planificación, decide `LIBREFOLIO_DEFAULT_TIMEZONE` **en el archivo `.env`**, si está definida; desde el primer guardado, prevalece tu valor, incluso cuando vuelve a ser `UTC` ([Variables de entorno](../configuration_accounts/sign_ups.md#accounts)). |
| **Actualizar cada** | 10 minutos | Con qué frecuencia se actualizan los precios actuales, de 1 a 1440 minutos. |
| **Horas de sincronización** | `06:00`, `23:00` | Cuándo se ejecuta la sincronización del historial; **Añadir hora** añade un horario. |
| **Días de sincronización** | Lun a sáb | Los días de la sincronización del historial. |
| **Horizonte de retrospectiva** | 14 días | Cuántos días pasados comprueba cada sincronización como mínimo, de 1 a 365. Retrocede más, hasta un año, cuando el último precio o tipo guardado es más antiguo. |
| **Horas de lectura** | `03:00` | En **Lectura del perfil de los activos**: cuándo se ejecuta la lectura semanal del perfil; **Añadir hora** añade un horario. |
| **Días de lectura** | Sáb | En **Lectura del perfil de los activos**: los días de la lectura del perfil. |

Mantén al menos una hora y un día, para la sincronización del historial y para la lectura del perfil. Una sincronización después del cierre de los mercados (por ejemplo, `22:00`) obtiene los datos más completos.

??? warning "🌍 Cambiar la zona horaria — las tareas se desplazan en el tiempo"

    Las horas y los días conservan sus valores, pero cuentan en la nueva zona horaria: las tareas se ejecutan en otro momento. También siguen el horario de verano de la zona horaria: `06:00` en `Europe/Rome` se ejecuta a las 05:00 UTC en invierno y a las 04:00 UTC en verano.

---

## 📜 Leer el log del planificador {: #read-the-scheduler-log }

**Dónde:** **Configuración global › Tarea de actualización › Estado del planificador**. Solo los administradores leen el estado y el log.

La fila muestra la última actualización del precio actual, con un punto para su resultado.

Mientras hay un reintento pendiente, una línea adicional indica su hora: **Falló: siguiente intento a las …** después de una actualización que no pudo terminar; de lo contrario, **Elementos pausados reintentados a las …** para los precios aplazados porque su proveedor estaba en pausa. Tras varias actualizaciones seguidas que no pudieron terminar, una línea roja indica cuántas: **3 ejecuciones fallidas seguidas**.
Haz clic en la fila (o en **Detalles…**): se abre el **Log de ejecución del planificador**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <img class="gallery-img" data-category="settings" data-name="scheduler-log" alt="El Log de ejecución del planificador: una ejecución de Sincronización del historial con algunos elementos fallidos y una ejecución de Precio actual sin ningún acierto, bajo los filtros por tarea, estado y periodo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Cada entrada es una ejecución: tarea (la lectura semanal es **Lectura del perfil**), hora, duración y cuántos elementos se completaron correctamente. 🟢 **OK**: todos, o nada que hacer; 🟡 **Parcial**: algunos fallaron o se aplazaron porque su proveedor se pausó tras demasiadas solicitudes; 🔴 **Error**: ninguno se completó correctamente y ninguno se aplazó.
- Haz clic en una entrada: cada activo o par FX, su proveedor y los precios modificados (**Delta**). Pasa el cursor sobre un error para leerlo completo; haz doble clic (mantén pulsado en un teléfono) para copiarlo.
- Un elemento aplazado muestra un icono de pausa y **Aplazado: proveedor en pausa**: pasa el cursor sobre la etiqueta para leer el mensaje del proveedor. La entrada cuenta los elementos aplazados con ⏸, junto a ✓ y ✗ (por ejemplo, `3/5 ✓ · 1 ⏸ · 1 ✗`), y **Reintento a las** en la cabecera indica la hora del reintento. Un elemento aplazado cuyo proveedor indicó cuánto esperar también da su propia hora, **Reintento a las …**, junto a **Aplazado**.
- Filtra por tarea, estado o período, desde la última hora hasta los últimos 30 días. Solo se conservan las ejecuciones más recientes.
