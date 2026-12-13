# 📊 Crecimiento compuesto

Un índice de referencia de crecimiento compuesto representa el **interés compuesto**: el valor crece exponencialmente, lo que significa que los rendimientos se reinvierten.

---

## 💡 Significado financiero

Este es el modelo de crecimiento natural para la mayoría de los activos financieros y el supuesto estándar en el análisis de flujo de caja descontado (DCF). El crecimiento compuesto produce una curva exponencial que se acelera con el tiempo — la base de la creación de riqueza a largo plazo.

---

## 🔢 Fórmula matemática

$$
y(t) = y_0 \cdot (1 + o) \cdot (1 + r)^t
$$

donde:

- $y_0$ es el valor inicial (el primer punto de la serie base mostrada en el gráfico),
- $o$ es el **Desplazamiento**, como decimal (p. ej., 0,05 para 5%): un desplazamiento vertical expresado como una fracción de $y_0$, aplicado una vez al valor inicial,
- $r$ es la tasa de crecimiento anual (decimal),
- $t$ es el tiempo en años desde el primer punto, con un año contado como 365 días naturales (Actual/365 Fixed).

Con $o = 0$, esta es la fórmula del **interés compuesto** $A = P(1 + r)^t$ con capitalización anual. La fórmula generalizada con $n$ períodos de capitalización por año es:

$$
A = P \cdot \left(1 + \frac{r}{n}\right)^{n \cdot t}
$$

El índice de referencia de crecimiento compuesto no tiene opción de frecuencia de capitalización: utiliza la forma anual $y_0(1+o)(1+r)^t$ anterior, calculada día a día (véase más abajo), por lo que sus únicos parámetros son la tasa anual y el desplazamiento.

Cuando $n \to \infty$ (capitalización continua):

$$
A = P \cdot e^{r \cdot t}
$$

---

## 🔄 Cálculo iterativo (paso diario)

En LibreFolio, la curva compuesta se calcula **iterativamente**: cada punto es el valor anterior multiplicado por el factor diario elevado al número de días transcurridos desde el punto anterior:

$$
\text{dailyFactor} = (1 + r)^{1/365}
$$

El primer punto es $y_0(1+o)$ (el desplazamiento se aplica una vez, al inicio). Luego, para cada punto de datos sucesivo, con $\Delta d_i$ los días naturales transcurridos desde el punto anterior (1 en días consecutivos, más durante los fines de semana y festivos):

$$
y_{i+1} = y_i \cdot \text{dailyFactor}^{\,\Delta d_i}
$$

El factor se calcula una vez y cada punto se encadena al anterior. Esto es matemáticamente equivalente a la forma cerrada $y_0(1+o)(1+r)^t$, y sigue el mismo principio que el de los bancos que devengan interés compuesto a diario. Dado que las fechas pueden tener huecos, cada punto sigue requiriendo una llamada a la función potencia, con el intervalo de días como exponente.

!!! tip "Regla del 72"

    Un atajo mental rápido: una inversión que crece a $r$% anual se duplicará aproximadamente
    en $72 / r$ años. Al 7% → ~10,3 años.

---

## ⚙️ Parámetros

| Parámetro | Clave | Predeterminado | Descripción |
|---|---|---|---|
| Tasa anual | `annualRate` | 8 | Tasa de crecimiento compuesto en porcentaje por año. |
| Desplazamiento | `offset` | 0 | Desplazamiento vertical como % del valor base. |

---

## 🔍 Interpretación

La curva es recta en una escala **logarítmica** — esta es la señal inequívoca del crecimiento exponencial. Superponer un índice de referencia de crecimiento compuesto sobre un gráfico de escala logarítmica es la forma más clara de juzgar si un activo está creciendo más rápido o más lento que una tasa objetivo.

:material-link: [Interés compuesto en Wikipedia](https://en.wikipedia.org/wiki/Compound_interest){ target="_blank" }
