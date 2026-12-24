# 📊 Panel

El Panel es el **centro de control de tu cartera**: una sola pantalla que te dice cuánto vale tu cartera, cómo
está rindiendo y dónde está asignado tu dinero.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="La parte superior del Panel: los rangos de tiempo predefinidos y las fechas, los filtros de divisa y bróker, Exportación IA y Actualizar, las pestañas, y después las tarjetas P&L período, Rentabilidades y Patrimonio neto, y los Saldos de efectivo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗂️ Diseño por pestañas

1. **Resumen** (predeterminado) — las cifras y los gráficos de toda la cartera, más abajo.
2. **[Posiciones](positions/index.md)** — posiciones abiertas, ponderaciones y los lotes (FIFO) que hay detrás de cada una.
3. **[Asignación](allocation.md)** — dónde está expuesta una parte de tu cartera: filtros por clase, activo y grupo de exposición, un
   gráfico o un mapa, una tabla y una matriz de clase por dimensión.
4. **[Riesgo](#risk-tab)** — el panel **Riesgo de la cartera**.
5. **[Transacciones](#transactions-tab)** — las operaciones del rango y los brókers seleccionados.

---

## 📈 Pestaña Resumen

| Sección | Descripción |
|---------|-------------|
| **[Tarjetas KPI](kpi-cards.md)** | Patrimonio neto, P&L período y métricas de rentabilidad. |
| **Saldos de efectivo** | Saldos líquidos por divisa en los brókers del ámbito seleccionado. |
| **[Gráfico de crecimiento](charts/growth.md)** | Valor de la cartera a lo largo del tiempo en tres vistas: valores absolutos (Abs), tasas de rentabilidad (%) y el dinero realmente ganado (P&L). |
| **[Panel de asignación](charts/allocation-panel.md)** | De qué está compuesta la cartera, por Tipo, Sector, Área o Activo, hoy y a lo largo del tiempo. |
| **[Calendario de cupones](coupon-calendar.md)** | Cuándo pagan tus bonos, cuánto, y qué has cobrado. Solo cuando tienes bonos. |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="El Resumen del Panel: las tarjetas KPI y los Saldos de efectivo arriba, después el gráfico de Crecimiento de la cartera en vista Abs junto al gráfico de anillo de Asignación de activos por tipo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🪙 Saldos de efectivo

El panel **Saldos de efectivo** suma tu efectivo por divisa: USD en un bróker y EUR en otro aparecen uno al lado del
otro. Con el filtro de bróker activado, cuenta solo el efectivo de los brókers seleccionados.

---

## 🛡️ Pestaña Riesgo {: #risk-tab }

El panel **Riesgo de la cartera** responde a cinco preguntas: **¿Cuánto puede doler?**, **¿Cómo se mueve?**, **¿Estoy tan
diversificado como creo?**, **¿Me están pagando por este riesgo?** y **¿Qué pasa si…?** Consulta [Pestaña Riesgo](risk/index.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="El bloque ¿Cuánto puede doler?: las tarjetas Un mal día, Treinta malos días y La peor caída, cada una con su importe, y sus líneas de detalle (el peor día y cuándo, los peores 30 días y cuándo, las fechas de la peor caída y cuánto duró, recuperación necesaria, caída en riesgo, promedio más allá del umbral, índice de Ulcer); después tiempo bajo el pico, y la distribución de rentabilidades diarias con el umbral VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Respeta el rango de fechas y la divisa objetivo del panel, y abarca todos los brókers que posees con una participación
superior al 0%, o solo aquellos que conserva el filtro de bróker: un subtítulo indica entonces que el riesgo es el de ese
subconjunto.

---

## 💸 Pestaña Transacciones {: #transactions-tab }

Las operaciones del rango y los brókers seleccionados, en una lista que funciona como la pestaña Transacciones de un
bróker, con los mismos botones, columnas, acciones de fila y barra de selección. Consulta [Transacciones](../transactions/index.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="transactions-tab" alt="La pestaña Transacciones del Panel: las operaciones del rango y los brókers seleccionados, en la misma lista que la pestaña Transacciones de un bróker" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Con un bróker en el filtro, **Importar** y **Agregar Transacción** se inician en él; con varios, eliges el bróker en
  el formulario.
- **Informes Cargados** muestra una sección por cada bróker del filtro.
- Una transferencia emparejada con un bróker que solo puedes ver no tiene casilla de verificación.

---

## 🎛️ Rango de fechas, filtros y exportación IA

- **Rango de tiempo** — rangos predefinidos de **1W** a **All**, o un rango personalizado mediante el selector de fechas.
- **Filtro de bróker** — los brókers contabilizados, en todas las pestañas, incluida Riesgo.
- **Divisa objetivo** — la única divisa a la que se convierte cada importe. La lista ofrece tu divisa por defecto y
  ambos extremos de cada uno de tus pares FX.
- **Exportación IA** (:material-brain:) — una exportación al portapapeles de los datos del ámbito (**Exportar datos**), o de los datos con
  una pregunta enfocada (**Solicitar análisis**), con el nivel de detalle **Compacto**, **Estándar** o **Completo**. LibreFolio no
  contacta con ningún servicio de IA. Consulta [Exportación IA de la cartera](../ai-export/portfolio.md) o el
  [Resumen de exportación IA](../ai-export/index.md).
- **Actualizar** (:material-refresh:) — recalcula todo: consulta [Volver y actualizar](#coming-back-and-refreshing).

Tus elecciones duran durante la sesión en esta pestaña del navegador, incluida una recarga, y se restablecen al cerrar sesión. El
rango de tiempo se comparte con las otras páginas que tienen uno (Activos, FX, sus páginas de detalle y la página de cada bróker).

??? info "💱 Falta una divisa en la lista"

    Una divisa por la que solo pasa una [ruta en cadena](../fx/add-pair.md) no se ofrece: sincronizar una cadena almacena solo
    el tipo de cambio de su propio par, así que LibreFolio no tiene tipos de cambio para convertir a esa divisa. Dale un par propio: elige
    **Crear forex…** al final de la lista, o marca **Crear también los pares intermedios** cuando añadas un par mediante
    una ruta en cadena.

!!! tip "El ámbito importa"

    Cuando filtras a un solo bróker, las transferencias de fondos *a otros brókers* se convierten en flujos externos para ese ámbito. Esto afecta a los cálculos de [Capital depositado](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) y de [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md).

!!! note "Compartir afecta a estas cifras"

    El panel cuenta solo los brókers de los que eres **propietario** con una participación superior al 0%, cada uno **escalado según tu porcentaje
    de propiedad**: con una participación del 50% ves la mitad del valor, los ingresos y el P&L de ese bróker en los totales.

    Los brókers en los que eres **Editor** o **Lector** (siempre con una participación del 0%) quedan fuera de los totales, del filtro de bróker y de todas las pestañas, igual que aquellos de los que eres propietario al 0%. Su propia página de bróker los cuenta **enteros**, para cualquier rol. Consulta
    [Compartir brókers](../brokers/sharing.md).

La página de un bróker es este mismo Panel sobre un solo bróker, con la pestaña **Info** propia de ese bróker: consulta [La página del bróker es el Panel sobre un solo bróker](../brokers/index.md#broker-page-is-dashboard).

---

## 🔄 Volver y actualizar {: #coming-back-and-refreshing }

Vuelve al Panel, desde la barra lateral o con la **←** de la página de un activo, y muestra al instante lo que mostraba
cuando lo dejaste, todas las pestañas incluidas: sin marcadores de carga, y las cifras KPI no cuentan desde cero. Si
mientras tanto cambiaste el rango de tiempo en otra página, se abre con ese rango.

- **Si nada ha cambiado mientras tanto**, LibreFolio no recalcula nada.
- **Si algo ha cambiado** (una transacción; precios, tipos de cambio o eventos introducidos a mano o sincronizados; un activo editado o
  fusionado; uno de tus brókers o tu acceso a él; el precio en vivo que comprueba una página de activo abierta), las cifras anteriores permanecen en
  pantalla mientras LibreFolio recalcula, y después los números pasan a los nuevos valores. Una sincronización que no trajo nada nuevo no es
  un cambio.

**Actualizar** recalcula todo, incluso cuando nada ha cambiado: las cifras, la vista del período, el panel de lotes y la
pestaña Riesgo. Lo que ves permanece en pantalla mientras tanto.

Si un recálculo falla, las cifras que ya están en pantalla se mantienen y un mensaje te lo indica. En la pestaña Riesgo esto se cumple
solo para el período y la divisa que estás viendo: una nueva elección cuyo cálculo falla muestra *No se pudieron cargar los datos de riesgo.*
en lugar de las cifras de tu elección anterior.

---

## 🌡️ Banner de calidad de datos {: #data-quality-banner }

Cuando en la fecha final falta un precio o un tipo de cambio, o alguno está obsoleto, un banner encima de las tarjetas KPI indica a qué activos o
pares afecta y cómo corregirlos: [Banner de calidad de datos](data-quality.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Banner de calidad de datos del Panel con enlaces por activo: dos activos con precios obsoletos y un par con tipos de cambio faltantes" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 En esta sección

- 💰 **[Tarjetas KPI](kpi-cards.md)** — Patrimonio neto, P&L período y Rentabilidades explicados
- 📊 **[Gráficos](charts/index.md)** — Gráfico de crecimiento y Panel de asignación explicados
- 🗓️ **[Calendario de cupones](coupon-calendar.md)**: los cupones de tus bonos, cobrados y esperados
- 🌡️ **[Banner de calidad de datos](data-quality.md)** — precios y tipos de cambio faltantes u obsoletos, y qué hacer
- 🔍 **[Posiciones y análisis](positions/index.md)** — Posiciones abiertas, vistas de tabla frente a mapa, y análisis detallado de lotes fiscales FIFO.
- 🥧 **[Asignación](allocation.md)** — Filtra tu cartera y observa dónde está expuesta esa parte, por sector, área, tipo o activo.

## 🔗 Teoría relacionada

- **[NAV / Patrimonio neto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Valor contable](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[P&L período](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)**
- **[Capital depositado y P&L total](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- **[Resumen de métricas de rendimiento](../../financial-theory/technical-analysis/performance-metrics/index.md)**
