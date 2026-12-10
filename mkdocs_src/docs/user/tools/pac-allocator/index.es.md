---
title: Asignador PAC
description: Planifica las compras que acercan lo más posible una nueva inversión a su asignación objetivo, en unidades enteras o por importe, sin realizar órdenes.
---

# 🧮 Asignador PAC

El **asignador PAC** responde a una pregunta:

> Con el dinero disponible para este ciclo de aportaciones, ¿qué compras acercan
> mi asignación lo más posible a su objetivo?

Abre **Herramientas** desde la barra lateral y haz clic en la tarjeta del asignador PAC: se abre un planificador guiado. Describes un escenario paso a paso, pulsas **Calcular plan** y obtienes un plan de compra para evaluar. Es una simulación: no se compra nada y no se envía ninguna orden a un bróker.

## 🗺️ Uso del planificador

El planificador te guía por estos pasos, en orden. El paso **Cambio** solo aparece cuando el escenario necesita tipos de cambio.

- 🎬 **[Escenario, liquidez, brókeres y activos](scenario.md)** — la divisa de valoración, de dónde viene el dinero, dónde y qué puede comprar el plan.
- 🔀 **[Rutas y objetivos](routing-targets.md)** — qué Bróker puede comprar qué Activo, y el objetivo y los límites de cada Activo.
- 💱 **[Cambio](fx.md)** — los tipos de cambio y el diferencial de conversión, solo cuando el escenario los necesita.
- 🧠 **[Estrategia y cálculo](strategy.md)** — cuánto puede gastar el plan para acercarse a los objetivos, la última comprobación, el cálculo.
- 📊 **[Leer el resultado](result.md)** — el resultado, el plan que seguir y su prueba.

## 📋 Valores copiados o introducidos {: #copied-or-typed-values }
El planificador funciona sin ningún bróker o Activo registrado: todo se puede introducir a mano. Cuando prefieras partir de tus datos de LibreFolio, los copias con una acción explícita: **Elegir bróker existente**, **De tus brókeres**, la búsqueda de Activos o **Tus Activos**, y **Copiar la distribución actual**. En el paso **Cambio**, un tipo **Auto** se lee de LibreFolio en cuanto se abre el paso.

Cada valor muestra de dónde proviene (**Copiado**, **Manual** o **Modificado**), y una copia también muestra su fecha. Una copia no sigue a su fuente mientras editas, y una copia que hayas modificado se puede restaurar.

Cuando pulsas **Calcular plan**, el planificador primero vuelve a leer de LibreFolio los precios, tipos y saldos que copiaste y no has cambiado. Los valores que introdujiste o cambiaste permanecen como están. Si esa lectura falla, no se calcula nada: puedes **Reintentar** o **Calcular con los datos copiados** para usar las copias anteriores.

## 🎯 Cómo debe interpretarse su objetivo

El asignador PAC distribuye la liquidez disponible **ahora**: efectivo existente más nuevas aportaciones. Sus objetivos describen cómo debería asignarse ese dinero; no describen la mezcla final de una cartera que ya posees.

El cálculo no toma en absoluto las posiciones que ya posees como entrada, así que cambiarlas no puede cambiar lo que planifica esta herramienta. **Copiar la distribución actual** solo las convierte en pesos objetivo para que los edites, y esos pesos no siguen cambios posteriores.

## 🚫 Lo que esta herramienta nunca hace

El planificador y el cálculo que hay detrás se mantienen dentro del contrato de la plataforma de Herramientas:

- no realiza órdenes, no ejecuta operaciones ni contacta con un bróker;
- no escribe en tus Activos, brókeres o transacciones;
- no lee tu cartera por sí mismo: el cálculo recibe solo el escenario enviado desde **Revisión**, y el planificador lee tus datos de LibreFolio solo cuando copias algo o abres el paso **Cambio** (para sus tipos **Auto**), y luego de nuevo justo antes de un cálculo para los valores copiados que no hayas cambiado;
- su resultado es un plan para evaluar, no un consejo ni una instrucción.

## 🔒 Tus datos financieros

El cálculo se ejecuta sobre el escenario enviado con la solicitud. No se le entrega una cartera en vivo, una conexión a la base de datos ni tu sesión iniciada, y no produce nada que se almacene.

Tu borrador vive solo en la página abierta: no se guarda ni en el servidor ni en el navegador. Salir del planificador, o recargar o cerrar la pestaña, con un borrador en curso te pide confirmación primero. Cerrar sesión o cambiar de cuenta descarta el borrador sin preguntar.

Como siempre, evita pegar valores reales de cartera, exportaciones de bróker o identificadores de cuenta en ejemplos o mensajes de soporte.

## 📊 Leer el resultado {: #reading-the-result }

Los resultados de un cálculo y cómo se estructura un plan: [Leer el resultado](result.md).

## 🔗 Relacionado

- [Resumen de Herramientas](../index.md)
- [Preferencias de usuario](../../settings/preferences.md), incluido el modo privacidad
