# 📈 Rentabilidades y tasas de crecimiento

Esta página cubre los fundamentos matemáticos de las **rentabilidades de la inversión**: cómo medir, comparar y anualizar tasas de crecimiento. Estos conceptos se utilizan en todas las herramientas de medición y en la analítica de carteras de LibreFolio.

---

## 📊 Rentabilidad simple (discreta)

La **rentabilidad simple** a lo largo de un periodo es la variación porcentual:

$$
R_{simple} = \frac{P_{end} - P_{start}}{P_{start}} = \frac{P_{end}}{P_{start}} - 1
$$

!!! example

    Si el EUR/USD pasa de 1,10 a 1,14:

    $$R = \frac{1.14 - 1.10}{1.10} = 0.0364 = 3.64\%$$

### 📊 Propiedades

- **Intuitiva**: representa directamente "cuánto has ganado/perdido"
- **No es aditiva**: no basta con sumar las rentabilidades simples de varios periodos para obtener la rentabilidad total
- **Capitalización compuesta**: las rentabilidades de varios periodos deben **multiplicarse**, no sumarse

$$
R_{total} = (1 + R_1)(1 + R_2) \cdots (1 + R_n) - 1
$$

---

## 📐 Rentabilidad logarítmica (continua)

La **rentabilidad logarítmica** es el logaritmo natural del cociente de precios:

$$
r_{log} = \ln\left(\frac{P_{end}}{P_{start}}\right) = \ln(P_{end}) - \ln(P_{start})
$$

### 📊 Propiedades

- **Aditiva en el tiempo**: la rentabilidad logarítmica total = suma de las rentabilidades logarítmicas de los subperiodos

$$
r_{total} = r_1 + r_2 + \cdots + r_n
$$

- **Simétrica**: un movimiento del +5 % seguido de un movimiento del −5 % devuelve exactamente al punto de partida
- **Aproximadamente igual** a la rentabilidad simple para valores pequeños: $r_{log} \approx R_{simple}$ cuando $R_{simple}$ es pequeño

### 🔄 Conversión

$$
r_{log} = \ln(1 + R_{simple}) \qquad R_{simple} = e^{r_{log}} - 1
$$

---

## 📅 Rentabilidad anualizada

Para comparar rentabilidades de periodos de distinta duración, las **anualizamos**: proyectamos la tasa de crecimiento observada a un año completo.

### 📈 Tasa de crecimiento anual compuesta (CAGR)

El método de anualización más habitual. Dada una rentabilidad total a lo largo de $d$ días naturales:

$$
R_{annual} = \left(\frac{P_{end}}{P_{start}}\right)^{365/d} - 1
$$

Esto es lo que la [herramienta Medidas](../../user/fx/detail/measures.md) de LibreFolio muestra como variación anual, con dos condiciones: los periodos inferiores a 30 días muestran "—" (sin valor anualizado), y lo mismo ocurre con una línea que cambia de signo, porque un factor de crecimiento negativo no tiene tasa compuesta.

!!! example

    El EUR/USD pasa de 1,10 a 1,14 en 90 días:

    $$R_{annual} = \left(\frac{1.14}{1.10}\right)^{365/90} - 1 = (1.0364)^{4.056} - 1 \approx 15.5\%$$

### 📐 Rentabilidad logarítmica anualizada

Para las rentabilidades logarítmicas, la anualización consiste simplemente en un escalado:

$$
r_{annual} = r_{log} \times \frac{365}{d}
$$

Esta linealidad es una de las principales ventajas de las rentabilidades logarítmicas en las finanzas cuantitativas.

---

## 🔄 Relación entre rentabilidad simple y logarítmica

| Propiedad | Rentabilidad simple $R$ | Rentabilidad logarítmica $r$ |
|----------|:---:|:---:|
| **Capitalización compuesta** | Multiplicativa: $(1+R_1)(1+R_2)$ | Aditiva: $r_1 + r_2$ |
| **Simetría** | Asimétrica: +10 % y luego −10 % ≠ 0 | Simétrica: +10 % y luego −10 % = 0 |
| **Anualización** | $(1+R)^{365/d} - 1$ | $r \times 365/d$ |
| **Rentabilidades de cartera** | La suma ponderada funciona ✅ | La suma ponderada no funciona ❌ |
| **Series temporales** | No aditiva ❌ | Aditiva ✅ |
| **Interpretación** | "He ganado un 5 %" | "La tasa de crecimiento logarítmica fue 0,0488" |

!!! tip "¿Cuándo usar cada una?"

    - **Rentabilidades simples** para informar a los usuarios y calcular rentabilidades a nivel de cartera
    - **Rentabilidades logarítmicas** para análisis estadístico, estimación de volatilidad y modelos de series temporales

---

## 🔁 Rentabilidad móvil {: #rolling-return }

Una **rentabilidad móvil** es la rentabilidad simple de las secciones anteriores, medida sobre una ventana que se desplaza a lo largo de la serie: un valor por fecha, cada uno mirando hacia atrás sobre el mismo intervalo. LibreFolio cuenta ese intervalo en **días naturales**, y un mismo cálculo sirve a dos funcionalidades de la página de un activo: el modo **Rentabilidad móvil** del gráfico y la señal **Rentabilidad móvil** del panel de Señales, dentro de la familia de riesgo, que dibuja esa misma serie sobre los precios. El botón de guía 📖 de la tarjeta de la señal **Rentabilidad móvil** abre esta página.

### 🗓️ Sobre una ventana de días naturales {: #rolling-return-calendar }

Cada fecha se mide contra el cierre exactamente $N$ días naturales antes. Siendo $\hat{P}(d)$ el cierre resuelto del día natural $d$ —el último cierre disponible en o antes de $d$, convertido a la divisa del gráfico, de modo que un fin de semana o un festivo toma el cierre de la sesión anterior—, la rentabilidad del día $d$ es

$$
R^{[N]}(d) = \frac{\hat{P}(d)}{\hat{P}(d - N)} - 1
$$

En el modo del gráfico, los preajustes **1W**, **1M**, **3M** y **1Y** fijan $N$ en 7, 30, 90 y 365 días, y una ventana personalizada cuenta 7 días por semana, 30 por mes y 365 por año; en la tarjeta de la señal, $N$ es la **Ventana**, un número entero de días —30 por defecto, como mínimo 1—. Un punto se deja vacío, nunca estimado, cuando alguno de los extremos no tiene cierre resuelto o tiene un cierre que no es positivo; cuando no puede calcularse ningún punto del rango, el resultado no está disponible. El modo del gráfico muestra además, para cada punto, la fecha de referencia solicitada y las fechas del precio y del tipo de cambio realmente utilizados; véase el [Gráfico interactivo](../../user/assets/detail/chart.md#rolling-return).

### ⚖️ Días naturales, no sesiones {: #sessions-or-calendar-days }

La ventana es un intervalo de tiempo, no un número de cotizaciones. Los demás indicadores del panel de Señales, en cambio, cuentan cotizaciones: los [indicadores técnicos](../technical-analysis/indicators/index.md) cuentan sesiones, es decir, los días con una cotización propia, y la volatilidad móvil, el ratio de Sharpe y la beta cuentan observaciones de rentabilidad. Un mismo número puede entonces significar intervalos distintos —30 sesiones de un instrumento cotizado en días laborables abarcan unas seis semanas, y 30 sesiones de uno cotizado todos los días abarcan 30 días—, mientras que una ventana de $N$ días naturales abarca exactamente $N$ días en cualquier activo, sea cual sea su ritmo de cotización: dos rentabilidades móviles con la misma $N$ siempre comparan el mismo intervalo. La rentabilidad se define en cada fecha del gráfico, y un día cerrado en cualquiera de los extremos se resuelve con el último cierre anterior a él.

La rentabilidad móvil es una rentabilidad simple basada únicamente en el precio: no añade dividendos, cupones ni flujos de caja, y no se anualiza. Para compararla con una rentabilidad de otro intervalo, anualízala con la fórmula del CAGR anterior, siendo $d$ igual a $N$, sin perder de vista la advertencia sobre periodos muy cortos que aparece más abajo.

---

## 📏 Convenciones de cómputo de días

El número de días $d$ puede calcularse de distinta forma según la convención:

- **Actual/365**: días naturales (lo que usa LibreFolio)
- **Actual/360**: días naturales sobre un año de 360 días (habitual en los mercados monetarios)
- **30/360**: supone meses de 30 días y un año de 360 días

Para más detalles, véase [Convenciones de cómputo de días](day-count.md).

---

## 💰 Métodos de rentabilidad de cartera

Cuando una cartera tiene **flujos de caja** (depósitos, retiros), una sola fórmula de rentabilidad no basta, porque las aportaciones o retiros de capital diluirían o inflarían artificialmente la rentabilidad porcentual.

Para resolverlo se utilizan métricas de rendimiento avanzadas:
- **TWRR (rentabilidad ponderada por el tiempo):** aísla el rendimiento de los activos, ignorando el momento de los flujos de caja del inversor.
- **MWRR (rentabilidad ponderada por el dinero):** mide el rendimiento personal del inversor, teniendo en cuenta el momento de los flujos de caja.

Para profundizar en cómo funcionan estas métricas, por qué difieren y cómo las utiliza LibreFolio, véase el capítulo dedicado a las [Métricas de rendimiento](../technical-analysis/performance-metrics/index.md).

---

## ⚠️ Advertencias

1. **Periodos muy cortos**: anualizar una rentabilidad de 3 días puede producir cifras engañosas (por ejemplo, un movimiento del 0,1 % en 3 días → 12,5 % anualizado). Por este motivo, LibreFolio no anualiza periodos inferiores a 30 días: la herramienta Medidas y el CAGR del backend muestran "—" en su lugar
2. **Precios negativos**: las rentabilidades logarítmicas no están definidas para valores negativos; no es un problema para los tipos de cambio
3. **Frecuencia de capitalización**: el CAGR supone capitalización continua; los instrumentos del mundo real pueden capitalizar diariamente, mensualmente o trimestralmente
