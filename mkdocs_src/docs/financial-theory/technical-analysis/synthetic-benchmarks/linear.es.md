# 📈 Crecimiento lineal

Un índice de referencia de crecimiento lineal representa el **interés simple**: el valor aumenta en una cantidad absoluta fija en cada período.

---

## 💡 Significado financiero

Esto modela el escenario en el que **no reinviertes** las ganancias (dividendos, intereses, cupones): los pagos en efectivo se reciben pero se apartan, por lo que solo el principal original genera rendimientos.

Si, en cambio, **reinviertes** esas ganancias —ya sea manualmente o automáticamente mediante instrumentos de acumulación (p. ej., ETFs de acumulación, que reinvierten los dividendos internamente y se benefician del [diferimiento fiscal](../../fundamentals/taxation.md#tax-deferral-advantage))—, deberías esperar un **[crecimiento compuesto](compound.md)**, en el que los rendimientos generan nuevos rendimientos.

En la práctica, la diferencia entre el crecimiento lineal y el compuesto se amplía drásticamente en horizontes largos. Por eso el índice de referencia Lineal aparece como una línea recta, mientras que el índice de referencia Compuesto se curva hacia arriba de forma exponencial.

!!! abstract "Plusvalías y minusvalías"

    Al vender un activo por encima de su precio de compra, la diferencia es una **plusvalía**;
    por debajo, una **minusvalía**. Cada jurisdicción tiene sus propias normas en cuanto a tasas impositivas,
    umbrales de período de tenencia, duración del arrastre de pérdidas y métodos de asignación
    (FIFO, LIFO, identificación específica). Para obtener un resumen teórico, consulta
    [Fiscalidad y eficiencia fiscal](../../fundamentals/taxation.md).

---

## 🔢 Fórmula matemática

$$
y(t) = y_0 \cdot (1 + o + r \cdot t)
$$

donde:

- $y_0$ es el valor inicial (el primer punto de la serie base que se muestra en el gráfico),
- $o$ es el **Desplazamiento**, como decimal (p. ej., 0.05 para 5 %): un desplazamiento vertical expresado como una fracción de $y_0$,
- $r$ es la tasa de crecimiento anual (expresada como decimal, p. ej., 0.07 para 7 %),
- $t$ es el tiempo en años desde el primer punto, calculado como los días naturales transcurridos divididos por un 365 fijo (Actual/365 Fixed); no se aplica ninguna otra convención de recuento de días.

Con $o = 0$, esta es la fórmula del **interés simple** $A = P(1 + rt)$.

En la vista porcentual, la línea se traza como $(o + r \cdot t) \times 100$.

---

## ⚙️ Parámetros

| Parámetro | Clave | Predeterminado | Descripción |
|---|---|---|---|
| Tasa anual | `annualRate` | 2 | Tasa de crecimiento en porcentaje por año. |
| Desplazamiento | `offset` | 0 | Desplazamiento vertical como % del valor base. |

---

## 🔍 Interpretación

La línea es perfectamente recta en una escala lineal. Cualquier punto en el que el precio actual esté *por encima* de la línea significa que el activo ha superado el objetivo; cualquier punto *por debajo* significa un rendimiento inferior. Dado que el crecimiento es aditivo, la línea se curva hacia abajo en una escala logarítmica, lo que facilita distinguirla visualmente del crecimiento compuesto.

:material-link: [Interés simple en Wikipedia](https://en.wikipedia.org/wiki/Interest#Simple_interest){ target="_blank" }
