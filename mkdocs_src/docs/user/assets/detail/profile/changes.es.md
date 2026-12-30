# ✏️ Corregir los datos y mirar atrás

Escribe a mano un valor del perfil, consulta qué ha cambiado últimamente y revisa el historial de cada dato.

## ✏️ Editar los datos {: #edit-data }

**Editar los datos** abre la ventana **Datos del perfil**, para escribir el perfil a mano:

- **Buscar un dato y añadirlo**, luego escribe su valor, o elige **Dejar vacío** para vaciarlo a propósito. **Añadir fila**
  añade una fila en la que elegir su dato, con un buscador: su casilla aparece con el contorno rojo hasta que elijas uno.
- **Marca varias filas** para actuar sobre ellas a la vez: **Preguntar**, **Dejar vacío** o **Quitar de la lista**. La línea bajo
  el título cuenta las filas y cuántas son nuevas, cuántas proceden de la fuente o del archivo y cuántas se han dejado vacías;
  cada tipo tiene su propio color de fila.
- Los sectores y los países tienen cada uno su propio editor, en un panel que permanece cerrado hasta que uno de ellos cambia:
  haz clic en su título para abrirlo. Consulta **Establecer la descripción, los sectores y los países** en [Crear y editar](../../create-edit/index.md).
- Los datos de la moneda (como sus categorías) solo se ofrecen en un activo cripto; uno que ya tiene un valor se mantiene.
- **Preguntar** (en una fila) y **Preguntar todo** consultan a los enriquecedores del activo sin guardar: un dato vacío se rellena *desde
  la fuente*, y uno distinto pasa a **Comparación con las fuentes**, donde eliges qué valor tomar. Un valor tomado
  de una fuente se guarda a nombre de esa fuente, no al tuyo.
- **Guardar todo** guarda todo a la vez.

La misma ventana se abre desde la fila **Datos del perfil** del formulario del activo, justo debajo de la descripción; allí **Conservar los cambios** los pasa al
formulario, que los guarda junto con el activo.

## 📜 Últimos cambios {: #latest-changes }

El panel **Últimos cambios**, en la parte inferior de la pestaña, está cerrado al principio: haz clic en su título para abrirlo. Muestra los
últimos cambios del activo, del más reciente al más antiguo, veinte por página (las páginas están en la barra de la parte inferior de la tabla):

- **Cuándo** — el día del cambio;
- **Dato** — el dato;
- **Antes** y **Después** — los dos valores, uno al lado del otro; un guion cuando no hay ninguno. Para los países y los sectores,
  solo aquellos cuyo peso ha cambiado, los tres cambios más grandes y luego cuántos más, y **Mostrar el gráfico** despliega bajo la
  fila el mismo gráfico que en el [historial](#data-history). Una breve nota bajo **Después** aclara lo que los dos valores no indican: *Primer valor leído*, *Escrito a mano*, *Corregido a mano*, *Dejado vacío a propósito*, *Vuelta al
  valor de …*, *Confirmado por …* (una fuente lee el valor que habías escrito a mano), *Dato de … (antes, de …)*.
  Un valor escrito a mano en un día distinto de aquel desde el que vale indica también *Escrito a mano el …*;
- **Quién** — la persona que lo escribió a mano, o la fuente que lo proporcionó, con su icono; un valor que ya estaba ahí
  antes de que existiera el perfil aparece como **Sistema**.

Los valores que cambian en cada lectura (tamaño del fondo, capitalización bursátil, rentabilidad bruta y neta, duración modificada,
interés devengado) aparecen aquí solo cuando se escriben a mano, y con la lectura que los sustituyó: sus demás pasos están en
su [historial](#data-history).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-changes" alt="El panel Últimos cambios: el coste anual leído por justETF, corregido a mano y luego vuelto a leer" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Olvidar** elimina un cambio como si nunca se hubiera hecho: el dato vuelve al valor que tenía antes. Úsalo en una
fila (su menú) o en las filas que selecciones: la barra encima de la tabla muestra **Olvidar** con el número de filas. LibreFolio
pregunta primero, ya que no se puede deshacer.

## 🕘 Historial de los datos {: #data-history }

El reloj 🕘 abre la ventana **Historial de** para un dato. Lo encuentras en una tarjeta de cifra clave, junto a los títulos de la
distribución sectorial, la distribución geográfica y la descripción; hacer clic en una fila de detalle con un valor también la abre.

- Para un **número** (un porcentaje, un importe, una duración…), un gráfico desde el primer día del dato: una marca abre cada nuevo
  valor: un círculo para una fuente, un rombo para uno escrito a mano, un rombo hueco para uno anterior al perfil.
- Para los **países** y los **sectores**, un gráfico de un cambio, el más reciente primero; haz clic en otra fila de la tabla para
  ver ese cambio. **Barras** muestra solo las entradas cuyo peso cambió, el cambio más grande primero: el peso anterior en gris,
  el peso posterior en el color de la entrada y la diferencia en puntos porcentuales. Diez al principio, luego **Mostrar N más**.
  **Área** muestra todo el historial, apilado, como en el panel. Una entrada tiene el mismo color en ambos gráficos. La
  ventana recuerda tu elección en este navegador.
  Una participación con un solo país o sector no tiene gráfico.
- Debajo, la misma tabla que en **Últimos cambios**, con todos los cambios de este dato, en el orden de **Cierto desde**: una corrección del pasado queda en su día. Tiene el mismo **Olvidar**.
- Un texto no tiene gráfico.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-history" alt="El historial del coste anual: una línea con una banda por valor en el color de quien lo escribió, un gráfico escalonado con un círculo por cada valor de una fuente y un rombo por el escrito a mano, su leyenda, y todos los cambios debajo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-history-map" alt="El historial de los países: la línea de sus versiones con su leyenda, las barras del cambio más reciente, el peso anterior de cada país en gris y el posterior en su color, con la diferencia en puntos, y todos los cambios debajo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Para escribir un nuevo valor, cierra la ventana y usa **Editar los datos**.

---

## 🔗 Relacionado

- 🗂️ **[Clasificación](../classification.md)** — La distribución sectorial y geográfica en detalle
- ➕ **[Crear y editar](../../create-edit/index.md)** — El formulario del activo, donde se eligen los enriquecedores
- 🔌 **[Proveedores](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko y las demás fuentes
- 🕐 **[Planificador de datos de mercado](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Para administradores: el día y la hora de la lectura semanal
