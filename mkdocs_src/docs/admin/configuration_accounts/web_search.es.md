# 🔎 Opcional: búsqueda web de nuevos activos {: #optional-web-search-for-new-assets }

Cuando creas un activo, también desde el asistente de importación de brókeres, y la búsqueda propia de un proveedor no encuentra nada,
LibreFolio puede encontrar la página del activo con una búsqueda web mediante la
biblioteca [`ddgs`](https://pypi.org/project/ddgs/). Está activa de forma predeterminada y nunca se usa para las
actualizaciones de precios.

**Dónde**: en el `.env` de LibreFolio: descomenta una línea de `.env.example` para cambiar una. Todas opcionales. Después reinicia
LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

| Variable | Predeterminado | Qué hace |
| --- | --- | --- |
| `LIBREFOLIO_WEB_LINK_FINDER_ENABLED` | `1` | `0` desactiva la búsqueda web; la búsqueda propia de los proveedores sigue funcionando. |
| `LIBREFOLIO_WEB_LINK_FINDER_ENGINE` | `ddgs` | `ddgs` no necesita configuración. `apikey` está reservado para un servicio de búsqueda de pago y aún no devuelve resultados. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_REGION` | `wt-wt` | Región de búsqueda. `wt-wt` (mundial) evita que los sitios nacionales como Borsa Italiana queden relegados. Ejemplos: `it-it`, `us-en`. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND` | `auto` | Motores que consulta `ddgs`: `auto` los rota para la mayor cobertura; una lista como `google,bing,duckduckgo` da resultados más estables. |
| `LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT` | `6` | Límite de tiempo de una búsqueda, en segundos: como mínimo `1`. Cualquier otro valor significa el predeterminado. |
| `LIBREFOLIO_WEB_LINK_FINDER_MAX` | `5` | Máximo de enlaces devueltos por una búsqueda: un número entero, como mínimo `1`. Cualquier otro valor significa el predeterminado. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | _vacío_ | Clave para el motor `apikey`. `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` la lee de un archivo en su lugar: consulta [Secretos](../configuration_secrets/secrets.md#secrets). |

??? tip "🔁 Los resultados cambian entre intentos — cuando un activo conocido a veces no se encuentra"

    Con `auto`, cada búsqueda puede llegar a motores distintos, así que la misma consulta puede ir mejor o peor
    de un intento a otro. Vuelve a intentarlo una vez, o define
    `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND=google,bing,duckduckgo`.
