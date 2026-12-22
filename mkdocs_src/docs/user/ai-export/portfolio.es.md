# 🧠 Exportación IA de la cartera

Exporta toda tu cartera, tal como la muestra el panel, para preguntar a una IA sobre su
estructura, su rendimiento, un plan de inversión recurrente, tus pérdidas fiscales o cómo
gestionar su riesgo. Las opciones y cómo pegar el resultado están en el
[resumen de la exportación IA](index.md).

---

## 📍 Dónde encontrarlo

En el **Panel**, selecciona **Exportación IA** en la barra de herramientas, junto a
**Actualizar**. Se abre primero en **Plan de inversión recurrente**.

La exportación sigue el [Panel](../dashboard/index.md):

- los brókeres que **posees** con una participación superior al 0%, acotados por el filtro de
  brókeres cuando está activo; los brókeres compartidos contigo como editor o lector quedan
  fuera. Con un filtro activo, el prompt sigue nombrando todos los brókeres que posees,
  incluidos los que quedan fuera (ver [Privacidad](index.md#privacy));
- **tu parte** de cada bróker, en las posiciones, el efectivo y los lotes FIFO: en un bróker del
  que posees el 50%, la exportación cuenta la mitad. En cambio, el panel
  [Análisis de lotes FIFO](../dashboard/positions/lots.md) de la aplicación muestra
  los importes totales del bróker, por lo que sus lotes y los de la exportación pueden diferir;
- la divisa del panel, con el último día de su rango de fechas como fecha de la exportación.

El botón se activa una vez que el panel ha cargado tus brókeres, y permanece desactivado si no
posees ninguno con una participación superior al 0%.

---

## 📤 Datos de la exportación

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="dialog-dataset" alt="El panel Exportación IA abierto en el Panel: Exportar datos elegido, Resumen e historial de la cartera como conjunto de datos, el nivel de detalle Estándar, el periodo de IA de 3 meses y el botón Copiar exportación IA" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Opción | Qué obtienes |
| :--- | :--- |
| **Resumen e historial de la cartera** | Posiciones, efectivo, asignaciones, rendimiento, flujos, ingresos, costes registrados, un resumen FIFO económico, un contexto de mercado compacto por activo y la caída |
| **Historial de activos de la cartera** | Precios detallados, rentabilidades, indicadores, estados y eventos de cada activo que posees, con cobertura |

---

## 🎯 Análisis

Todos los análisis de esta página responden con el formato breve descrito en el
[resumen](index.md#short-answers): primero la respuesta, en aproximadamente una página,
y después algunas preguntas de seguimiento que merece la pena plantear.

| Análisis | Qué hace la IA |
| :--- | :--- |
| **Plan de inversión recurrente** | Planifica inversiones recurrentes a partir de tus cifras: dónde rinde más el dinero nuevo, de una sola vez o por etapas, y el plan que se desprende de ello |
| **Rebalanceo de la cartera** | Mide cuánto se aleja tu cartera de los objetivos que indiques, si ahora merece la pena asumir el coste de moverla y cómo hacerlo |
| **Rendimiento de la cartera y factores del mercado** | Explica qué impulsó tu resultado en el periodo, con noticias fechadas que verifica en la web para los movimientos relevantes: usa una IA que pueda buscar en la web |
| **Estrategias de compensación de minusvalías** | Muestra qué ofrecen tus lotes FIFO para tus pérdidas fiscales, pregunta lo que necesita y después compara las alternativas |
| **Estrategias de protección** | Indica si ahora tiene sentido proteger la cartera y, solo si tiene sentido, con qué protección, sobre qué parte y con qué tamaño |
| **Régimen de mercado y gestión del riesgo** | Indica en qué fase se encuentra la parte más expuesta de la cartera y qué rumbo de gestión del riesgo tiene más sentido ahora |

??? note "📅 Plan de inversión recurrente — qué te preguntará la IA"

    La IA parte de tus datos y de lo que le cuentes, y se le indica que no deduzca de tus cifras tu
    presupuesto, tu meta, tu horizonte, tus objetivos ni tu tolerancia al riesgo.

    Cuando falta algo, se le pide que aun así ofrezca un plan de referencia basado en los supuestos
    más prudentes y que diga qué ha supuesto. Después plantea hasta cinco preguntas que cambiarían
    el plan: el importe disponible ahora, tu meta y tu horizonte, tu reserva de emergencia, la mayor caída que puedes
    soportar y si se permiten ventas.

    Compara invertir de una sola vez con invertir por etapas. El
    número de unidades y las órdenes se dejan al asignador PAC de LibreFolio (ver
    [más abajo](#calculate-it-in-librefolio)).

??? note "🧾 Estrategias de compensación de minusvalías — primero pregunta, luego compara"

    Tus pérdidas fiscales proceden de ti, nunca de los datos: una minusvalía realizada en LibreFolio
    puede estar ya utilizada, haber caducado o no computar a efectos fiscales. Se le indica a la IA
    que no deduzca tu país ni tu régimen fiscal de tu divisa, tus brókeres o tu idioma.

    - **Sin tus pérdidas fiscales**, la primera respuesta es breve: qué muestran tus lotes, un mapa
      de las posiciones que importan (las que están en plusvalía, que podrían absorber una
      minusvalía; las que están en minusvalía). Después, hasta cinco preguntas: tu país de residencia fiscal
      y tu régimen; cada minusvalía aún utilizable, con su importe, caducidad y bróker; qué quieres
      obtener de ellas; las posiciones que no deben venderse; las ventas ya previstas este año.
    - **Con ellas**, busca en la web las normas de tu país que determinan la respuesta, cada una
      con su fuente y fecha.
    - **Después compara las alternativas**: dejar caducar las minusvalías, realizar
      plusvalías para aprovecharlas o realizar minusvalías a propósito cuando esa sea tu intención.
      Para cada una, indica qué utiliza o genera, con qué fecha límite, cuánto cuesta y qué cambia
      en tu cartera.

    Los lotes FIFO son el cálculo económico de LibreFolio, no tu situación fiscal legal: la IA
    califica una posición como candidata, nunca como deducible, y te indica que confirmes las
    normas con tu bróker o con un asesor. El ahorro fiscal es una razón entre otras, y dejar
    caducar una minusvalía puede ser la opción razonable.

??? note "🛡️ Estrategias de protección — los datos de riesgo que incluye"

    La IA responde primero sí o no: ¿tiene sentido proteger ahora? Lo juzga a partir de cuánto han
    caído la cartera y cada posición desde sus máximos, su tendencia, qué parte de la cartera está
    realmente expuesta, tu efectivo libre y la volatilidad actual del mercado más próximo a tus
    posiciones expuestas, que consulta en la web.

    Solo si la respuesta es sí indica qué
    protección, sobre qué parte, con qué tamaño y a qué coste en comparación con tu efectivo
    libre, sopesando movimientos sencillos (reducir posiciones, constituir un colchón de efectivo,
    bandas de rebalanceo) antes que cualquier instrumento de cobertura, y solo instrumentos que
    ofrezcan tus propios brókeres.

    La exportación incluye las medidas de riesgo propias de LibreFolio:

    - la **contribución de cada posición al riesgo de la cartera**, junto a su peso;
    - la **pérdida de un mal mes** (95% de confianza, horizonte de 30 días);
    - las **posiciones que se mueven juntas**: los pares más correlacionados y los menos
      correlacionados.

    Todas cubren los 12 meses anteriores a la fecha de la exportación, sea cual sea el periodo de
    IA que elijas. El mal mes aparece dos veces:

    - **sobre las posiciones actuales**, como si las hubieras tenido siempre: cuánto podría
      costarte un mal mes ahora;
    - **sobre el historial de la cartera**, con las posiciones y el efectivo que tenías de verdad
      cada día: lo que ya has vivido.

    La IA decide según la primera. Una posición sin una serie de precios utilizable queda fuera de
    las medidas sobre las posiciones actuales, y los datos indican cuál.

    !!! example "Acciones compradas hace dos meses"

        Tenías casi solo efectivo y hace 60 días pusiste la mayor parte en acciones. En tu
        historial, el mal mes es una pérdida del 0,7%; sobre las posiciones actuales, del 5,8%.

    La [pestaña Riesgo](../dashboard/risk/index.md) muestra la del historial de la cartera, en el
    periodo del panel, así que su cifra puede ser distinta.

??? note "🧭 Régimen de mercado y gestión del riesgo — la fase y el rumbo"

    La IA identifica el grupo de posiciones que concentra la mayor parte del riesgo de la cartera
    e indica en qué fase se encuentra: complacencia o euforia, tendencia alcista sana, corrección
    inicial, liquidación avanzada, rebote o fase mixta.

    Expone los dos hechos que mejor respaldan
    la fase y el que va en contra. Después elige uno de cuatro rumbos y los niveles que cambiarían
    la respuesta:

    - **no hacer nada** (ninguna acción táctica, la opción por defecto);
    - **rebalancear o fijar bandas de pesos**;
    - **mantener efectivo por etapas**, invirtiéndolo en tramos a niveles fijados de antemano;
    - **cubrir** el grupo expuesto (qué cobertura y con qué tamaño es tarea de Estrategias de
      protección).

    La exportación incluye las mismas medidas de riesgo que Estrategias de protección y la
    **volatilidad reciente de los últimos 60 días** junto a la de hasta un año: para cada posición,
    y para la cartera tanto sobre las posiciones actuales como sobre su historial. La IA lee la
    fase en las posiciones actuales, porque el historial también se mueve cuando compras, vendes o
    depositas.

    Los niveles de mercado como el VIX **no** los proporciona LibreFolio: la IA los
    consulta en la web, así que usa un asistente que pueda buscar. Sin él, se le pide a la IA que
    lo diga en su primera línea y que califique la fase de provisional.

    Este análisis pide a la IA sugerencias financieras: antes de prepararlo, LibreFolio muestra el
    [aviso de aceptación](index.md#acceptance-notice).

---

## 🧮 Calcúlalo en LibreFolio {: #calculate-it-in-librefolio }

Algunos análisis incluyen una sección después de los datos, **Calcúlalo en LibreFolio**, que
orienta a la IA, y por tanto a ti, hacia las herramientas propias de LibreFolio. Está escrita en el
idioma de tu interfaz, con las etiquetas que ves en la aplicación.

| Análisis | Remite a |
| :--- | :--- |
| **Plan de inversión recurrente** | El [asignador PAC](../tools/pac-allocator/index.md), con los valores que hay que introducir paso a paso. Se pide a la IA que no calcule por su cuenta las unidades ni las órdenes |
| **Rebalanceo de la cartera** | El [rebalanceador de cartera](../tools/portfolio-rebalancer/index.md), con los valores que hay que introducir paso a paso y el ajuste de fidelidad a los objetivos que conviene al plan |
| **Régimen de mercado y gestión del riesgo** | En resumen, el rebalanceador de cartera, el asignador PAC y el análisis Estrategias de protección: sus nombres y dónde encontrarlos. La IA te remite solo al que requiere su rumbo |

Los demás análisis no incluyen ninguna referencia.

---

## 🔗 Relacionado

- 🧠 **[Resumen de la exportación IA](index.md)** — opciones, cómo pegar y privacidad
- 📊 **[Panel](../dashboard/index.md)** — el alcance que sigue esta exportación
- 🛠️ **[Herramientas](../tools/index.md)** — el asignador PAC y el rebalanceador de cartera
