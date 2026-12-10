# 🧠 Estrategia y cálculo

## 🧠 Estrategia

La estrategia es **Proporcional**: solo compras, no vende nada.

Entre todos los planes de compra que respetan tus ajustes, elige el mejor con una cascada de criterios, y cada uno decide solo entre los planes que siguen empatados en los anteriores:

1. **Cercanía a los objetivos (distancia L2)**: la menor distancia

    $$
    D = \sum_i \big(V_i - w_i\,R\big)^2
    $$

    donde $V_i$ es el valor del Activo $i$ después del plan, $w_i$ su objetivo, y $R$ la **Base de los objetivos**: el efectivo que elegiste que puede llegar a un bróker donde pueda comprar (en un PAC nada está ya invertido). Así, $w_i\,R$ es el valor ideal del Activo $i$. Los valores están en la divisa de valoración, al precio de cotización, sin comisiones ni margen sobre el precio. Elevar al cuadrado hace que las grandes diferencias pesen más, y $D$ se mide en dinero al cuadrado, por ejemplo EUR².

2. **Liquidez no invertida**: el menor dinero que queda fuera de los Activos, $R - \sum_i V_i$.

3. **Prioridad de brókeres y fuentes**: la menor suma de los números de **Prioridad** de las órdenes y fuentes de efectivo que usa el plan.

4. **Costes explícitos (comisiones, spread, margen)**: el menor total de comisiones, spread de conversión y margen sobre el precio, en la divisa de valoración.

5. **Número de órdenes**: el menor número de órdenes.

Un orden fijo de Activos y brókeres resuelve cualquier empate final, por lo que una búsqueda que se completa siempre da el mismo plan para los mismos datos; una búsqueda detenida por un límite de tiempo o de nodos puede dar un plan diferente en una máquina más lenta o más ocupada.

## ✅ Revisión {: #review }
Una última comprobación antes del cálculo. Enumera la copia completa que se enviará (el backend recibe esta copia, y solo esta), señala los campos que aún faltan por completar y ofrece **Calcular plan**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-review" alt="El paso Revisión: el resumen de cada paso, con el paso Objetivos señalado; el campo que aún falta completar antes de calcular, con un enlace a su paso; Datos del cálculo plegados; y Calcular plan, deshabilitado hasta que se complete ese campo">
</div>

## ⏳ Mientras calcula {: #while-it-calculates }
Mientras la solicitud está activa, el planificador muestra **Cálculo en curso** y la configuración queda bloqueada. **Dejar de esperar** detiene solo la espera: el servidor puede terminar de todos modos, y esa respuesta se descarta.

Si cambias el borrador después de un resultado, aparece un aviso de **Resultado no actualizado**: los valores anteriores todavía se pueden consultar, pero ya no describen el borrador actual. Desde el aviso, **Volver a Revisión** regresa al último paso, y **Descartar el resultado anterior** elimina el resultado antiguo y también te lleva allí.
