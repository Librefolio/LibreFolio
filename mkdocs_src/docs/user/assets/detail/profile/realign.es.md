# 🔄 Realinear {: #refresh }

En la pestaña **Perfil**, la barra de herramientas muestra **Realinear** donde las demás pestañas muestran **Sincronizar**: ejecuta los enriquecedores del activo cuando lo solicitas y guarda lo que haya cambiado. Su información emergente indica cuándo se leyeron por última vez (*última lectura: …*, o *aún sin leer*). En un teléfono aparece solo como icono, una flecha circular con un punto, para que no lo confundas con **Sincronizar**. **Recargar**, junto a él, vuelve a leer lo que LibreFolio tiene guardado, incluido el perfil.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="realign-window" alt="La ventana de Realinear de un activo, con su sección Enriquecedores"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Realinear** abre una ventana pequeña con la sección **Enriquecedores**, la misma que la [ventana **Sincronizar todo**](#refresh-all), solo para este activo. Enumera los enriquecedores del activo, marcando el que *no está activo en esta instancia* o que aún está *por configurar*, y tiene el campo **Tiempo de espera** de las ventanas de sincronización: cuánto tiempo espera tu navegador la respuesta. No se lee nada hasta que pulses **Iniciar**; **Cancelar** cierra la ventana y no lee nada. Mientras lee, la sección lo indica, y el botón **Realinear** de la barra de herramientas gira. Puedes cerrar la ventana: la lectura continúa y la pestaña muestra los nuevos valores cuando termina. Si la respuesta tarda más que la espera, la ventana indica que el servidor sigue leyendo por su cuenta.

Al final el activo tiene su línea y un aviso te indica cómo fue:

| Línea | Qué significa |
|---|---|
| *3 datos actualizados* | Las fuentes dieron valores nuevos; la pestaña los muestra. |
| *nada ha cambiado* | Todas las fuentes respondieron con los valores que ya tenías. |
| *leído* | Otra lectura (un guardado u otro **Realinear**) leyó una fuente hace un momento, y LibreFolio usó esa lectura: el perfil está al día, pero no se muestra un recuento, porque puede que esa lectura ya guardara los valores nuevos antes. |
| *sin respuesta de …* | Algunas fuentes fallaron; las demás se guardaron. La lectura semanal lo intentará de nuevo. |
| *ningún enriquecedor activo* | Todos los enriquecedores del activo están desactivados o no configurados en esta instancia. |
| *no leído* | No se pudo leer nada: inténtalo de nuevo más tarde. |

Sin enriquecedores, **Realinear** aparece atenuado y tachado: su información emergente dice que elijas uno con **Configurar**.

## 🔁 Todos los perfiles juntos {: #refresh-all }

En la [página de Activos](../../index.md), una sincronización lee los precios y los enriquecedores a la vez:

- la ventana **Sincronizar todo**, y la ventana de **Sincronizar** de las filas seleccionadas, tienen una sección **Enriquecedores** debajo de los precios. El único botón **Iniciar** de la ventana sincroniza los precios y lee los enriquecedores de todos los activos que tengan alguno, también de un activo sin proveedor de precios (entonces **Iniciar** está activo solo para los enriquecedores). Si ningún activo tiene enriquecedores, la sección no se muestra;
- **Sincronizar** en una tarjeta o en una fila sincroniza los precios de ese activo y, cuando tiene enriquecedores, también los lee, con un aviso propio. La tarjeta gira hasta que ambas cosas han terminado.

Los enriquecedores se siguen eligiendo activo por activo. En la sección **Enriquecedores**:

- Cada fuente se lee lentamente, así que puede tardar unos minutos. No hay porcentaje que mostrar: mientras lee, la sección lo indica. Puedes cerrar la ventana: la lectura continúa y un aviso te lo indica cuando termina.
- Al final cada activo tiene su línea: cuántos datos se actualizaron, *nada ha cambiado* o qué fuente no dio respuesta. Un activo cuyas fuentes otra lectura leyó hace un momento (un guardado u otro **Realinear**) dice *leído*: puede que esa lectura ya guardara los valores nuevos, así que no aparece ningún recuento. Entonces el aviso final tampoco cuenta datos.

## 🧭 Ningún enriquecedor configurado {: #no-enricher }

Un activo sin enriquecedores muestra, en la parte superior de la pestaña, el recuadro **Ningún enriquecedor configurado**: los datos de la pestaña se escribieron a mano o llegaron al crear el activo, y nada los mantiene al día. Su botón **Configurar** abre el formulario del activo con la ventana **Enriquecedores del activo** ya abierta encima ([Elegir los enriquecedores](enrichers.md#choose-enrichers)).

## 🔗 Comprobar un valor en su fuente {: #enricher-sources }

En la parte inferior de la pestaña, el recuadro **Enriquecedores del activo** enumera los enriquecedores del activo en su orden, **#1**, **#2**…, cada uno con su icono y su nombre. El orden refleja su [prioridad](enrichers.md): para cada elemento, gana el primer enriquecedor que lo tenga.

Junto a cada enriquecedor:

- **Abrir** abre la página propia de esa fuente para este activo, en una pestaña nueva, para que puedas comprobar a simple vista un valor del perfil con la fuente. Por ejemplo, Borsa Italiana para IT0005634800 abre `https://www.borsaitaliana.it/borsa/search/scheda.html?code=IT0005634800&lang=it`.
- **Ninguna página para este activo** significa que no hay ninguna página que abrir. ESMA (FIRDS), un registro público, no tiene ninguna para un instrumento concreto. Un enriquecedor que ya no está instalado, o que el administrador ha desactivado (**Los proveedores activos** en [Configuración: Cuentas y búsqueda de activos](../../../../admin/configuration_accounts/index.md)), conserva su lugar en la lista pero no tiene enlace, y muestra su código en lugar de su nombre.

Un activo sin enriquecedores no tiene ese recuadro: consulta [Ningún enriquecedor configurado](#no-enricher).

---

## 🔗 Relacionado

- 🗂️ **[Clasificación](../classification.md)** — La distribución sectorial y geográfica en detalle
- ➕ **[Crear y editar](../../create-edit/index.md)** — El formulario del activo, donde se eligen los enriquecedores
- 🔌 **[Proveedores](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko y las demás fuentes
- 🕐 **[Planificador de datos de mercado](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Para administradores: el día y la hora de la lectura semanal
