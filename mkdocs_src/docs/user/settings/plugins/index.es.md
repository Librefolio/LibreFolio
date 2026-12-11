# 🧩 Configuración de plugins

La pestaña **Plugins** contiene lo que piden las fuentes de precios y de tipos de cambio: la clave API de una fuente de datos de pago, una región o una preferencia propia. Todos los usuarios la tienen; lo que puedes cambiar allí depende de [a quién pertenece el ajuste](personal-and-instance.md).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins"
         alt="La pestaña Plugins: el menú de la izquierda con Todos, Por configurar y las familias, cada una con su recuento; el campo de búsqueda; la familia Precios con los formularios de Borsa Italiana, CoinGecko, CSS Web Scraper, JustETF y Yahoo Finance, cada uno con su insignia, su configuración y su bloque Llamadas">
</div>

Abre **Configuración** (icono de engranaje en la barra lateral), luego **Plugins**, después de **Preferencias**; en un teléfono, la pestaña con el icono de pieza de puzle. El icono de libro en la parte superior de la pestaña abre esta guía.

---

## 📋 Qué enumera la pestaña {: #what-is-listed }

Aparecen todos los plugins que piden algo y todos los plugins que llaman a un servicio externo, por su bloque [Llamadas](calls.md).

Cada uno aparece bajo su familia, como **Precios** para los [proveedores de precios](../../assets/providers/index.md), **Tipos de cambio** para los [proveedores de tipos de cambio](../../fx/providers/index.md) e **Importaciones de brókeres** para los [plugins de importación de bróker](../../transactions/import/index.md). Se omite una familia que no tenga ningún plugin de este tipo.

Entre los plugins incluidos con LibreFolio:

| Plugin | Qué pide |
|---|---|
| **JustETF**, **Borsa Italiana** | Una [preferencia de búsqueda](search-preferences.md) personal |
| **CoinGecko** | Una [tarjeta de cuenta](../coingecko-key.md) (clave API y plan) y cierta configuración propia |
| **Banxico**, **BOK** (tipos de cambio) | Una clave; para Banxico, un token |
| **Generic CSV** (importación de bróker) | Un **Formato de las fechas** personal, el orden de día, mes y año en tus archivos ([Formato de las fechas](../../transactions/import/generic-csv.md#day-month-order)) |
| **Yahoo Finance**, la mayoría de los bancos centrales | Nada: solo su bloque **Llamadas** |

Un plugin añadido a tu instalación puede pedir más. El grupo **Herramientas** aparece solo para una [Herramienta](../../tools/index.md) con configuración propia, y ninguna la tiene. Cuando ningún plugin pide nada, la pestaña dice *Ningún plugin instalado pide ajustes.*

---

## 📚 En esta sección {: #in-this-section }

| Página | Qué cubre |
|---|---|
| 🧾 **[Un plugin, un formulario](form.md){: #form }** | Guardar, descartar, los mensajes de un guardado rechazado, [Usar el predeterminado](form.md#use-the-default){: #use-the-default } |
| 👥 **[Configuración personal y de toda la instancia](personal-and-instance.md){: #personal-and-instance }** | De quién es cada ajuste y [la configuración que establece el servidor](personal-and-instance.md#set-by-the-server){: #set-by-the-server } |
| 🔐 **[Secretos](secrets.md){: #secrets }** | Claves API y tokens: de solo escritura, reemplazar, borrar |
| 🚦 **[Configurado o por configurar](status.md){: #configured }** | La insignia de cada plugin y [lo que dice un ajuste con un problema](status.md#problems){: #problems } |
| 📊 **[Llamadas y sus límites](calls.md){: #calls }** | Cuántas llamadas ha hecho un plugin y los límites que establece un administrador |
| 🛠️ **[Configurar, desde un activo](configure.md){: #configure }** | El mismo formulario, abierto desde el diálogo del activo o desde **Buscar en línea** |
| 🔎 **[Preferencias de búsqueda](search-preferences.md){: #search-preferences }** | La moneda de JustETF y el idioma de Borsa Italiana, y [la 👑 en los resultados](search-preferences.md#crown){: #crown } |

---

## 🧭 El menú {: #menu }

A la izquierda de la pestaña, como en **Configuración global**, un menú elige lo que muestra la página:

- **Todos**: cada plugin una vez, bajo su familia. Las tarjetas de configuración compartida están solo en **Compartidos**; un plugin que usa una de ellas enlaza a ella.
- **Por configurar**: solo los plugins a los que todavía les falta algo. Aparece cuando hay alguno.
- Una familia: **Precios**, **Cambio**, **Importaciones** (los plugins de importación de bróker), **Herramientas**, **Perfil del activo** y **Compartidos** (una tarjeta de configuración que comparten varios plugins, como la [cuenta de CoinGecko](../coingecko-key.md)).

Cada entrada muestra cuántos plugins contiene; un punto ámbar marca una familia con un plugin por configurar. En un teléfono, el menú es la lista **Categoría** encima de la página. **Abrir**, en la fila de configuración compartida de un plugin, muestra la tarjeta incluso cuando el menú la oculta.

### 🔎 Búsqueda {: #search }

El campo **Buscar plugins o ajustes** conserva las tarjetas que contienen **todas las palabras** que escribes, en cualquiera de sus textos: nombre y código, descripción, y los nombres y descripciones de la configuración, en el idioma de la página.

- Las mayúsculas y los acentos no importan; la ortografía sí (*gecko*, no *geko*).
- Los números nunca se buscan: un recuento o un límite no es una palabra.

!!! example "Dos búsquedas"

    *swiss* encuentra el **Banco Nacional Suizo**, cuya descripción lo indica (*svizzera* en italiano). *gecko daily limit*
    encuentra solo la tarjeta de cuenta de **CoinGecko**: el plugin de precios de CoinGecko no tiene un límite propio.

Los números del menú siguen a la búsqueda, y sus entradas permanecen, con 0. Cuando no coincide nada, la página lo indica; dentro de una familia, un enlace busca en todas las familias.

La dirección de la página conserva la elección y la búsqueda, como en `…/settings/plugins?family=fx&q=swiss`: guárdala en marcadores o envíala, y **Atrás** vuelve a la elección anterior. El enlace de la ventana *por configurar* abre la página en el plugin correspondiente.

---

## 🔗 Relacionado {: #related }

- 🎛️ **[Preferencias de usuario](../preferences.md)** — Idioma, moneda base, tema y guías
- ⚙️ **[Resumen de configuración](../index.md)** — Cada pestaña de Configuración
- 📡 **[justETF](../../assets/providers/justetf.md)** y 🇮🇹 **[Borsa Italiana](../../assets/providers/borsa-italiana.md)** — Los dos proveedores con una preferencia de búsqueda
- 🔑 **[Obtener y establecer la clave de CoinGecko](../coingecko-key.md)** — Una cuenta compartida: la clave que usa cada plugin de CoinGecko
- 🛠️ **[Configuración de plugins para administradores](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Las variables del servidor, la clave de instancia y el cifrado de los secretos
- 🧩 **[Configuración de plugins para desarrolladores](../../../developer/architecture/patterns/plugin_settings/index.md)** — Cómo declara un plugin su configuración
