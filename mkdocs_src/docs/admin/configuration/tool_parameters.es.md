# 💻 Parámetros establecidos por las herramientas {: #parameters-set-by-the-tools }

`./dev.py` y Docker Compose los establecen por ti: cámbialos solo si sabes por qué.

## `HOST` {: #host }

Dirección en la que escucha `./dev.py server`; `127.0.0.1` acepta solo conexiones locales. Docker Compose siempre usa `0.0.0.0`.

**Valor predeterminado**: `0.0.0.0`.

## `LIBREFOLIO_LOG_LEVEL` {: #librefolio-log-level }

Sustituye a `LOG_LEVEL` cuando se establece; `./dev.py server --debug` y `./dev.py server --test` la establecen en `DEBUG`.

**Valor predeterminado**: no establecida: decide [`LOG_LEVEL`](server.md#log-level).

## `LIBREFOLIO_API_DOCS` {: #api-docs-debug }

Establecida en `1` por `./dev.py server --debug`, que activa las páginas de documentación de la API ([`LIBREFOLIO_API_DOCS`](protections.md#librefolio-api-docs)).

**Valor predeterminado**: `false`.

## `LIBREFOLIO_NO_SCHEDULER` {: #librefolio-no-scheduler }

Cualquier valor no vacío, `0` incluido, desactiva las sincronizaciones programadas de precios y de tipos de cambio. La establece `./dev.py server --no-scheduler`.

**Valor predeterminado**: no establecida: las sincronizaciones se ejecutan.

## `LIBREFOLIO_TEST_MODE` {: #librefolio-test-mode }

`1`, `true`, `on` o `yes`, sin distinguir mayúsculas de minúsculas y sin contar los espacios alrededor, cambia a la carpeta de datos de prueba. Solo para las ejecuciones de prueba de LibreFolio: `./dev.py server --test` y los ejecutores de pruebas la establecen, y `./dev.py server` la desactiva.

**Valor predeterminado**: no establecida: la carpeta de datos de producción.

Un servidor iniciado sin `./dev.py` (`uvicorn` directamente, una unidad de servicio) la toma de su propio entorno. En una instancia en uso, fuera del ejecutor de pruebas, las [comprobaciones de arranque](../configuration_security/startup_checks.md#startup-checks) la señalan como un error.

## `LIBREFOLIO_TEST_DATA_DIR` {: #librefolio-test-data-dir }

Carpeta de los datos de prueba; no puede solaparse con la de producción.

**Valor predeterminado**: `./backend/data/test`.
