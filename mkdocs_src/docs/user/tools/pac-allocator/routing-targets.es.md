# 🔀 Rutas y objetivos

## 🔀 Rutas {: #routing }
Para cada bróker, elige qué Activos puede comprar: **Permitir todo**, **Excluir todo**, o haz clic en cada uno.

Luego, solo donde los necesites, establece límites en cada ruta. Se miden como las órdenes de ese bróker, en unidades o como importe. Con $q$ la compra del Activo en ese bróker:

- **Compra mínima** $q_{\min}$: si el plan compra allí, compra al menos esta cantidad, así que $q = 0$ o $q \ge q_{\min}$.
- **Compra obligatoria** $q_{\text{req}}$: se compra pase lo que pase, $q \ge q_{\text{req}}$. Si los recursos no son suficientes, el plan se vuelve imposible.
- **Compra máxima** $q_{\max}$: lo máximo que el plan puede comprar allí, $q \le q_{\max}$.

Dos ajustes más determinan cómo compra allí el plan:

- **Prioridad** ($0$ = preferida): solo rompe empates entre planes igual de cerca del objetivo.
- **Margen sobre el precio** $m$: cada compra se cuenta a $p\,(1 + m)$ en lugar del precio $p$ de una unidad, para cubrir una subida de precio antes de la orden. Un margen del $0.5\%$ sobre un precio de $100$ cuenta $100.50$. La diferencia es una reserva, no se invierte. Por importe, una orden de $A$ compra $A / \big(p\,(1 + m)\big)$ unidades.

Los campos vacíos no restringen nada.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-routing" alt="El paso Rutas: para cada bróker, sus ajustes de orden, Permitir todos, Excluir todos y cuántos Activos puede comprar; en el primer bróker, Activos excluidos y uno permitido con su Compra mínima, Compra obligatoria, Compra máxima, Margen sobre el precio y Prioridad">
</div>

## ⚖️ Objetivos

Aquí repartes el dinero que inviertes ahora entre los Activos: un objetivo $w_i$ por Activo, en porcentaje, se permiten decimales. Para calcular, los objetivos deben sumar exactamente $100\%$:

$$
\sum_i w_i = 100\%
$$

Dos acciones te ayudan a conseguirlo:

- **Equilibrar todo** reescala cada objetivo, manteniendo sus proporciones:

    $$
    w_i' = \frac{w_i}{\sum_j w_j} \cdot 100\%
    $$

    Si todos son $0$, cada Activo recibe una parte igual. El redondeo mantiene el total exactamente en $100\%$. Para cambiar solo algunas filas, **Equilibrar al 100 %** en una fila da a ese Activo lo que falta, o quita el exceso, y **Equilibrar las filas seleccionadas al 100 %** reescala solo las filas que marques. No aparece cuando el total ya es $100\%$, y está desactivada, con su motivo, cuando un objetivo no es un número o cuando las filas no marcadas ya suman $100\%$ o más.

- **Copiar la distribución actual** lee cuánto pesa hoy cada uno de estos Activos en los brókeres que marques, contando solo estos Activos y no el efectivo. Con $H_i$ el valor de mercado del Activo $i$ mantenido allí hoy — lo que te costó, para un Activo sin ningún precio, cuya **Valoración** indica *valorado al coste · sin precio*:

    $$
    w_i = \frac{H_i}{\sum_j H_j} \cdot 100\%
    $$

    Los pesos se redondean a $0.01$ puntos porcentuales y siguen sumando exactamente $100\%$, y un Activo que introdujiste a mano recibe $0$. Son solo pesos, una base para editar y no un consejo: los ves antes de usarlos, y un objetivo que hayas cambiado no se sobrescribe sin tu confirmación.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-targets" alt="El paso Objetivos del asignador PAC: un porcentaje objetivo por Activo, con su barra de distribución, sumando 100%; Equilibrar todo, deshabilitado porque los objetivos ya están equilibrados; y Copiar distribución actual">
</div>
