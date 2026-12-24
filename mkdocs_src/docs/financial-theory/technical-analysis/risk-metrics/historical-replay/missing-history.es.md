# 🧩 Posiciones sin historial suficiente {: #holdings-without-enough-history }

Un episodio de 2008 no puede reproducirse sobre un fondo lanzado en 2019: no hay rentabilidades que aplicar. El análisis
ni rellena el hueco con una suposición ni se detiene: **deja fuera la posición** y reproduce las demás.

Cada posición se juzga por sus propias cotizaciones, no por el calendario compartido. Solo participa si tiene precio en
ambos extremos de la ventana, con un margen de los siete días naturales del
[umbral de obsolescencia](../data-quality/freshness.md#staleness-threshold):

- **al inicio**, una cotización en los siete días anteriores al comienzo de la ventana — o, para un historial que empieza
  dentro de la ventana, una primera cotización como máximo siete días después del comienzo de la ventana;
- **al final**, una última cotización como máximo siete días antes de que termine la ventana.

La comprobación se ejecuta antes de preparar las series de rentabilidad, y el orden importa. Las series reproducidas
comparten un único calendario (véase [Limitaciones](index.md#limitations)): una posición que empieza tarde, si se
mantuviera, desplazaría el inicio de ese calendario y acortaría la reproducción de todas las demás posiciones para
ajustarla a la suya.

---

## 🏷️ Por qué se deja fuera una posición {: #why-a-holding-is-left-out }

Cada posición dejada fuera lleva exactamente un motivo:

| Motivo | Qué muestran las cotizaciones de la posición |
|---|---|
| Sin precios en el periodo | Ninguna cotización dentro de la ventana, y ninguna en los siete días anteriores a su comienzo. |
| Primera cotización posterior al inicio del periodo | Su historial comienza dentro de la ventana, más de siete días después del inicio. |
| Sin precio reciente al comenzar el periodo | Se cotizó antes de la ventana, pero no en los siete días anteriores a su comienzo: un hueco en un historial más antiguo, o un ritmo disperso como un NAV mensual. |
| Sin precio reciente al final del periodo | Ningún precio en los últimos siete días de la ventana. Las cotizaciones se leen solo hasta el final de la ventana, así que un hueco y una exclusión de cotización se ven iguales allí y comparten este motivo. |
| Sin tipo de cambio a su moneda | Ningún tipo de cambio desde su divisa a la moneda en la que se expresa el análisis. |
| Precio a cero en el periodo | Una cotización dentro de la ventana, o aquella de la que parte, es cero: a partir de ella no se puede calcular un rendimiento. |
| Excluida por usted | El lector la dejó fuera a mano, cuando es posible — véase [Proxies](#proxies). |

---

## ⚖️ Qué ocupa su lugar {: #what-takes-its-place }

Lo que ocurre con una posición dejada fuera depende de si la reproducción tiene pesos.

**En una cartera** — la pestaña Riesgo del panel o de la página de un bróker — la posición sale de la reproducción, pero su
peso no. El peso excluido se suma a la proporción de efectivo $c$: se reproduce como si **ganara exactamente cero**
durante todo el episodio.

Ese cero pertenece al total, no a la posición. La posición no obtiene una rentabilidad propia, y las rentabilidades por
posición solo incluyen las posiciones que se reprodujeron: un cero entre ellas afirmaría una rentabilidad que nadie midió.

!!! warning "Una posición dejada fuera se mantiene plana"

    Dejar fuera una posición no hace más pequeña la cartera; hace que esa fracción de la cartera quede plana. En un
    episodio en el que todo cayó, una posición del 10 % mantenida plana es una afirmación implícita de que habría sido
    lo mejor que tenía.

    El motor lo aplica por su cuenta, y por eso el resultado nombra cada posición que dejó fuera, con su motivo y su
    parte del valor.

**En una selección de activos sin pesos** — la [pestaña Correlación](../../../../user/assets/correlation/index.md) de la
página de Activos — no hay proporción de efectivo que mantenga nada.

El activo simplemente se omite: no obtiene rentabilidad alguna, no una rentabilidad de cero. Una selección no tiene
composición que sumar, así que las rentabilidades por activo de los activos reproducidos son toda la respuesta.

---

## 🔎 Qué muestra el resultado {: #what-the-result-shows }

En esas tres pestañas, la reproducción indica qué dejó fuera antes de las cifras que presenta.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="¿Y si…? en la pestaña Correlación tras Ejecutar reproducción: el recuadro de activos dejados fuera, como insignias agrupadas por motivo, con el botón del periodo común, encima de la tabla de los activos reproducidos, con Rentabilidad y Efecto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Más de la mitad del valor de la cartera dejado fuera**: una advertencia por encima de todo lo demás indica la parte
  que el resultado sigue cubriendo. Más allá de ese punto, el total representa a una minoría de la cartera, con el resto
  mantenido plano a su lado.
- **Al menos una posición dejada fuera**: un recuadro encima del total y de la tabla las lista, agrupadas por motivo. En
  una cartera, cada una lleva su parte del valor, bajo una línea que indica cuánto del valor cuenta como efectivo con
  rentabilidad cero. El [periodo común](#the-common-period), cuando existe, se ofrece en ese mismo recuadro.
- **Todas las posiciones dejadas fuera**: ninguna cifra. El resultado indica que no hay **nada que reproducir** y
  enumera los motivos.

La tabla solo lista las posiciones que se **reprodujeron**, de peor a mejor; al hacer clic en el título de una columna se
ordena por esa columna.

| Columna | Qué contiene |
|---|---|
| **Peso** | Su peso en la composición de hoy (solo cartera) |
| **Rentabilidad** | Su propia rentabilidad a lo largo del periodo |
| **Contribución** | El peso multiplicado por esa rentabilidad: las contribuciones suman el total (solo cartera) |
| **Impacto** | La cantidad ganada o perdida (solo cartera) |
| **Efecto** | Una barra desde una línea cero en el centro — pérdidas a la izquierda en rojo, ganancias a la derecha en verde — sobre una escala compartida por todas las filas, con la mayor magnitud llegando al borde: la contribución en una cartera, la rentabilidad en una selección. Arrastre el borde de su título para ensancharla |

Una columna sin nada que mostrar se omite, no se rellena con guiones: una selección de activos no tiene pesos,
contribuciones ni dinero, así que su tabla muestra solo **Rentabilidad** y **Efecto**. Una posición dejada fuera
[no tiene rentabilidad propia](#what-takes-its-place), así que no recibe fila alguna, ni una fila a cero.

---

## 📆 El periodo común {: #the-common-period }

Cuando lo que dejó fuera a las posiciones son los extremos de la ventana — un inicio tardío, un hueco antes de la
ventana, ningún precio reciente al final — el análisis propone la parte de la ventana en la que también tienen precio:

- **comienza** el día siguiente a la primera cotización de fecha más tardía, dentro de la ventana, correspondiente a una
  posición sin precio al inicio, de modo que esa cotización pasa a ser su precio de partida;
- **termina** en la cotización final más temprana de una posición sin precio reciente al final.

Antes de ofrecerlo, una segunda lectura de las cotizaciones en esa ventana más corta lo confirma: toda posición que
recupera, y toda posición que la ventana ya cubría, debe tener precio en ambos extremos de dicha ventana, o no se propone
nada.

Una posición dejada fuera por no tener precios en la ventana, o por no tener tipo de cambio, nunca forma parte de él:
ninguna ventana más corta la recuperaría.

!!! example "Un préstamo cotizado por primera vez en enero"

    Usted reproduce del 9 de noviembre de 2025 al 9 de noviembre de 2026, y la primera cotización de un préstamo es el
    8 de enero de 2026. La propuesta es *Reproducir del 9 de enero de 2026 al 9 de noviembre de 2026*: la primera
    cotización del préstamo pasa a ser su precio de partida, y vuelve a entrar.

En esas pestañas, la propuesta es un botón dentro del recuadro de lo que se dejó fuera: muestra sus fechas y cuántas
posiciones recupera, y con un clic se reproduce — también cuando no se pudo reproducir nada en absoluto en la ventana
original.

!!! info "Un periodo común dentro de una crisis integrada"

    Cuando la reproducción se ejecutó sobre una de las crisis integradas y la propuesta es más corta, se señala que
    cubre solo parte de la crisis. Recupera las posiciones, pero todo lo que el mercado hizo fuera de ese tramo queda
    fuera de la respuesta.

    Elegir **Sin preajuste**, un rango rápido o una fecha propia deja de lado la crisis: la siguiente reproducción es de
    un periodo y no lleva tal marca.

---

## 🎭 Proxies {: #proxies }

Un proxy permite que la serie de rentabilidad de otro activo sustituya a una posición que carece de historial. El backend
acepta un proxy para una posición, o su exclusión, como parámetros de la petición; ninguna reproducción de la aplicación
envía ninguno de los dos, ni en las tres pestañas anteriores ni en la pestaña **Riesgo y escenarios** de la página de
detalle de un activo.

Una posición con proxy se reproduce con las rentabilidades de su proxy en lugar de quedar fuera. Un proxy sin
rentabilidades utilizables en la ventana se rechaza como opción no válida, nunca se descarta en silencio.

!!! warning "Un proxy es una elección, no un hecho"

    Un resultado con proxy ya no dice qué le habría pasado a esa posición; dice qué habría pasado **si esa posición se
    hubiera comportado como su sustituto** a lo largo de ese episodio.

    Esa condición forma parte de la respuesta: un índice amplio que actúe como proxy de una posición concentrada
    subestimará cómo se habría movido esa posición, y ninguna parte de la aritmética puede detectar la discrepancia. El
    resultado registra qué posiciones se trataron con proxy.
