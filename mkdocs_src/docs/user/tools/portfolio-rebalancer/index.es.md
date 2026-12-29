---
title: Reequilibrador de cartera
description: Acerca una cartera que ya tienes a sus objetivos con el efectivo que aportas, contando comisiones y costes, sin colocar órdenes.
---

# ⚖️ Reequilibrador de cartera

El **Reequilibrador de cartera** responde a una pregunta:

> Dado lo que ya tengo y el efectivo que aporto, ¿qué compras acercan lo más
> posible toda mi cartera a sus objetivos y cuánto cuestan?

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-result" alt="Un plan calculado por el Reequilibrador: la cabecera con los recuadros Calidad del plan (Óptimo demostrado) y Puntuación, las insignias de resultado, Editar configuración y Calcular nuevo plan; las Cifras clave Vale hoy, Valdrá después, Costes y comisiones, Distancia máxima al objetivo, Queda en liquidez y Órdenes, junto al cuadro Cálculo; y la tabla Asignación por partida, con la parte hoy, la parte objetivo y la parte final de cada activo">
</div>

Abre **Herramientas** en la barra lateral y haz clic en la tarjeta Reequilibrador de cartera: se abre un planificador guiado. Describes un escenario paso a paso, pulsas **Calcular plan** y obtienes un plan para evaluar. Es una simulación: no se compra nada y no se envía ninguna orden a un bróker.

El reequilibrador es el mismo planificador que el
[asignador PAC](../pac-allocator/index.md), con una diferencia que cambia todo lo demás: parte de las **posiciones que tienes**. El PAC reparte el dinero nuevo como si la cartera estuviera vacía; el reequilibrador tiene en cuenta en conjunto tus posiciones, tu efectivo y tus aportaciones, y acerca todo ese conjunto lo más cerca posible de los objetivos. Lo hace comprando y, si eliges **Invertir y vender**, también vendiendo (véase [Estrategia](strategy.md#strategy){: #strategy }).

## 🗺️ Uso del planificador

El planificador tiene los mismos pasos que el asignador PAC, en el mismo orden. El paso **Cambio** aparece solo cuando el escenario necesita tipos de cambio, y un paso más, **Fiscalidad**, solo cuando el plan puede vender. Las páginas siguientes describen lo que es diferente aquí; cuando un paso funciona exactamente como en el PAC, remiten al [asignador PAC](../pac-allocator/index.md) en lugar de repetirlo.

- 🎬 **[1. Escenario, efectivo, brókers y posiciones](scenario.md)** — incluidos [Activos y posiciones](scenario.md#assets-and-positions){: #assets-and-positions }
- 🔀 **[2. Rutas y objetivos](routing-targets.md)** — dónde se compra cada activo y sus [objetivos](routing-targets.md#targets){: #targets }
- 🧠 **[3. Estrategia y cálculo](strategy.md)** — Cambio, [Estrategia](strategy.md#strategy), Revisión y lo que hace el motor
- 📊 **[4. Lectura del resultado](result.md){: #reading-the-result }** — el plan, entrada por entrada y bróker por bróker

## ⚠️ Límites a tener en cuenta {: #limits }

- **Necesita una cartera de la que partir.** Sin posiciones, o con posiciones que no valen nada, el cálculo no comienza: indica que faltan las posiciones o que la cartera actual no tiene valor. Para planificar una nueva inversión desde una cartera vacía, usa el [asignador PAC](../pac-allocator/index.md).
- **Con Solo invertir, nunca vende.** Una posición por encima de su objetivo sigue por encima de él, incluso con un objetivo de $0\%$: el plan solo compra, para acercar las demás filas, así que un objetivo bajo no es una orden de venta. Para que el plan pueda vender, elige **Invertir y vender**.
- **El efectivo por debajo del umbral se queda donde está.** Si invertir una suma de dinero cuesta más de lo que acerca la cartera a los objetivos, tal como muestra la tabla **Coste máximo aceptable**, el plan no la mueve. Para hacer que el plan invierta diferencias más pequeñas, elige una fidelidad mayor, hasta **El objetivo ante todo**.
- **La fidelidad es un coste máximo aceptable, no un límite de gasto.** Indica cuánto puede gastar el plan en costes para corregir la colocación incorrecta de una suma determinada; por encima de eso, deja el dinero donde está. **Personalizado** te permite escribir tú mismo esa cifra.
- **El objetivo ante todo no tiene máximo.** Paga cualquier coste con tal de acercarse, y por eso no tiene columna en la tabla.
- **No hay compra obligatoria.** La **Compra mínima** en una ruta se aplica solo si el plan compra allí. Para forzar una compra, establece un mínimo para el activo en la columna **Límites**, por encima del valor actual del activo.
- **Se supone que las transferencias entre brókers son gratuitas e inmediatas.** Si tus brókers cobran por una transferencia, o esta tarda días, el plan no lo contempla.
- **Las posiciones no se pueden introducir manualmente.** Solo proceden de LibreFolio; puedes cambiar una cantidad copiada, pero no añadir una posición a mano.

## 🚫 Lo que esta herramienta nunca hace

- no coloca órdenes, no ejecuta operaciones ni contacta con un bróker;
- no registra transacciones, no escribe en tus activos ni en tus posiciones, y solo cambia un bróker mediante **Guardar en el bróker**, después de que confirmes la lista de cambios;
- no lee tu cartera por sí mismo: el cálculo recibe solo el escenario enviado desde **Revisión**, y el planificador lee tus datos de LibreFolio solo cuando copias algo, abres el paso **Cambio** (por sus tipos de cambio **Auto**), añades al plan un bróker de **solo posiciones** o guardas en un bróker, y de nuevo justo antes de un cálculo para los valores copiados y las posiciones que no hayas cambiado;
- su resultado es un plan para evaluar, no un consejo ni una instrucción.

## 🔒 Tus datos financieros

Como en el PAC, el cálculo se ejecuta sobre el escenario enviado con la solicitud y no almacena nada. Tu borrador solo existe en la página abierta: si sales del planificador, recargas o cierras la pestaña con un borrador en curso, se te pide confirmación primero; y cerrar sesión o cambiar de cuenta lo descarta sin preguntar.

## 🔗 Relacionado

- [Resumen de Herramientas](../index.md)
- [Asignador PAC](../pac-allocator/index.md)
- [Preferencias de usuario](../../settings/preferences.md), incluido el modo privacidad
