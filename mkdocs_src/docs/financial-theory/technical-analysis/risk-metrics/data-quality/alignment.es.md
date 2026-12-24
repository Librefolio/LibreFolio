# 🧮 Calendario compartido y cobertura

Un análisis que abarca varias posiciones —una matriz de correlación, un desglose de contribución al riesgo— se calcula sobre un **único calendario compartido**. La construcción de ese calendario es donde los datos faltantes se convierten en un coste visible; las ratios de cobertura indican entonces qué proporción de lo que podría haberse observado se observó realmente.

---

## 🧮 Alineación: lo que realmente cuestan los datos faltantes {: #alignment-what-missing-data-actually-costs }

1. **Candidatas.** Una fecha es candidata si al menos una posición tuvo una cotización fresca en ella; un [arrastre almacenado](freshness.md#stored-carries) no cuenta. Las candidatas son la unión de los calendarios de cotización de las posiciones durante la ventana solicitada.
2. **Todas las posiciones valoradas.** Una candidata entra en el análisis solo si **todas** las posiciones pudieron valorarse en ella. Un precio o un tipo de cambio arrastrado desde una fecha anterior cuenta, sin límite de antigüedad, así que en la práctica la prueba falla solo antes del primer precio utilizable de una posición, o cuando no pudo resolverse su conversión a la divisa objetivo.
3. **La línea base.** La línea base es la última fecha anterior al inicio solicitado en la que todas las posiciones podían valorarse. Si no hay ninguna, el análisis comienza dentro de la ventana, en la primera fecha en la que todas las posiciones pueden valorarse, y se nombran las posiciones responsables del inicio tardío.

```mermaid
flowchart LR
    Q{"¿Alguna posición<br/>cotizó ese día?"} -->|no| X["no es candidata"]
    Q -->|sí| V{"¿Todas las posiciones<br/>valoradas?"}
    V -->|sí| K["una observación"]
    V -->|no, antes de que empiece el calendario| S["inicio tardío:<br/>ventana más corta"]
    V -->|no, después de que haya empezado| I["fecha incompleta:<br/>resultado parcial"]
```

Merece la pena enunciar la consecuencia con claridad: **una posición que empieza tarde acorta la ventana para todas**. Un hueco dentro de un historial no acorta nada, porque el precio o el tipo de cambio faltante se arrastra. No se interpola nada: un valor arrastrado es el último conocido.

!!! example "Una posición que empezó a cotizar en marzo"

    Analizas un fondo que cotiza desde enero junto con una acción que empezó a cotizar el 1 de marzo. Todas las fechas anteriores al 1 de marzo fallan el paso 2, así que el calendario compartido empieza ahí para las dos: no se usan dos meses del historial del fondo.

Una posición nunca se incluye parcialmente: o la fecha sirve para todas o no es una observación. Las dos formas de perder una fecha se notifican de forma distinta:

- **Un inicio tardío** no hace que el resultado sea `partial`. Las fechas que cuesta no se listan como incompletas; el informe nombra las posiciones responsables en sus entradas de `short_history`, y la pérdida se refleja en el recuento de observaciones y en la cobertura del calendario compartido que aparece a continuación.
- **Una fecha perdida después de que haya empezado el calendario** se lista como incompleta y hace que el resultado sea `partial`.

Un valor arrastrado que supera el [umbral de obsolescencia](freshness.md#staleness-threshold) corresponde al estado `carried_forward`, no a la duración de la ventana. Uno más reciente no degrada el estado, pero todo precio arrastrado, sea cual sea su antigüedad, cuenta en contra de la medida de frescura que se describe a continuación.

---

## 📏 Cobertura {: #coverage }

Varias ratios distintas reciben el nombre de *cobertura*. No comparten denominador y no todas miden el mismo tipo de cosa: dos cuentan observaciones y la tercera cuenta posiciones y no contiene ninguna observación.

| Pregunta | La ratio | A qué apunta un valor bajo |
|---|---|---|
| **¿Cuánto costó el calendario compartido?** | De las fechas candidatas, la proporción en la que todas las posiciones pudieron valorarse | Una posición cuyo historial comienza bastante después del inicio solicitado, o conversiones que no pudieron resolverse —rara vez huecos, ya que los huecos se arrastran— |
| **¿Qué parte de los datos es realmente fresca?** | Sobre el conjunto posiciones × observaciones, la proporción de puntos cuyo precio se cotizó en esa fecha en lugar de arrastrarse | Precios arrastrados de cualquier antigüedad |
| **¿Qué parte de la cartera pudo clasificarse?** | De las posiciones en el ámbito, la proporción cuyo sector o geografía se conoce en lugar de quedar en `Other` | Metadatos de activo ausentes: no entra ningún precio ni fecha. Un [choque hipotético](../hypothetical-shock.md) informa de esta ratio |

La ratio de frescura usa un criterio más estricto que el estado `carried_forward`: todo precio arrastrado cuenta en su contra, por reciente que sea, mientras que el estado solo cuenta los que superan el umbral de obsolescencia. Además, solo cuenta precios: una cotización fresca convertida con un tipo de cambio arrastrado sigue contando como fresca, porque las conversiones arrastradas son, en sí mismas, una señal.

Así que una frescura inferior al 100% no implica por sí misma `carried_forward`, y una frescura del 100% no lo descarta por sí misma ni, por tanto, descarta un resultado `partial`.

### 🗓️ El denominador depende de la ruta {: #the-denominator-depends-on-the-path }

Para un análisis construido a partir de cotizaciones de instrumentos, el denominador de la densidad lo forman las fechas de cotización candidatas. Una cifra más baja ahí apunta a fechas que el calendario compartido perdió realmente —un inicio tardío o una conversión que no pudo resolverse—, nunca a un mercado cerrado:

- una fecha en la que no se cotizó nada, o en la que los únicos precios almacenados fueron arrastres, no es candidata;
- en una fecha en la que solo se cotizaron algunas posiciones, las demás se arrastran y siguen valoradas, así que el cierre se refleja en la medida de frescura.

En el caso de una serie de cartera, el denominador son los **días de observación** de la cartera. El análisis lee la [rentabilidad ponderada por tiempo](../../performance-metrics/portfolio-engine/twrr.md) propia de la cartera solo en los días en que al menos un activo mantenido ese día tuvo una cotización propia, y encadena la rentabilidad de cada uno de los días restantes con la del día siguiente. Lo que mueve el valor después del último de esos días, como una venta o un tipo de cambio, cuenta en el día del último movimiento.

El denominador cuenta esos días a lo largo del intervalo —o cada día natural abarcado, si ningún activo mantenido tuvo una cotización propia—. En un tramo solo en efectivo, o en activos que aún no han cotizado o que llevan más de una semana sin cotizar, cuentan los días en que cotizó un activo que mantuviste en el periodo: la cartera estaba quieta con el mercado abierto.

En una serie de cartera, esa cifra es alta por construcción. El historial de la cartera tiene un punto por cada día natural, arrastrando el último valor conocido cuando no se cotizó nada, así que la cifra no certifica nada sobre los precios que hay detrás.

La pregunta *¿se cotizaron estos precios o se arrastraron?* la responde la medida de frescura, no la cifra que un resultado presenta bajo el nombre de *cobertura*.

!!! warning "Una cobertura sin nada observado es una ratio de clasificación"

    Cuando un resultado informa de `n_observations = 0` y `calendar_days = 0` junto a una cobertura distinta de cero, esa cobertura no se refiere a la densidad de datos: no se observó nada. Está indicando qué parte de la cartera se clasificó.

    Las dos exigen acciones distintas. Una cobertura del 80% leída como densidad dice *falta una quinta parte de los precios*; como clasificación, dice *falta una quinta parte de las etiquetas de sector o geografía*: un hueco en los metadatos del activo, no en los datos de mercado.

Consulta [Anualización observada](../observed-annualization.md) para ver cómo el intervalo y el recuento de observaciones producen también el factor de anualización.
