# ⚙️ Ajustes del gráfico

La ventana **Ajustes del gráfico** cambia el aspecto de los gráficos y qué superposiciones dibujan. Sirve tanto a la [lista de divisas](index.md) como a la [lista de activos](../assets/index.md), y cada lista mantiene su propia configuración: cambiar los gráficos de divisas nunca afecta a los gráficos de activos.

---

## 🔓 Abrir los ajustes del gráfico

- 🌐 **Para todos los gráficos** — haz clic en **Configuración** (⚙️) en la barra de herramientas de la lista. La ventana se titula **Ajustes del gráfico**. Al aplicarla, se sustituyen los ajustes personalizados de todos los gráficos de la lista, incluidas las páginas de detalle, y la ventana te avisa de ello.
- 🎯 **Para un solo gráfico** — haz clic en ⚙️ en una tarjeta. La ventana se titula **Ajustes del gráfico (Local)** y sus ajustes se aplican solo a ese gráfico.

!!! note "Las páginas de detalle usan paneles integrados"

    En una [página de detalle de par](detail/index.md) (y en una página de detalle de activo), el ⚙️ del gráfico abre los mismos ajustes de apariencia en un panel, y el panel **Señales** situado encima del gráfico contiene las superposiciones. Son los mismos ajustes que los locales de la tarjeta.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="chart-settings" alt="Ventana modal de ajustes del gráfico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 👀 Vista previa antes de aplicar

La ventana muestra un gráfico de vista previa con un selector de vista. Es la vista guardada del gráfico, y **Aplicar** la guarda: **Abs**, **%** o **Rentabilidad móvil**. Es el mismo gráfico que el de las páginas de detalle del [par](detail/index.md) y del [activo](../assets/detail/chart.md), solo que más alto que el gráfico de una tarjeta: una línea (sin velas), sin la barra de herramientas, los marcadores de eventos ni la herramienta de medida, y puedes hacerle zoom con la rueda del ratón como en la página de detalle. Se dibuja con el aspecto y los rangos de ejes que estás editando, y una señal de comparación muestra el icono y el tipo de su activo en la información emergente. Tus gráficos solo cambian cuando haces clic en **Aplicar**; **Cancelar** pregunta antes de descartar tus cambios.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="chart-settings" alt="Ventana modal de ajustes del gráfico con la vista previa en vivo">
</div>

- 🌐 **Para todos los gráficos**, la vista previa dibuja una curva de demostración. El servidor calcula los indicadores sobre ella, de modo que se ven exactamente como se verán en tus gráficos reales.
- 🎯 **Para un solo gráfico**, la vista previa usa los datos reales de ese gráfico. Los indicadores muestran los últimos ajustes aplicados hasta que hagas clic en **Aplicar**, y un banner te lo recuerda.

Una señal se ve igual en la vista previa que en la tarjeta, así que lo que ves aquí es lo que dibujará la tarjeta tras pulsar **Aplicar**.

### 🔁 Vista de rentabilidad móvil {: #rolling-return-view }

En **Rentabilidad móvil**, la vista previa dibuja la rentabilidad móvil del tipo de cambio o del activo, junto con las rentabilidades móviles de sus comparaciones. Para un solo gráfico usa los datos reales de la tarjeta y, en un gráfico de divisas, los pares FX comparados en él; para todos los gráficos dibuja una curva de demostración. Dos controles más eligen la ventana móvil: **1W**, **1M**, **3M**, **1Y** o una cantidad personalizada. Hasta que elijas una, la ventana móvil es automática: el mayor preajuste que encaja con el periodo mostrado en la lista, o **1W** si ninguno encaja. La lista de señales muestra solo las comparaciones que dibuja esta vista, con otro par FX en un gráfico de divisas y con otro activo en un gráfico de activos; los indicadores técnicos y los índices de referencia siguen guardados pero están ocultos hasta que vuelvas a cambiar la vista previa a **Abs** o **%**.

---

## 🎨 Apariencia

| Ajuste | Qué hace | Predeterminado |
|---------|--------------|---------|
| **Colores de línea base** | Verde por encima y rojo por debajo del inicio del periodo, con una línea base discontinua. Se aplica a las tarjetas de las listas, a las páginas de detalle y a la vista previa | Activado |
| **Relleno de área** | Degradado bajo la línea | Activado |
| **Líneas de cuadrícula** | Cuadrícula horizontal discontinua | Activado |
| **Degradado de datos obsoletos** | Atenúa los días sin un valor nuevo, que repiten uno anterior | Activado |
| **Forma de la línea** | Cómo une el gráfico sus puntos: **Segmentos**, **Escalones** o **Curva suave**. Esta fila está en el panel de apariencia integrado de las páginas de detalle, solo para ese gráfico; la forma de cada gráfico es una preferencia de tu configuración de usuario | **Segmentos** |

### 📏 Rangos de ejes

**Escala del eje Y** tiene una fila por cada eje del gráfico: el eje principal (el tipo de cambio, o el porcentaje en la vista %) y uno por cada escala de indicador, como el **eje RSI**. Los indicadores que comparten una escala comparten una fila.

- **Automático** ajusta los datos de ese eje. **Predeterminado** en el eje principal en la vista **Abs**.
- **Incluir 0** ajusta los datos y también muestra el cero. **Predeterminado** en el eje principal en la vista **%**.
- **Personalizado** usa los valores **Min** y **Max** que introduzcas.

Las vistas **Abs** y **%** mantienen rangos separados: cambia la vista previa a **%** para establecer el del porcentaje.

---

## 📈 Señales de superposición

Añade superposiciones desde tres menús desplegables, igual que en el [panel de Señales](detail/signals.md) de la página de detalle:

- 🧮 **Indicadores técnicos** — 10 indicadores funcionan con los tipos de cambio (los gráficos de activos ofrecen más), agrupados por familia con un cuadro de búsqueda. Las matemáticas están en [Indicadores técnicos — Teoría financiera](../../financial-theory/technical-analysis/indicators/index.md).
- ↔️ **Comparación de datos** — otro par FX o un activo en el mismo gráfico. En una tarjeta de divisas, la línea de un activo es su precio en la moneda propia del activo, sin conversión, exactamente como la dibuja la [página de detalle del par](detail/index.md): léela en la vista **%**, donde empieza en su propio primer valor como el tipo de cambio. En **Abs** se sitúa en el eje del tipo de cambio. La lista carga los precios diarios de los activos comparados una vez para todas las tarjetas, y no realiza ninguna petición cuando ninguna tarjeta compara un activo. En la ventana abierta para **todos los gráficos** no se dibuja una comparación con un activo, porque la curva de demostración no tiene un activo real con el que comparar (como en la [lista de activos](../assets/index.md)). Un activo se elige en el mismo panel que el de la comparación de riesgo: un cuadro de búsqueda, filtros **Tipo** y **Moneda**, con cada fila mostrando el icono, el nombre, el tipo y la moneda del activo, y los índices de referencia listados primero; un clic elige y cierra. El activo propio del gráfico aparece en gris, y uno que ya usa otra comparación lleva una marca de advertencia pero aún puede elegirse.
- 📐 **Benchmarks sintéticos** — curvas de referencia construidas solo a partir de parámetros, no de datos de mercado: [Lineal](../../financial-theory/technical-analysis/synthetic-benchmarks/linear.md), [Compuesta](../../financial-theory/technical-analysis/synthetic-benchmarks/compound.md) y [Onda sinusoidal](../../financial-theory/technical-analysis/synthetic-benchmarks/sine-wave.md).

Cada señal se convierte en una tarjeta con sus parámetros, un enlace 📖 a su página de teoría y, una vez calculada, un icono de diagnóstico.

---

## 💾 Dónde se guarda la configuración

- Los ajustes del gráfico se guardan en **este navegador**, para tu usuario, por separado para las listas de divisas y de activos. Los ajustes propios de un gráfico se superponen a los de su lista.
- No se almacenan en el servidor: otro navegador o dispositivo parte de los valores predeterminados, y borrar los datos de navegación de este sitio los restablece. La excepción es la **Forma de la línea** de cada gráfico: es una preferencia de usuario que guarda el servidor, con el valor predeterminado del administrador, así que te acompaña a otros navegadores. Solo la forma propia de un gráfico permanece en este navegador.
- El periodo seleccionado no es un ajuste del gráfico: las páginas de la misma pestaña del navegador lo comparten.
