# ⚡ Choque hipotético

Un choque hipotético sustituye el episodio histórico por uno elegido, lo que permite probar un escenario que el historial disponible nunca contuvo.

La [Repetición histórica](historical-replay/index.md) pregunta *¿qué me haría ese episodio?*: los movimientos son reales y tú solo eliges las fechas. Un choque hipotético pregunta *¿qué ocurriría si yo decidiera esto?*: los movimientos los eliges tú. Ninguno de los dos es una previsión, y la diferencia entre ambos está en de dónde vienen los números.

---

## 🔢 Cómo se calcula el choque {: #how-the-shock-is-computed }

Eliges una **dimensión** a lo largo de la cual aplicar el choque —clase de activo, sector o geografía— y asignas un rendimiento a sus buckets: *tecnología cae un 30%, energía sube un 5%*. El análisis procede entonces en dos pasos.

Primero, el choque de cada posición se compone a partir de sus exposiciones a esos buckets:

$$
s_i = \sum_b e_{ib} \cdot \text{shock}_b
$$

donde $e_{ib}$ es la exposición de la posición $i$ al bucket $b$. Una posición rara vez está *en* un único bucket: un fondo diversificado repartido entre varios sectores recibe una **mezcla ponderada por exposición** de los choques que configuraste, no uno de ellos.

Segundo, el impacto en la cartera es la suma ponderada de esos choques por posición, y la contribución de cada posición es su propio término:

$$
r_{shock} = \sum_i w_i \, s_i, \qquad \text{contribution}_i = w_i \, s_i
$$

!!! example "Un fondo repartido entre dos sectores"

    Un fondo tiene un 60% en tecnología y un 40% en energía, y pesa el 25% de la cartera. Con tecnología a −30% y energía a +5%:

    $$
    s = 0.6 \times (-30\%) + 0.4 \times 5\% = -16\%, \qquad \text{contribution} = 0.25 \times (-16\%) = -4\%
    $$

En este cálculo no hay historial de rendimientos. A diferencia de cualquier otro analítico de la sección, un choque hipotético no lee una sola observación pasada: necesita los pesos de hoy y las clasificaciones de hoy, y nada más. El resultado informa de cero observaciones exactamente por ese motivo.

---

## 🧾 Qué ocurre con lo que no configuraste {: #what-you-did-not-configure }

Un escenario nunca está completo. Aplicas el choque a tecnología, y la cartera también contiene bonos, oro y un fondo en el que nunca pensaste. Lo que el análisis hace con el resto es lo más importante de esta página, y **no es lo mismo para todas las dimensiones**.

| Dimensión | Qué ocurre con lo que no configuraste |
|---|---|
| **Sector**, **geografía** | No puedes dejarlo sin definir. El escenario se **rechaza** a menos que incluya un bucket `Other`, de modo que el resto se mueve en una cuantía **que tú elegiste** |
| **Clase de activo** | Un bucket no configurado recibe un choque de **cero**, y el resultado lo registra con la regla `unconfigured_zero`; la aplicación lista esos buckets bajo el total |

El rechazo de la primera fila ocurre en la puerta: un escenario de sector o de geografía sin un bucket `Other` se rechaza **antes de que se calcule nada**, de modo que nunca existe un resultado parcial construido sobre un residual no declarado.

!!! warning "Un choque de cero no es neutralidad: es una predicción"

    Dejar una posición sin choque no la elimina del escenario. Afirma que, mientras las acciones caen un 30%, esa posición **no se mueve**. Eso es una afirmación sobre el mundo y, en una venta masiva generalizada, suele ser generosa.

    La afirmación queda al menos **registrada por escrito**: el escenario registra, para cada posición y cada bucket, que se aplicó un cero porque no se configuró nada. El supuesto sigue siendo un supuesto, solo que no está oculto.

En sector y geografía estás **obligado** a declarar el residual; en clase de activo, no. Así que, si aplicas el choque por clase de activo, comprueba si algo volvió como no configurado.

---

## 🖥️ Qué muestra el resultado {: #what-the-result-shows }

Un choque hipotético se ofrece en la pestaña **Riesgo** del panel y de la página de un bróker, como segunda herramienta de **¿Qué pasa si…?**, y en la pestaña **Riesgo y escenarios** de la página de detalle de un activo, que monta el mismo panel.

La [pestaña Correlación](../../../user/assets/correlation/what-if.md) de la página de Activos no lo ofrece: una selección no tiene pesos a los que aplicar un choque.

Un escenario es un clic. Cada escenario con nombre —*Aversión global al riesgo*, *Crac bursátil*, *Crisis bancaria*, *Choque de la Unión Europea*— se ejecuta en cuanto se elige, a lo largo de la dimensión para la que está escrito.

- **Mostrar el choque por grupo** despliega sus buckets, cada uno con su choque en porcentaje entero.
- Cambiar uno deja de lado el escenario con nombre, ya que los buckets en pantalla describen entonces otro.
- **Ejecutar escenario** ejecuta el editado.

El resultado se lee así:

- el total, $r_{shock}$, como *Este escenario movería el ámbito en …*, con la cuantía que representa;
- una tabla con **una fila por bucket del escenario**, no una por posición, empezando por el peor:

    | Columna | Qué contiene |
    |---|---|
    | **Rendimiento** | El choque aplicado al bucket |
    | **Contribución** | El peso de cada posición multiplicado por la parte de su choque que suministró este bucket, sumado sobre las posiciones — las filas cuadran con el total |
    | **Efecto** | Una barra de esa contribución, en una escala compartida por todas las filas |

- cuando un bucket en cartera quedó fuera del escenario, una nota que lo nombra: *No está en este escenario, por lo que recibe un choque de 0*, contando el total como si no se hubiera tocado;
- cuando no se pudieron clasificar todas las posiciones, una nota que indica la proporción que sí se pudo clasificar — véase [Cuando falta la clasificación](#when-the-classification-is-missing).

La dimensión es aquella para la que está escrito el escenario con nombre elegido; no hay un selector de dimensión aparte. Sobre un único activo no se ofrecen los escenarios de clase de activo, ya que un solo activo no tiene una mezcla de clases a la que aplicar un choque. La vista posición por posición, con la regla que hay detrás de cada choque aplicado, es la auditoría de más abajo, que la aplicación no muestra.

---

## 🔍 Cómo leer la auditoría {: #reading-the-audit }

La aplicación no dibuja la auditoría, pero el análisis la devuelve junto con el resultado (el `bucket_audit` de cada posición en la salida de la API), y es ahí donde un escenario deja de ser algo en lo que crees y pasa a ser algo que verificas. La aplicación la lee solo para construir las filas por bucket y para nombrar los buckets no configurados. Cada línea de auditoría informa de:

| Columna | Qué te dice |
|---|---|
| Grupo de exposición | A qué grupo de la dimensión elegida se refiere esta fila |
| Exposición | Cuánto de la posición está en ese bucket |
| Bucket aplicado | El choque de qué bucket se usó realmente; a menudo, pero no siempre, el mismo |
| Choque | El rendimiento aplicado |
| Contribución | Ese choque escalado por la exposición |
| Regla | **Cómo** se eligió el bucket aplicado |

La última columna es la que hay que leer primero: dos posiciones pueden mostrar el mismo choque por motivos completamente distintos y solo la regla las distingue. Existen seis reglas, nombradas tal como las devuelve la API. En la dimensión de geografía forman una cascada que se prueba en orden:

```mermaid
flowchart TD
    H["Exposición por país de una posición"] --> M{"Clasificación<br/>disponible?"}
    M -- "no" --> MO["missing_metadata_other:<br/>Other 100%"]
    M -- "sí" --> C{"¿Ese país<br/>configurado?"}
    C -- "sí" --> CO["country"]
    C -- "no" --> G{"¿Un grupo configurado<br/>lo contiene?"}
    G -- "sí, uno" --> GG["geography_group"]
    G -- "sí, dos o más" --> X["Rechazado: se notifica el conflicto"]
    G -- "no" --> O["other: el residual"]
```

| Regla | Cuándo aparece esta regla en una fila |
|---|---|
| `direct` | El bucket propio de la posición es uno que configuraste; el caso ordinario en clase de activo y sector |
| `country` | Geografía, primer paso: configuraste **ese país** en sí |
| `geography_group` | Geografía, segundo paso: no el país, sino un **grupo que lo contiene**, como un bucket regional |
| `other` | Geografía, último paso —y el equivalente en sector—: nada de lo anterior coincidió, así que se aplicó el residual obligatorio |
| `missing_metadata_other` | La clasificación de la posición no estaba disponible, así que se trató como `Other` al 100% |
| `unconfigured_zero` | Solo clase de activo: el bucket nunca se configuró y se aplicó cero |

Recorrer esa lista de arriba abajo te dice cuánto se alejó un choque de tu intención antes de aterrizar:

- una fila `country` es el escenario que escribiste;
- una fila `other` es el residual atrapando algo que no nombraste;
- una fila `missing_metadata_other` es un problema de clasificación disfrazado con la misma ropa.

!!! info "La ambigüedad se rechaza, no se resuelve"

    Un país puede pertenecer a más de un grupo que configuraste: una posición en un país cubierto por dos buckets regionales solapados no tiene un único choque correcto. En lugar de elegir uno, el análisis **se detiene y notifica el conflicto**, nombrando el país y los grupos que colisionaron. Cuando el escenario está genuinamente indeterminado, la respuesta no es un valor.

---

## 🏷️ Cuando falta la clasificación {: #when-the-classification-is-missing }

Los choques de sector y geografía dependen de saber a qué está expuesta cada posición. Cuando esos metadatos no están disponibles, la posición no se descarta ni se adivina: se trata como **`Other` al 100%**, que es la razón por la que esas dos dimensiones exigen el bucket `Other` . La posición se marca, de modo que el fallback sea visible allí donde ocurrió.

!!! info "La cifra de cobertura de este analítico no tiene que ver con la densidad de datos"

    En otras partes de la sección, la cobertura describe con qué densidad se muestreó un periodo; véase [Calidad de datos](data-quality/index.md). Un choque hipotético no lee ningún historial, así que aquí la cifra de cobertura es la proporción del ámbito clasificada a partir de **metadatos reales** en lugar de recurrir a `Other`.

    Una cifra baja no significa precios escasos: significa que buena parte del escenario aterrizó en el bucket residual en vez de en los buckets que configuraste.

---

## 💡 Interpretación {: #interpretation }

El resultado es una afirmación lineal de un solo periodo: *si estos movimientos ocurrieran, de golpe, sobre una cartera compuesta como lo está hoy, el impacto sería este.*

Cada palabra de esa frase tiene peso.

- **Un solo periodo.** No hay trayectoria. La aritmética da un punto final, no una secuencia, así que del resultado no puede leerse nada del camino hasta él: ni la caída por el camino, ni el [tiempo de recuperación](max-drawdown.md#recovery-time), ni el orden de los eventos.
- **Lineal.** El impacto es exactamente la suma ponderada de lo que especificaste. No hay efectos de segundo orden, ni retroalimentación, ni contagio de un bucket a otro.
- **Sin correlaciones.** Esta es la diferencia más marcada con el resto de la sección. [Correlación](correlation.md) y [Contribución al riesgo](risk-contribution.md) derivan del historial cómo se mueven juntas las posiciones; un choque hipotético no lo consulta. Si configuras que la tecnología cae y los bonos se quedan planos, eso es exactamente lo que hacen: los movimientos conjuntos del escenario son los que **tú** afirmaste.

La parte en efectivo no recibe choque: no contribuye en nada al impacto, así que una cartera que mantiene efectivo ve el resultado reducido únicamente por la fracción invertida. Para el efectivo, ese supuesto es mucho menor que para una posición no configurada, pero el mecanismo es el mismo.

Bien usado, es la herramienta para una pregunta que el historial no puede responder, porque el escenario que quieres probar nunca ocurrió. Usado sin cuidado, da cualquier número: nada en la aritmética te dirá que un escenario es inverosímil.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "No puede contradecirte"

    Todas las demás métricas de esta sección están limitadas por los datos. Esta lo está solo por tu criterio: calculará fielmente el impacto de un escenario internamente incoherente —uno en el que activos correlacionados se mueven en direcciones opuestas, o en el que un choque queda muy fuera de cualquier cosa que haya ocurrido— sin ninguna señal de que algo va mal.

!!! warning "No dice nada sobre la probabilidad"

    El impacto está condicionado a que el escenario ocurra exactamente como se especifica. El análisis no le asigna ninguna probabilidad a eso, y un impacto mayor de un escenario más extremo no es prueba de que ese escenario sea más probable. Comparar dos choques es comparar dos supuestos, no dos riesgos.

!!! warning "La composición es la de hoy"

    Al igual que en la [Repetición histórica](historical-replay/index.md), el choque se aplica a la cartera tal como está ahora. Es una afirmación sobre la exposición actual, no sobre nada que se mantuviera antes.

---

## 🔗 Relacionado {: #related }

- ⏮️ **[Repetición histórica](historical-replay/index.md)** — la misma estructura con un episodio real en lugar de uno elegido
- 🧩 **[Contribución al riesgo](risk-contribution.md)** — qué posiciones soportan el riesgo, una cuestión derivada del historial y no afirmada
- 🔗 **[Correlación](correlation.md)** — los movimientos conjuntos que un choque hipotético deliberadamente no utiliza
- 📉 **[Caída máxima](max-drawdown.md)** — la visión que tiene en cuenta la trayectoria que un choque de un solo periodo no puede producir
- 🧪 **[Calidad de datos](data-quality/index.md)** — qué significa la cobertura en los analíticos que sí leen el historial
