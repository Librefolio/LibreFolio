# 🧮 La deriva es una estimación {: #the-drift-is-an-estimate }

Sea cual sea el modo, el centro del cono descansa sobre el crecimiento medio de la ventana: el bootstrap extrae cada fila con la misma probabilidad, la curva normal fija su deriva a partir de la misma media. Esa media es una estimación muestral, con su propio error estándar.

El cono no contiene ese error: es la dispersión de las trayectorias *dada* la deriva. Así que, junto al resultado, una línea indica cuánto mueve a la mediana solo ese error.

---

## 📐 El factor del 95% {: #the-95-factor }

Con $\hat{\sigma}$ la desviación estándar de la rentabilidad logarítmica de la cartera por observación sobre las $n$ observaciones que lee la simulación —el efectivo contado con su ponderación, sin rentar nada— y $H$ el horizonte en pasos, el factor del 95% es

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

A la mediana $M$ del último día se le asigna el rango $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$: *La deriva procede de … observaciones: solo eso sitúa esta mediana entre … y ….*

Cuando $\varphi$ supera la dispersión del propio cono, $(1 + P_{95})/(1 + P_{5})$, la línea se convierte en un aviso ámbar: la incertidumbre sobre la deriva sola es entonces más ancha que la banda que dibujó la simulación.

!!! example "Un año de historia, un año por delante"

    Una cartera se mueve $\hat{\sigma} = 1\%$ por observación; la simulación lee $n = 252$ observaciones y proyecta $H = 252$ pasos. El exponente es $1.96 \times 252 \times 0.01 / \sqrt{252} \approx 0.311$, así que $\varphi \approx 1.365$.

    Con una mediana de +8,0%, la deriva sola la sitúa entre $1.08 / 1.365 - 1 \approx -20.9\%$ y $1.08 \times 1.365 - 1 \approx +47.4\%$. Cuatro años de historia ($n = 1\,008$) reducen el exponente a la mitad: $\varphi \approx 1.168$.

El exponente crece con $H$ y solo se reduce con $\sqrt{n}$: duplicar el horizonte lo duplica, mientras que reducirlo a la mitad exige cuatro veces más historia. Esa es la [relación entre horizonte e historia](index.md#horizon-against-history), escrita como un número.
