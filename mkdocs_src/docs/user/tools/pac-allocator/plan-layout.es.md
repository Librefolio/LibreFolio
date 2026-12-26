# 🗂️ Cómo se organiza un plan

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

## 🔎 Una orden en detalle

Haz clic en una orden, o en su botón **Detalle**. El detalle muestra la instrucción, la cantidad, los precios usados (origen,
medio y con el margen sobre el precio), el cargo en efectivo y la comisión, las conversiones que la financian y la prioridad, el límite y
los mínimos de su ruta. **Mostrar procedencia** enumera de dónde vino cada valor, **Copiado** o **Manual**, con su
fecha y hora.

---

<nav class="lf-step-nav" markdown>
[← 5. Leer el resultado](result.md){ .lf-step-nav__prev }
</nav>
