# 🧮 La deriva es una estimación {: #the-drift-is-an-estimate }

Sea cual sea el modo, el centro del cono descansa sobre el crecimiento medio de la ventana —el bootstrap extrae cada fila con la misma probabilidad, la curva normal fija su deriva a partir de la misma media—, y esa media es una estimación muestral, con su propio error estándar. El cono no contiene ese error: es la dispersión de las trayectorias *dada* la deriva. Así que, junto al resultado, una línea indica cuánto mueve a la mediana solo ese error.

Con $\hat{\sigma}$ la desviación estándar de la rentabilidad logarítmica de la cartera por observación sobre las $n$ observaciones que lee la simulación —el efectivo contado con su ponderación, sin rentar nada— y $H$ el horizonte en pasos, el factor del 95% es

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

y a la mediana $M$ del último día se le asigna el rango $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$: *La deriva procede de … observaciones: solo eso sitúa esta mediana entre … y ….* Cuando $\varphi$ supera la dispersión del propio cono, $(1 + P_{95})/(1 + P_{5})$, la línea se convierte en un aviso ámbar: la incertidumbre sobre la deriva sola es entonces más ancha que la banda que dibujó la simulación.

El exponente crece con $H$ y solo se reduce con $\sqrt{n}$: duplicar el horizonte lo duplica, mientras que reducirlo a la mitad exige cuatro veces más historia. Esa es la [relación entre horizonte e historia](index.md#why-beta), escrita como un número.
