# 🔎 Opcional: búsqueda web de nuevos activos {: #optional-web-search-for-new-assets }

Cuando creas un activo, también desde el asistente de importación de brókeres, y la búsqueda propia de un proveedor no encuentra nada,
LibreFolio puede encontrar la página del activo con una búsqueda web mediante la
biblioteca [`ddgs`](https://pypi.org/project/ddgs/). Está activa de forma predeterminada y nunca se usa para las
actualizaciones de precios.

**Dónde**: en el `.env` de LibreFolio: descomenta una línea de `.env.example` para cambiar una. Todas opcionales. Después reinicia
LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

## `LIBREFOLIO_WEB_LINK_FINDER_ENABLED` {: #librefolio-web-link-finder-enabled }

`0` desactiva la búsqueda web; la búsqueda propia de los proveedores sigue funcionando.

**Predeterminado**: `1`.

## `LIBREFOLIO_WEB_LINK_FINDER_ENGINE` {: #librefolio-web-link-finder-engine }

El motor de búsqueda. `ddgs` no necesita configuración. `apikey` está reservado para un servicio de búsqueda de pago y aún no devuelve resultados.

**Predeterminado**: `ddgs`.

## `LIBREFOLIO_WEB_LINK_FINDER_DDGS_REGION` {: #librefolio-web-link-finder-ddgs-region }

Región de búsqueda. `wt-wt` (mundial) evita que los sitios nacionales como Borsa Italiana queden relegados.

**Predeterminado**: `wt-wt`.

Ejemplos: `it-it`, `us-en`.

## `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND` {: #librefolio-web-link-finder-ddgs-backend }

Motores que consulta `ddgs`: `auto` los rota para la mayor cobertura; una lista como `google,bing,duckduckgo`
da resultados más estables.

**Predeterminado**: `auto`.

??? tip "🔁 Los resultados cambian entre intentos — cuando un activo conocido a veces no se encuentra"

    Con `auto`, cada búsqueda puede llegar a motores distintos, así que la misma consulta puede ir mejor o peor
    de un intento a otro. Vuelve a intentarlo una vez, o define
    `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND=google,bing,duckduckgo`.

## `LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT` {: #librefolio-web-link-finder-timeout }

Límite de tiempo de una búsqueda, en segundos.

**Predeterminado**: `6`.

Como mínimo `1`. Cualquier otro valor significa el predeterminado.

## `LIBREFOLIO_WEB_LINK_FINDER_MAX` {: #librefolio-web-link-finder-max }

Máximo de enlaces devueltos por una búsqueda.

**Predeterminado**: `5`.

Un número entero, como mínimo `1`. Cualquier otro valor significa el predeterminado.

## `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` {: #librefolio-web-link-finder-api-key }

Clave para el motor `apikey`. Consulta [Secretos](../configuration_secrets/secrets.md#secrets).

**Predeterminado**: vacío.

`LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` la lee de un archivo en su lugar.
