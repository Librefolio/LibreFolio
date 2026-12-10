# 🔄 Sincronización de FX

Los pares con un proveedor obtienen sus tipos de cambio de fuentes oficiales de bancos centrales. LibreFolio los descarga al añadir un par, siempre que lo solicites y — si tu administrador lo ha activado — de forma programada.

---

## 🔄 Sincronizar todos los pares

1. En la [página de FX](index.md), elige el periodo en el selector de fechas. Selecciona **Todo** para abarcar todo el historial.
2. Haz clic en **Sincronizar todo**. La ventana **Sincronizar tipos de cambio** enumera todos los pares con proveedor: los pares que solo tienen tipos de cambio manuales no tienen nada que descargar.
3. Haz clic en **Iniciar sincronización**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="sync-progress" alt="Progreso de la sincronización" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 Cómo leer los resultados

- Cada fila muestra un par, el proveedor que respondió, **↓** los tipos de cambio descargados y **Δ** los tipos de cambio nuevos o modificados.
- Una fila ámbar significa que el proveedor no envió tipos de cambio para el periodo; una fila roja significa que la sincronización falló. Pasa el cursor sobre el mensaje para leerlo completo y haz clic en el botón ↻ de la fila para reintentar ese par.
- El resumen de la parte inferior muestra cuántos pares se sincronizaron y los totales. **Reintentar N fallidos** vuelve a ejecutar todos los pares fallidos.
- Un historial largo puede necesitar más tiempo: si la ventana informa *Se agotó el tiempo de espera de la solicitud*, aumenta su **Tiempo de espera** y haz clic en **Reintentar N fallidos**.

---

## 🎯 Sincronizar un solo par

- En la página de FX, el botón **Sincronizar** de la tarjeta de un par, o de una fila de la tabla, descarga los tipos de cambio de ese par para el periodo seleccionado. Un mensaje informa del resultado.
- En la [página de detalle](detail/index.md) del par, **Sincronizar** abre la ventana de sincronización para el par y para cualquier par o activo con el que lo compares en el gráfico.

**Sincronizar** aparece atenuado en los pares que solo tienen tipos de cambio manuales.

---

## ⏳ Una sincronización por par a la vez

Un par se sincroniza mediante una sola solicitud a la vez. Mientras un par se está sincronizando, los botones **Sincronizar** de su tarjeta, de su fila de la tabla y de su página, y el botón **Iniciar** de la ventana de sincronización cuando esta incluye el par, quedan desactivados y muestran **Ya hay una sincronización de EUR/USD en curso: espera a que termine.** No se encola nada: cuando termina la sincronización, los botones vuelven a estar disponibles y puedes iniciar la siguiente. **Sincronizar todo** cuenta como una sincronización de todos los pares que abarca, por lo que no se puede iniciar una sincronización más corta de un solo par mientras **Sincronizar todo** está en curso.

Lo mismo se aplica entre pestañas del navegador y entre usuarios: el servidor rechaza una segunda sincronización de un par que ya se está sincronizando, y la aplicación lo indica con las mismas palabras. La sincronización automática (se ejecuta los días y a las horas que establece el administrador) deja el par que estás sincronizando para tu sincronización y se ocupa de los demás.

## ⚠️ Qué cambia una sincronización

- Las fechas del periodo que ya están almacenadas toman el valor del proveedor; las fechas que faltan se añaden. Antes de empezar, la ventana avisa cuando el periodo ya contiene tipos de cambio almacenados y para cuántos de sus pares.
- Las fechas fuera del periodo no se modifican.
- Si la primera ruta de un par falla, LibreFolio prueba la siguiente: consulta
  [Configuración del proveedor](detail/provider.md).

!!! warning "El proveedor tiene la última palabra"

    Una sincronización sobrescribe los tipos de cambio que editaste a mano dentro de su periodo. Para conservar tus propios tipos de cambio, usa un par sin proveedor (solo tipos de cambio manuales).

??? tip "🕰️ Falta historial más antiguo — cuando el gráfico de un par empieza más tarde de lo esperado"

    Un par que añades con un proveedor descarga todo su historial por sí solo. Si el gráfico de un par más antiguo empieza más tarde que el historial del proveedor, pon el periodo de la página de FX en **Todo** y haz clic una vez en **Sincronizar todo**: LibreFolio descarga todo lo que publican los proveedores, hasta hoy.

---

## 🕐 Sincronización automática

Cuando tu administrador activa el planificador en segundo plano, LibreFolio actualiza por su cuenta los tipos de cambio recientes de cada par con proveedor, a las horas que elija: consulta
[Planificador de datos de mercado](../../admin/settings/scheduler.md#market-data-scheduler).

---

## 🔗 Relacionado

- ➕ **[Añadir un par](add-pair.md)** — Rutas directas y en cadena
- 🔌 **[Proveedores de FX](providers/index.md)** — Los bancos centrales de los que LibreFolio lee los tipos de cambio
- ⚙️ **[Configuración del proveedor](detail/provider.md)** — Rutas, prioridades y fallbacks de un par
- 🧑‍💻 Para desarrolladores: **[Configuración y enrutamiento de FX](../../developer/backend/fx/configuration/index.md)**
