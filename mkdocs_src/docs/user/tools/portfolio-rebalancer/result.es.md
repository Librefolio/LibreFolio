# 📊 4. Lectura del resultado {: #reading-the-result }

Un plan calculado se abre con el mismo encabezado que en el PAC: los [recuadros **Calidad del plan** y **Puntuación**](../pac-allocator/result.md), las insignias de resultado, la **Puntuación** con su $\lambda$, la **Distancia en dinero** $D/F$, y los **Costes y comisiones** $C$ (con **El objetivo ante todo**, la distancia y los costes por separado), y las notas. Los resultados (**Plan disponible** con **Óptimo demostrado** u **Óptimo local**, **Ninguna operación**, **Inviable con estas restricciones**, **Ningún plan dentro de los límites**, **Se necesitan más datos**, **Entrada no válida**, **Escenario no admitido**) significan lo mismo que en el PAC: consulta
[Lectura del resultado](../pac-allocator/result.md) en el asignador PAC.

Cuando no existe ningún plan y el paso **Objetivos** tiene límites, el aviso dice **Ninguna solución con estos límites** y enumera cada fila con un límite, su mínimo y su máximo, cada una con un enlace al paso **Objetivos**. El planificador no elige qué límite relajar.

## 🗂️ Cómo se estructura un plan

1. **Cifras clave**:
    - **Vale hoy**: la cartera completa hoy, $F$: los activos que tienes a su precio de cotización, más todo el efectivo y la aportación elegidos para el plan. Debajo, las dos partes, **Activos** y **Liquidez**.
    - **Valdrá después**: la cartera completa después del plan, los activos y el efectivo restantes. Es el valor de hoy menos los costes y las comisiones.
    - **Costes y comisiones**: lo que te cuesta el plan, $C$, con sus partes debajo.
    - **Distancia máxima al objetivo**: cuánto se aleja de su objetivo la fila más alejada de él después del plan, en puntos porcentuales, con la misma cifra antes del plan. Cuentan las partidas de activos y de efectivo, incluida **Toda la liquidez** con un objetivo; la parte sin objetivo no cuenta.
    - **Queda en liquidez**: todo el efectivo al final del plan, con cuánto había al principio y cuánto queda, divisa por divisa.
    - **Órdenes**: cuántas órdenes te pide colocar el plan y cuántos brókers, transferencias y cambios de divisas implica.
2. **Asignación por partida**: para cada activo y cada partida de efectivo, su **Parte hoy** y **Valor hoy**, su **Parte objetivo** y **Valor ideal**, su **Parte final** y **Valor final**, la **Diferencia con el ideal** y el **Valor comprado**. Cada parte se calcula sobre la cartera completa de hoy, efectivo incluido. Las dos últimas filas separan lo que no tiene objetivo: **Liquidez sin objetivo** y **Costes y comisiones**. Cuando una fila tiene un límite, aparecen las columnas **Mínimo** y **Máximo**.
    - Con un objetivo, la fila [**Toda la liquidez**](routing-targets.md#targets) ocupa el lugar de **Liquidez sin objetivo**.
    - Solo con límites, es una fila más que repite **Liquidez sin objetivo**, para comparar con tus límites. No se suma al 100 %.
3. **Plan operativo**: los pasos a seguir, numerados. Primero los depósitos, las transferencias y los cambios de divisas, en el orden mostrado; después, las compras, una tabla por bróker (**Compras en** seguido del nombre del bróker). El detalle de una orden funciona como en el PAC.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="tools" data-name="rebalancer-result-plan" alt="El Plan operativo en pasos numerados: una aportación al bróker, después la tabla Ventas en Interactive Brokers, con la venta de 6 títulos de Apple, su precio, su plusvalía y su impuesto, y después Compras en Interactive Brokers, con la compra de 5 títulos de Microsoft">
    </div>

4. **Exposiciones – hoy, después del plan, objetivo**: cómo se distribuye la cartera completa, efectivo incluido, por tipo de activo, sector y país, hoy, después del plan y en tu objetivo. El efectivo es la última fila de cada gráfico. Los gráficos no modifican el plan.
5. **Saldos por bróker y divisa**: cómo evoluciona cada saldo de efectivo, con **Transferencias entrantes** y **Transferencias salientes** entre las columnas, y lo que queda.
6. **Prueba y solver**: como en el PAC.

El modo privacidad oculta las mismas cifras que en el PAC, y también las cantidades de tus posiciones.

---

## 🔗 Relacionado

- ⚖️ **[Reequilibrador de cartera](index.md)** — los pasos del planificador y sus límites
- 📊 **[Lectura del resultado en el asignador PAC](../pac-allocator/result.md)** — los resultados y el encabezado en detalle

<nav class="lf-step-nav" markdown>
[← 3. Estrategia y cálculo](strategy.md){ .lf-step-nav__prev }
</nav>
