# 🧩 Posiciones sin suficiente historial {: #holdings-without-enough-history }

Un episodio de 2008 no puede repetirse sobre un fondo lanzado en 2019: no hay rendimientos que aplicar. El análisis ni rellena el hueco con una suposición ni se detiene: **deja fuera la posición** y repite las demás.

Cada posición se juzga por sus propias cotizaciones, no por el calendario compartido. Solo participa si tiene precio en ambos extremos de la ventana, con un margen de siete días naturales del [umbral de obsolescencia](../data-quality/freshness.md#staleness-threshold): al inicio, una cotización en los siete días anteriores al comienzo de la ventana — o, para un historial que comienza dentro de la ventana, una primera cotización no más de siete días después del comienzo de la ventana; al final, una última cotización no más de siete días antes del final de la ventana. La prueba se ejecuta antes de preparar las series de rendimientos, y el orden importa. Las series de la repetición comparten un calendario (véase [Limitaciones](index.md#limitations)): una posición que empieza tarde, si se mantuviera dentro, movería el inicio de ese calendario y acortaría la repetición de todas las demás posiciones para ajustarla a la suya.

---

## 🏷️ Por qué se deja fuera una posición {: #why-a-holding-is-left-out }

Cada posición excluida lleva exactamente un motivo:

| Motivo | Lo que muestran las cotizaciones de la posición |
|---|---|
| Sin precios en el período | Ninguna cotización dentro de la ventana, y ninguna en los siete días anteriores a su comienzo. |
| Primera cotización después de que comenzó el período | Su historial comienza dentro de la ventana, más de siete días después del inicio. |
| Sin precio reciente cuando comenzó el período | Se cotizó antes de la ventana, pero no en los siete días anteriores a su comienzo — un hueco en un historial más antiguo, o un ritmo espaciado como un NAV mensual. |
| Sin precio reciente al final del período | Ningún precio en los últimos siete días de la ventana. Las cotizaciones se leen solo hasta el final de la ventana, así que un hueco y una retirada de cotización se ven igual allí y comparten este motivo. |
| Sin tipo de cambio a tu moneda | Ningún tipo de cambio de su moneda a la moneda en la que se expresa el análisis. |
| Excluida por ti | El lector la excluyó manualmente, cuando es posible — véase [Proxies](#proxies). |

---

## ⚖️ Qué ocupa su lugar {: #what-takes-its-place }

Lo que ocurre con una posición excluida depende de si la repetición tiene ponderaciones.

**En una cartera** — la pestaña Riesgo del panel o de la página de un bróker — la posición sale de la repetición, pero su ponderación no. La ponderación excluida se añade a la proporción en efectivo $c$, lo que significa que se repite **rindiendo exactamente cero** durante todo el episodio. Ese cero pertenece al total, no a la posición: la posición no obtiene un rendimiento propio, y los rendimientos por posición solo enumeran las posiciones que se repitieron — un cero entre ellos indicaría un rendimiento que nadie midió.

Vale la pena detenerse un momento en ese tratamiento, porque no es neutral. Excluir una posición no hace que la cartera sea más pequeña; hace que esa fracción de la cartera quede plana. En un episodio en el que todo cayó, una posición del 10% mantenida plana es una afirmación implícita de que habría sido lo mejor que poseías. Nadie hace esa afirmación a propósito — el motor la aplica por su cuenta —, y por eso el resultado nombra cada posición que dejó fuera, con su motivo y su proporción del valor.

**En una selección de activos sin ponderaciones** — la [pestaña Correlación](../../../../user/assets/correlation/index.md) de la página de Activos — no hay una proporción en efectivo que mantenga nada. El activo simplemente se omite: no obtiene ningún rendimiento, no un rendimiento de cero, y las cifras hablan de los activos que se repitieron. Una selección no tiene una composición que sumar, así que esos rendimientos por activo son toda la respuesta.

---

## 🔎 Qué muestra el resultado {: #what-the-result-shows }

En esas tres pestañas, la repetición dice qué dejó fuera antes de las cifras que reporta:

- una advertencia **por encima de todo lo demás** cuando se deja fuera más de la mitad del valor de la cartera, que indica la proporción que el resultado aún cubre: pasado ese punto, el total habla por una minoría de la cartera, con el resto mantenido plano junto a ella;
- en cuanto se deja fuera una posición, un cuadro **encima del total, cuando lo haya, y la tabla** enumeran las posiciones excluidas, **agrupadas por motivo**, cada una como una insignia con su icono y su nombre — en una cartera, también con su proporción del valor, bajo una línea que indica cuánto del valor cuenta como efectivo con rendimiento cero. El [período común](#the-common-period), cuando lo haya, se ofrece en el mismo cuadro;
- la tabla enumera solo las posiciones que se **repitieron**, de peor a mejor — al hacer clic en el título de una columna se ordena por esa columna —, cada una en una fila: su **Ponderación**; su **Rendimiento**, el suyo en el período; su **Contribución**, la ponderación multiplicada por ese rendimiento, de modo que las contribuciones sumen el total; su **Impacto**, la cantidad ganada o perdida; y su **Efecto**, una barra en una columna que puedes ampliar arrastrando el borde de su título. La barra muestra la contribución en una cartera y el rendimiento en una selección. Crece desde una línea cero en el centro de la columna — las pérdidas a la izquierda en rojo, las ganancias a la derecha en verde — sobre una escala compartida por todas las filas, y la mayor magnitud llega al borde. Una posición excluida [no tiene rendimiento propio](#what-takes-its-place), así que no obtiene fila, no una fila en cero;
- una columna sin nada que mostrar se deja fuera, no se rellena con guiones: una selección de activos no tiene ponderaciones, ni contribuciones, ni dinero, así que su tabla muestra solo el **Rendimiento** y el **Efecto**;
- cuando todas las posiciones quedan excluidas, no hay cifra: el resultado dice que **no hay nada que repetir** y enumera los motivos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="¿Y si…? en la pestaña Correlación tras Ejecutar repetición: el cuadro de activos excluidos, como insignias agrupadas por motivo, con el botón de período común, encima de la tabla de los activos de la repetición, con Rendimiento y Efecto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📆 El período común {: #the-common-period }

Cuando son los bordes de la ventana los que dejaron fuera posiciones — un inicio tardío, un hueco antes de la ventana, ningún precio reciente al final —, el análisis propone la parte de la ventana en la que también tienen precio. Esa parte comienza el día siguiente a la cotización inicial más tardía, dentro de la ventana, de una posición sin precio al inicio, de modo que esa cotización pasa a ser su precio inicial; termina en la cotización final más temprana de una posición sin precio reciente al final. Antes de ofrecerse, una segunda lectura de las cotizaciones sobre esa ventana más corta lo confirma: toda posición que recupere, y toda posición que la ventana ya cubría, debe tener precio en ambos extremos de esa ventana, o no se propone nada. Una posición excluida por no tener precios en la ventana, o por no tener tipo de cambio, nunca forma parte de él: ninguna ventana más corta la recuperaría.

En esas pestañas, la propuesta es un botón dentro del cuadro que enumera lo que se dejó fuera: muestra sus fechas y cuántas posiciones recupera, y con un clic se repite — también cuando no pudo repetirse nada en absoluto sobre la ventana original. Cuando la repetición se ejecutó sobre una de las crisis integradas — aún elegida en el menú, en las fechas propias de la crisis — y la propuesta es más corta, se marca como que cubre solo parte de la crisis. Esa es la contrapartida: recuperas las posiciones, pero repites un tramo más corto que el episodio, y lo que el mercado hiciera fuera de ese tramo ya no está en la respuesta. Elegir **Sin preajuste**, un rango rápido o una fecha propia deja de lado la crisis: la siguiente repetición es de un período, ya no de la crisis, y no lleva tal marca.

---

## 🎭 Proxies {: #proxies }

Un proxy permite que la serie de rendimientos de otro activo sustituya a una posición sin historial. La repetición lo admite, pero ninguna pantalla lo ofrece todavía: el backend acepta un proxy para una posición, o su exclusión, como parámetros de la solicitud, mientras que ninguna repetición de la aplicación envía ninguno de los dos. Una posición con proxy se repite con los rendimientos de su proxy en lugar de quedar fuera, y un proxy sin rendimientos utilizables en la ventana se rechaza como una elección no válida, nunca se descarta en silencio. Ninguna repetición de la aplicación, en las tres pestañas anteriores o en la pestaña **Riesgo y escenarios** de la página de detalle de un activo, ofrece un proxy ni una exclusión manual.

!!! warning "Un proxy es una elección, no un hecho"

    Sustituir una posición por un proxy cambia lo que significa el resultado. Ya no dice qué habría pasado con esa posición; dice qué habría pasado **si esa posición se hubiera comportado como su sustituto** durante ese episodio. Esa condición forma parte de la respuesta, no es una nota al pie — un índice amplio que actúe como proxy de una posición concentrada subestimará cómo se habría movido esa posición, y ninguna parte de la aritmética puede detectar la discrepancia. El resultado registra qué posiciones se repitieron con proxy.
