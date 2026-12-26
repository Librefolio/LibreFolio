# 📊 5. Leer el resultado {: #reading-the-result }

Un plan calculado se abre con una cabecera: la fecha del escenario, la divisa de valoración, la revisión del borrador y la versión del backend. Debajo, dos recuadros resumen el plan, seguidos de una fila de insignias. Pasa el puntero sobre una insignia, tócala o enfócala para leer qué significa.

- **Calidad del plan** dice si está [demostrado que el plan es el mejor, o lo lejos que puede estar del mejor](#proven-or-not).
- La **Puntuación** es la $J$ del plan ([Estrategia](strategy.md)): cuanto más baja, mejor. La explican su título y su
  insignia, con el $\lambda$, la **Distancia en dinero** y los **Costes y comisiones**. Con **El objetivo ante todo**,
  el recuadro muestra la distancia y los costes por separado.
- Una insignia cuenta las notas que dejó el cálculo; se listan en **Notas sobre el cálculo**.
- **Editar configuración** te devuelve a **Revisión**; **Calcular nuevo plan** ejecuta el cálculo de nuevo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result" alt="Un plan calculado: la cabecera con los recuadros Calidad del plan y Puntuación, sus insignias de resultado y las notas, Editar configuración y Calcular nuevo plan; las Cifras clave, con las partes de la mayoría de ellas y, bajo Queda en liquidez, el efectivo al inicio y al final divisa por divisa, junto a la caja de Cálculo; y la tabla de Asignación por partida, con la parte objetivo de cada activo junto a su parte final, su valor ideal y su valor final, y luego las filas de Liquidez libre y Costes de la base, cada una explicada bajo la tabla">
</div>

---

## 🏁 El resultado

| Resultado | Qué significa |
|---|---|
| **Plan disponible** | Un plan que respeta todas las restricciones. Una segunda insignia indica su calidad: ver más abajo |
| **Ninguna operación** | Con el efectivo que elegiste, ninguna compra cumple las restricciones: el plan es no hacer nada |
| **Inviable con estas restricciones** | Ninguna combinación cumple todas las restricciones duras a la vez (**Inviabilidad demostrada**). No se muestra ningún plan parcial |
| **Ningún plan dentro de los límites** | La búsqueda no encontró ningún plan antes de su límite (**Optimalidad no demostrada**). No es una prueba de que no exista |
| **Se necesitan más datos** | Falta algo. Tu borrador está intacto: añade el dato que falta o elimina el activo |
| **Entrada no válida** | Algunos datos no son válidos |
| **Escenario no admitido** | No es un error en tus datos: la herramienta no maneja este caso |

Para los tres últimos resultados no se calcula nada. Los problemas se listan con un enlace a su paso; **Detalles** añade el código de cada problema.

### 🏅 Demostrado o no {: #proven-or-not }

Un **Plan disponible** lleva una de dos insignias:

- **Óptimo demostrado**: ningún plan tiene mejor puntuación, salvo el pequeño margen de cálculo del solver —normalmente unos céntimos, hasta algunas decenas de céntimos con importes grandes—, y la comprobación exacta del plan coincide con sus cifras.
- **Óptimo local**: el mejor plan encontrado, pero no se ha demostrado que sea el mejor. La búsqueda se detuvo en un límite de tiempo o de nodos, sus cifras no coincidieron con la comprobación exacta, o una segunda búsqueda no lo confirmó. **Óptimo local (dentro de …)** indica como máximo cuánto mejor podría ser el mejor plan:
  una estimación, no una prueba. Cuando otra búsqueda puede mejorar el plan, la página pregunta si quieres
  [seguir buscando](strategy.md#keep-searching).

En **Calidad del plan**, una marca de verificación señala un plan demostrado. Si no, el recuadro, como la insignia, pasa del verde al amarillo: cuanto más lejos del mejor pueda estar el plan, más amarillo, y una barra muestra dónde se sitúa. Cuando esa distancia no se conoce, el recuadro es amarillo.

!!! example "Óptimo local con un margen de 2,00 €"

    El mejor plan posible debería tener una puntuación como máximo 2,00 € inferior a la de este. Cuanto más grande es el plan, más euros hacen falta para que el color llegue al amarillo.

<!-- [Screenshot Placeholder: pac-result-margin — la cabecera de un plan «Óptimo local con un margen de …», con los dos recuadros y la barra de color] -->

Todo plan mostrado se ha vuelto a comprobar en aritmética decimal exacta, al margen del solver: **Verificado en Decimal**. La última insignia indica cómo terminó la búsqueda: **Completado**, **Límite de tiempo** o **Límite de nodos**.

??? info "Avisos sobre un plan"

    - Cuando la búsqueda se detuvo en el límite de nodos, o por un error numérico dentro del solver, un aviso indica que puede
      existir un plan mejor. Cuando solo se detuvo un desempate, indica que puede existir un plan igual de bueno.
    - Si el redondeo deja a un bróker con un ligero déficit, un aviso indica cuánto más efectivo necesita ese bróker.
    - Con importes de unos diez mil millones de unidades de una divisa o más, el solver puede perder precisión: la
      herramienta puede detenerse con un error, o marcar el plan como **Óptimo local**.

### 🚧 Cuando nada encaja

- **Inviable con estas restricciones** con límites en los objetivos se lee como **Ninguna solución con estos límites**. Enumera
  cada entrada con límite, cada una con un enlace al paso **Objetivos**. De lo contrario, enumera el efectivo que puede llegar a
  los brókers, con un enlace al paso **Liquidez**. El planificador no elige qué relajar.
- En el PAC, cuando el plan no puede alcanzar parte de la liquidez elegida, **Inviable con estas restricciones**, con
  o sin límites, dice cuánto. Para usarla, deja que la use un bróker que pueda comprar (paso **Brókeres**, **Liquidez
  utilizable**), o que el bróker que la tiene compre un activo (paso **Rutas**).
- **Ningún plan dentro de los límites**: prueba una búsqueda más ligera, con menos activos o rutas, una **Compra máxima** más baja o un
  **Incremento** mayor.
- Un tiempo de espera agotado, una cola llena o un worker caído es un error de la plataforma, no una conclusión sobre tu escenario. Tu borrador
  permanece intacto: inténtalo de nuevo más tarde y, si la herramienta no está disponible, consulta
  [Configuración → Acerca de → Diagnóstico de plugins](../../settings/about/index.md).

---

## 🗂️ Cómo se organiza un plan

**Asignación por partida** y **Plan operativo** empiezan abiertas; las demás secciones se abren a petición. **Expandir todo** y
**Contraer todo** actúan sobre todas ellas a la vez.

1. **Cifras clave**: **Base de los objetivos**, **Invertido después**, **Queda en liquidez**, **Liquidez elegida**, **Costes y comisiones**
   y **Órdenes**, cada una con un **?** que la explica. Debajo de la mayoría de ellas, las partes que las componen. Junto a ellas,
   la caja **Cálculo**: cuánto tiempo trabajó el optimizador, con sus límites y, desde la segunda
   ronda, el número de **Rondas**.
2. **Asignación por partida**: para cada activo, y para cada liquidez con un objetivo, su **Parte objetivo** junto a su **Parte final**, su **Valor ideal**,
   su **Valor final** y su **Diferencia con el ideal**. Las dos últimas filas, **Liquidez libre** y **Costes de la base**, completan el
   100 % de la base. Cuando una entrada tiene un límite, aparecen las columnas **Mínimo** y **Máximo**.
    - Con un objetivo, la fila [**Toda la liquidez**](cash-targets.md#all-the-cash) ocupa el lugar de **Liquidez libre**.
    - Solo con límites, **Toda la liquidez** es una fila más, fuera del 100 %, con su valor final y sus límites.
    - Las filas de liquidez sin objetivo pueden mostrar el mismo dinero más de una vez: una línea bajo la tabla lo indica.
3. **Plan operativo**: los pasos a seguir, en orden: el efectivo (**Efectivo disponible**, **Transferencia**, **Depósito**),
   los cambios de divisas que haces tú mismo y, después, una tabla de órdenes por bróker. Una conversión que hace el bróker cuando compras
   se muestra encima de sus órdenes como **Conversión automática**.
4. **Exposiciones – ideal vs real**: mapas y barras por país, tipo y sector, a partir de las composiciones de los activos.
   No modifican el plan.
5. **Saldos por bróker y divisa**: cómo evoluciona cada saldo de efectivo y qué queda.
6. **Prueba y solver**: las insignias de resultado, demostración y parada, el valor exacto de la puntuación, los desempates en su
   orden, las etapas del solver y los tiempos. **Prueba y tiempos**, en la parte superior del resultado, abre la sección.

!!! example "Leer una fila de Asignación por partida"

    La base de los objetivos es 1.000,00 EUR y un ETF tiene un objetivo del 60 %. Su **Valor ideal** es 600,00; el plan
    compra 11 unidades a 52,00, así que su **Valor final** es 572,00 y su **Diferencia con el ideal** −28,00.

Sin un plan (**Inviable con estas restricciones** o **Ningún plan dentro de los límites**), **Prueba y solver** es la
única sección, y las cifras clave muestran solo la caja **Cálculo**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="El Plan operativo: pasos numerados, primero las transferencias y el depósito que llevan el efectivo a un bróker, luego un cambio de divisas con su tipo de cambio, cada uno con su importe; después las órdenes de ese bróker, con Instrucción, Precio, Importe de la orden y Comisión; y las órdenes del siguiente bróker">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-proof" alt="La sección Prueba y solver: las insignias de Resultado, Demostración y Parada; el valor exacto de la Puntuación, con su λ, Distancia en dinero y Costes y comisiones; los desempates en orden, Menos operaciones, Prioridad de brókeres y fuentes y un orden fijo de activos y brókers; la tabla de Etapas del solver; los Tiempos del backend; y Reparto del tiempo, una barra de las fases del cálculo">
</div>

### 🔎 Una orden en detalle

Haz clic en una orden, o en su botón **Detalle**. El detalle muestra la instrucción, la cantidad, los precios usados (origen,
medio y con el margen sobre el precio), el cargo en efectivo y la comisión, las conversiones que la financian y la prioridad, el límite y
los mínimos de su ruta. **Mostrar procedencia** enumera de dónde vino cada valor, **Copiado** o **Manual**, con su
fecha y hora.

---

## 🙈 Modo privacidad

Todas las cifras vienen del backend; la página no suma nada. Con el modo privacidad activado
([Preferencias de usuario](../../settings/preferences.md)), el resultado oculta lo que revelaría cuánto posees:

- **oculto**: todos los importes, incluidas la **Puntuación** y la **Distancia en dinero**, todas las cantidades, y la **Compra mínima** y la **Compra máxima** de una ruta;
- **visible**: precios de mercado, tipos de cambio, porcentajes, el $\lambda$, incrementos, prioridades, recuentos y fechas.

Lo mismo se aplica en los pasos: las sumas de los límites, **Revisa los límites**, el **Coste máximo aceptable** y la
cifra **Personalizada** quedan ocultos.

---

## 🔗 Relacionado

- 🧮 **[Asignador PAC](index.md)** — resumen del planificador
- 🧠 **[Estrategia y cálculo](strategy.md)** — la puntuación y la fidelidad a los objetivos

<nav class="lf-step-nav" markdown>
[← 4. Estrategia y cálculo](strategy.md){ .lf-step-nav__prev }
</nav>
