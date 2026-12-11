# 🔁 Historial remezclado (bootstrap por bloques) {: #block-bootstrap }

El modo predeterminado no estima nada. Toma las rentabilidades simples de las posiciones sobre las observaciones más recientes de la [ventana propia](index.md#why-beta) de la simulación que encajan, alineadas en un calendario común —una fila por fecha de observación, una columna por posición—, las convierte en rentabilidades logarítmicas $x_{s,i} = \ln(1 + r_{s,i})$ y construye cada futuro a partir de **bloques** de filas consecutivas de esa matriz.

---

## 🧱 Cómo se ensambla una trayectoria {: #how-a-path-is-assembled }

Con $n$ observaciones en la ventana y bloques de $b$ observaciones, una trayectoria de $H$ pasos se ensambla a partir de $\lceil H/b \rceil$ bloques:

```mermaid
flowchart LR
    W["la ventana:<br/>n filas × posiciones"] --> D["extraer una fila inicial<br/>uniformemente entre las n"]
    D --> B["tomar b filas desde ella,<br/>dando la vuelta tras la última"]
    B --> J{"¿alcanzados<br/>H pasos?"}
    J -->|no| D
    J -->|sí| C["cortar en H pasos"]
```

Los bloques se colocan uno tras otro. La posición $i$ crece a lo largo de la trayectoria según la suma compuesta de sus rentabilidades logarítmicas extraídas, y la cartera es la composición de hoy mantenida sin reequilibrar, con su proporción en efectivo $c$ sin rentar nada:

$$
G_i(s) = \exp\Big(\sum_{u=1}^{s} x_{u,i}\Big), \qquad R(s) = c + \sum_i w_i \, G_i(s) - 1
$$

donde $w_i$ son las ponderaciones de hoy y $R(s)$ es la rentabilidad de la cartera tras $s$ pasos. De ahí se derivan tres propiedades:

- **Se extraen filas completas.** La rentabilidad de una posición en una fecha viaja con la rentabilidad de todas las demás posiciones en la misma fecha, de modo que su comovimiento se conserva por construcción: no se estima, invierte ni comprueba ninguna covarianza, y ninguna puede fallar.
- **Las rentabilidades consecutivas permanecen juntas dentro de un bloque.** La dependencia de corto alcance —una semana turbulenta, una racha de días tranquilos— sobrevive dentro de cada bloque y solo se rompe en las uniones.
- **Sin régimen, cada paso ocurrió.** Las colas son las de la propia ventana, no las de una curva de campana: un solo paso no puede moverse más que el mayor movimiento registrado en la ventana.

---

## 📏 Días naturales y pasos {: #calendar-days-and-steps }

El horizonte se expresa en días naturales, pero la historia es una secuencia de observaciones: una serie cotizada en días bursátiles contiene unas 252 observaciones al año, no 365. Por tanto, un horizonte de $D$ días naturales se convierte a la frecuencia observada $f$ de la ventana, el número de observaciones que contiene al año (véase [Anualización observada](../observed-annualization.md)):

$$
H = \max\Big(1,\ \operatorname{round}\Big(\frac{D \, f}{365}\Big)\Big)
$$

Los $H$ pasos se simulan y luego se leen de vuelta un punto por día natural: el día $d$ muestra el paso $\lfloor d \, H / D \rfloor$.
Un día que cae entre dos pasos repite el anterior —sin cotización, sin movimiento—.

!!! example "Un horizonte de un año en días bursátiles"

    $D = 365$ y $f = 252$ dan $H = 252$ pasos. El día 100 del cono muestra el paso $\lfloor 100 \times 252 / 365 \rfloor = 69$.

---

## 🧱 La longitud del bloque {: #block-length }

A menos que se solicite una longitud de bloque, esta sigue la regla empírica del bloque móvil, proporcional a la raíz cúbica de la muestra:

$$
b = \max\big(2,\ \min(n,\ \operatorname{round}(n^{1/3}))\big)
$$

Eso da 6 observaciones para un año de días bursátiles y 9 para tres años: lo bastante largo para conservar el agrupamiento de la volatilidad a lo largo de unos pocos días consecutivos, y lo bastante corto para dejar muchos bloques distintos de los que extraer. El resultado indica la longitud utilizada, convertida de nuevo en días naturales, como *Longitud del bloque*.

??? info "Una longitud de bloque enviada directamente al análisis"

    El análisis también acepta una longitud solicitada, `block_length_days`, de 1 a 5 000 días naturales, convertida en observaciones con la misma frecuencia $f$. El paso **¿Qué pasa si…?** no la ofrece y siempre usa la regla anterior, así que solo una solicitud enviada directamente al análisis puede fijarla, y solo una solicitud así puede encontrarse con el rechazo descrito en [Rechazos y límites de tamaño](limits.md#limits).
