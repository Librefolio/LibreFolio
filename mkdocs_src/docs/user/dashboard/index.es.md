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
| **[Gráfico de crecimiento](charts.md#portfolio-growth-chart)** | Valor de la cartera a lo largo del tiempo en tres vistas: valores absolutos (Abs), tasas de rentabilidad (%) y el dinero realmente ganado (P&L). |
| **[Panel de asignación](charts.md#allocation-panel)** | Gráficos de anillo y apilados históricos agrupados por tipo, sector, área o activo. |

### 🪙 Saldos de efectivo

Justo debajo de las tarjetas KPI, el panel **Saldos de efectivo** muestra el total de tu efectivo líquido agregado por divisa. Por ejemplo, si tienes USD en el bróker A y EUR en el bróker B, ambos saldos se mostrarán uno al lado del otro. 

Cuando aplicas un filtro de brókeres, los saldos de efectivo se actualizan automáticamente para reflejar solo el efectivo mantenido en los brókeres seleccionados.

---

## 🛡️ Pestaña Riesgo {: #risk-tab }

La pestaña Riesgo contiene el panel **Riesgo de la cartera**, que responde a cinco preguntas sobre el riesgo de tu cartera: **¿Cuánto puede perjudicarme?**, **¿Cómo se mueve?**, **¿Estoy tan diversificado como creo?**, **¿Me están compensando por este riesgo?** y **¿Y si…?** Cubre todos los brókeres que posees con una participación superior al 0%, o solo los brókeres que conserva el filtro de brókeres, y sigue el rango de fechas y la divisa de destino del Panel: cuando hay un filtro activo, un subtítulo indica que el riesgo es el de ese subconjunto de brókeres. Consulta [Pestaña Riesgo](risk.md) para ver los bloques y las herramientas que muestran.

---

## 🎛️ Rango de fechas, filtros y exportación IA

En la esquina superior derecha del Panel tienes varios controles para personalizar tu vista:

- **Rango temporal** — preajustes desde **1 sem** hasta **Todo**, o un rango personalizado mediante el selector de fechas.
- **Filtro de brókeres** — filtra las métricas a uno o varios brókeres concretos, en todas las pestañas, incluida Riesgo.
- **Divisa de destino** — convierte dinámicamente todos los activos y saldos de efectivo a una única divisa seleccionada para verlos de forma agregada. La lista ofrece tu divisa predeterminada y las divisas de tus pares FX configurados — ambos extremos de cada par. Una divisa por la que solo pasa una [ruta en cadena](../fx/add-pair.md) no se ofrece: al sincronizar una cadena solo se almacena el tipo de cambio de su propio par, por lo que LibreFolio no tiene tipos con los que convertir a esa divisa. Para que una divisa esté disponible, asígnale un par propio: elige **Crear forex…** al final de la lista, o marca **Crear también pares intermedios** al añadir un par mediante una ruta en cadena.
- **Exportación IA** (:material-brain:) — abre una exportación al portapapeles. Elige **Exportar datos** para exportar solo los datos seleccionados, o **Solicitar análisis** para incluir los datos más una pregunta concreta y una estructura de respuesta; después, selecciona el **nivel de detalle** (Compacto, Estándar o Completo). La instantánea del backend sigue el filtro de brókeres, el rango de fechas y la divisa de destino activos; LibreFolio no contacta con ningún servicio de IA. Consulta [Exportación IA de la cartera](../ai-export/portfolio.md) o la [descripción general de la exportación IA](../ai-export/index.md).

El rango temporal, el filtro de brókeres y la divisa de destino se mantienen tal como los configures durante el resto de tu sesión en esta pestaña del navegador —recargar la página también los conserva— y se restablecen cuando cierras la sesión. El rango temporal se comparte con las demás páginas que tienen uno (las páginas de Activos y FX, sus páginas de detalle y la página de cada bróker), por lo que un cambio realizado allí también se refleja aquí. Junto a **Exportación IA**, el botón **Actualizar** (:material-refresh:) recalcula todo a petición: consulta [Volver y actualizar](#coming-back-and-refreshing).

!!! tip "El ámbito importa"

    Cuando filtras a un solo bróker, las transferencias de fondos *a otros brókeres* se convierten en flujos externos para ese ámbito. Esto afecta a los cálculos de [Capital depositado](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md) y [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md).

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

Si faltan precios o tipos de cambio FX en la fecha final, aparece un banner en la parte superior que explica qué activos no se pudieron valorar.
<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Banner de calidad de datos del Panel con enlaces por activo">
</div>
 Los activos sin proveedor de precios (introducidos manualmente, como proyectos de crowdfunding inmobiliario) se valoran al precio de su última compra o venta, a menos que introduzcas tú mismo un precio más reciente; esto es intencional y no genera un aviso. Un activo que sí tiene proveedor de precios pero sigue sin precio de mercado en la fecha final, más de dos semanas después de que lo compraras por primera vez, también se valora mientras tanto al precio de su última compra o venta, y el banner lo incluye en la lista: por ejemplo, un bono comprado en la emisión, antes de su primera cotización.

Un ajuste registra cuánto costaron las unidades, nunca un precio. Una transferencia también, con una excepción: para un activo que aún no tiene nada más —ni precio de mercado, ni compra o venta, ni ajuste, ni salida anterior—, el coste que asignaste a una transferencia entrante cuenta como su precio, una estimación, hasta que un precio real o una operación lo sustituyan. Ese activo se valora a ese coste convertido al tipo de cambio de cada día, por lo que su valor se mueve con el tipo, y el banner lo trata como un activo valorado a su última compra o venta: para un activo con proveedor de precios, se incluye en la lista más de dos semanas después de que llegara la transferencia, si sigue sin precio de mercado. Un activo cotizado trasladado entre tus brókeres conserva su precio de mercado. Un activo que tienes sin ningún precio —sin precio de mercado, sin compra o venta y sin una transferencia de ese tipo, como uno que recibiste mediante un ajuste— se valora en lo que te costó, cuando se conoce ese coste, sin ganancia o pérdida no realizada. Para un activo manual esto es intencional y no genera ningún aviso; para un activo con proveedor de precios, a partir de más de dos semanas después de que lo adquirieras por primera vez, el banner lo incluye como *valorado a coste* hasta que obtenga un precio.

El banner también te avisa cuando un activo que tienes tiene proveedor de precios pero su último precio tiene **más de una semana de antigüedad** en la fecha final: haz clic en **Sincronizar precios** para obtener los precios que faltan, y el aviso desaparece en cuanto estén actualizados. Los activos manuales nunca se marcan de esta forma, ya que no hay nada que sincronizar.

Lo mismo ocurre con los **tipos de cambio antiguos**. Cuando la cartera se valora en la fecha final con un tipo de cambio cuyo último tipo almacenado tiene **más de una semana de antigüedad**, una fila de aviso enumera los pares de divisas afectados, con un único botón **Sincronizar tipos** para todos ellos. Si la sincronización se realiza correctamente pero el proveedor aún no tiene un tipo más reciente, una alerta lo indica —*El proveedor aún no tiene tipos más recientes para USD → EUR: inténtalo de nuevo más tarde*— en lugar de un mensaje de éxito simple; inténtalo de nuevo más tarde, y la fila desaparece en cuanto se almacena un tipo más reciente.

También enumera los activos con un **coste de compra faltante**: una transferencia o un ajuste que incorporó unidades sin un coste base. LibreFolio no puede saber cuánto costaron esas unidades, así que las cuenta como cero en tu coste de compra y muestra el coste medio y el P&L no realizado de esa posición como no disponibles (`—`). Para corregirlo, busca esa transferencia o ajuste entre tus [transacciones](../transactions/index.md) y asígnale su coste base.

También te avisa sobre **códigos de divisa que no son códigos ISO**: un número o un nombre, como `978` o `EURO`, guardado tal como se escribió en una versión anterior de LibreFolio. LibreFolio solo guarda códigos como `EUR`, por lo que las cantidades con un valor así no se pueden convertir, y una fila que lo contenga no se podrá volver a guardar tras una edición hasta que se corrija su código. El aviso indica el valor y el código que representa (`978` es `EUR`), y no enumera ningún tipo de cambio que añadir para él, ya que ninguno ayudaría. Cuando el valor es tu propia divisa predeterminada, te indica que la vuelvas a elegir en **Configuración › Preferencias**. Tu administrador puede enumerar todos esos valores con `./dev.py db currencies` ([Herramientas de administración CLI](../../admin/cli_tools.md), «Códigos de divisa que no son códigos ISO»).

También señala, sin pedirte que corrijas nada, las **transferencias entre brókeres de los que eres propietario con participaciones diferentes**: cada lado cuenta según la participación de su propio bróker, por lo que lo que sale de un bróker y lo que llega al otro difieren, y LibreFolio cuenta esa diferencia como una ganancia o una pérdida.

Los tipos de cambio se comprueban para cada transacción hasta la fecha final —cada compra, venta y movimiento de efectivo se convierte al tipo de su propia fecha— y, para valorar lo que tienes, en cada día del período que se muestra: tus valores y también el efectivo que mantienes en otra divisa, valorado cada día al tipo de ese día. Cuando un par FX configurado con proveedor no tiene **ningún tipo** para algunas de esas fechas, el banner lo enumera con el intervalo de las fechas faltantes. LibreFolio convierte una cantidad con el tipo más reciente en su fecha o anterior, por antiguo que sea, por lo que estas fechas son *anteriores* al primer tipo almacenado del par —a menudo bastante antes del período que se muestra, porque cada transacción pasada cuenta para totales como tu P&L total y tu coste de compra—. Haz clic en **Sincronizar tipos** para completarlas:

- LibreFolio descarga ese intervalo de fechas con **una semana adicional a cada lado** (nunca más allá de hoy), sea cual sea el período que muestre el Panel. La semana adicional cubre los fines de semana y los días festivos, cuando los proveedores no publican nada: un día así en el borde del intervalo toma entonces el tipo del día hábil anterior.
- Cuando termina la descarga, el Panel se actualiza y un mensaje informa del resultado para cada par.
- Si la descarga se completa pero los mismos pares siguen marcados, el proveedor no tiene tipos para las fechas que aún faltan —normalmente porque son anteriores al inicio de su historial—. El mensaje se convierte entonces en un aviso que lo indica: introduce esos tipos a mano en el [Editor de datos](../fx/detail/data-editor.md) del par.

Los pares solo con tipos manuales (sin proveedor) reciben un aviso propio: su botón **Ver FX** abre la página del primer par que enumera, donde añades los tipos tú mismo.

!!! tip "Rellena todo el historial de un par de una vez"

    Abre la [página FX](../fx/index.md), elige el rango **Todo** y haz clic en [Sincronizar todo](../fx/sync.md): LibreFolio descarga todo lo que los proveedores publican para tus pares, hasta hoy. Un par que añadas con proveedor hace esto por sí solo; consulta [Añadir un par de divisas](../fx/add-pair.md).

---

## 🔗 En esta sección

- 💰 **[Tarjetas KPI](kpi-cards.md)** — Patrimonio neto, P&L período y rentabilidades explicados
- 📊 **[Gráficos](charts.md)** — Gráfico de crecimiento y panel de asignación explicados
- 🔍 **[Posiciones y análisis](positions/index.md)** — Posiciones abiertas, vistas de tabla frente a mapa y análisis detallado de lotes fiscales FIFO.
- 🥧 **[Asignación](allocation.md)** — Filtra tu cartera y comprueba dónde está expuesta esa parte, por sector, área, tipo o activo.

## 🔗 Teoría relacionada

- **[NAV / Patrimonio neto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Valor contable](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[P&L período](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md)**
- **[Capital depositado y P&L total](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md)**
- **[Descripción general de las métricas de rendimiento](../../financial-theory/technical-analysis/performance-metrics/index.md)**
