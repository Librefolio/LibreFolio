# 🌊 Onda senoidal

Un índice de referencia de onda senoidal representa una **oscilación periódica**. Es el único índice de referencia no basado en crecimiento de LibreFolio.

---

## 💡 Significado financiero

Útil para:

- Modelar la **estacionalidad** (p. ej., materias primas agrícolas, divisas vinculadas al turismo).
- Proporcionar una referencia visual para los **patrones cíclicos** que los operadores sospechan que existen en los datos.
- Probar el pipeline de renderizado con una forma de onda analítica conocida.

---

## 🔢 Fórmula matemática

$$
y(t) = y_0 \cdot \left(1 + \frac{\text{offset}}{100} + \frac{A}{100} \cdot \sin\!\left(\frac{2\pi t}{T}\right)\right)
$$

donde:

- $A$ es la amplitud en % del valor base: el semirrecorrido (de cero a pico), por lo que la curva se mueve $A$% por encima y por debajo de su línea central, y el rango de pico a pico es $2A$%,
- $T$ es el periodo en días,
- $t$ es el número de días desde el primer punto de datos,
- $y_0$ es el valor base (primer punto de datos),
- $\text{offset}$ es un desplazamiento vertical en % del valor base.

---

## ⚙️ Parámetros

| Parámetro | Clave | Predeterminado | Descripción |
|---|---|---|---|
| Amplitud | `amplitude` | 15 | Semirrecorrido (de cero a pico) como % del valor base; el rango de pico a pico es el doble de este semirrecorrido. |
| Periodo | `period` | 45 | Longitud del ciclo completo en días. |
| Desplazamiento | `offset` | 0 | Desplazamiento vertical como % del valor base. |

---

## 🔍 Interpretación

Si el precio real sigue aproximadamente la referencia senoidal, el mercado exhibe un componente cíclico detectable a esa frecuencia. Las desviaciones respecto a la senoide sugieren perturbaciones no periódicas o deriva de tendencia. Ajustar el parámetro de periodo permite explorar distintas longitudes de ciclo; en la práctica, esto equivale a realizar una versión manual del análisis espectral.

:material-link: [Onda senoidal en Wikipedia](https://en.wikipedia.org/wiki/Sine_wave){ target="_blank" }
