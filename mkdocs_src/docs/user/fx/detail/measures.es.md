# 📐 Medidas

El panel Medidas te indica cómo se movió el tipo de cambio entre dos puntos del gráfico: la variación, la
variación en % y la tasa anual.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-measures" alt="Panel de medidas del tipo de cambio" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🖱️ Tomar una medición

### 📏 Paso 1: Activa el modo de medición

Haz clic en 📏 (**Añadir medida**) en la esquina superior derecha del gráfico. El panel **Medidas**
situado debajo del gráfico se abre y muestra **Activa — haz clic en el gráfico**; sobre el gráfico, el
puntero se convierte en una cruz.

### 📍 Paso 2: Haz clic en el punto inicial

Una indicación muestra la fecha y el tipo de cambio que has elegido; una línea discontinua sigue al
puntero. Una medición necesita dos días distintos: al volver al día de inicio, la línea desaparece y el
puntero muestra el signo de *no permitido* (🚫), y un segundo clic ahí no hace nada.

### 🏁 Paso 3: Haz clic en el punto final

Haz clic en un punto de otro día. La medición se añade y el modo de medición se desactiva. Las dos fechas
se ordenan automáticamente.

??? tip "➕ Todo el periodo en un solo clic — práctico en el móvil"

    **+ Añadir medida** en la barra **Medidas** (en el móvil solo **+**) mide el periodo seleccionado
    desde su primer tipo de cambio hasta el último, sin hacer clic en el gráfico.

---

## 📊 Leer una medición

Cada medición es una tarjeta que muestra sus fechas, la variación en % y el número de días naturales;
también puedes ajustar el color y el estilo de su línea. Despliégala para cambiar las fechas —de nuevo
dos días distintos— y para ver **Inicio**, **Fin**, **Δ Abs**, **Δ %** y **Δ%/yr** del par y de cada
superposición en el mismo eje.

**Δ%/yr** es la tasa anual (CAGR), con $d$ los días naturales entre las dos fechas:

$$
\Delta\%_{yr} = \left(\frac{P_{end}}{P_{start}}\right)^{365/d} - 1
$$

Aparece a partir de 30 días: un intervalo más corto muestra `—`, como en el resto de LibreFolio. Una
línea que empieza en 0 muestra `—` en **Δ %** y **Δ%/yr**, y lo mismo ocurre, para **Δ%/yr**, con una
línea superpuesta cuyo valor cambia de signo entre las dos fechas.

Consulta [Rendimientos y tasas de crecimiento — Teoría financiera](../../../financial-theory/fundamentals/returns.md)
para los rendimientos logarítmicos y la capitalización.

---

## 🔁 Varias mediciones

Cada nueva medición se añade junto a las demás, con su propio color; 🗑️ elimina una. Permanecen hasta
que sales de la página.

---

## 💡 Consejos

- 🔍 **Haz zoom** antes de hacer clic, para acertar en los puntos exactos.
- 📰 Compara el movimiento **antes y después de un evento**, como el anuncio de un banco central.
- ⚠️ **Δ%/yr** espera 30 días porque la capitalización infla los movimientos cortos: un 1 % en 7 días
  se leería como aproximadamente un 68 % anual.
