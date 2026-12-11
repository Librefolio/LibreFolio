# 🧩 Configuración de plugins

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins" alt="Configuración de plugins">
</div>

La pestaña **Plugins** contiene lo que solicitan las fuentes de precios y de tipos de cambio: la clave de API de una fuente de datos de pago, una región o una preferencia propia. Abre **Configuración** (el icono de engranaje de la barra lateral) y luego la pestaña **Plugins**, después de **Preferencias** (en un teléfono, la pestaña con el icono de pieza de puzle). Todos los usuarios la tienen; lo que puedes cambiar allí depende de [de quién sea el ajuste](personal-and-instance.md#personal-and-instance). El icono de libro de su parte superior abre esta página.

Se enumeran los plugins que piden algo y también cada plugin que llama a un servicio externo, por su bloque [Llamadas](calls.md#calls): en **Precios**, para los [proveedores de precios](../../assets/providers/index.md), en **Tipos de cambio**, para los [proveedores de tipos de cambio](../../fx/providers/index.md), y en **Importaciones**, para los [plugins de importación de brókeres](../../transactions/import/index.md), cada encabezado después del icono de su familia (un gráfico de columnas para precios, monedas para tipos de cambio); un encabezado que no tenga ningún plugin de ese tipo se omite.

De los plugins incluidos con LibreFolio, **JustETF** y **Borsa Italiana** tienen cada uno una preferencia personal de búsqueda (consulta [Preferencias de búsqueda](search-preferences.md#search-preferences)); otros plugins piden otra cosa: **CoinGecko** tiene una tarjeta de cuenta (clave de API y plan) y algunas opciones de configuración propias, y los proveedores de tipos de cambio **Banxico** y **BOK** necesitan cada uno una clave (un token para Banxico). El plugin de importación **CSV genérico** tiene un **Formato de las fechas** personal, el orden de día, mes y año en tus archivos ([Formato de fecha](../../transactions/import/generic-csv.md#day-month-order)). Los demás que llaman a un servicio externo, como **Yahoo Finance** y la mayoría de los bancos centrales para tipos de cambio, muestran solo su bloque **Llamadas**. Un plugin añadido a tu instalación puede pedir más. La pestaña también tiene un grupo **Herramientas**, para las [Herramientas](../../tools/index.md) que tienen configuración propia; ninguna de ellas la tiene todavía, por lo que hoy no lo verás. Cuando ningún plugin pide nada, la pestaña dice *Ningún plugin instalado solicita configuración.*

---

## 📚 En esta sección {: #in-this-section }

- **[🧾 Un plugin, un formulario](form.md){: #form }** — [↩️ Volver al valor predeterminado](form.md#use-the-default){: #use-the-default }
- **[👥 Configuración personal y de toda la instancia](personal-and-instance.md){: #personal-and-instance }** — [🔒 Establecido por el servidor](personal-and-instance.md#set-by-the-server){: #set-by-the-server }
- **[🔐 Secretos](secrets.md){: #secrets }**
- **[🚦 Configurado o por configurar](status.md){: #configured }** — [⚠️ Cuando un ajuste tiene un problema](status.md#problems){: #problems }
- **[📊 Llamadas y sus límites](calls.md){: #calls }**
- **[🛠️ Configurar desde un activo](configure.md){: #configure }**
- **[🔎 Preferencias de búsqueda: JustETF y Borsa Italiana](search-preferences.md){: #search-preferences }** — [👑 La corona en los resultados de JustETF](search-preferences.md#crown){: #crown }

---

## 🧭 El menú {: #menu }

A la izquierda de la pestaña, como en **Configuración global**, un menú elige lo que muestra la página:

- **Todos**, cada plugin una vez, bajo su familia (las tarjetas de configuración compartida no se repiten aquí: están en **Compartida**, y un plugin que lee una de ellas enlaza a esa tarjeta);
- **Por configurar**, solo los plugins a los que todavía les falta algo (aparece cuando hay alguno);
- una familia: **Precios**, **Tipos de cambio**, **Importaciones** (los plugins de importación de brókeres, con el icono de Transacciones), **Herramientas**, **Perfil de activo** y **Compartida** (una tarjeta de configuración que comparten varios plugins, como la [cuenta de CoinGecko](../coingecko-key.md)).

Cada entrada muestra cuántos plugins contiene; un punto ámbar marca una familia con un plugin por configurar. En un teléfono, el menú es la lista **Categoría** encima de la página. **Abrir** en la fila de configuración compartida de un plugin la muestra incluso cuando el menú la oculta.

### 🔎 Búsqueda {: #search }

El campo **Buscar plugins o configuración** situado encima de las tarjetas conserva las tarjetas que contienen **todas las palabras** que escribes, en cualquiera de sus textos: el nombre y el código del plugin, su descripción, y los nombres y descripciones de sus opciones de configuración, en el idioma de la página. Las mayúsculas y los acentos no importan; las palabras deben escribirse tal como son (*gecko*, no *geko*). Los números nunca se buscan: un recuento o un límite no es una palabra.

- *swiss* encuentra el **Banco Nacional Suizo**, cuya descripción lo dice (*svizzera* en italiano);
- *gecko daily limit* encuentra solo la tarjeta de la cuenta de **CoinGecko**: el plugin de precios de CoinGecko no tiene un límite propio.

Los números del menú siguen a la búsqueda, y sus entradas permanecen (con 0). Cuando no coincide nada, la página lo indica; dentro de una opción del menú, un enlace busca en todas las familias.

La dirección de la página conserva la opción y la búsqueda, como en `…/settings/plugins?family=fx&q=swiss`: puedes guardarla en marcadores o enviarla, y **Atrás** vuelve a la opción anterior. El enlace de la ventana *por configurar* abre la página en su plugin.

---

## 🔗 Temas relacionados

- 🎛️ **[Preferencias del usuario](../preferences.md)** — Idioma, moneda base, tema y guías
- ⚙️ **[Resumen de configuración](../index.md)** — Cada pestaña de Configuración
- 📡 **[justETF](../../assets/providers/justetf.md)** y 🇮🇹 **[Borsa Italiana](../../assets/providers/borsa-italiana.md)** — Los dos proveedores con una preferencia de búsqueda
- 🔑 **[Obtener y establecer la clave de CoinGecko](../coingecko-key.md)** — Una cuenta compartida: la clave que usa cada plugin de CoinGecko
- 🛠️ **[Configuración de plugins para administradores](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Las variables del servidor, la clave de la instancia y el cifrado de los secretos
- 🧩 **[Configuración de plugins para desarrolladores](../../../developer/architecture/patterns/plugin_settings/index.md)** — Cómo declara su configuración un plugin
