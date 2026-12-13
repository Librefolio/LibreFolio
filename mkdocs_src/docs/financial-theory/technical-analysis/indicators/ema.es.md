# 📉 EMA — Media Móvil Exponencial

La EMA sigue la **tendencia** al suavizar el ruido del precio entre sesiones, dando más peso a las observaciones recientes que a las más antiguas.

---

## 💡 Significado financiero

Los operadores superponen EMAs de diferentes periodos en un gráfico de precios: cuando una EMA de periodo corto cruza *por encima* de una EMA de periodo largo, señala un impulso alcista (un «cruce dorado»); el cruce opuesto señala una desaceleración («cruce de la muerte»).

En el gráfico del activo, la EMA se dibuja sobre el precio, en el mismo panel:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-ema" alt="Gráfico del activo con una superposición de EMA"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔢 Fórmula matemática

La EMA se define mediante la recurrencia de primer orden:

$$
EMA_t = \alpha \cdot P_t + (1 - \alpha) \cdot EMA_{t-1}
$$

donde $P_t$ es el precio de cierre en el instante $t$ y $\alpha$ es el **coeficiente de suavizado**.

**Correspondencia $N$ → $\alpha$.**
Los operadores especifican un «periodo» $N$ (en sesiones). El coeficiente se obtiene igualando la *edad promedio* de los datos entre una EMA y una Media Móvil Simple (SMA) de la misma ventana:

$$
\text{Age}_{SMA} = \frac{N-1}{2}, \qquad
\text{Age}_{EMA} = \frac{1-\alpha}{\alpha}
$$

Al igualarlas:

$$
\alpha = \frac{2}{N+1}
$$

Por ejemplo, $N = 14 \implies \alpha = 2/15 \approx 0.133$.

**Inicio y calentamiento.**
La recurrencia necesita un valor inicial. LibreFolio calcula la EMA con pandas-ta-classic, que delega en TA-Lib. La serie **no tiene valores para las primeras $N-1$ sesiones** (se devuelven como valores faltantes y nunca se rellenan), y la EMA comienza en la sesión $N$. Dado que la influencia de ese valor inicial se desvanece únicamente de forma gradual, el backend solicita historial adicional para que la EMA pueda estabilizarse: se requieren al menos $N$ puntos y se solicitan $6N$ puntos en total (una tolerancia de estabilización de $10^{-6}$ sobre el valor normalizado). Por tanto, con historiales muy cortos, los primeros valores visibles aún pueden depender del valor inicial.

---

## ⚙️ Parámetros

| Parámetro | Clave | Valor predeterminado | Descripción |
|---|---|---|---|
| Periodo ($N$) | `period` | 14 | Ventana retrospectiva en sesiones. Cuanto mayor, más suave y lenta. |
| Desplazamiento | `offset` | 0 | Desplazamiento vertical como % del valor base. |

---

## 🎛️ Equivalente en procesamiento de señales — Filtro paso bajo IIR de primer orden

La recurrencia $y[n] = \alpha\,x[n] + (1-\alpha)\,y[n-1]$ es precisamente un **filtro paso bajo IIR (respuesta al impulso infinita) de primer orden**. Su función de transferencia en el dominio $z$ es:

$$
H(z) = \frac{\alpha}{1 - (1-\alpha)\,z^{-1}}
$$

La frecuencia de corte (normalizada) de $-3\,\text{dB}$ es:

$$
\omega_c = \cos^{-1}\!\left(1 - \frac{\alpha^2}{2(1-\alpha)}\right)
$$

Cuando $\alpha$ es pequeño ($N$ grande), la banda de paso se estrecha drásticamente y atenúa todo excepto la componente DC (la tendencia a largo plazo).

!!! tip "Ubicación del polo"

    El único polo se sitúa en $z = 1-\alpha$. Para $N = 200$, $\alpha \approx 0.01$, por lo que
    el polo está en $z = 0.99$ — extremadamente cerca del círculo unitario, lo que explica el
    suavizado intenso y el gran retardo de grupo.

:material-link: [EMA en Wikipedia](https://en.wikipedia.org/wiki/Exponential_smoothing){ target="_blank" }
