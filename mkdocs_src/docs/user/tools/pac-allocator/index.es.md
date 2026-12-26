---
title: Asignador PAC
description: Planifica las compras que acercan una nueva inversión lo más cerca posible de su asignación objetivo, en unidades enteras o por importe, sin cursar órdenes.
---

# 🧮 Asignador PAC

El **asignador PAC** responde a una pregunta:

> Con el dinero disponible para este ciclo de aportación, ¿qué compras acercan
> mi asignación lo más cerca posible de su objetivo?

Es una simulación: no se compra nada y no se envía ninguna orden a un bróker. Parte de una cartera vacía, así que lo que ya tienes no cuenta. Para planificar desde la cartera que tienes, usa **Solo invertir** en el [Reequilibrador de cartera](../portfolio-rebalancer/index.md).

!!! example "Una aportación mensual"

    Inviertes 1.000,00 EUR al mes en dos ETF, con objetivos del 60 % y el 40 %. El planificador propone cuántas unidades
    de cada uno comprar en tu bróker, teniendo en cuenta sus comisiones y sus incrementos de orden, para que el dinero acabe lo más cerca
    posible de 600,00 y 400,00 EUR.

## 🗺️ Uso del planificador

1. Abre **Herramientas** en la barra lateral y haz clic en la tarjeta del asignador PAC.
2. Recorre los pasos, en orden:
    - 🎬 **[1. Escenario, efectivo, brókeres y activos](scenario.md)** — la divisa de valoración, de dónde viene el dinero,
      dónde y qué puede comprar el plan.
    - 🔀 **[2. Rutas y objetivos](routing-targets.md)** — qué bróker puede comprar qué activo, y el objetivo y los límites
      de cada activo.
    - 💱 **[3. Cambio](fx.md)** — los tipos de cambio y el spread de conversión; el paso solo aparece cuando el escenario los necesita.
    - 🧠 **[4. Estrategia y cálculo](strategy.md)** — cuánto puede gastar el plan para acercarse a los objetivos,
      la última comprobación, el cálculo.
3. Haz clic en **Calcular plan** y lee el plan: 📊 **[5. Lectura del resultado](result.md)**.

<div class="lf-screenshot-carousel" data-carousel="carousel-pac-steps" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="tools" data-name="pac-step-liquidity" data-title="1. Liquidez" alt="El paso Liquidez, junto a la lista de pasos: efectivo de un bróker, con el importe a usar de lo disponible; una nueva aportación, con su importe y su moneda; y una cuenta externa, con su efectivo declarado y el importe a usar">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-assets" data-title="1. Activos" alt="El paso Activos: Buscar activo, Tus activos y Activo manual, después un activo de LibreFolio con precio Automático, otro con precio Manual, y un Activo manual con su insignia Manual, cada uno con su precio y su composición">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-routing" data-title="2. Rutas" alt="El paso Rutas: para cada bróker, su configuración de órdenes, Permitir todo, Excluir todo y cuántos activos puede comprar; en el primer bróker, los activos excluidos y uno permitido con su Compra mínima, Compra máxima, Margen sobre el precio y Prioridad">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-targets" data-title="2. Objetivos" alt="El paso Objetivos del asignador PAC: la nota sobre qué escribir en la columna Límites; para cada activo, su barra de distribución, su porcentaje objetivo y sus campos mínimo y máximo; la fila Total al 100 %; Equilibrar todo, deshabilitado porque los objetivos ya están equilibrados, Copiar distribución actual y Añadir una entrada de efectivo">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-review" data-title="4. Revisión" alt="El paso Revisión: el resumen de cada paso, con el paso Objetivos marcado; el campo que aún queda por completar antes de calcular, con un enlace a su paso; Datos del cálculo plegados; y Calcular plan, deshabilitado hasta que se complete ese campo">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-result" data-title="5. El resultado" alt="Un plan calculado: la cabecera con los recuadros Calidad del plan y Puntuación, sus insignias de resultado y las notas, Editar configuración y Calcular nuevo plan; las Cifras clave, con el desglose de la mayoría de ellas y, bajo Queda en efectivo, el efectivo al inicio y al final moneda por moneda, junto al cuadro Cálculo; y la tabla Asignación por entrada, con la parte objetivo de cada activo junto a su parte final, su valor ideal y su valor final, después el Efectivo libre y los Costes de las filas base, cada uno explicado debajo de la tabla">
</div>

## 📋 Valores copiados o escritos {: #copied-or-typed-values }
Todo se puede escribir: el planificador funciona sin necesidad de tener ningún bróker ni activo registrado. Para partir de tus datos de LibreFolio, cópialos con una de estas acciones: **Elegir bróker existente**, **De tus brókeres**, la búsqueda de activos o **Tus activos**, y **Copiar la distribución actual**.

- Cada valor muestra de dónde procede: **Copiado**, **Manual** o **Modificado**. Una copia también muestra su fecha.
- Una copia no sigue a su origen mientras editas. Una copia que hayas modificado se puede restaurar.
- En el paso **Cambio**, un tipo de cambio **Auto** se lee de LibreFolio en cuanto se abre el paso.

Antes de cada cálculo, el planificador vuelve a leer los precios, los tipos de cambio y los saldos que copiaste y no modificaste. Si esa lectura falla, no se calcula nada: **Reintentar**, o **Calcular con los datos copiados** para usar las copias anteriores.

## 🎯 Qué describen los objetivos

Los objetivos reparten el efectivo disponible **ahora**, el efectivo existente más las nuevas aportaciones. No describen la mezcla final de una cartera que ya tienes. **Copiar la distribución actual** solo convierte las posiciones de hoy en pesos objetivo para que los edites.

## 🚫 Lo que esta herramienta nunca hace

- No cursa órdenes, no ejecuta operaciones ni contacta con un bróker.
- No escribe en tus activos ni en tus transacciones. Solo modifica un bróker mediante **Guardar en el bróker**, después de que confirmes la lista de cambios.
- Solo lee tus datos de LibreFolio cuando copias algo, abres el paso **Cambio**, guardas en un bróker o calculas.
- Su resultado es un plan para evaluar, no un consejo ni una instrucción.

## 🔒 Tu borrador

Tu borrador solo existe en la página abierta: no se guarda ni en el servidor ni en el navegador, y el cálculo no almacena nada.

- Al salir del planificador, al recargar o al cerrar la pestaña, se te pedirá confirmación.
- Cerrar sesión o cambiar de cuenta descarta el borrador sin preguntar.

## 📊 Lectura del resultado {: #reading-the-result }

Los resultados de un cálculo y cómo se presenta un plan: [Lectura del resultado](result.md), [Cómo se organiza un plan](plan-layout.md).

## 🔗 Relacionado

- 🧰 **[Resumen de Herramientas](../index.md)**
- ⚖️ **[Reequilibrador de cartera](../portfolio-rebalancer/index.md)** — el mismo planificador, partiendo de tus posiciones
- 🙈 **[Preferencias de usuario](../../settings/preferences.md)** — modo privacidad
- 🛠️ **[Motor del planificador](../../../developer/backend/pac_allocator/index.md)** — para desarrolladores: cómo funciona el cálculo
  y demuestra su plan
