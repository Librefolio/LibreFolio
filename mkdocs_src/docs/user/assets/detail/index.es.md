# 🔍 Página de detalle del activo

Haz clic en un activo de la [página de Activos](../index.md) para abrir su propia página: su historial de precios, las herramientas para analizarlo y los datos que hay detrás.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart" alt="Página de detalle del activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La página tiene tres pestañas: **Resumen**, descrito a continuación, **[Perfil](profile/index.md)** y **[Riesgo y escenarios](#risk-scenarios)**.

---

## 🧭 Qué muestra el Resumen

De arriba a abajo:

### 📊 [Señales](signals.md)

Dibuja cualquiera de los **24 indicadores técnicos**, otro activo o par de divisas, o una curva de referencia sobre el gráfico.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals" alt="Panel de señales del activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📈 [Gráfico interactivo](chart.md)

El historial de precios o el **[Rendimiento móvil](chart.md#rolling-return)** sobre una ventana que elijas (1S, 1M, 3M, 1A o una duración personalizada). Amplía, desplaza y conviértelo a otra divisa.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart-rolling-return" alt="Gráfico del activo en modo Rentabilidad móvil con la ventana 1Y y un activo de comparación" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ✏️ [Editor de datos](data-editor.md)

Añade, corrige o elimina precios y eventos, uno a uno o desde un archivo CSV.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-editor" alt="Editor de datos del activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📐 [Medidas](measures.md)

Haz clic en dos puntos del gráfico para leer la variación entre ellos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-measures" alt="Panel de medidas del activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🗂️ [Clasificación](classification.md)

El desglose por sector y país, en la parte superior de la pestaña **Perfil**, con la descripción del activo, las cifras clave y los detalles.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="Panel de clasificación del activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 👤 [Perfil](profile/index.md)

La pestaña **Perfil** en conjunto: qué es el activo, los enriquecedores que lo leen una vez a la semana, **Realinear**, **Editar datos**, los últimos cambios y el historial de cada elemento.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-profile-changes" alt="El panel Últimos cambios: el coste anual leído por justETF, corregido a mano y leído de nuevo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📅 [Eventos](events.md)

Dividendos, desdoblamientos, intereses y otros eventos del activo, dibujados como marcadores en el gráfico.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-events" alt="Gráfico del activo con el cursor sobre un marcador de evento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛡️ Riesgo y escenarios {: #risk-scenarios }

Una radiografía de este único activo, dibujada con los mismos bloques que la [pestaña Riesgo](../../dashboard/risk/index.md) del panel, en el periodo y en la divisa que muestra la página. Sus bloques:

- 📉 **[¿Cuánto puede doler?](../../dashboard/risk/hurt.md)** — las pérdidas por las que realmente ha pasado este activo: un mal día, treinta malos días, la peor caída, cuánto está hoy por debajo de su máximo.
- 📈 **[¿Cómo se mueve?](../../dashboard/risk/move.md)** — los gemelos verdes: el mejor día, treinta buenos días, el mayor repunte y cómo han sido sus días.
- 🔮 **[¿Y si…?](../../dashboard/risk/what-if.md)** — una crisis pasada reproducida sobre el activo, resumida en una frase; un choque por sector o región; en un bono, subidas o bajadas de tipos; una simulación.

Como en el Panel, una pantalla estrecha muestra una pregunta cada vez y una ancha tiene una barra con sus nombres.

La **tasa libre de riesgo** bajo la línea del periodo (en las demás páginas de riesgo aparece junto a **Comparar con**) es la del panel y la de todas las páginas de riesgo: cambiarla aquí la cambia allí → [pestaña Riesgo](../../dashboard/risk/index.md#risk-free-rate).

En qué se diferencia del panel:

- **Tu posición**: cuando posees el activo, los importes se refieren al valor de tu posición hoy, en todos tus brókers, y una línea encima de los bloques indica de qué valor se trata. Cuando no lo posees, los bloques muestran solo porcentajes.
- **Sin bloque de diversificación**: un solo activo no tiene nada que diversificar.
- **Sin comparación con una referencia**: [¿Me están pagando por este riesgo?](../../dashboard/risk/paid.md) no se dibuja aquí, porque un activo frente a una referencia no merece una tabla; se mantiene en el panel, en la página de un bróker y en el [laboratorio de conjuntos de activos](../correlation/index.md).
- **Subida o bajada de tipos**: cuando el perfil del activo contiene una duración modificada (en un bono, Borsa Italiana la publica), *¿Y si…?* ofrece una herramienta de **Tipos al alza o a la baja**. Elige **Los tipos suben** o **Los tipos bajan**, en medio punto, un punto o dos: indica aproximadamente cuánto se movería el precio —la duración multiplicada por el movimiento, con el signo opuesto— y, cuando posees el activo, cuánto supone eso en tu posición. Indica la duración que utilizó, su fuente y el día en que se leyó; cuando esa duración lleva más de 30 días sin confirmarse, también advierte de que no está actualizada y de cuándo se confirmó por última vez, como hace la pestaña **Perfil**. Es una estimación de primer orden: ignora la convexidad y los cupones que recibes, por lo que es más precisa para movimientos pequeños. En un bono cuyo perfil no tiene duración, una línea lo indica y lleva a la pestaña **Perfil**.
- **Precios de un plan**: en una inversión programada y en un activo de tipo *Crowdfund*, *crowdfunding inmobiliario* o *activo mantenido*, una nota indica que los precios proceden del plan, no del mercado; la volatilidad y el VaR dicen entonces lo regular que es el plan, no lo arriesgado que es el activo.
- **Los botones de la barra de herramientas**: la pestaña no tiene un botón **Sincronizar** propio; los botones **Sincronizar** y **Recargar** de la barra de herramientas también la actualizan, y su **Rango de fechas** y **Convertir a** establecen su periodo y su divisa. Un aviso sobre datos faltantes aún puede ofrecer su propio botón **Sincronizar**.

---

## 🔧 Encabezado y barra de herramientas

- **←** vuelve a la lista, o a la página de la que viniste, en un solo paso, incluso después de navegar con las flechas.
- **El activo**: un punto (verde activo, rojo archivado), su nombre, tipo y divisa, una insignia **⇄ Transacciones** con su número cuando tiene alguna, y su insignia del proveedor (o **✏️ Manual**). Cuando el activo tiene una página web —la que hayas establecido en él o, en su defecto, la del proveedor—, la insignia del proveedor muestra ↗ y la abre en una nueva pestaña.
- **‹ n/N ›**: el activo anterior o siguiente, manteniendo las mismas fechas (consulta el panel de abajo).
- En un teléfono, ← y ‹ n/N › comparten la fila superior, el nombre ocupa la siguiente y las insignias van después.
- **Rango de fechas** y **Convertir a**: el periodo y la divisa del [gráfico](chart.md). Pasa el ratón sobre la variación junto al precio para ver el día desde el que se mide.
- **Exportación IA**: copia los datos del activo para un asistente de IA ([Exportación IA del activo](../../ai-export/asset.md)).
- **Editar** (✏️): abre el formulario del activo ([Crear y editar](../create-edit/index.md)).
- **Sincronizar** (🔄): descarga los últimos precios, junto con los de los activos comparados y los tipos de cambio que necesita el gráfico; se muestra como **Recalcular** para una inversión programada. No está disponible para un activo sin proveedor ni para uno archivado.
- **Recargar** (↻): recarga los datos de la página desde lo que LibreFolio tiene almacenado.

??? info "🧭 Qué orden siguen las flechas ‹ ›"

    - **Abierto desde la página de Activos**: la lista tal como la dejaste —su búsqueda, filtros, vista de cuadrícula o de tabla y, en la tabla, su orden y filtros de columna—.
    - **Abierto de cualquier otra forma** (un enlace o marcador, una recarga, el panel, Transacciones…), o para un activo que esa lista no muestra: todos los activos en el orden predeterminado de la página de Activos, los archivados solo cuando el activo que abriste está archivado.
    - El contador (por ejemplo, 3/12) muestra dónde estás. Las flechas se detienen en ambos extremos y desaparecen cuando solo hay un activo que explorar.

---

## 🔗 Relacionados

- ➕ **[Crear y editar](../create-edit/index.md)** — Crear y configurar activos
- 📋 **[Resumen de activos](../index.md)** — Volver a la página de la lista de activos
