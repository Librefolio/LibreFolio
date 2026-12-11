# 📊 Leer el resultado {: #reading-the-result }

Un plan calculado se abre con un encabezado: la fecha del escenario, la divisa de valoración y la revisión del borrador, luego una fila de insignias. Cada insignia se explica cuando la señalas, la tocas o la enfocas. Un plan también muestra su **distancia L2** a los objetivos (la $D$ del paso **Estrategia**), cuánto es **No invertido** y cuántas notas dejó el cálculo; las notas se enumeran justo debajo, en **Notas sobre el cálculo**. **Editar configuración** te lleva de vuelta al paso **Revisión**, y **Calcular nuevo plan** ejecuta el cálculo de nuevo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result" alt="Un plan calculado: el encabezado con sus insignias de resultado, la distancia L2, No invertido y las notas, Editar configuración y Calcular nuevo plan; las Cifras clave, cada una con sus partes, junto a la caja de Cálculo; y la tabla Asignación por Activo, con la parte objetivo de cada Activo junto a su parte después del plan, su valor después del plan y su valor ideal, y los totales">
</div>

Un cálculo termina con uno de estos resultados:

| Resultado | Qué significa |
|---|---|
| **Plan disponible** | Un plan que respeta todas las restricciones. Una segunda insignia dice cuánto vale. **Óptimo demostrado**: el solucionador demostró, dentro de su pequeño margen de cálculo (que crece con los importes), que no existe un plan mejor, objetivo por objetivo en el orden del paso **Estrategia**, y la comprobación exacta del plan coincide con sus números. **Optimalidad no demostrada**: el solucionador alcanzó su límite de tiempo o de nodos, o sus propios números no coinciden con la comprobación exacta del plan; entonces es el mejor plan encontrado, pero no está demostrado que sea el mejor. |
| **Ninguna operación** | Con el efectivo que elegiste, ninguna compra cumple las restricciones: el plan es no hacer nada. Ninguna orden, ningún cambio de divisas y ninguna financiación. |
| **Inviable con estas restricciones** | Marcado **Inviabilidad demostrada**: ninguna combinación cumple todas las restricciones duras a la vez. Se enumeran las restricciones implicadas (cada **Compra obligatoria**, y la liquidez que puede llegar a los brókeres), cada una con un enlace al paso donde puedes cambiarla. El planificador no elige cuál relajar, y ningún plan parcial se muestra como válido. |
| **Ningún plan dentro de los límites** | El solucionador no encontró ningún plan antes de alcanzar su límite. Esto no es una prueba de que no exista. Una búsqueda más ligera ayuda: menos Activos o rutas, una **Compra máxima** más baja o un **Incremento** mayor. |
| **Se necesitan más datos** | Falta algo. Tu borrador está intacto, y ningún Activo se elimina en silencio: añade el dato que falta o elimina el Activo tú mismo. |
| **Entrada no válida** | Algunos de los datos no son válidos. |
| **Escenario no admitido** | No es un error en tus datos: la herramienta aún no maneja este caso. |

Cada plan mostrado se ha comprobado de nuevo en aritmética decimal exacta, independientemente del solucionador: esa es la insignia **Verificado en decimal**. Una última insignia indica cómo terminó la búsqueda: **Completado** (el solucionador terminó su búsqueda por sí mismo), **Límite de tiempo** o **Límite de nodos**. Cuando se encontró un plan pero la búsqueda se detuvo en un límite, un aviso añade que puede existir un plan mejor; el resultado sigue completo y se puede consultar. Si el redondeo a la unidad mínima de una divisa deja a un bróker ligeramente corto, un aviso indica cuánto efectivo más necesita ese bróker para ejecutar el plan.

Los tres últimos resultados significan que el cálculo no pudo comenzar con tus datos: no se calcula nada, y se enumeran los problemas encontrados, con un enlace al paso correspondiente cuando lo haya. **Detalles** añade el código de backend de cada problema.

Los errores de plataforma, como un tiempo de espera agotado, una cola llena o un trabajador caído, no son conclusiones financieras sobre tu escenario: tu borrador permanece intacto, así que inténtalo de nuevo más tarde. Si la herramienta no está disponible, consulta [Configuración → Acerca de → Diagnóstico de plugins](../../settings/about/index.md).

## 🗂️ Cómo se estructura un plan

Debajo del resultado, un plan se estructura en este orden:

1. **Cifras clave**: el plan en unos pocos números, **Base de los objetivos**, **Invertido después**, **No invertido**, **Efectivo elegido**, **Costes** y **Órdenes**, cada uno con un **?** que lo explica y, bajo el valor, las partes que lo componen. Junto a ellos, la caja **Cálculo** muestra cuánto tiempo trabajó el optimizador, el tiempo que se le permitió para cada objetivo y cuántos objetivos cerró.
2. **Asignación por Activo**: para cada Activo, su parte objetivo junto a su parte después del plan, con su valor ideal $w_i\,R$, su valor después del plan $V_i$, la diferencia respecto al ideal $V_i - w_i\,R$, y el valor comprado.
3. **Plan operativo**: los pasos a seguir, en orden. Primero el efectivo (**Efectivo disponible**, **Transferencia**, **Depósito**), luego los cambios de divisas que haces tú mismo, luego una tabla de órdenes por bróker, con la **Instrucción** que introducir en el bróker, el **Precio**, el **Importe de la orden** y la **Comisión**. Una conversión que el bróker hace por sí mismo cuando compras no tiene número: aparece encima de las órdenes de ese bróker como **Conversión automática**. Esta sección se muestra solo cuando el plan tiene algo que hacer.
4. **Exposiciones – ideal vs real**: mapas y barras por país, tipo y sector, construidos a partir de las composiciones de los Activos. Los gráficos no cambian el plan.
5. **Saldos por bróker y divisa**: cómo se mueve cada saldo de efectivo y qué queda.
6. **Prueba y solver**: cómo se estableció el resultado. Las insignias de resultado, prueba y parada, el valor exacto de cada objetivo, las etapas del solucionador y los tiempos del backend.

**Asignación por Activo** y **Plan operativo** se abren al inicio; las demás secciones se abren a petición, y **Expandir todo** / **Contraer todo** las abre o cierra juntas. Sin plan (**Inviable con estas restricciones** o **Ningún plan dentro de los límites**), **Prueba y solver** es la única sección, y las cifras clave muestran solo la caja **Cálculo**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="El plan operativo: pasos numerados, primero las transferencias y el depósito que llevan el efectivo a un bróker, luego un cambio de divisa con su tipo, cada uno con su importe; después las órdenes de ese bróker, con Instrucción, Precio, Importe de la orden y Comisión; y las órdenes del siguiente bróker">
</div>

Haz clic en una orden, o en su botón **Detalle**, para abrir su detalle: la instrucción, la cantidad económica, los precios usados (precio de origen, precio medio y precio de cargo con el margen sobre el precio), el débito de efectivo y la comisión, las conversiones que la pagan, y la prioridad, el límite y los mínimos de su ruta. **Mostrar procedencia** enumera de dónde proviene cada valor, **Copiado** o **Manual**, con la fecha y hora de la copia o de tu introducción.

**Prueba y tiempos**, en la parte superior del resultado, abre **Prueba y solver** y se desplaza hasta él.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-proof" alt="La sección Prueba y solucionador: las insignias de Resultado, Prueba y Parada; el valor exacto de cada objetivo, en orden, con el desempate final; la tabla de Etapas del solucionador; los Tiempos del backend; y Dónde se fue el tiempo, una barra de las fases del cálculo">
</div>

Cada cifra proviene de la contabilidad del backend; la interfaz no suma nada. Con el modo privacidad activado (consulta [Preferencias de usuario](../../settings/preferences.md)), el resultado oculta lo que revelaría cuánto posees: cada importe (cifras clave, valores, saldos, importes de órdenes, comisiones y costes, y los valores de objetivo y del solucionador medidos en dinero, incluida la **distancia L2**), cada cantidad y los límites de compra de una ruta (**Compra mínima**, **Compra obligatoria**, **Compra máxima**). Los importes de los problemas enumerados cuando un cálculo no pudo comenzar también se ocultan. Los precios de mercado, tipos de cambio, porcentajes (objetivos, partes, pesos de exposición, spreads y márgenes sobre el precio), incrementos, prioridades, recuentos y fechas permanecen visibles, porque no dicen nada sobre cuánto posees.
