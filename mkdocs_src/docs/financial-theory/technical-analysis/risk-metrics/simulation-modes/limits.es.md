# 🚧 Rechazos y límites de tamaño {: #limits }

Una simulación se rechaza, en lugar de ejecutarse mal, en los casos siguientes. El rechazo es en sí mismo el resultado — la simulación se devuelve como no disponible — y el banner de **¿Qué pasa si…?** indica por qué:

| Rechazo | Cuándo | En pantalla | Qué cambiar |
|---|---|---|---|
| Historial insuficiente | Menos de 30 observaciones en la ventana de la simulación | *Historial insuficiente para este cálculo.* | Ninguna configuración: el historial compartido crece con el tiempo, o se puede simular, desde la página del propio bróker, un bróker sin la posición recién cotizada |
| Bloque más largo que el historial | La longitud de bloque solicitada abarca más observaciones de las que lee la simulación | *Parámetros de cálculo no válidos.* | Un bloque más corto |
| Número de trayectorias | Cuasi-Monte Carlo con un número de trayectorias que no es una potencia de dos | *Parámetros de cálculo no válidos.* | Una potencia de dos: 4 096, 8 192, 16 384… |
| Demasiado grande incluso con 1 024 trayectorias | Cualquier modo, cuando una solicitud por encima de los presupuestos seguiría superando uno de los presupuestos con 1 024 trayectorias — en la práctica, 1 024 × días del horizonte × posiciones por encima de 200 000 000 | *Esta simulación es demasiado grande para ejecutarse, incluso bajando las trayectorias a 1.024. Usa un horizonte más corto.* | Un horizonte más corto (una solicitud de menos de 1 024 trayectorias que cabe tal como se solicita se ejecuta tal como se solicita) |
| Secuencia demasiado grande | Curva normal con cuasi-Monte Carlo, cuando posiciones × días del horizonte supera 21 201 | *Esta simulación cuasi-Monte Carlo es demasiado grande para ejecutarse. Acorta el horizonte o elige el muestreo Monte Carlo.* | Un horizonte más corto, o muestreo Monte Carlo |
| Demasiadas posiciones | Cualquier modo, cuando participan más de 100 posiciones | *Una simulación puede incluir como máximo 100 posiciones, y esta cartera tiene más. Simula en su lugar un bróker con menos posiciones.* | Ninguna configuración: un bróker con menos posiciones, simulado desde su propia página |

Una solicitud que supera varios límites se topa con ellos uno a uno: cada rechazo nombra uno, y el siguiente aparece una vez que se corrige. En todos los recuentos siguientes, las posiciones son las que lee la simulación, por lo que una posición [excluida](../data-quality/exclusions.md#exclusions) no cuenta en ninguno de ellos.

---

## 📦 Los presupuestos de trayectorias {: #the-path-budgets }

Dos presupuestos limitan cada simulación:

| Presupuesto | Límite máximo |
|---|---|
| trayectorias × (días del horizonte + 1) | 20 000 000 |
| trayectorias × días del horizonte × posiciones | 200 000 000 |

Una solicitud que respeta ambos presupuestos se ejecuta tal como se solicita. Por encima de ellos, la simulación no se rechaza: el número de trayectorias se reduce a la mayor potencia de dos que cabe, nunca por debajo de 1 024. En el paso **¿Qué pasa si…?**, el resultado lo indica: *… trayectorias en lugar de …: tantas como caben en el cálculo para esta cartera y este horizonte.*

!!! example "Dónde acaban las 8 192 trayectorias predeterminadas"

    - **365 días.** Con 66 posiciones se ejecutan 8 192 trayectorias; con 67, 4 096, porque 8 192 × 365 × 67 = 200 335 360.
    - **Más allá de 2 440 días**, el primer presupuesto actúa como límite con cualquier número de posiciones: a 3 650 días, 8 192 × 3 651 = 29 908 992, así que el número se reduce a 4 096 (14 954 496).
    - **3 650 días, muchas posiciones.** El segundo presupuesto también actúa como límite: 4 096 trayectorias caben hasta 13 posiciones (4 096 × 3 650 × 13 = 194 355 200).

Solo cuando ni siquiera 1 024 trayectorias caben se rechaza la simulación. Dado que 1 024 trayectorias permanecen dentro del primer presupuesto en todos los horizontes ofrecidos, esto solo ocurre por el segundo presupuesto: con 100 posiciones, 1 024 trayectorias caben hasta 1 953 días (1 024 × 1 953 × 100 = 199 987 200), y un horizonte más largo se rechaza.

Por encima de 100 posiciones, ninguna configuración ayuda: se rechaza el ámbito de la simulación antes de que se remuestree o se estime nada, y solo queda simular un único bróker con menos posiciones.

---

## 🔢 La secuencia de cuasi-Monte Carlo {: #the-quasi-monte-carlo-sequence }

El rechazo de Sobol indica el número de dimensiones de la secuencia que necesita — una por posición y por día del horizonte — y el límite, 21 201. El número de trayectorias no interviene en ello, y el muestreo Monte Carlo no tiene ese límite.

| Horizonte | Posiciones admitidas |
|---|---|
| 365 días (el valor predeterminado) | hasta 58 |
| 3 650 días (el más largo) | hasta 5: cinco necesitan 18 250 dimensiones, seis necesitan 21 900 |

---

## 🧾 Qué conlleva un rechazo {: #what-a-refusal-carries }

- **Un límite de tamaño** devuelve `resource_limit` — demasiado grande para ejecutarse, lo que no es ni un fallo ni un error en los parámetros. Sus detalles indican el límite encontrado, el valor alcanzado y el límite máximo.
- **Su `remedy`** indica qué hace que la solicitud vuelva a estar dentro de los límites y elige la frase que se muestra en pantalla. Un rechazo por tamaño que no indica ningún remedio, o uno para el que el banner no tiene una frase, se muestra con la frase general *Este cálculo es demasiado grande para ejecutarse.*
- **El rechazo por longitud de bloque** es, en cambio, el rechazo de una configuración: parámetros no válidos en lugar de historial insuficiente. Indica la longitud solicitada, las observaciones que abarca y las observaciones que lee la simulación. El remedio es un bloque más corto, ya que no se dispone de más historial.
