# 📊 Panel

El Panel es el **centro de mando de tu cartera** —una única pantalla que te dice cuánto vale tu cartera, cómo se está comportando y dónde está asignado tu dinero.

<div class="lf-screenshot-carousel" data-carousel="carousel-dashboard-main" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="main" data-title="📈 Vista principal (Absoluta)" alt="Panel — Modo absoluto">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="main-pct" data-title="📈 Vista principal (Porcentual)" alt="Panel — Modo porcentual">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="allocation-type-now" data-title="📊 Asignación" alt="Panel — Asignación">
</div>

## 🗂️ Diseño con pestañas

La interfaz del Panel se organiza en cinco pestañas principales, que te permiten cambiar entre distintos niveles de detalle:

1. **Resumen** (predeterminada): métricas clave, saldos de efectivo y gráficos visuales de tu cartera.
2. **[Posiciones](positions/index.md)**: posiciones abiertas, ponderaciones y análisis detallado de lotes fiscales (FIFO).
3. **[Asignación](allocation.md)**: dónde estás expuesto, examinando solo una parte de tu cartera: filtros por clase, activo y grupo de exposición, un gráfico o mapa, una tabla y una matriz de clase por dimensión.
4. **[Riesgo](#risk-tab)**: el panel **Riesgo de la cartera**, que responde a cinco preguntas sobre el riesgo de tu cartera.
5. **Transacciones**: las operaciones del rango de fechas y el ámbito de brókeres seleccionados, como una lista paginada que funciona como la pestaña Transacciones de un bróker: **Informes subidos**, **Ver en Transacciones**, las columnas, **Importar** y **Añadir transacción** encima de ella, las acciones de fila y la barra de selección, y el lápiz en el visor de una transacción (haz doble clic en una fila; en un teléfono, mantén pulsada la fila y elige **Ver**). Con un solo bróker en el filtro, **Importar** y **Añadir transacción** se inician en él; con varios, eliges el bróker en el formulario. **Informes subidos** muestra una sección por cada bróker del filtro. Una transferencia vinculada a un bróker que solo puedes ver no tiene casilla de verificación. Consulta [Transacciones](../transactions/index.md) para ver la guía completa.

---

## 📈 Pestaña Resumen

La pestaña Resumen es la página de inicio predeterminada. Se estructura en las siguientes secciones:

| Sección | Descripción |
|---------|-------------|
| **[Tarjetas KPI](kpi-cards.md)** | Resumen del patrimonio neto, P&L período y las métricas de rentabilidad. |
| **Saldos de efectivo** | Saldos líquidos agrupados por divisa en el ámbito de brókeres activo. |
| **[Gráfico de crecimiento](charts/growth.md)** | Valor de la cartera a lo largo del tiempo en tres vistas: valores absolutos (Abs), tasas de rentabilidad (%) y el dinero realmente ganado (P&L). |
| **[Panel de asignación](charts/allocation-panel.md)** | Gráficos de anillo y apilados históricos agrupados por tipo, sector, área o activo. |

### 🪙 Saldos de efectivo

Justo debajo de las tarjetas KPI, el panel **Saldos de efectivo** muestra el total de tu efectivo líquido agregado por divisa. Por ejemplo, si tienes USD en el bróker A y EUR en el bróker B, ambos saldos se mostrarán uno al lado del otro. 

Cuando aplicas un filtro de brókeres, los saldos de efectivo se actualizan automáticamente para reflejar solo el efectivo mantenido en los brókeres seleccionados.

---

## 🛡️ Pestaña Riesgo {: #risk-tab }

La pestaña Riesgo contiene el panel **Riesgo de la cartera**, que responde a cinco preguntas sobre el riesgo de tu cartera: **¿Cuánto puede perjudicarme?**, **¿Cómo se mueve?**, **¿Estoy tan diversificado como creo?**, **¿Me están compensando por este riesgo?** y **¿Y si…?** Cubre todos los brókeres que posees con una participación superior al 0%, o solo los brókeres que conserva el filtro de brókeres, y sigue el rango de fechas y la divisa de destino del Panel: cuando hay un filtro activo, un subtítulo indica que el riesgo es el de ese subconjunto de brókeres. Consulta [Pestaña Riesgo](risk/index.md) para ver los bloques y las herramientas que muestran.

---

## 🎛️ Rango de fechas, filtros y exportación IA

En la esquina superior derecha del Panel tienes varios controles para personalizar tu vista:

- **Rango temporal** — preajustes desde **1 sem** hasta **Todo**, o un rango personalizado mediante el selector de fechas.
- **Filtro de brókeres** — filtra las métricas a uno o varios brókeres concretos, en todas las pestañas, incluida Riesgo.
- **Divisa de destino** — convierte dinámicamente todos los activos y saldos de efectivo a una única divisa seleccionada para verlos de forma agregada. La lista ofrece tu divisa predeterminada y las divisas de tus pares FX configurados — ambos extremos de cada par. Una divisa por la que solo pasa una [ruta en cadena](../fx/add-pair.md) no se ofrece: al sincronizar una cadena solo se almacena el tipo de cambio de su propio par, por lo que LibreFolio no tiene tipos con los que convertir a esa divisa. Para que una divisa esté disponible, asígnale un par propio: elige **Crear forex…** al final de la lista, o marca **Crear también pares intermedios** al añadir un par mediante una ruta en cadena.
- **Exportación IA** (:material-brain:) — abre una exportación al portapapeles. Elige **Exportar datos** para exportar solo los datos seleccionados, o **Solicitar análisis** para incluir los datos más una pregunta concreta y una estructura de respuesta; después, selecciona el **nivel de detalle** (Compacto, Estándar o Completo). La instantánea del backend sigue el filtro de brókeres, el rango de fechas y la divisa de destino activos; LibreFolio no contacta con ningún servicio de IA. Consulta [Exportación IA de la cartera](../ai-export/portfolio.md) o la [descripción general de la exportación IA](../ai-export/index.md).

El rango temporal, el filtro de brókeres y la divisa de destino se mantienen tal como los configures durante el resto de tu sesión en esta pestaña del navegador —recargar la página también los conserva— y se restablecen cuando cierras la sesión. El rango temporal se comparte con las demás páginas que tienen uno (las páginas de Activos y FX, sus páginas de detalle y la página de cada bróker), por lo que un cambio realizado allí también se refleja aquí. Junto a **Exportación IA**, el botón **Actualizar** (:material-refresh:) recalcula todo a petición: consulta [Volver y actualizar](#coming-back-and-refreshing).

!!! tip "El ámbito importa"

    Cuando filtras a un solo bróker, las transferencias de fondos *a otros brókeres* se convierten en flujos externos para ese ámbito. Esto afecta a los cálculos de [Capital depositado](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) y [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md).

!!! note "El uso compartido afecta a estas cifras"

    El Panel solo cuenta los brókeres de los que eres **propietario** con una participación superior al 0%, y cada importe procedente de ellos se **escala según tu participación de propiedad**: un Propietario con una participación del 50% ve la mitad del valor, los ingresos y el P&L de ese bróker contabilizados en los totales. Los brókeres en los que eres **Editor** o **Lector** —que por norma siempre tienen una participación del 0%— quedan excluidos, igual que aquellos de los que eres propietario con una participación del 0%: faltan en los totales, en el filtro de brókeres, en la pestaña Posiciones (incluidas la vista de período y el panel de lotes), en la pestaña Riesgo y en la pestaña Transacciones. Los ves en su propia página de bróker, que cuenta el bróker **entero** para todos los roles. Consulta [Uso compartido de brókeres](../brokers/sharing.md) para obtener más detalles.

La página de un bróker es este mismo Panel con un solo bróker, con su propia pestaña **Información**: consulta [La página del bróker es el Panel con un solo bróker](../brokers/index.md#broker-page-is-dashboard).

---

## 🔄 Volver y actualizar {: #coming-back-and-refreshing }

Vuelve al Panel —desde la barra lateral o con el botón **←** de retroceso de una página de activo— y este muestra de inmediato lo que mostraba cuando lo dejaste: las tarjetas KPI, los gráficos, la pestaña Posiciones con su vista de período y el panel [Análisis de lotes FIFO](positions/lots.md), y la pestaña Riesgo. No hay marcadores de carga, y las cifras de KPI aparecen directamente con su valor en lugar de ir contando desde cero. Si mientras tanto cambiaste el rango temporal en otra página, el Panel se abre en ese rango.

- **Si nada ha cambiado mientras tanto**, eso es todo: LibreFolio no recalcula nada.
- **Si algo ha cambiado** —por ejemplo, una transacción; precios, tipos de cambio o eventos introducidos a mano o traídos por una sincronización; un activo editado o fusionado; un cambio en uno de tus brókeres o en tu acceso a él; o el precio en vivo que comprueba una página de activo mientras está abierta—, las cifras antiguas permanecen en pantalla mientras LibreFolio recalcula en segundo plano; después, los números pasan a los nuevos valores. Una sincronización de precios o tipos de cambio que no trajo nada nuevo no es un cambio.

El botón **Actualizar** recalcula todo, incluso cuando nada ha cambiado: las cifras, la vista de período, el panel de lotes y la pestaña Riesgo. Lo que ves permanece en pantalla mientras tanto.

Si falla un recálculo, las cifras que ya están en pantalla permanecen y un mensaje te lo indica. En la pestaña Riesgo, esto solo se cumple para las cifras del período y la divisa que estás viendo: si cambias a un período o a una divisa para los que la pestaña aún no tiene cifras y el cálculo falla, muestra *No se pudieron cargar los datos de riesgo.* en lugar de sus niveles, en vez de las cifras de tu elección anterior.

---

## 🌡️ Banner de calidad de datos {: #data-quality-banner }

Cuando falta un precio o un tipo de cambio, o es antiguo, en la fecha final, un banner encima de las tarjetas KPI indica a qué activos o pares afecta y cómo solucionarlo: [Banner de calidad de datos](data-quality.md).

---

## 🔗 En esta sección

- 💰 **[Tarjetas KPI](kpi-cards.md)** — Patrimonio neto, P&L período y rentabilidades explicados
- 📊 **[Gráficos](charts/index.md)** — Gráfico de crecimiento y panel de asignación explicados
- 🌡️ **[Banner de calidad de datos](data-quality.md)** — precios y tipos que faltan o son antiguos, y qué hacer
- 🔍 **[Posiciones y análisis](positions/index.md)** — Posiciones abiertas, vistas de tabla frente a mapa y análisis detallado de lotes fiscales FIFO.
- 🥧 **[Asignación](allocation.md)** — Filtra tu cartera y comprueba dónde está expuesta esa parte, por sector, área, tipo o activo.

## 🔗 Teoría relacionada

- **[NAV / Patrimonio neto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Valor contable](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[P&L período](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)**
- **[Capital depositado y P&L total](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- **[Descripción general de las métricas de rendimiento](../../financial-theory/technical-analysis/performance-metrics/index.md)**
