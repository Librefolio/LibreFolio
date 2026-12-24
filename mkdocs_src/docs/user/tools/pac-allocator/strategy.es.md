# 🧠 4. Estrategia y cálculo

Los últimos pasos indican cuánto puede gastar el plan para acercarse a los objetivos; también permiten revisar el borrador y ejecutar el cálculo.

## 🧠 Estrategia

La estrategia es **Proporcional**: compra para que el dinero que inviertes se reparta entre los activos lo más cerca posible
de tus objetivos. Solo compra; nunca vende.

Elige la **Fidelidad al objetivo**: cuánto puede gastar el plan para acercarse a los objetivos.

| Nivel | Qué hace el plan |
|---|---|
| **Atento a los costes** | Solo actúa ante desviaciones grandes |
| **Equilibrado** (predeterminado) | Un término medio |
| **Fiel al objetivo** | También actúa ante desviaciones pequeñas |
| **El objetivo ante todo** | Paga cualquier coste con tal de acercarse |
| **Personalizada** | Tú escribes cuánto aceptas gastar para la fila de referencia de la tabla de abajo |

### 💰 Coste máximo aceptable

La tabla convierte la fidelidad en dinero. Cada fila es una cantidad de dinero que está en el lugar equivocado; cada celda es lo máximo
que el plan puede gastar para devolverla al lugar que marcan los objetivos. Si devolverla cuesta más, el plan deja la diferencia sin cubrir.

- La fila de **referencia** es una cifra redonda, una potencia de diez de 10 a 10.000 (1.000 a 1.000.000 en una moneda sin
  céntimos, como el yen): la más cercana al 5 % de la base de los objetivos. Con una base muy pequeña o muy grande, se
  queda en la primera o en la última de ellas.
- Las demás filas son un quinto, la mitad y el doble de la referencia.
- Con **Personalizada**, la cifra que escribes es la celda de la fila de referencia. **El objetivo ante todo** no tiene columna: no tiene
  máximo.

!!! example "Una base de 47.000 €"

    Las filas son 200, 500, 1.000 y 2.000 €. Con **Equilibrado**, devolver 1.000 € al objetivo vale como máximo
    42,55 €; con **Atento a los costes**, 10,64 €; con **Fiel al objetivo**, 170,21 €.

Así que la tabla no es un presupuesto que el plan gasta: es el precio por encima del cual el plan prefiere dejar la diferencia antes que pagar el coste.

??? info "📐 La puntuación que minimiza el plan"

    Entre todos los planes que respetan tu configuración, el cálculo elige el que tiene la puntuación más baja

    $$
    J = \lambda\,\frac{D}{R} + C
    $$

    - $R$ es la **Base de los objetivos**: el efectivo que elegiste, que puede llegar a un bróker en el que pueda comprar, o a una
      [liquidez con un objetivo](routing-targets.md#cash-as-a-target). Con un objetivo en
      [**Toda la liquidez**](routing-targets.md#all-the-cash), es todo el dinero que elegiste.
    - $D$ es la distancia a los objetivos. Sin un objetivo en una liquidez, $D = \sum_i (V_i - w_i\,R)^2 + N^2$, donde $V_i$
      es el valor del activo $i$ después del plan, $w_i$ su objetivo y $N$ la parte de la base que no acaba en ningún activo.
    - Con un objetivo en una liquidez, esa liquidez cuenta como un activo, y el dinero gastado en costes cuenta como si
      siguiera en liquidez, donde más pesa. Así, pagar una comisión nunca acerca el plan.
    - Con un objetivo $w$ en **Toda la liquidez**, la liquidez sin objetivo propio se mide desde $w\,R$, no desde cero.
    - Los valores están a precio de cotización, sin comisiones ni margen. $D/R$ es la **Distancia en dinero** del resultado.
    - $C$ son los **Costes y comisiones**: comisiones, diferenciales de cambio, márgenes sobre el precio y redondeo.
    - $\lambda$ es $1/4$ para **Atento a los costes**, $1$ para **Equilibrado**, $4$ para **Fiel al objetivo**; para
      **Personalizada**, el valor calculado a partir de tu cifra.

    Mover $d$ desde donde hay demasiado hasta donde falta acorta $D$ en aproximadamente $2\,d^2$, así que una celda de la
    tabla es $2\,\lambda\,d^2 / R$. **El objetivo ante todo** no tiene $\lambda$: primero hace que $D$ sea lo más pequeño posible y, después,
    entre esos planes, $C$.

??? info "Empates: cuando dos planes obtienen la misma puntuación"

    Entre los planes con la misma puntuación, el cálculo prefiere, por orden: el menor número de operaciones (órdenes, movimientos
    de efectivo y cambios), la menor suma de los números de **Prioridad** utilizados y, después, un orden fijo de activos y brókeres.

    Varios planes pueden alcanzar exactamente la misma mejor puntuación: cada uno es óptimo, y el cálculo solo demuestra que
    no se puede superar esa puntuación. Un plan procedente de una búsqueda detenida por un límite de tiempo o de nodos no está demostrado, y los mismos datos pueden
    dar uno diferente.

## ✅ Revisión {: #review }
Una última comprobación antes del cálculo:

1. Lee el resumen de cada paso. Un paso al que le falta algo aparece marcado, con un enlace a él.
2. Despliega **Datos del cálculo** para ver la copia completa que se enviará: el cálculo recibe esto, y solo
   esto.
3. Haz clic en **Calcular plan**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-review" alt="El paso Revisión: el resumen de cada paso, con el paso Objetivos marcado; el campo que aún falta por completar antes de calcular, con un enlace a su paso; Datos del cálculo plegados; y Calcular plan, deshabilitado hasta que se complete ese campo">
</div>

??? info "Un escenario muy grande se rechaza"

    Un escenario que supera el tamaño que acepta la herramienta no se calcula, y los pasos que muestran cifras lo dicen
    antes de que hagas clic en **Calcular plan**. Quita algunos activos o brókeres, o desactiva las rutas que no
    necesites. Un activo con muchos países y sectores es el que más pesa.

## ⏳ Mientras se calcula {: #while-it-calculates }
El planificador muestra **Cálculo en curso** y bloquea la configuración. **Detener el cálculo** lo
termina; la configuración se queda como está.

El cálculo ejecuta tres búsquedas. En un servidor con menos de tres procesadores utilizables se turnan, y el panel indica
en qué turno está. Mientras buscan, su barra cuenta los segundos frente a su límite de tiempo; antes y después solo se mueve.

Si cambias el borrador después de obtener un resultado, aparece un banner de **Resultado no actualizado**: las cifras anteriores siguen siendo legibles,
pero ya no describen el borrador.

- **Volver a Revisión** vuelve al último paso.
- **Descartar el resultado anterior** elimina el resultado antiguo y también te lleva allí.

### 🔁 Seguir buscando, o quedarse con el plan {: #keep-searching }

Cuando la búsqueda se detiene en su límite de tiempo con un plan que no ha podido demostrar que sea el mejor, la página
muestra ese plan y pregunta qué hacer. Cuando lo sabe, indica también a qué distancia está, como máximo, del mejor posible.

- **Seguir buscando** ejecuta una ronda más, desde donde se detuvo la anterior y otra vez con todo el tiempo.
- **Está bien así** conserva el plan. Durante una ronda más, este botón ocupa el lugar de **Detener el cálculo** y conserva
  el plan ya encontrado.

Sin respuesta en 2 minutos, la búsqueda se cierra y el plan se queda. Una ronda más solo puede mejorar el plan: nunca
pierdes el que ves.

<!-- [Screenshot Placeholder: pac-search-paused — la franja sobre un plan no demostrado óptimo, con Seguir buscando y Está bien así] -->

!!! example "Una ronda más"

    La primera ronda se detiene con un plan que está, como máximo, a 4,20 € del mejor posible. Haces clic en **Seguir
    buscando**, y la segunda ronda reduce esa distancia a 0,90 €. Haces clic en **Está bien así**: otra espera podría
    mejorar el plan en 0,90 € como máximo.

La página solo lo pregunta por un plan que otra búsqueda puede mejorar: nunca por un **Óptimo demostrado**, ni cuando no
hay plan.

??? info "Por qué una búsqueda se cierra antes"

    El plan se queda, y una línea indica por qué se cerró la búsqueda:

    - otro cálculo necesitaba su lugar en el servidor;
    - has pedido un plan nuevo en otra pestaña;
    - el servidor no tenía memoria para otra ronda;
    - el servidor se está deteniendo;
    - se ha perdido la conexión con el servidor;
    - la búsqueda siguiente se detuvo por un error;
    - has vuelto a la configuración, o la has cambiado.

---

<nav class="lf-step-nav" markdown>
[← 3. Cambio (solo cuando sea necesario)](fx.md){ .lf-step-nav__prev }
[5. Lectura del resultado →](result.md){ .lf-step-nav__next }
</nav>
