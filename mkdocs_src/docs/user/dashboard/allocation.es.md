# 🥧 Pestaña Asignación

La pestaña **Asignación** del [Panel](index.md) responde a una pregunta: **¿dónde estoy expuesto, mirando solo una parte de mi cartera?** Conservas las clases que te importan, quitas lo que no quieres que cuente y la pestaña muestra cómo se reparte esa parte por sector, área, tipo o activo. Se encuentra entre **Posiciones** y **Riesgo**, y la página de cada bróker tiene la misma pestaña solo para ese bróker.

- 🧮 **[Las tres cajas](#three-boxes)** — qué es el 100%, qué deja fuera el filtro, qué queda excluido
- 🎚️ **[Filtros](#filters)** — clases, qué quitar del 100%, activos individuales
- 🔀 **[Dimensiones y vistas](#dimensions-and-views)** — sector, área, tipo o activo; ahora o a lo largo del tiempo
- 📋 **[La tabla](#table)** — las porciones, los activos que hay detrás, qué queda excluido
- 🧩 **[La matriz Clase × dimensión](#matrix)** — dónde se sitúa la selección en toda la cartera
- 📌 **[Conviene saber](#good-to-know)** — alcance, privacidad, qué se recuerda

Para ver de un vistazo tu asignación en la pestaña Resumen, consulta el [Panel de asignación](charts/allocation-panel.md): su insignia **Analizar** abre esta pestaña. La tarjeta de asignación de la pestaña [Posiciones](positions/index.md) tiene la misma insignia y abre esta pestaña en la dimensión **Activo**.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="allocation-tab" alt="La pestaña Asignación: las tres cajas arriba (Base del 100%, Fuera del filtro, Excluido del 100%), los filtros junto al gráfico, el gráfico de anillo con la base en su centro y la tabla de porciones debajo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧮 Las tres cajas {: #three-boxes }

Cada euro de tu patrimonio neto cae exactamente en uno de tres lugares, y las tres cajas de la parte superior de la pestaña los muestran:

| Caja | Qué contiene |
|-----|---------------|
| **Base del 100%** | La parte que estás mirando: el importe que el gráfico y la tabla dividen en porciones, con su cuota del total de la cartera y una barra que lo dibuja. |
| **Fuera del filtro** | Lo que deja fuera tu filtro de clases: cada activo de una clase que has desactivado, y tu efectivo cuando **Liquidez** está desactivada, enumerados clase por clase. |
| **Excluido del 100%** | Lo que has quitado tú mismo (un activo completo, o la parte **Sin dato** u **Otro** de las porciones) y dos importes que LibreFolio no puede situar en la dimensión actual, cada uno con su motivo. |

**Base + Fuera del filtro + Excluido del 100% = tu patrimonio neto** el último día del periodo, la misma cifra que la [tarjeta KPI](kpi-cards.md) de Patrimonio neto. Sin filtro activo, la base es toda la cartera y las otras dos cajas dicen *Nada*.

Los dos importes que LibreFolio no puede situar son filas fijas, no opciones:

- **Valores en tránsito entre brókers** — las unidades que han salido de un bróker y aún no han llegado al otro no tienen activo ese día, por lo que no tienen sector, área ni tipo. Siempre se muestran como excluidas.
- **La liquidez no tiene país** — en la dimensión **Área**, el efectivo no pertenece a ningún país, por lo que con **Liquidez** activada se muestra como excluido.

En un teléfono las tres cajas se convierten en una: la base, su barra y una línea con los otros dos importes.

---

## 🎚️ Filtros {: #filters }

<div class="screenshot-container" style="max-width: 420px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="allocation-filters" alt="El panel de filtros con sus tres paneles plegables: Clases, con un interruptor y un importe para cada clase; Fuera del 100%, con los interruptores Sin clasificar y Otro; y Activos incluidos, con un interruptor para cada activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

En una pantalla ancha los filtros son una columna junto al gráfico; en un teléfono se abren desde el botón **Filtros** situado encima, con el número de opciones activas en el botón, y cada opción aparece también como una etiqueta que puedes quitar con un clic. Cada cambio recalcula toda la pestaña.

### 🏷️ Clases {: #filters-classes }

Una **clase** es lo que un activo *contiene*, no la etiqueta que lleva: un ETF de acciones cuenta como **Acciones**, un ETF de bonos como **Bonos**, y lo mismo para materias primas, inmuebles y criptomonedas. Un ETF sin contenido declarado permanece en **ETF**, y tu efectivo es **Liquidez**. Solo se enumeran las clases que tienes en el periodo, cada una con su total del último día y un interruptor; el recuento de la parte superior indica cuántas se mantienen.

**Dos niveles.** Una clase que contiene más de un tipo de activo se despliega con un clic: debajo, cada tipo con su importe y su propio interruptor — **Acciones** se despliega en *ETF de acciones* y *Acciones*, **Inmuebles** en *ETF inmobiliario* y *Crowdfunding inmobiliario*.

- El interruptor de una **clase** activa o desactiva todos sus tipos, y una clase activada también incluye los tipos que comprarás más adelante.
- Con solo algunos de sus tipos activados, la clase está **mixta**: su interruptor queda en el medio, con un guion. Un clic desde ahí la activa por completo.

El mismo interruptor está en el título de cada panel, para todo lo que enumera el panel.

### ❔ Sin clasificar {: #filters-outside }

La parte de las porciones que no dice nada sobre tu cartera. Todo está activado al principio; desactiva una entrada para quitarla de la base, donde la dimensión actual la tenga:

| Entrada | Qué es | Dónde existe |
|-------|------------|-----------------|
| **Sin dato** | La fuente no indica el sector, el país ni el tipo | Sector, Área y Tipo |
| **Otro** | La propia fuente dice «Otro» | Solo Sector |

El panel solo muestra las entradas que existen en la dimensión que estás mirando, y se oculta cuando no hay ninguna (la dimensión **Activo** no tiene ninguna). **Liquidez** no está aquí: es una clase, que se activa y desactiva con las demás.

### 🔎 Activos incluidos {: #filters-assets }

Cada activo de los tipos que están activados, cada uno con un interruptor: desactivar uno saca el activo completo de la base, y su valor pasa a **Excluido del 100%**. Con más de 10 activos, un cuadro de búsqueda te permite encontrar uno por nombre o ticker, y el interruptor del título del panel actúa entonces sobre los activos que muestra.

**Quitar filtros** lo restablece todo. Tus opciones se recuerdan para cada página: el Panel y la página de cada bróker tienen las suyas, así que una selección hecha en un bróker nunca cambia otra. La primera vez que abres una página, muestra toda la cartera.

---

## 🔀 Dimensiones y vistas {: #dimensions-and-views }

**Agrupar por** elige el criterio por el que se dividen las porciones, con un botón para cada dimensión y su icono. Los nombres permanecen junto a los iconos mientras quepan; en un teléfono estrecho solo quedan los iconos, y al posarte sobre uno, o con una pulsación larga, se muestra su nombre.

| Dimensión | Porciones |
|-----------|--------|
| **Sector** | Sectores industriales, con **Liquidez** para tu efectivo |
| **Área** | Países, dibujados en un mapa mundi coloreado según la selección: una línea bajo el mapa indica qué significan los colores (el 100% es la base). El efectivo no tiene país y es una fila fija excluida |
| **Tipo** | Los tipos de activo que tienes, más **Liquidez** |
| **Activo** | Una porción por activo |

La pestaña se abre en **Sector** y **Ahora**; la dimensión y la vista no se recuerdan, solo los filtros.

- **Ahora** — el reparto en el último día del periodo: un anillo con la base escrita en su centro, o el mapa para **Área**. Al pasar el ratón sobre una porción se muestran su porcentaje e importe.
- **Histórico** — la misma selección a lo largo del periodo, dibujada en escalones: cada porción mantiene su valor hasta el siguiente cambio. Práctico para ver cómo evolucionó la parte que elegiste. Si la selección no contenía nada en el periodo, la pestaña lo indica.

Cuando los resultados tienen espacio para ambos gráficos — unos 670 píxeles: una pantalla grande, o una tableta en vertical, donde los filtros quedan detrás del botón **Filtros** — **Ahora** e **Histórico** se dibujan uno al lado del otro y desaparecen los dos botones que permiten elegir entre ellos. En un portátil la columna de filtros ocupa parte de ese espacio, así que una pantalla de hasta unos 1300 píxeles de ancho mantiene un solo gráfico. El historial puede aparecer un momento después del anillo. En una pantalla más estrecha hay un solo gráfico y los botones, y la vista que elegiste allí vuelve cuando la ventana se estrecha de nuevo.

Si la base es cero o menos, no se puede calcular ninguna cuota y la pestaña lo indica en lugar de dibujar porciones iguales. Un saldo de efectivo negativo (un descubierto) tampoco se puede dibujar en el anillo: una nota muestra su importe, que permanece en la tabla.

---

## 📋 La tabla {: #table }

Bajo el gráfico, una fila por porción, de mayor a menor:

| Columna | Qué muestra |
|--------|---------------|
| *La dimensión* | El sector, país, tipo o activo |
| **Importe** | El valor de la porción |
| **% de la selección** | Su cuota de la base: esta columna suma el 100% |
| **% de la cartera** | Su cuota del total de la cartera: esta columna suma la cuota de la base |
| **Activos** | Cuántos activos componen la porción |

Haz clic en una fila para abrir los activos que la componen, cada uno con su importe y su cuota de la porción; haz clic de nuevo para cerrarla.

**Encuentra una porción en la tabla.** Haz doble clic (o doble toque) en un país del mapa, o en una porción del anillo, y la tabla abre su fila. A la inversa, al posar el ratón sobre una fila se dibuja su país o porción como si el ratón estuviera sobre el elemento correspondiente.

- **Columnas.** Arrastra el borde de un encabezado para ensanchar o estrechar una columna; el botón del ojo sobre la tabla oculta columnas y cambia su orden. Tu disposición se recuerda, igual en el Panel y en la página de cada bróker.
- **Nombres largos** se desplazan por sí solos cuando no caben.
- **La fila de un activo** — un activo bajo una porción, un activo de la dimensión **Activo**, un activo que excluiste — tiene un menú (**⋮**, o clic derecho): **Ver activo** abre su página.

Lo que está excluido queda al final, tachado y sin cuota: los activos y grupos que quitaste, y luego las filas fijas (**La liquidez no tiene país**, **Valores en tránsito entre brókers**).

---

## 🧩 La matriz Clase × Dimensión {: #matrix }

Bajo la tabla, una cuadrícula con una fila por clase y una columna por grupo de la dimensión que elegiste arriba: **Sector** o **Área**. No hay matriz para **Tipo** y **Activo**, donde cada grupo pertenece a una sola clase.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="allocation-matrix" alt="La matriz Clase por Sector en la primera apertura: una fila para cada clase, una columna para cada sector, cada celda muestra su cuota del total de la cartera en un tinte proporcional a su peso, con las celdas que mantiene la selección enmarcadas" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Cada celda es una **cuota del total de la cartera**, digan lo que digan los filtros; un punto significa que la celda está vacía. El tinte solo dibuja el peso de la celda junto al de la más pesada.
- Las **celdas enmarcadas** son la selección: las clases que están activadas, enteras o en parte, en las columnas que no has quitado. Así ves dónde se sitúa tu selección en el conjunto.
- **Haz clic en una celda** (o en el nombre de una clase) para mantener solo esa clase; haz clic de nuevo en la misma clase para recuperar todas las clases.
- **Haz clic en la columna Sin dato u Otro** para quitarla del 100%, y haz clic de nuevo para volver a ponerla.
- Lo que no tiene columna — el efectivo en la geografía, los valores en tránsito — aparece listado bajo la cuadrícula, de modo que la cuadrícula y esa línea suman tu patrimonio neto.

La matriz se muestra bajo la tabla tanto en **Ahora** como en **Histórico**.

---

## 📌 Conviene saber {: #good-to-know }

- **Alcance.** La pestaña del Panel abarca los brókers que posees, según tu cuota de propiedad, con el rango de fechas, el filtro de brókers y la moneda del Panel. La página de un bróker cuenta ese bróker **entero**, sea cual sea tu cuota, como el resto de su página. Consulta [Brókers compartidos](../brokers/sharing.md).
- **El periodo.** El reparto es el del **último día** del periodo; las listas de clases y activos abarcan todos los activos mantenidos en cualquier día del periodo, así que un activo vendido mientras tanto puede seguir apareciendo en la lista (con un importe cero).
- **Privacidad.** El interruptor de privacidad oculta todos los importes, incluido el del centro del anillo; los porcentajes permanecen visibles.
- **Actualizar.** El botón **Actualizar** de la página también recalcula esta pestaña.
- **De dónde vienen las cifras.** El backend calcula todos los importes y porcentajes a partir de las mismas cifras que el resto del Panel; la pestaña solo los dibuja.

!!! note "No es asesoramiento financiero"

    La pestaña describe cómo se compone tu cartera. No te dice qué comprar, vender o reequilibrar.

---

## 🔗 Relacionado {: #related }

- 📊 **[Panel](index.md)** — las demás pestañas, el rango de fechas, la moneda y el filtro de brókers
- 🥧 **[Gráficos](charts/allocation-panel.md)** — el Panel de asignación del Resumen, con su insignia **Analizar**
- 🔍 **[Posiciones y análisis](positions/index.md)** — las posiciones que hay detrás de las porciones
- 🏦 **[Brókers](../brokers/index.md)** — la página de cada bróker, con su propia pestaña Asignación
