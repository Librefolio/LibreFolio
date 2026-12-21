# 💼 Activos

Los activos son los instrumentos que posees o sigues: acciones, ETF, bonos, cripto o una cuenta de ahorro con intereses programados. La página **Activos** los lista todos, cada uno con un pequeño gráfico de precios, y abre la página de detalle de cualquiera de ellos.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-list" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="list" data-title="🔲 Vista de cuadrícula de tarjetas" alt="Página de lista de activos (cuadrícula)">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="list-table" data-title="📋 Vista de tabla de datos" alt="Página de lista de activos (tabla)">
</div>

## 📌 ¿Qué es un activo?

Cada activo tiene:

- **un nombre y unos identificadores** — ISIN, ticker u otros códigos;
- **un tipo** — acción, ETF, bono, cripto, materia prima… ([tipos de activo](../../financial-theory/instruments/asset-types/index.md));
- **una divisa** — aquella en la que se cotizan sus precios;
- **un proveedor de precios**, opcional — descarga por ti el precio actual y el historial ([Proveedores](providers/index.md));
- **un desglose por sector y país**, opcional;
- **eventos** — dividendos, desdoblamientos, intereses… ([Eventos del activo](detail/events.md)).

Los activos son compartidos por todos los usuarios de este LibreFolio: tus transacciones deciden cuáles son tuyos.

## 📋 Explorar la lista

Abre **Activos** en la barra lateral y, después:

- **Elige un diseño** — los dos botones junto a **Añadir activo** alternan entre tarjetas con un pequeño gráfico (**Mostrar como tarjetas**) y una tabla ordenable (**Mostrar como tabla**). Tu elección se recuerda en este navegador.
- **Elige el periodo** — el rango de fechas fija el periodo de los gráficos de las tarjetas y de la variación que muestran. Cuando el gráfico de una tarjeta agrupa los días en semanas o meses porque la representación es demasiado estrecha para tantos días, una pequeña insignia **Semanal** o **Mensual** en su esquina superior izquierda lo indica, como en el [gráfico de la página de detalle](detail/chart.md). En la tabla, las columnas **Δ** dan la variación de un día, de todo el rango — **Δ Abs** en la divisa del activo y **Δ %**, la misma variación que muestran las tarjetas — y de cada periodo, de 1S a 5A, que quepa en el rango. Un activo sin variación muestra **—** y se ordena al final.
- **El día desde el que se mide una variación** — pasa el ratón sobre la variación de una tarjeta para verlo.
- **Consulta el riesgo de cada activo** — en la tabla, la columna **Caída máxima** da la mayor caída de cada activo en el periodo, en la divisa de la página. **Volatilidad**, **Rentabilidad anual**, **Sharpe**, **Sortino**, **Peor día**, **Mejor día** y **Mayor repunte** esperan en el menú de columnas. Cada fila se calcula únicamente para su propio activo, con tu tasa libre de riesgo: la misma cifra que la [pestaña Riesgo](detail/index.md#risk-scenarios) de ese activo con el mismo periodo, divisa y tasa. Una fila que aún se está midiendo muestra **…**; una cifra que no se puede medir muestra **—**, y su información emergente explica por qué (por ejemplo, historial insuficiente en el periodo). Ambos se ordenan al final.
- **Filtrar** — escribe en **Buscar activos...** para filtrar por nombre, y elige una o varias divisas y tipos en los dos menús; la ✕ borra la búsqueda y restablece ambos menús.
- **Mostrar activos archivados** — la lista empieza mostrando solo los **Activos**: activa **Inactivos** para añadir los archivados, o desactiva **Activos** para ver solo los inactivos.

Haz clic en una tarjeta o en una fila para abrir la **[página de detalle](detail/index.md)** del activo. Allí, las flechas **‹ ›** recorren los activos en el orden en que los muestra esta lista, incluidos los filtros y la ordenación.

??? note "📉 Abs., % o Rentabilidad móvil en las tarjetas — solo en la vista de cuadrícula"

    El conmutador de la barra de herramientas tiene tres opciones: el icono de línea de gráfico, el mismo que aparece en las tarjetas, para los precios absolutos (su información emergente dice **Mostrar absoluto**), **%** (la variación en el periodo) y el icono de calendario para la **Rentabilidad móvil**. Tu elección se aplica a todas las tarjetas, a su gráfico y a su variación, y se recuerda en este navegador, para tu usuario, junto con los ajustes del gráfico.

    El botón de vista de una tarjeta pasa a la vista siguiente, **%** → **Rentabilidad móvil** → **Abs.** → **%**, y muestra la vista a la que irá. Una tarjeta conserva su propia elección, incluso después de recargar, hasta que vuelvas a cambiar la barra de herramientas: eso restablece todas las tarjetas a la vista de la barra de herramientas.

    En **Rentabilidad móvil**, una tarjeta dibuja la rentabilidad móvil del activo, la misma rentabilidad de ventana de calendario que el modo **Rentabilidad móvil** de la [página de detalle del activo](detail/index.md), y, sobre ella, las rentabilidades móviles de las comparaciones de activos guardadas en esa tarjeta. Los demás indicadores permanecen guardados, aunque ocultos en esta vista. El precio y la variación en la parte superior de la tarjeta no cambian. Si el activo tiene menos historial que la ventana, la tarjeta muestra un mensaje breve en lugar del gráfico.

    La ventana se elige en [Ajustes del gráfico](../fx/chart-settings.md): 1S, 1M, 3M, 1A o una personalizada. Hasta que elijas una, es automática: el mayor preajuste que quepa en el periodo mostrado en la lista, de modo que un rango de 3 meses usa 3M y un rango de un año o más usa 1A.

    La [página de detalle](detail/index.md) del activo se abre en la vista de su tarjeta, y con la ventana de Rentabilidad móvil de la tarjeta. Una vista elegida allí pasa a ser la de la tarjeta.

??? note "⚙️ El aspecto de los gráficos de las tarjetas"

    **Configuración** en la barra de herramientas fija el aspecto y las superposiciones de todos los gráficos de activos a la vez, y al aplicarla se sustituye la configuración propia de cada activo, incluidas las páginas de detalle. El ⚙️ de una tarjeta cambia solo esa tarjeta. Consulta [Ajustes del gráfico](../fx/chart-settings.md).

### 🗂️ Tus activos, los activos de otros usuarios y los vigilados

Ambos diseños dividen la lista en hasta tres paneles, cada uno con su recuento; un panel vacío no se muestra.

| Panel | Qué contiene |
|---|---|
| **Tus activos** | Activos que posees ahora en un bróker propio |
| **Activos de otros usuarios** | Activos que ahora solo poseen otros usuarios — en brókers que no son tuyos |
| **Vigilados** | Activos que ahora no posee nadie — nunca comprados o ya vendidos, mantenidos en el radar |

Lo que cuenta es la posición **hoy**: cuando vendes toda tu posición, el activo pasa a *Activos de otros usuarios* si alguien más aún lo posee, y a *Vigilados* en caso contrario. Los brókers compartidos contigo como **Editor** o **Lector** cuentan como brókers de otros usuarios, y una posición reducida a un resto insignificante cuenta como no poseída.

En la vista de tabla, cada panel es una tabla con sus propias páginas; cambiar el tamaño, mover u ocultar una columna se aplica a las tres.

## 🔄 Mantener los precios al día

- **Sincronizar todo** abre una ventana en la que **Iniciar** descarga los últimos precios de cada activo que tenga un proveedor y, de paso, lee los [enriquecedores](detail/profile/realign.md#refresh-all) de cada activo que los tenga; **Recargar todo** vuelve a cargar la lista a partir de lo que LibreFolio tiene almacenado. Pasa el ratón por **Configuración**, **Sincronizar todo** o **Recargar todo** durante medio segundo para leer qué hace el botón. Cuando el periodo ya contiene precios almacenados para algunos de los activos, la ventana lo indica antes de que empieces: la sincronización los sustituye por los valores del proveedor, incluidas tus ediciones manuales. En la pestaña **[Correlación](correlation/index.md)** pasan a ser **Sincronizar selección**, que además descarga los tipos de cambio que se usan para convertir los activos seleccionados, y **Recargar todo**, que recalcula todos los análisis.
- **Precios en vivo** — mientras el rango de fechas termine hoy, los precios se actualizan solos: cada minuto en esta página, cada 30 segundos en la página de un activo. Un precio se vuelve verde cuando ha subido desde la actualización anterior, y rojo cuando ha bajado; cuando el mercado está cerrado ves el último cierre, sin color. Para ahorrar trabajo al servidor y a los proveedores de precios, la actualización se pausa mientras la pestaña del navegador está en segundo plano y tras dos minutos sin usar la página: entonces aparece una pequeña etiqueta **Actualizaciones en pausa** en la parte superior de la página. No hay nada que pulsar: en cuanto vuelves a la pestaña, mueves el ratón o pulsas una tecla, los precios se actualizan de nuevo por sí solos.
- **En segundo plano**, el servidor actualiza los precios según una programación que establece tu administrador ([Planificador de datos de mercado](../../admin/settings/scheduler.md#market-data-scheduler)). El Panel muestra los precios almacenados.

## 🖱️ Actuar sobre un activo

Cada tarjeta tiene sus propios botones; en la tabla, el **⋮** al final de una fila, o un clic con el botón derecho (en un teléfono, mantener pulsada la fila), abre las mismas acciones:

- **Editar** — en la tabla, abre el editor del activo ahí mismo, con todo lo que muestra **Editar** en la página de detalle, sin salir de la lista ([Crear y editar](create-edit/index.md)).
- **Sincronizar** — descarga los precios del activo para el periodo seleccionado y, cuando el activo tiene [enriquecedores](detail/profile/realign.md#refresh-all), también los lee. Necesita un proveedor, y la tabla además lo bloquea para un activo archivado.
- **Recargar** — vuelve a cargar sus precios a partir de lo que LibreFolio tiene almacenado.
- **Combinar con…** — fusiona un duplicado en otro activo, que conserva todo ([Crear y editar](create-edit/index.md)).
- **Eliminar** — borra un activo que ninguna transacción usa, junto con su proveedor, sus precios y sus eventos (dividendos, desdoblamientos…).

En la tabla, marca varias filas para **Editar** ([varias a la vez](create-edit/bulk-edit.md)), **Sincronizar**, **Recargar** o **Eliminar** en conjunto, en la barra de la parte inferior de la pantalla. Cada acción muestra sobre cuántos activos actúa: **Sincronizar** toma solo los activos con proveedor y no aparece cuando ninguno lo tiene; **Recargar** vuelve a cargar únicamente los precios de los activos seleccionados.

??? warning "🗑️ Cuando un activo no se puede eliminar"

    Un activo no se elimina mientras lo use **cualquier** transacción, ni siquiera una de un bróker que no puedes ver. El resultado muestra cuántas transacciones lo usan, con un enlace **Transacciones** filtrado por ese activo. Esa página muestra solo los brókers a los que tienes acceso, así que puede listar menos transacciones que el recuento.

    Cuando la lista ya cuenta transacciones del activo, su confirmación se abre directamente en ese resultado, sin botón **Eliminar**: no hay nada que confirmar. En caso contrario, el resultado aparece después de que confirmes, y LibreFolio vuelve a comprobar antes de eliminar.

## 🧭 Funciones

### ➕ [Crear y editar](create-edit/index.md)

Crea un activo, conéctalo a un proveedor de precios y mantén sus datos correctos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-wizard-modal" alt="Crear activo desde el asistente" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧪 [Pestaña Correlación](correlation/index.md)

Compara una selección de activos lado a lado: matriz de correlación, pérdidas, riesgo frente a rentabilidad y repetición histórica, solo en porcentajes.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La sección Correlación con cinco activos: la matriz triangular con su leyenda, los cinco botones de orden y las insignias de tipo, sector y región; Los más parecidos emparejan RE Loan Roma con RE Loan Milano en 0,94, casi idénticos, y la lista Los que se compensan está vacía" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 [Página de detalle del activo](detail/index.md)

El gráfico de precios con sus señales, medidas y eventos, el editor de datos y la clasificación.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart" alt="Página de detalle del activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔌 [Proveedores](providers/index.md)

Precios automáticos de Yahoo Finance, justETF, Borsa Italiana, CoinGecko, el CSS Scraper o el motor de Inversión programada.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="search-premium" alt="La ventana Agregar Activo: Buscar en Línea «sample world equity» con los chips de los proveedores que respondieron, dos resultados de Borsa Italiana entre las fuentes Premium, las fuentes no premium plegadas debajo, y después los detalles del activo y la Asignación de Proveedor" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 Relacionado

- 📚 **[Teoría financiera — Tipos de activo](../../financial-theory/instruments/asset-types/index.md)** — Acción, ETF, Bono, Cripto, etc.
- 💱 **[Tipos de cambio](../fx/index.md)** — Tipos de cambio de divisas usados para la conversión entre divisas
- 🛠️ **[Precios en vivo](../../developer/frontend/components/features/live-ticker.md)** — Para desarrolladores: cómo consultan las páginas los precios en vivo
