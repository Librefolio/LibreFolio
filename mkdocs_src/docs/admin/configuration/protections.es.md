# 🛡️ Protecciones del navegador y documentación de la API {: #protections-and-api-docs }

## `LIBREFOLIO_FRAME_PROTECTION` {: #librefolio-frame-protection }

Déjala sin establecer: solo las páginas propias de LibreFolio, y las que incluyas en la lista de más abajo, pueden mostrarlo en un marco. Consulta [Protección de marcos](../configuration_security/frame_protection.md#frame-protection).

**Valor predeterminado**: `true`.

Cada respuesta lleva `X-Frame-Options: SAMEORIGIN` y `Content-Security-Policy: frame-ancestors 'self'`. `false` quita ambas, y entonces cualquier página puede mostrar LibreFolio en un marco.

Valores válidos: `true` o `false`; `1`/`0`, `yes`/`no` y `on`/`off` también, sin distinguir mayúsculas de minúsculas; cualquier otro valor detiene el servidor al arrancar.

## `LIBREFOLIO_FRAME_ANCESTORS` {: #librefolio-frame-ancestors }

Las direcciones de otras páginas a las que se permite mostrar LibreFolio en un marco, como tu Home Assistant: separadas por comas, `http(s)://name[:port]`. Consulta [Mostrar LibreFolio en Home Assistant](../configuration_security/frame_protection.md#frame-home-assistant).

**Valor predeterminado**: ninguno.

Con una lista, `frame-ancestors` las nombra después de `'self'` y `X-Frame-Options` no se envía. Un valor que no es una dirección detiene el servidor al arrancar.

## `LIBREFOLIO_CSP_REPORT_ONLY` {: #librefolio-csp-report-only }

Déjala sin establecer en una instalación propia. `true` añade una segunda Content-Security-Policy, más amplia, a las páginas de la aplicación web, en modo de solo informe. Consulta [La política de solo informe](../configuration_security/report_only.md#csp-report-only).

**Valor predeterminado**: `false`.

Solo las páginas de la aplicación web, no la documentación ni la API. No bloquea nada: el navegador enumera en su consola de desarrollador lo que esa política bloquearía, sin enviar ningún informe a ninguna parte. La [Content-Security-Policy](../configuration_security/csp.md#csp) aplicada siempre sigue activa. Los mismos valores que `LIBREFOLIO_FRAME_PROTECTION`.

## `LIBREFOLIO_API_DOCS` {: #librefolio-api-docs }

Déjala sin establecer. `true` sirve las páginas de documentación de la API: Swagger UI en `/api/v1/docs`, ReDoc en `/api/v1/redoc`, esquema en `/api/v1/openapi.json`.

**Valor predeterminado**: `false`.

**`LIBREFOLIO_API_DOCS`** desactivada: las páginas responden `404`, en todos los perfiles y también con Docker (una instancia en uso no publica el mapa de su propia API).

- **Un navegador** que abre una de estas direcciones, otra dirección bajo `/api/` o una página de documentación que no existe bajo `/mkdocs/` se redirige a la aplicación (`/`).
- **Un programa** sigue recibiendo `404` con `{"detail": "Not Found"}`.
- **En la aplicación web**, una página que no existe te devuelve a la página de la que venías, o al Panel.

`./dev.py server --debug` la activa; las ejecuciones de prueba de LibreFolio la mantienen activada. Valores válidos: `true` o `false`; `1` y `0` también. La política propia de las páginas: [La Content-Security-Policy](../configuration_security/csp.md#csp).
