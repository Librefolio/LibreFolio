# 🧩 Pasos que aparecen solo cuando se necesitan {: #only-when-needed }

Según lo que encuentre **Procesar**, pueden aparecer hasta tres pasos antes de **Revisar**, en este orden. Abre el que te muestre el asistente:

??? abstract "🧬 Unificar activos — cuando el mismo valor aparece con más de un nombre o código"

    Tus archivos describen el mismo valor más de una vez — con dos nombres o códigos, o en dos archivos. Unifícalo aquí, o se convertirá en dos activos con sus transacciones repartidas entre ellos.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-assets-step" alt="Asistente de importación — Paso Unificar activos con un grupo propuesto">
    </div>

    Cada tarjeta es un valor: un borde **verde sólido** significa unificado, **ámbar discontinuo** significa pendiente de confirmar, **gris** significa que no hay nada que decidir.

    - **Confirmar** o **Dividir** una propuesta; combina o separa tarjetas con **⋮** (**Combinar con…**, **Quitar del grupo**) o arrastrando y soltando.
    - **Haz clic en una insignia de código** para convertirla en el código principal (⭐) — elige el que se usa para cotizar los precios; los demás permanecen como alternativas.
    - **Renombrar** con el lápiz; un valor que ya está en tu biblioteca (**en el archivo**) conserva su nombre.
    - **Continuar** espera hasta que no quede ninguna propuesta abierta: **Confirmar todo (N)** las resuelve a la vez, y **Restaurar agrupación automática** empieza de nuevo.

??? warning "🔧 Correcciones — cuando el importador registró filas que no pudo entender por completo"

    El importador registró filas que no pudo entender por completo — actualmente, filas de informes de [Crédit Agricole](../credit_agricole/index.md) y [Danske Bank](../danske-bank/index.md).

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-fix-step" alt="Asistente de importación — Paso Correcciones con filas marcadas">
    </div>

    Las filas se agrupan por pregunta. Da una respuesta a cada una:

    - **Corregirla**: elige el tipo y, cuando corresponda, el valor y la cantidad, y luego **Aplicar corrección**. Una comisión o impuesto puede pertenecer a **Sin instrumento (cargo del bróker)**.
    - **Dividirla**: separa el precio de las comisiones, impuestos o intereses acumulados que aparecen en tu nota de contrato. Cada cargo pasa a ser una **Comisión** o un **Impuesto** (los intereses acumulados son una **Comisión**) [vinculado a la operación](../../form.md#linked-charges): en el editor masivo espera bajo la operación, en un grupo cerrado que abre el chip **N gastos** ([Gastos vinculados en el espacio de trabajo](../../bulk-workspace.md#bulk-linked-charges)), y sigue vinculado una vez guardado. Si desmarcas la operación en **Revisar**, o allí está desmarcada por duplicada, sus gastos llegan como filas propias. Una importación nunca vincula filas que guardaste antes.
    - **Mantener tal como se registró**: acepta lo que leyó el importador.

    **Fila N en el archivo** muestra la línea original, y **Restaurar** deshace una respuesta. **Continuar** espera todas las respuestas; **Mantener las N filas restantes tal como se leyeron** responde a todas las que siguen abiertas.

??? note "🧹 Duplicados — cuando el mismo movimiento está en dos de los archivos que importas juntos"

    El mismo movimiento está en dos de los archivos que importas juntos, como un extracto anual y uno trimestral. Las coincidencias con transacciones ya guardadas no abren este paso: **Revisar** las señala.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-duplicates-step" alt="Asistente de importación — Paso Duplicados con un par entre archivos">
    </div>

    - **Prioridad de archivos**: arrastra los archivos al orden en que confías y haz clic en **Recalcular por prioridad**. Cada grupo conserva la copia del archivo con mayor prioridad — nunca una ya guardada o pendiente en el espacio de trabajo masivo.
    - **Mantener**: marca las copias que quieres importar, fila por fila; **Restablecer valores predeterminados** restaura la elección automática.
    - **Comparar** muestra las copias una al lado de la otra, con las diferencias resaltadas.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-nway-compare" alt="Modal de comparación de N vías con las diferencias por campo resaltadas">
    </div>

    Los grupos se enumeran en **Solapamiento total** (copias idénticas) y **Solapamiento parcial** (algo difiere).

<nav class="lf-step-nav" markdown>
[← Paso 3: Procesar](parse.md){ .lf-step-nav__prev }
[Paso 4: Revisar →](review.md){ .lf-step-nav__next }
</nav>
