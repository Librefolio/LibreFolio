# 🔒 Privacidad de esta guía

Esta página trata de la guía que estás leyendo: el sitio web público y la copia incluida en una instalación de LibreFolio en
`/mkdocs/`. La aplicación guarda sus propios datos y establece sus propias conexiones, que esta página no cubre.

Quien gestiona una instalación puede leer todo lo que contiene. Puedes llevarte una copia de tus datos con
**Descargar mis datos**, en tu [perfil](../user/settings/profile/index.md#your-data). Si gestionas una instalación,
lee [Privacidad para quien aloja](../admin/privacy_for_hosts.md).

La guía no tiene herramientas de analítica y no instala cookies. La búsqueda se ejecuta en tu navegador.

---

## 💾 Lo que la guía guarda en tu navegador

| Nombre | Lo que recuerda |
|---|---|
| `….__palette` | El tema claro u oscuro |
| `gallery-lang` | El idioma de las capturas de pantalla |
| `librefolio-locale`, `librefolio-theme` | Tu idioma y tu tema, compartidos con la aplicación |
| `lf-docs-search-all-languages` | Si la búsqueda mira en todos los idiomas |
| `….__source` | Las cifras de GitHub en la parte superior de la página |
| `lf-docs-search-query`, `docs-scroll-pct` | Tu búsqueda y tu posición en la página, mientras se recarga |

`…` representa la dirección de la guía, por ejemplo `/mkdocs/`.

Las dos últimas filas se olvidan al cerrar la pestaña; las demás permanecen hasta que borres los datos del sitio.

Dentro de una instalación, la guía y la aplicación comparten la misma dirección, así que la guía lee el tema y el idioma de la aplicación.

---

## 🌐 Otros sitios que contacta tu navegador

Cada uno de estos sitios puede ver tu dirección IP, tu navegador y la dirección del sitio que aloja la guía.

| Sitio | Cuándo | Para qué |
|---|---|---|
| GitHub (`api.github.com`) | En cualquier página | Estrellas, forks y última versión en la parte superior |
| GitHub (`raw.githubusercontent.com`, `api.github.com`) | En la página de inicio, junto a las cifras de descargas | Estadísticas de descargas |
| Un banco central, un bróker o un servicio de precios | Cuando la guía no tiene una copia de su logotipo (unos pocos sitios), o cuando no se carga ni la copia de la guía ni la de la guía pública | Ese logotipo |

La guía muestra sus propias copias de los logotipos de bancos, brókeres y servicios de precios, así que leer sobre uno de ellos
no contacta con su sitio. La excepción son los pocos sitios que no permiten que la guía guarde una copia.

Un sitio que envía un archivo a tu navegador también puede instalar sus propias cookies.

Un enlace a otro sitio solo contacta con ese sitio cuando haces clic en él.

### 🏠 Una copia dentro de una instalación

Es tu propio servidor el que envía estas páginas, y quien lo administra decide qué registra. El navegador también contacta con:

- **La guía pública** (`librefolio.github.io`), en cada página, para obtener la lista de páginas de cada idioma.
- **La guía pública** de nuevo para las capturas de pantalla y los logotipos que la copia no contiene, como las capturas de
  pantalla en la imagen Docker ligera.
- **jsDelivr** para fórmulas y diagramas, solo si los propios archivos de la guía para ello no se cargan.

---

## 🌍 El sitio web público

La guía pública está alojada en GitHub Pages. GitHub registra y almacena la dirección IP de cada visitante por motivos de
seguridad, tanto si el visitante ha iniciado sesión en GitHub como si no
([descripción de GitHub](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection)).

La forma en que GitHub trata esos datos está en la
[Declaración de privacidad de GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).
