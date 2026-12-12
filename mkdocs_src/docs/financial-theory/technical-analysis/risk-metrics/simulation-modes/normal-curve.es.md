# 📈 La curva normal (GBM)

## 📈 Movimiento browniano geométrico {: #the-process }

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
| Límite adicional | — | posiciones × días de horizonte como máximo 21 201 — véase [La secuencia cuasi-Monte Carlo](limits.md#the-quasi-monte-carlo-sequence) |

Ambas son totalmente reproducibles: la misma semilla, o el mismo índice de inicio, regenera las mismas trayectorias. Una semilla y un índice de inicio de Sobol son mutuamente excluyentes.

La interfaz no ofrece índice de inicio: el paso de simulación entra siempre en la secuencia en 0, tanto en el panel como en la página del activo. Solo la API acepta otro.

---

## 📐 De dónde vienen los parámetros {: #parameters }

En la curva normal, el modelo lo proporciona la medición, no la elección. Las rentabilidades de la [ventana completa](index.md#why-beta) de la simulación se convierten en rentabilidades logarítmicas y, a partir de ellas:

- la **covarianza** es la covarianza muestral, simetrizada y escalada a términos anuales. Todas las observaciones de la ventana tienen la misma ponderación: una rentabilidad del primer día cuenta exactamente lo mismo que una del último;
- las **volatilidades** son las raíces cuadradas de su diagonal, y la **matriz de correlación** es lo que queda una vez dividida esa escala;
- el escalado a términos anuales usa el factor medido del intervalo observado que se describe en [Anualización observada](../observed-annualization.md), no una convención fija.

```mermaid
flowchart LR
    W["rentabilidades<br/>logarítmicas de la ventana"] --> C["covarianza<br/>× f"]
    C --> V["volatilidades"]
    C --> R["matriz de correlación"]
    W --> M["media × f<br/>+ σ²/2"]
    V --> G["un solo GBM<br/>para todas las posiciones"]
    R --> G
    M --> G
    G --> P["trayectorias: Monte Carlo<br/>o cuasi-Monte Carlo"]
```

La deriva es el único parámetro que no es simplemente el promedio medido:

$$
\mu = \bar{r}_{\log} \cdot f + \frac{\sigma^{2}}{2}
$$

donde $\bar{r}_{\log}$ es la rentabilidad logarítmica media por observación, $f$ el factor de anualización y $\sigma^{2}$ la varianza anual. El término de media varianza es la corrección de convexidad de Itô.

La deriva del proceso es una tasa de crecimiento *simple* esperada, mientras que lo medido es una rentabilidad *logarítmica* media;
ambas difieren exactamente en la mitad de la varianza. Volver a añadirla hace que el crecimiento logarítmico esperado de las trayectorias simuladas sea igual a la
rentabilidad logarítmica media de la ventana. Sin ella, las trayectorias crecerían más despacio que los datos de los que proceden.

!!! example "Una ventana que creció un 6 % anual en términos logarítmicos"

    $\bar{r}_{\log} \cdot f = 0.06$ y $\sigma = 0.20$, así que $\sigma^2 / 2 = 0.02$ y $\mu = 0.08$. Las trayectorias simuladas
    crecen entonces $\mu - \sigma^2/2 = 0.06$ al año en términos logarítmicos, como la ventana.

El efectivo se trata de forma distinta a las posiciones, en todos los modos. Entra en la trayectoria de la cartera con su ponderación y permanece allí: el componente de efectivo **renta exactamente cero** durante todo el horizonte y no aporta variación propia.
