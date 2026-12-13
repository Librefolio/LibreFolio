# 🎛️ Preferencias de usuario

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="user-preferences" alt="La pestaña Preferencias: Visualización, Moneda, Apariencia e Introducción a la izquierda, y después Idioma, Moneda predeterminada, Tema, Forma de las líneas y la tarjeta Introducción y guías">
</div>

La pestaña **Preferencias** controla **cómo se ve y se comporta la aplicación para ti** — los cambios se aplican solo a tu cuenta. Tu identidad (nombre de usuario, correo electrónico, avatar, contraseña) reside, en su lugar, en la pestaña **[Perfil](profile/index.md)**.

## ⚙️ Los ajustes {: #settings }

Elige una categoría en la barra lateral —en un teléfono, en el menú **Categoría**— para mostrar solo su configuración;
**Toda la configuración** muestra todo.

Cada ajuste parte de un valor predeterminado que tu administrador elige para toda la instancia; un cambio se aplica en cuanto lo
**guardas**.

### 🌍 `Idioma` {: #language }

El idioma de la interfaz: 🇬🇧 English, 🇮🇹 Italiano, 🇫🇷 Français o 🇪🇸 Español, en la categoría **Visualización**. Se aplica en cuanto lo guardas y también decide cómo se escriben los números y las fechas.

**Predeterminado**: el idioma predeterminado de la instancia, inglés salvo que tu administrador lo haya cambiado
([Idioma predeterminado](../../admin/settings/what_each_setting.md#setting-default-language)).

!!! info "🌍 Los números y las fechas siguen el idioma de la interfaz"

    Los importes, los porcentajes y las fechas se escriben tal como los escribe el idioma de la interfaz: por ejemplo, `14.788,01` y
    `12 ott 2026` en italiano, `14 788,01` y `12 oct. 2026` en francés, `14.788,01` y `12 oct 2026` en español.

    Tu navegador solo añade su región, y únicamente cuando usa el mismo idioma. En inglés, un navegador configurado en inglés de EE. UU. escribe `14,788.01` y `Oct 12, 2026`; un navegador en otro idioma recibe el formato británico, `14,788.01` y `12 Oct 2026`.

### 💰 `Moneda predeterminada` {: #default-currency }

Tu propia moneda base, en la categoría **Moneda**. El panel, la página de Brókers y la página de cada bróker, así como la pestaña **Correlación** de la página de Activos, se abren en ella, y la exportación IA de un par FX también la usa; una moneda que elijas en el panel se mantiene durante la sesión. También se propone cuando creas algo nuevo: un activo, el primer saldo de efectivo de un bróker nuevo, un plan PAC. Este menú incluye todas las monedas.

**Predeterminado**: la moneda predeterminada de la instancia, EUR salvo que tu administrador la haya cambiado
([Moneda predeterminada](../../admin/settings/what_each_setting.md#setting-default-currency)).

### 🎨 `Tema` {: #theme }

☀️ Claro, 🌙 Oscuro o 🖥️ Automático (sigue tu sistema operativo), en la categoría **Apariencia**. Se guarda con tu cuenta, así que te acompaña en todos los navegadores y dispositivos. El botón de sol/luna de la cabecera sigue cambiando el tema solo en este navegador.

**Predeterminado**: el tema predeterminado de la instancia, Automático salvo que tu administrador lo haya cambiado
([Tema predeterminado](../../admin/settings/what_each_setting.md#setting-default-theme)). Hasta que elijas uno, se muestra una insignia **Global** junto a él; el botón **↺** junto a un tema que hayas elegido vuelve a ese valor predeterminado una vez que **guardas**.

### 📈 `Forma de las líneas` {: #line-shape }

La forma de cada línea de los gráficos: segmentos, escalones o una curva suave. Un gráfico concreto puede tener su propia forma en sus ajustes del gráfico. Cómo se ven las formas: **[Gráficos del panel](../dashboard/charts/growth.md#line-shape)**.

**Predeterminado**: la forma de línea predeterminada de la instancia, segmentos salvo que tu administrador la haya cambiado
([Forma de línea predeterminada de los gráficos](../../admin/settings/what_each_setting.md#setting-default-chart-line-shape)). Hasta que elijas una, se muestra una insignia **Global** junto a ella; **↺** vuelve a ese valor predeterminado una vez guardada.

!!! tip "Menús de moneda en el panel y en las páginas de activos"

    Los menús de moneda del **panel** y de una página de activos son más cortos que **Moneda predeterminada**: solo ofrecen las monedas de tus pares FX, y **Crear forex…** al final de la lista añade un par que falte. Consulta **[Panel](../dashboard/index.md)**.

## 💾 Guardar, deshacer y restablecer

Cada campo mantiene su propio estado:

- Al cambiar un campo, aparecen **Guardar** y **Deshacer**; la cabecera ofrece **Guardar todo** y **Deshacer todo**
  para todos los campos modificados.
- Cuando un valor guardado difiere del **valor predeterminado de la instancia** (establecido por tu administrador en
  [Configuración global](../../admin/settings/index.md)), aparece un botón naranja **Restablecer al valor predeterminado**: devuelve
  el valor predeterminado al campo, listo para guardar. **Restablecer todo a los valores predeterminados** lo hace para todos
  los campos.

---

## 🧭 Introducción y guías {: #onboarding-and-guides }

La categoría **Introducción** enumera todas las guías, agrupadas por dónde aparecen. Cada una muestra su
estado — **Pendiente**, **Completada** u **Omitida** — y la versión que has visto.
**Nueva versión por ver** significa que hay contenido actualizado esperando: la guía se inicia de nuevo la próxima vez que
llegues a ella.

| Grupo | Guías |
|---|---|
| **Configuración** | Configuración de bienvenida |
| **Recorrido principal** | Recorrido rápido |
| **Transacciones** | Resumen de transacciones, Guía para añadir transacciones, Resumen del espacio de trabajo masivo, Guía de importación |
| **Brókers** | Resumen de brókers, Guía del bróker, Guía de detalles del bróker |
| **FX** | Resumen de FX, Guía de FX, Guía de detalles de pares FX |
| **Activos** | Resumen de activos, Guía del activo, Guía de detalles del activo |
| **Herramientas** | Página de herramientas |

### 🔁 Repetir una guía

- **Configuración de bienvenida** y **Recorrido rápido** — **Repetir** las inicia de inmediato.
- Cualquier otra guía — **Repetir en el próximo disparador** la deja preparada: se inicia la próxima vez que abras su
  página, formulario, asistente o espacio de trabajo. **Cancelar activación** lo revierte.
- **Repetir todo** deja preparadas todas las guías y abre primero la página de bienvenida.

Una repetición nunca cambia el estado guardado, y las guías nunca hacen clic ni guardan por ti. Una excepción: en
una repetición de la bienvenida, **Continuar** guarda el idioma, la moneda y la imagen que elegiste (**Salir del recorrido**
sale sin guardar).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="onboarding-replay" alt="La categoría Introducción de Preferencias: Introducción y guías con Repetir todo; Configuración y Recorrido principal desplegados, cada guía con su insignia Completada, Vista v1 · actual v1 y Repetir; las demás áreas plegadas con sus recuentos">
</div>

??? info "🧩 Guía de importación y resumen del espacio de trabajo masivo — guías con pasos"

    Despliega la fila de cualquiera de las dos guías para ver cada paso con su propio estado. Un paso opcional de importación
    (**Unificar identidades de activos**, **Resolver filas marcadas**, **Elegir entre duplicados**, **Alinear con el banco**) permanece **Pendiente**
    hasta que una importación lo necesite por primera vez.

    En estas dos guías, **✕** omite solo el paso actual: el siguiente comienza cuando el asistente o
    el espacio de trabajo llega a él. En una repetición, **✕** elimina el paso de la repetición sin cambiar
    su estado guardado.

??? note "💾 Dónde se guarda una repetición — solo en este navegador"

    Una repetición se guarda en este navegador, para tu cuenta: una a medias sobrevive a una recarga,
    al cierre del navegador, o a cerrar sesión y volver a entrar. No se comparte con otras cuentas,
    navegadores ni dispositivos.

    Termina cuando la finalizas o sales de ella, la cancelas aquí, o una actualización trae una
    versión más reciente de la guía — y entonces también se cierra en tus otras pestañas abiertas.

Si no se puede cargar la lista de guías, esta sección muestra su propio botón **Reintentar**.

---

## 🙈 Modo privacidad {: #privacy-mode }

El modo privacidad oculta cuánto posees mientras otra persona puede ver tu pantalla — un compañero que pasa por
detrás, una pantalla compartida, un proyector. No es un campo de esta pestaña: es el **botón del ojo** de la
cabecera de la página, arriba a la derecha, junto a los botones de tema e idioma.

- :material-eye-outline: **Ocultar importes** — los importes son visibles; haz clic para ocultarlos.
- :material-eye-off-outline: **Mostrar importes** — el modo privacidad está activado; haz clic para volver a mostrar los importes.

El cambio se aplica al instante en la página en la que estás, sin recargar, y el modo privacidad permanece activado mientras
navegas entre páginas y tras una recarga, hasta que lo desactives. No debe confundirse con el icono del ojo de una
**barra de herramientas de tabla**, que muestra u oculta columnas de la tabla.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="El panel con el modo privacidad activado: el botón del ojo tachado en la cabecera, los importes de las tarjetas de KPI y de los Saldos de efectivo mostrados como ••• con su signo y su moneda, los porcentajes aún legibles y el eje de Crecimiento de la cartera enmascarado">
</div>

### 🔒 Qué se oculta

El modo privacidad sustituye el **número** de un importe por `•••`. La moneda siempre se mantiene, y también
el signo, de modo que una ganancia sigue leyéndose como ganancia y una pérdida como pérdida:

| Normalmente | Con el modo privacidad |
|---|---|
| `1,234.56 € 🇪🇺 EUR` | `••• € 🇪🇺 EUR` |
| `-1,234.56 € 🇪🇺 EUR` | `-••• € 🇪🇺 EUR` |
| `€1,234.56` o `1234,56 €` | `€•••` o `••• €` |
| `—` (sin valor) | `—` |

`•••` son siempre los mismos tres puntos —incluso desaparecen la **K** o la **M** de una cifra abreviada—, así que
nunca revela el orden de magnitud. Afecta a:

- **Panel**, **Brókers** y los **paneles de riesgo** — sus importes: las tarjetas de KPI, los Saldos de efectivo,
  la información emergente de Asignación, las tarjetas de bróker y la página de detalles del bróker.
- **[Posiciones](../dashboard/positions/index.md)** y
  **[Análisis de lotes FIFO](../dashboard/positions/lots.md)** — todos los importes excepto los
  precios por unidad, en las tablas, el modal de Detalle del lote y los gráficos, y las cantidades que posees
  (la columna **Cantidad** de Posiciones, las cantidades de los lotes). Un lote parcialmente cerrado muestra su parte abierta, por
  ejemplo `••• (60%)`.
- **Transacciones** — el importe en efectivo de cada transacción.
- **[Asignador PAC](../tools/pac-allocator/result.md)** — todos los importes y
  cantidades del resultado, y los límites de compra de una ruta.

### 👀 Qué permanece visible

Los números que no indican **cuánto posees** siguen siendo legibles, para que puedas seguir trabajando:

- la **moneda** de cada importe oculto, los **porcentajes** (rentabilidades, pesos, cuotas de asignación,
  rendimiento sobre coste) y los **tipos de cambio**;
- los **precios por unidad** — precios de mercado, las columnas **Precio** y **Coste medio** de Posiciones, los
  precios de los lotes y las líneas de precio del gráfico PMC / Precio de mercado;
- los **recuentos, las fechas y los nombres**, y los **eventos de activos** como un dividendo o un desdoblamiento, que describen
  el activo y no tu cartera;
- las **cantidades de la lista de Transacciones** — una elección deliberada, aunque una cantidad multiplicada por
  el precio público insinúe el tamaño de una operación;
- los números dentro de los **campos de edición**, por ejemplo mientras añades o editas una transacción: un campo que
  no puedes leer es un campo que no puedes editar.

### 🌐 Dónde se guarda el ajuste

El modo privacidad pertenece a **este navegador**, no a tu cuenta: tiene que ver con la pantalla que alguien puede
estar mirando.

- Está desactivado hasta que lo activas. Cerrar sesión o cambiar de cuenta lo deja como está, y no te
  sigue a otro navegador ni dispositivo.
- Otras pestañas de LibreFolio ya abiertas en este navegador adoptan el cambio cuando las recargas.
- Si el navegador bloquea el almacenamiento del sitio, el modo privacidad sigue funcionando en esta pestaña, pero puede volver a estar
  desactivado tras una recarga.

!!! warning "Lo que el modo privacidad no cubre"

    - La **[exportación IA](../ai-export/index.md)** copia las cifras reales al portapapeles incluso con
      el modo privacidad activado. Revisa el texto antes de compartirlo.
    - **Las descargas y los archivos exportados** contienen las cifras reales.
    - Oculta lo que está **dibujado en la pantalla**. Las cifras siguen llegando a tu navegador, así que no es
      una protección contra alguien que pueda usar tu dispositivo o sus herramientas de desarrollador.
    - Algunas cifras todavía pueden **deducirse**: el signo distingue una ganancia de una pérdida, y cuando tienes
      una sola unidad de un activo, su precio visible es su valor.

---

## 🔗 Relacionado

- 👤 **[Perfil](profile/index.md)** — Nombre de usuario, correo electrónico, avatar, contraseña, eliminar cuenta
- ⚙️ **[Resumen de configuración](index.md)** — Resumen de la configuración general
- ℹ️ **[Acerca de](about/index.md)** — Información de versión, plugins y registro de cambios
- 🛡️ **[Configuración global](../../admin/settings/index.md)** — Opciones del administrador y planificador
- 🛠️ **[Componentes de configuración](../../developer/frontend/components/features/settings/index.md)** — Cómo se construyen esta pestaña y su lista de Introducción (para desarrolladores)
