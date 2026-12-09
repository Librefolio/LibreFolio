# 🧰 El espacio de trabajo masivo {: #bulk-workspace }

El espacio de trabajo es una cuadrícula de filas en borrador — marcadas como **nueva**, **editar** o **eliminar** — donde preparas los cambios antes de escribirlos:

- **Añadir fila**, **Importar** y **Restablecer todo** están encima de la cuadrícula. Al marcar filas aparece la barra de selección en la parte superior de la tabla — baja a la barra inferior cuando te desplazas — con **Restablecer seleccionadas**, **Vincular los gastos**, **Desenlazar los gastos**, **Eliminar seleccionadas** y, para un par que coincida, **🔗 Promover par**, cada una con el número de filas sobre las que actúa. Una acción que no se aplica a las filas marcadas no aparece; una que se aplica pero está bloqueada aparece desactivada y dice por qué — **Promover par**, por ejemplo, cuando una de las dos todavía tiene gastos vinculados.
- Las filas se comprueban mientras trabajas: los problemas aparecen arriba, bajo *Se encontraron errores de validación*, y un clic te lleva a la fila. Con muchas filas, la comprobación automática se pausa: pulsa **⚡ Validar ahora** antes de guardar.
- Cuando dos filas parecen las dos mitades de una misma transferencia o cambio, un banner verde ofrece **Fusionar** para fusionarlas — dos filas nuevas, dos ya guardadas o una de cada. Cuando propone más de un par, **Fusionar todos (N)** los fusiona de una vez. Si las dos filas de un par tienen descripciones distintas o etiquetas distintas, una misma elección se aplica a todos los pares: **Todo a la izquierda** conserva la descripción y las etiquetas de la primera fila, tal como las lista el banner; **Todo a la derecha**, las de la segunda fila; **Combinar**, la opción por defecto, conserva ambas descripciones y las etiquetas de las dos filas. Una descripción admite como máximo 500 caracteres, como en cualquier transacción: con **Combinar**, un par cuyas dos descripciones juntas superarían ese límite no se fusiona, y un mensaje indica cuántos pares quedaron sin fusionar — fusiónalos de uno en uno con **Fusionar**, donde puedes acortar la descripción.
- Cuando la otra mitad ya está guardada pero no está en el espacio de trabajo — por ejemplo, una transferencia cuyo primer lado importaste el mes pasado —, el botón 💡, encima de la cuadrícula y en el menú de la fila, ofrece añadirla: una vez dentro, el banner ofrece el par.
- **Guardar todo** escribe todo de una vez. Si hay sugerencias de fusión que no has revisado — el 💡 que nunca abriste, el banner verde en el que nunca hiciste clic —, pregunta primero (*Sugerencias que no has revisado*): **Mostrar las sugerencias** abre la lista del 💡 o trae el banner a la vista; **Guardar de todos modos** continúa. Una vez que has revisado, no vuelve a preguntar hasta que cierres el espacio de trabajo. **Cancelar** cierra el espacio de trabajo, preguntando antes si tienes cambios sin guardar.

??? warning "🚦 Banners tras una importación — cuándo aparecen"

    Tras una importación, los banners encima de la cuadrícula listan lo que hay que revisar antes de **Guardar todo**:

    - **rojo** — filas que el importador no entendió del todo: **Guardar todo** permanece desactivado hasta que las completes;
    - **ámbar** — campos derivados automáticamente que hay que verificar: **Guardar todo** te pide primero **Revisar** o **Guardar de todos modos**;
    - **ámbar, fechas** — filas con fecha anterior al 1 de enero de 1900, listadas una a una (haz clic en una línea para ir a la fila): **Guardar todo** pregunta una vez por todas ellas (*Sí, las fechas son correctas*). Una fecha tan antigua suele ser un error tipográfico; una vez confirmada, se guarda como cualquier otra.
    - **ámbar** — filas que pueden ser desdoblamientos de acciones (importaciones de Revolut y Trading212): vincula un evento de desdoblamiento a cada una, o créalo desde el banner; consulta [Revolut](import/revolut.md#stock-splits).

    Haz clic en un banner para desplegar su lista y luego en una entrada: la cuadrícula pasa a la página de esa fila y la resalta. Los problemas de saldo listan las filas que los causan (*Filas del espacio de trabajo: …*), y un clic abre la primera en el orden de clasificación actual. Si tus filtros de columna ocultan la fila, un mensaje te lo indica.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-todo-banner" alt="Espacio de trabajo masivo con el banner de campos a verificar desplegado y la fila de la entrada seleccionada resaltada en la cuadrícula">
</div>

Después de un guardado, de **Promover par** o de **Separar par**, la página Transacciones borra su selección, ya que esas filas pueden haber cambiado; cerrar o cancelar la mantiene. Si se rechaza **Promover par** o **Separar par**, nada cambia: un mensaje de error explica por qué y la confirmación permanece abierta.
