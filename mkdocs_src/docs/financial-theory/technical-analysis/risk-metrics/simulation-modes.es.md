# 🎲 Modos de simulación

La simulación proyecta una cartera hacia el futuro generando un gran número de futuros posibles y leyendo la distribución de dónde llegan. Es el único lugar de esta sección donde **nada de lo que aparece en la salida ocurrió**: cada trayectoria se fabrica, y la forma en que se fabrica decide lo que los resultados pueden contener y lo que no.

Hay cinco formas de fabricarlos. El resultado nombra el que utilizó, con su configuración, en un bloque breve —*Lo que supuso esta simulación*—, pero no lo que implica esa configuración. Esta página lo expone.

---

## 🧭 Los cinco modos {: #the-five-modes }

En la pestaña **Riesgo** del panel y de la página de un bróker, la simulación es la tercera herramienta de **¿Y si…?**, después de la repetición histórica y el choque hipotético. Ofrece cinco modos, cada uno con su supuesto escrito bajo su nombre:

| Modo | Cómo se generan las trayectorias | Supuesto añadido al historial |
|---|---|---|
| **Historial remezclado** — *Recomendado*, el predeterminado | [Bootstrap de bloques conjuntos](#block-bootstrap) | Ninguno: sus propias rentabilidades, remezcladas en bloques |
| **Mercado tranquilo** | Bootstrap de bloques conjuntos con un [régimen](#prescribed-regimes) | Oscilaciones reducidas un 30% durante todo el horizonte |
| **Crisis prolongada** | Bootstrap de bloques conjuntos con un régimen | Oscilaciones ×2,5 y un nivel que cae un 20% al año, durante 14 meses |
| **Shock y recuperación** | Bootstrap de bloques conjuntos con un régimen | Una caída del 35% durante los dos primeros meses y, después, el historial tal como era |
| **Curva normal (MBG)** — *Avanzado* | [Movimiento browniano geométrico](#the-process) | Rentabilidades gaussianas con deriva, volatilidad y correlación constantes |

Las cuatro primeras extraen rentabilidades reales de la [ventana propia](#why-beta) de la simulación y solo difieren en el régimen que declaran sobre ellas; la última extrae de un modelo ajustado a esa ventana. Un régimen no puede combinarse con la curva normal, y la lista no ofrece tal pareja.

Junto al modo, el paso solicita un **Horizonte (días)** —365 de forma predeterminada, como máximo 3 650; escriba un número de días, o años, meses y días (`2y3m5d`: 2 años, 3 meses y 5 días), donde un año cuenta 365 días y un mes 30, de modo que `2y3m5d` son 825 días; el campo muestra los días resultantes— y un número de **Trayectorias de simulación** —8 192 de forma predeterminada, de 256 a 100 000, ejecutadas tal como se solicitan salvo que la solicitud supere los [presupuestos de tamaño](#limits), en cuyo caso el recuento baja a la mayor potencia de dos que encaje— y, solo para la curva normal, una **Estrategia de muestreo**. Una **Semilla aleatoria** fija las extracciones —cuasi-Monte Carlo no necesita ninguna— para que las mismas entradas den siempre el mismo resultado. **Simular** lo ejecuta. La respuesta ofrece la **Rentabilidad media terminal**, la **Probabilidad de pérdida** —la proporción de trayectorias que terminan por debajo de su punto de partida— y el rango del percentil 5 al 95 en el último día, sobre un cono que dibuja los percentiles 5, 50 y 95 día a día.

La pestaña **Riesgo y escenarios** de la página de detalle de un activo muestra, para ese único activo, el mismo panel que en el panel: su paso **¿Y si…?** ofrece los mismos cinco modos, con *Historial remezclado* como predeterminado. La **Estrategia de muestreo** aparece allí, como en el panel, solo para la curva normal.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="El cuadro de simulación ¿Y si…? del panel: la advertencia del modelo, los cinco modos con Historial remezclado recomendado, horizonte, trayectorias y semilla, y tras Simular las cifras terminales, el cono y Lo que supuso esta simulación" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧪 Cuánta historia lee la simulación {: #why-beta }

La simulación no lee el periodo elegido en la página. Como la [repetición histórica](historical-replay.md), prepara una ventana propia: de forma predeterminada, toda la historia que comparten las posiciones, desde el día siguiente al primer precio más reciente entre ellas —el primer día en que todas las posiciones tienen un precio detrás— hasta hoy. Cambiar el periodo de la página deja esa ventana sin cambios. El paso tiene su propia opción, **Días extraídos de**: *Toda la historia común* (la opción predeterminada) o *Un periodo que elijo*, con un selector de fechas. Un periodo elegido reduce la ventana a ese periodo dentro de la historia común; un inicio anterior a la historia común se desplaza a ella, con una advertencia, y un periodo que termina antes de que empiece la historia común o que empieza después de que termine se rechaza. Qué posiciones participan se decide todavía sobre toda la historia disponible, y el cono sigue comenzando donde termina la historia disponible, no donde lo hace el periodo elegido. Su inicio tampoco se adelanta más de lo que permite el presupuesto de precios de una preparación, 1 000 000 de días de precios entre todas las posiciones: unos 27 años de días naturales con 100 posiciones, más con menos.

Cuánto de esa ventana usa cada modo depende de lo que lleva al cálculo:

- **Los modos de historial remezclado** —el bootstrap y sus regímenes— llevan el historial en sí y conservan sus observaciones **más recientes** que encajan: como máximo 5 000, y como máximo 250 000 dividido por el número de posiciones. El primer límite gobierna hasta 50 posiciones; el segundo, por encima de ellas, desciende hasta 2 500 observaciones, unos diez años de días bursátiles, con 100 posiciones. Una historia más larga nunca se rechaza: se dejan fuera sus observaciones más antiguas.
- **La curva normal** solo lleva sus estimaciones —deriva, volatilidad, correlación— y las ajusta sobre toda la ventana.

En el paso **¿Y si…?**, el resultado indica la historia en la que se basa: *Estimado sobre … de historia, de … a … (… observaciones), sea cual sea el periodo elegido arriba.* Cuando se dejaron fuera observaciones más antiguas, añade: *Existe una historia común más larga: estas son sus … observaciones más recientes, tantas como puede soportar el cálculo.* Cuando se eligió un periodo, el resultado añade *(periodo elegido)*. El cono comienza donde termina esa historia. En la parte superior del paso de simulación, una advertencia sigue ahí de forma permanente, porque un modelo sigue siendo un modelo: *Este es el único peldaño que es un modelo en lugar de una medición. Léalo como un rango de posibilidades, no como una previsión.*

Lo que sigue actuando es la relación entre el horizonte $H$, contado en pasos, y las $n$ observaciones que lee la simulación. Una trayectoria remuestreada de $H$ pasos reutiliza cada observación $H/n$ veces en promedio: a partir de una cuarta parte de la historia, un horizonte de un año es esa cuarta parte, remezclada y repetida unas cuatro veces, y lo que hiciera esa cuarta parte —una subida, un periodo de calma, un descenso— se convierte en el año. La curva normal no escapa a ello, porque su deriva y su volatilidad son las de la ventana, arrastradas sin cambios por largo que sea el horizonte. La historia compartida es corta cuando lo es una posición: una posición cotizada recientemente la acortaría para todas ellas (véase [Calidad de datos](data-quality.md#alignment-what-missing-data-actually-costs)). Así que una posición cuya propia historia —desde su primer precio, o desde su primer tipo de cambio a la divisa de la página cuando este llega más tarde— es más corta que el horizonte queda fuera de la simulación: su ponderación cuenta como efectivo que no renta nada, y el resultado la nombra, junto con su historia y el horizonte; un horizonte más corto la devuelve. Cuando ninguna posición alcanza el horizonte, participan todas, y la historia compartida solo crece con el tiempo. Cuando esa historia, contada en días naturales hasta hoy, es más corta que el horizonte, una línea ámbar lo indica —*La simulación proyecta … días a partir de … días de historia: la banda solo es tan ancha como esa historia.*— sin rechazar la simulación y sin marcar el resultado como parcial. La [incertidumbre de la deriva](#the-drift-is-an-estimate), mostrada junto a cada resultado, es esa relación en acción.

---

## 🔁 Historial remezclado: el bootstrap de bloques conjuntos {: #block-bootstrap }

El modo predeterminado no estima nada. Toma las rentabilidades simples de las posiciones sobre las observaciones más recientes de la [ventana propia](#why-beta) de la simulación que encajan, alineadas en un calendario común —una fila por fecha de observación, una columna por posición—, las convierte en rentabilidades logarítmicas $x_{s,i} = \ln(1 + r_{s,i})$ y construye cada futuro a partir de **bloques** de filas consecutivas de esa matriz.

Con $n$ observaciones en la ventana y bloques de $b$ observaciones, una trayectoria de $H$ pasos se ensambla a partir de $\lceil H/b \rceil$ bloques. Cada bloque comienza en una fila extraída uniformemente al azar entre las $n$ y toma las $b$ filas desde allí, dando la vuelta de la última fila a la primera; los bloques se colocan uno tras otro y se cortan en $H$ pasos. La posición $i$ crece a lo largo de la trayectoria según la suma compuesta de sus rentabilidades logarítmicas extraídas, y la cartera es la composición de hoy mantenida sin reequilibrar, con su proporción en efectivo $c$ sin rentar nada:

$$
G_i(s) = \exp\Big(\sum_{u=1}^{s} x_{u,i}\Big), \qquad R(s) = c + \sum_i w_i \, G_i(s) - 1
$$

donde $w_i$ son las ponderaciones de hoy y $R(s)$ es la rentabilidad de la cartera tras $s$ pasos. De la construcción se derivan tres propiedades:

- **Se extraen filas completas.** La rentabilidad de una posición en una fecha viaja con la rentabilidad de todas las demás posiciones en la misma fecha, de modo que su comovimiento se conserva por construcción: no se estima, invierte ni comprueba ninguna covarianza, y ninguna puede fallar.
- **Las rentabilidades consecutivas permanecen juntas dentro de un bloque.** La dependencia de corto alcance —una semana turbulenta, una racha de días tranquilos— sobrevive dentro de cada bloque y solo se rompe en las uniones.
- **Sin régimen, cada paso ocurrió.** Las colas son las de la propia ventana, no las de una curva de campana: un solo paso no puede moverse más que el mayor movimiento registrado en la ventana, y una trayectoria no contiene nada que la ventana no contuviera.

### 📏 Días naturales y pasos {: #calendar-days-and-steps }

El horizonte se expresa en días naturales, pero la historia es una secuencia de observaciones: una serie cotizada en días bursátiles contiene unas 252 observaciones al año, no 365. Por tanto, un horizonte de $D$ días naturales se convierte a la frecuencia observada $f$ de la ventana, el número de observaciones que contiene al año (véase [Anualización observada](observed-annualization.md)):

$$
H = \max\Big(1,\ \operatorname{round}\Big(\frac{D \, f}{365}\Big)\Big)
$$

Los $H$ pasos se simulan y luego se leen de vuelta un punto por día natural: el día $d$ muestra el paso $\lfloor d \, H / D \rfloor$, de modo que un día que cae entre dos pasos repite el anterior —sin cotización, sin movimiento—.

### 🧱 La longitud del bloque {: #block-length }

A menos que se solicite una longitud de bloque, esta sigue la regla empírica del bloque móvil, proporcional a la raíz cúbica de la muestra:

$$
b = \min\big(n,\ \max(2,\ \operatorname{round}(n^{1/3}))\big)
$$

Eso da 6 observaciones para un año de días bursátiles y 9 para tres años: lo bastante largo para conservar el agrupamiento de la volatilidad a lo largo de unos pocos días consecutivos, y lo bastante corto para dejar muchos bloques distintos de los que extraer. El resultado indica la longitud utilizada, convertida de nuevo en días naturales, como *Longitud del bloque*.

El análisis también acepta una longitud solicitada, `block_length_days`, de 1 a 5 000 días naturales, convertida en observaciones con la misma frecuencia $f$. El paso **¿Y si…?** no la ofrece y siempre usa la regla anterior, así que solo una solicitud enviada directamente al análisis puede fijarla, y solo una solicitud así puede encontrarse con el rechazo descrito en [Límites](#limits).

---

## 🌦️ Regímenes prescritos {: #prescribed-regimes }

*Mercado tranquilo*, *Crisis prolongada* y *Shock y recuperación* remuestrean exactamente como arriba y después transforman cada rentabilidad logarítmica extraída durante el intervalo del régimen:

$$
\tilde{x}_{s,i} = \bar{x}_i + k_s \, (x_{s,i} - \bar{x}_i) + \delta_s
$$

donde $\bar{x}_i$ es la rentabilidad logarítmica media de la posición $i$ sobre la ventana, $k_s$ escala las oscilaciones en torno a ella y $\delta_s$ desplaza su nivel. Fuera del intervalo, $k_s = 1$ y $\delta_s = 0$: el historial se extrae tal como era.

| Modo | Intervalo | $k_s$ | $\delta_s$, por paso |
|---|---|---|---|
| Mercado tranquilo | todo el horizonte | $0.7$ | $0$ |
| Crisis prolongada | los primeros 426 días naturales (14 meses) | $2.5$ | $\ln(0.8)/f$ |
| Shock y recuperación | los primeros 61 días naturales (2 meses) | $1$ | $\ln(0.65)/m$ |

donde $f$ es la frecuencia observada de la ventana y $m$ el número de pasos que cubre el choque. A lo largo de un año de pasos, el desplazamiento de la crisis se compone hasta un factor de $0.8$ —un nivel un 20% inferior cada año al que daría el historial por sí solo— sobre unas oscilaciones dos veces y media más amplias. El choque se compone hasta $0.65$, una caída del 35% sobre el historial, a lo largo de su intervalo, y siempre en su totalidad: en un horizonte más corto que dos meses, toda la caída queda dentro del horizonte. Los intervalos se convierten en pasos del mismo modo que el horizonte.

Un régimen es **declarado, nunca estimado**: estos números son la hipótesis, escrita, no algo medido a partir de sus datos. Cada paso aplica el mismo $k_s$ y el mismo $\delta_s$ a cada posición, lo que deja las correlaciones entre ellas como las del historial.

Cuando el horizonte es más corto que el intervalo de un régimen, el régimen cubre solo el horizonte y el resultado lo indica; para una crisis sobre un horizonte de un año: *Declarado para 426 días, aplicado durante 365: el cono responde a la pregunta más corta.*

---

## 📈 La curva normal: movimiento browniano geométrico {: #the-process }

En el modo *Curva normal (MBG)*, cada trayectoria procede de un **movimiento browniano geométrico**. Para un único activo, el valor $S_t$ evoluciona como

$$
dS_t = \mu S_t \, dt + \sigma S_t \, dW_t
$$

donde $\mu$ es la deriva, $\sigma$ la volatilidad y $W_t$ un movimiento browniano, que es por donde entra la aleatoriedad. Cada activo simulado parte de 1,0, de modo que su trayectoria es un factor de crecimiento y no un precio, y avanza un día a la vez hasta alcanzar el horizonte.

Los activos no se simulan por separado y se suman después. Se ensamblan en un único proceso cuyos choques están ligados por **una única matriz de correlación**, de modo que un movimiento en un activo llega acompañado de los movimientos que implica su comovimiento medido.

Integrar la ecuación da la trayectoria en forma cerrada:

$$
S_t = S_0 \exp\left(\left(\mu - \frac{\sigma^{2}}{2}\right) t + \sigma W_t\right)
$$

Dos propiedades de este modelo hacen la mayor parte del trabajo, y ambas son restricciones:

- **$\mu$ y $\sigma$ son constantes.** Cada una toma un valor y lo mantiene durante todo el horizonte, y lo mismo hace cada entrada de la matriz de correlación. Nada en la simulación cambia su propia volatilidad, ni sus propias correlaciones, mientras se ejecuta.
- **La aleatoriedad entra solo a través de $W_t$**, de modo que, sobre cualquier intervalo, la rentabilidad logarítmica se distribuye normalmente. La forma de las rentabilidades simuladas queda fijada antes de extraer la primera trayectoria, y esa forma es la curva de campana.

La segunda propiedad es la que hay que llevar a todo lo que sigue: la distribución normal tiene **colas más finas** que las rentabilidades que producen realmente los mercados, y las colas son aquello para lo que se lee una simulación de riesgo.

---

## 🎲 Dos formas de generar el mismo modelo {: #sampling-strategies }

La **Estrategia de muestreo** que se ofrece con la curva normal —y solo con ella— está entre **Monte Carlo** y **cuasi-Monte Carlo**. Es una elección sobre cómo se producen los números aleatorios, y sobre nada más. El bootstrap no tiene tal elección: siempre extrae los inicios de sus bloques de un generador pseudoaleatorio con semilla.

!!! warning "Dos entradas no son dos modelos"

    Un menú con dos elementos invita a leer que hay dos modelos disponibles y que uno de ellos podría convenir más que el otro a una cartera. No hay dos. Ambas entradas ponen en marcha el mismo movimiento browniano geométrico, con la misma deriva, la misma volatilidad y la misma matriz de correlación, y ambas extraen números **gaussianos** para hacerlo.

    Cuasi-Monte Carlo compra **convergencia**, no realismo. Su secuencia de baja discrepancia cubre el espacio muestral de forma más uniforme que las extracciones pseudoaleatorias, por lo que la estimación se estabiliza con menos trayectorias. No simula un mercado distinto y no repara ninguna de las suposiciones de esta página.

Lo que sí difiere es lo que cada una necesita para ser reproducible y lo que cada una exige al número de trayectorias:

| | Monte Carlo | Cuasi-Monte Carlo |
|---|---|---|
| Números extraídos de | un generador pseudoaleatorio | una secuencia de baja discrepancia de Sobol |
| Reproducido por | una semilla aleatoria | un índice de inicio en la secuencia |
| Número de trayectorias | sin requisito adicional | debe ser una **potencia de dos** |
| Límite adicional | — | posiciones × días de horizonte como máximo 21 201 — véase [Límites](#limits) |

Ambas son totalmente reproducibles: la misma semilla, o el mismo índice de inicio, regenera las mismas trayectorias. Ninguna acepta el parámetro de la otra: una semilla y un índice de inicio de Sobol son mutuamente excluyentes. La interfaz no ofrece índice de inicio: el paso de simulación entra siempre en la secuencia en 0, tanto en el panel como en la página del activo. Solo la API acepta otro.

---

## 📐 De dónde vienen los parámetros {: #parameters }

En la curva normal, el modelo lo proporciona la medición, no la elección. Las rentabilidades de la [ventana completa](#why-beta) de la simulación se convierten en rentabilidades logarítmicas y, a partir de ellas:

- la **covarianza** es la covarianza muestral, simetrizada y escalada a términos anuales. Todas las observaciones de la ventana tienen la misma ponderación: una rentabilidad del primer día cuenta exactamente lo mismo que una del último;
- las **volatilidades** son las raíces cuadradas de su diagonal, y la **matriz de correlación** es lo que queda una vez dividida esa escala;
- el escalado a términos anuales usa el factor medido del intervalo observado que se describe en [Anualización observada](observed-annualization.md), no una convención fija.

La deriva es el único parámetro que no es simplemente el promedio medido:

$$
\mu = \bar{r}_{\log} \cdot f + \frac{\sigma^{2}}{2}
$$

donde $\bar{r}_{\log}$ es la rentabilidad logarítmica media por observación, $f$ el factor de anualización y $\sigma^{2}$ la varianza anual. El término de media varianza es la corrección de convexidad de Itô. El parámetro de deriva del proceso es una tasa de crecimiento *simple* esperada, mientras que lo medido es una rentabilidad *logarítmica* media, y ambas difieren exactamente en la mitad de la varianza; volver a añadirla es lo que hace que el crecimiento logarítmico esperado de las trayectorias simuladas sea igual a la rentabilidad logarítmica media de la ventana. Sin ella, las trayectorias crecerían más despacio que los datos de los que proceden.

El efectivo se trata de forma distinta a las posiciones, en todos los modos. Entra en la trayectoria de la cartera con su ponderación y permanece allí: el componente de efectivo **renta exactamente cero** durante todo el horizonte y no aporta variación propia.

---

## 🧮 La deriva es una estimación {: #the-drift-is-an-estimate }

Sea cual sea el modo, el centro del cono descansa sobre el crecimiento medio de la ventana —el bootstrap extrae cada fila con la misma probabilidad, la curva normal fija su deriva a partir de la misma media—, y esa media es una estimación muestral, con su propio error estándar. El cono no contiene ese error: es la dispersión de las trayectorias *dada* la deriva. Así que, junto al resultado, una línea indica cuánto mueve a la mediana solo ese error.

Con $\hat{\sigma}$ la desviación estándar de la rentabilidad logarítmica de la cartera por observación sobre las $n$ observaciones que lee la simulación —el efectivo contado con su ponderación, sin rentar nada— y $H$ el horizonte en pasos, el factor del 95% es

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

y a la mediana $M$ del último día se le asigna el rango $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$: *La deriva procede de … observaciones: solo eso sitúa esta mediana entre … y ….* Cuando $\varphi$ supera la dispersión del propio cono, $(1 + P_{95})/(1 + P_{5})$, la línea se convierte en un aviso ámbar: la incertidumbre sobre la deriva sola es entonces más ancha que la banda que dibujó la simulación.

El exponente crece con $H$ y solo se reduce con $\sqrt{n}$: duplicar el horizonte lo duplica, mientras que reducirlo a la mitad exige cuatro veces más historia. Esa es la [relación entre horizonte e historia](#why-beta), escrita como un número.

---

## 🚧 Límites {: #limits }

Una simulación se rechaza, en lugar de ejecutarse mal, en los casos siguientes. El rechazo es en sí mismo el resultado —la simulación vuelve como no disponible— y el banner de **¿Y si…?** indica por qué:

| Rechazo | Cuándo | En pantalla | Qué cambiar |
|---|---|---|---|
| Historia insuficiente | Menos de 30 observaciones en la ventana de la simulación | *Historia insuficiente para este cálculo.* | Ninguna configuración: la historia compartida crece con el tiempo, o se puede simular un bróker sin la posición cotizada recientemente desde su propia página |
| Bloque más largo que la historia | La longitud de bloque solicitada abarca más observaciones de las que lee la simulación | *Parámetros de cálculo no válidos.* | Un bloque más corto |
| Número de trayectorias | Cuasi-Monte Carlo con un número de trayectorias que no es una potencia de dos | *Parámetros de cálculo no válidos.* | Una potencia de dos: 4 096, 8 192, 16 384… |
| Demasiado grande incluso con 1 024 trayectorias | Cualquier modo, cuando una solicitud por encima de los presupuestos seguiría superando uno con 1 024 trayectorias; en la práctica, 1 024 × días de horizonte × posiciones por encima de 200 000 000 | *Esta simulación es demasiado grande para ejecutarla, incluso después de reducir las trayectorias de simulación a 1 024. Use un horizonte más corto.* | Un horizonte más corto (una solicitud de menos de 1 024 trayectorias que encaje tal como se pide se ejecuta tal como se pide) |
| Secuencia demasiado grande | Curva normal con cuasi-Monte Carlo, cuando posiciones × días de horizonte supera 21 201 | *Esta simulación de cuasi-Monte Carlo es demasiado grande para ejecutarla. Acorte el horizonte o elija el muestreo de Monte Carlo.* | Un horizonte más corto, o muestreo de Monte Carlo |
| Demasiadas posiciones | Cualquier modo, cuando participan más de 100 posiciones | *Una simulación puede incluir como máximo 100 posiciones, y esta cartera tiene más. Simule un bróker con menos posiciones.* | Ninguna configuración: un bróker con menos posiciones, simulado desde su propia página |

Todo límite de tamaño responde con `resource_limit` —demasiado grande para ejecutarla, lo que no es ni un fallo ni un defecto en los parámetros—. Sus detalles indican el límite encontrado, el valor alcanzado y el techo, y un `remedy` indica lo que hace que la solicitud vuelva a estar dentro de los límites. El `remedy` elige la frase que aparece en pantalla, de modo que cada una dice qué cambiar; un rechazo por tamaño que no nombra ningún `remedy`, o uno para el que el banner no tiene frase, se muestra con el mensaje general *Este cálculo es demasiado grande para ejecutarlo.* El rechazo por longitud de bloque es, en cambio, un rechazo de una configuración, y su código lo indica: parámetros no válidos en lugar de historia insuficiente. Indica la longitud solicitada, las observaciones que abarca y las observaciones que lee la simulación: el `remedy` es un bloque más corto, ya que no hay más historia disponible. El rechazo de Sobol indica el número de dimensiones de secuencia que necesita —una por posición y por día del horizonte— y el límite. Con el horizonte predeterminado de 365 días, el límite admite 58 posiciones; con el más largo, 3 650 días, queda entre cinco y seis: cinco posiciones necesitan 18 250 dimensiones y seis necesitan 21 900. El número de trayectorias no interviene, y el muestreo de Monte Carlo no tiene ese límite.

Dos presupuestos de trayectorias limitan toda simulación: trayectorias × (días de horizonte + 1) como máximo 20 000 000, y trayectorias × días de horizonte × posiciones como máximo 200 000 000. Una solicitud dentro de ambos se ejecuta tal como se pide. Por encima de ellos, la simulación no se rechaza: el número de trayectorias baja a la mayor potencia de dos que encaje, nunca por debajo de 1 024, y en el paso **¿Y si…?** el resultado lo indica —*… trayectorias en lugar de …: tantas como encajan en el cálculo para esta cartera y este horizonte.*—. Con los 365 días y 8 192 trayectorias predeterminados, 66 posiciones ejecutan 8 192 trayectorias y 67 ejecutan 4 096: 8 192 × 365 × 67 = 200 335 360. Con las 8 192 trayectorias predeterminadas, cualquier horizonte superior a 2 440 días supera el primer presupuesto —con el más largo, 3 650 días, 8 192 × 3 651 = 29 908 992— y baja a 4 096 trayectorias, 14 954 496, o menos cuando el segundo presupuesto también limita: con 3 650 días, 4 096 trayectorias encajan hasta 13 posiciones (4 096 × 3 650 × 13 = 194 355 200). Solo cuando ni siquiera 1 024 trayectorias encajan se rechaza la simulación y, como 1 024 trayectorias se mantienen dentro del primer presupuesto en todos los horizontes ofrecidos, eso ocurre solo por el segundo: con 100 posiciones, 1 024 trayectorias encajan hasta 1 953 días (1 024 × 1 953 × 100 = 199 987 200), y un horizonte más largo se rechaza. Por encima de 100 posiciones no hay configuración que ayude: el alcance se rechaza antes de remuestrear o estimar nada, sea cual sea la configuración, y lo que queda es simular un único bróker con menos posiciones. En todos los recuentos, las posiciones son las que lee la simulación, por lo que una posición [excluida](data-quality.md#exclusions) no cuenta en ninguno de ellos. Una solicitud que supera varios límites se encuentra con ellos de uno en uno: cada rechazo nombra uno y el siguiente aparece una vez resuelto.

---

## 💡 Interpretación {: #interpretation }

Lea el resultado como lo que implica el modo, nunca como lo que se espera que ocurra:

- **Nada de ello es evidencia.** Una trayectoria remuestreada remezcla lo que contenía la ventana; una trayectoria de modelo es una consecuencia de la deriva, la volatilidad y las correlaciones introducidas. Ninguna aporta información que la ventana no contuviera ya, y un régimen solo añade la hipótesis que declara.
- **Más trayectorias reducen el error de muestreo, no el error de modelo.** Aumentar el número de trayectorias hace que el resultado converja, hacia la respuesta que da *este modo*. Ningún número de trayectorias añade una caída que la ventana no contuviera, engrosa una cola gaussiana ni hace que se mueva una correlación fija.
- **El centro de la distribución es una extrapolación.** Es el crecimiento medio de la ventana arrastrado sin cambios, desplazado, bajo una crisis o un choque, en la cuantía que declara el régimen. Una ventana que subió produce futuros que suben, mientras dure el horizonte, y la precisión con que se conoce esa media es la [incertidumbre de la deriva](#the-drift-is-an-estimate).
- **La dispersión es tan amplia como lo fue la ventana, y no más**, salvo por el factor que declara un régimen. Un periodo de estimación tranquilo proporciona oscilaciones tranquilas y un comovimiento cómodo, y la simulación produce entonces un futuro tranquilo con toda buena fe.

Las cifras que leen lo que realmente ocurrió —[Valor en riesgo](value-at-risk.md), [Peor realización](worst-realization.md), [Caída máxima](max-drawdown.md)— están al menos acotadas por una historia que ocurrió. Una simulación solo está acotada por sus propias suposiciones. La curva normal puede mostrar una pérdida peor que cualquier cosa registrada, cuya forma es la del modelo y no la del mercado; una trayectoria remuestreada larga puede encadenar bloques malos hasta formar una caída que el mercado nunca entregó de una sola vez.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "La ventana es la única fuente"

    Todos los modos leen una sola ventana —la [propia](#why-beta) de la simulación, toda la historia que comparten las posiciones o el periodo elegido dentro de ella, no el periodo de la página: el bootstrap reutiliza sus filas más recientes que encajan, la curva normal ajusta sus medias y ambos ponderan por igual todas las observaciones, sin dar más peso a las recientes. Una ventana sin una caída no contiene ninguna que extraer, y una ventana que subió se proyecta hacia delante subiendo, por largo que sea el horizonte. La ventana con la que se calculó cada resultado se publica con él, con sus fechas y su recuento de observaciones indicados junto al cono en el paso **¿Y si…?**; véase [Calidad de datos](data-quality.md).

!!! warning "La curva normal subestima las colas"

    Las rentabilidades reales del mercado producen movimientos extremos con más frecuencia, y de mayor magnitud, de lo que permite una distribución normal. El modo *Curva normal (MBG)*, construido sobre incrementos gaussianos, informa por tanto de resultados raros como más raros y más suaves de lo que han sido históricamente, y lo hace con mayor confianza en el extremo lejano de la distribución, la parte que una simulación de riesgo tiene precisamente la finalidad de describir. [Valor en riesgo](value-at-risk.md) cubre el mismo fallo en su forma paramétrica. El bootstrap conserva las colas de la propia ventana: ni más finas ni más gruesas.

!!! warning "La volatilidad solo se agrupa hasta un bloque"

    En la curva normal, la volatilidad es un único número para todo el horizonte, de modo que un día malo no hace que el día siguiente tenga más probabilidades de ser malo. El bootstrap conserva el agrupamiento de la ventana dentro de cada bloque, de unos pocos días, y lo pierde en las uniones: un periodo turbulento remuestreado dura aproximadamente lo que un bloque, no lo que el episodio del que procede, a menos que una *Crisis prolongada* declare uno. Los mercados reales se comportan de otro modo: los periodos turbulentos llegan en rachas y las crisis persisten. El peor tramo simulado no es el mismo objeto que una crisis histórica y no debe compararse con ella.

!!! warning "Las correlaciones nunca se rompen"

    La curva normal aplica una matriz de correlación a todos los futuros; el bootstrap conserva el comovimiento de la propia ventana, y los regímenes lo dejan sin cambios por diseño. Ninguno puede producir, salvo que la ventana lo contenga, el acontecimiento que más daña a una cartera diversificada: correlaciones que se acercan a uno justo cuando los mercados caen, dejando que posiciones que se habían estado compensando caigan juntas en su lugar. [Correlación](correlation.md) cubre la versión medida y cuánto depende de la ventana de la que se tomó.

!!! warning "El efectivo se queda quieto y no ocurre nada más"

    La parte en efectivo de la cartera ni crece ni varía a lo largo del horizonte, sea lo que sea que pudiera rentar en la realidad, y la composición se mantiene sin reequilibrar. Los costes, los flujos de efectivo y la inflación también quedan fuera: el resultado los enumera en *Fuera del cono*. Cuanto más largo es el horizonte, más importan estas simplificaciones.

---

## 🔗 Relacionados {: #related }

- 📊 **[Volatilidad](volatility.md)** — la medida de dispersión que la curva normal toma como uno de sus dos parámetros
- 🔗 **[Correlación](correlation.md)** — la estructura de comovimiento que la simulación mantiene fija en todas las trayectorias
- 📅 **[Anualización observada](observed-annualization.md)** — la frecuencia medida que convierte días naturales en pasos, y las estadísticas de la ventana en anuales
- 📉 **[Valor en riesgo](value-at-risk.md)** — la misma pregunta sobre las colas respondida a partir de rentabilidades observadas en lugar de generadas
- ⏮️ **[Repetición histórica](historical-replay.md)** — un episodio real aplicado a la cartera actual, donde no se genera nada
- 🧪 **[Calidad de datos](data-quality.md)** — la ventana y el recuento de observaciones a partir de los que se estimaron los parámetros
