# ⏳ Precios frescos y arrastrados

Un precio o un tipo de cambio arrastrado desde una fecha anterior es algo habitual: los fines de semana, los festivos y los instrumentos que cotizan según sus propios calendarios de mercado dejan huecos continuamente. Esta página explica cuándo un valor arrastrado empieza a contar en contra de una cifra y qué precios almacenados son en realidad valores arrastrados.

---

## ⏳ El umbral de obsolescencia {: #staleness-threshold }

Un valor arrastrado pasa a estar **obsoleto** cuando es más antiguo que la fecha a la que representa en más de **siete días naturales**. Solo un valor obsoleto cuenta en contra de la serie por activo de un análisis: se registra como un precio arrastrado o un punto FX, y basta con uno para `carried_forward`.

Uno más reciente no degrada nada, pero no es invisible. Un precio arrastrado sigue dando un rendimiento del periodo de cero, y ese rendimiento entra en la muestra (véase [Limitaciones](index.md#limitations)). El umbral decide qué cuenta como imperfección, no cuántas imperfecciones son tolerables.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="El laboratorio de correlación de la página de Activos con cinco activos seleccionados: un aviso indica que algunos resultados son parciales porque los precios de un activo, RE Loan Roma, tienen más de 7 días de antigüedad, y enumera las mediciones afectadas — día malo, mes malo, caídas por activo, riesgo y rendimiento por activo, KPI de riesgo por activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Siete días naturales es el único umbral de obsolescencia del proyecto. El
[laboratorio de correlación](../../../../user/assets/correlation/index.md) de la página de Activos y la repetición
histórica juzgan la antigüedad de un precio con esos mismos siete días, y las advertencias que informan de precios o
tipos de cambio obsoletos lo citan, como hace el aviso anterior para un activo.

---

## 🔁 Arrastres almacenados {: #stored-carries }

No todos los precios arrastrados llegan como un hueco. Algunas fuentes entregan una fila por cada día natural,
repitiendo el último cierre en los días en que su mercado está cerrado: justETF, por ejemplo, repite el cierre del
viernes el sábado y el domingo. Leídas como cotizaciones, esas filas añadirían un rendimiento de cero que ningún
mercado produjo.

Así pues, un precio almacenado es un **arrastre**, y no una cotización, cuando se cumplen ambas condiciones:

- está fechado en un sábado o un domingo, o en un día entre semana que sea festivo en al menos una de las principales
  bolsas — la unión de los calendarios que QuantLib proporciona para TARGET, Borsa Italiana, Xetra, Euronext Paris, la
  Bolsa de Londres, Suiza y la NYSE;
- su cierre, en la moneda propia del activo, es **exactamente** el cierre de la fila anterior, sin tolerancia.

Tres tipos de fila siguen siendo cotizaciones:

- el primer precio de una serie, que no tiene fila anterior;
- un precio sin cambios en un día laborable ordinario, porque un día plano de un bono o de un fondo del mercado
  monetario es real;
- un precio que se movió en un fin de semana o un festivo, como hace el de un criptoactivo.

!!! example "Un fin de semana en una serie de justETF"

    La fuente almacena 100,00 el viernes, 100,00 el sábado, 100,00 el domingo y 101,00 el lunes. El sábado y el
    domingo repiten el viernes exactamente, en un fin de semana: ambos son arrastres. El lunes se movió, así que es
    una cotización, y su rendimiento es de +1,00 % respecto al viernes.

La unión de las bolsas es segura porque la regla exige además la repetición exacta. Un instrumento que cotizó mientras
otra bolsa estaba cerrada casi siempre se ha movido, y un precio que se movió sigue siendo una cotización. En el peor
de los casos, un día realmente plano en una fecha así se interpreta como un arrastre.

??? info "Cuando falta la tabla de festivos"

    La tabla de festivos se construye al arrancar el servidor. Si no se pudo construir, se aplican solo los fines de
    semana hasta que un intento posterior lo consiga.

### 🧾 Qué cambia un arrastre {: #what-a-carry-changes }

Un arrastre es la última cotización genuina arrastrada, con fecha de esa cotización: durante un fin de semana ordinario
tiene uno o dos días de antigüedad, muy por debajo del umbral de obsolescencia. Su fecha no es una fecha de cotización
del activo, así que no añade:

- ningún candidato al [calendario compartido](alignment.md#alignment-what-missing-data-actually-costs);
- ningún día de observación a la serie de rendimientos de una cartera (véase [Cobertura](alignment.md#coverage));
- nada a las cotizaciones que deciden si un activo puede participar en un análisis de un conjunto de activos — al
  menos 20 en el periodo, el mínimo que aceptan los análisis estadísticos;
- nada a una [repetición histórica](../historical-replay/index.md), que necesita que el activo tenga precio en ambos
  extremos de su ventana.

Cuando la cotización de otro activo sitúa la fecha en un calendario compartido de todos modos, el activo se valora ahí
a su última cotización genuina. Ese punto cuenta como arrastrado en la medida de frescura de
[Cobertura](alignment.md#coverage).
