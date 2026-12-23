# ⏹️ Detener el servidor {: #shutdown }

Cuando se le pide que se detenga, el servidor debe hacerlo dentro del **presupuesto de apagado**: 8 segundos salvo
que lo cambies, contados desde la señal (SIGTERM de `docker stop`, `docker compose down` o un reinicio; SIGINT de
Ctrl+C).

**Dónde:** en el **archivo `.env`**.

## `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS` {: #librefolio-shutdown-timeout-seconds }

El presupuesto de apagado, en segundos. Súbelo junto con el tiempo del propio contenedor (aviso más abajo).

**Predeterminado**: `8`.

Un número entero de `2` a `600`, o `0` para indicar que no hay límite. Un valor que no se puede usar no detiene el servidor, a diferencia de las
[opciones principales](../configuration/index.md#main-options): el registro dice
`Shutdown budget setting cannot be used: the default applies`, y el presupuesto se queda en 8 segundos.

## `UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN` {: #uvicorn-timeout-graceful-shutdown }

Cuántos segundos espera uvicorn, el servidor web, a las peticiones en curso.

**Predeterminado**: 3/8 del presupuesto: `3` con el presupuesto predeterminado.

La imagen de Docker y `./dev.py server` lo calculan a partir del presupuesto. Un valor propio prevalece: mantenlo por debajo del presupuesto, que sigue contando para la detención completa.

## ⏱️ Cómo se gasta el presupuesto {: #budget }

En este orden:

1. **Peticiones en curso**: el servidor web no acepta nuevas y da a las que ya se están ejecutando 3/8 del
   presupuesto, 3 segundos por defecto. Luego cancela las que siguen ejecutándose, como una importación larga de
   bróker: lo que no habían guardado aún vuelve al estado anterior (rollback), y se repiten cuando LibreFolio
   vuelve.
   Un plan de las Herramientas que se está calculando no espera: termina enseguida, con la señal. La página conserva
   el plan que ya muestra, o dice que el servicio no está disponible y propone reintentar.
2. **El trabajo propio del servidor**: las sincronizaciones programadas, los procesos worker, las cachés… se detienen
   uno tras otro, cada uno dentro del tiempo restante. El último paso termina los procesos hijos que aún se ejecutan
   (importaciones de bróker, simulaciones de riesgo, Herramientas): ninguno sobrevive al servidor.
3. **Presupuesto agotado**: si algo todavía retiene el servidor, termina de todos modos con [estado de salida 75](#exit-status), y el
   registro dice qué seguía ejecutándose: `Shutdown budget exhausted: ending the process`.

!!! warning "🐳 Da al contenedor más tiempo que el presupuesto"

    Docker da a un contenedor 10 segundos para detenerse, y luego lo mata: el presupuesto predeterminado de 8
    segundos encaja. Si aumentas `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS`, da al contenedor al menos 2 segundos más; de
    lo contrario, Docker mata el servidor a los 10 segundos, sea cual sea su presupuesto.

    **En `docker-compose.yml`**, en el servicio `librefolio`, deja el resto como está y añade:

    ```yaml
    services:
      librefolio:
        stop_grace_period: 32s  # for LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS=30
    ```

    Luego ejecuta `docker compose up -d`.

`./dev.py server` mantiene ese margen por sí mismo: después de un Ctrl+C espera hasta el presupuesto más 2 segundos y
luego termina el servidor ([Iniciar el servidor](../cli_tools/server.md#start-the-server)).

## 🚦 Estado de salida {: #exit-status }

El código con el que termina el proceso del servidor, o su contenedor.
`docker inspect -f '{{.State.ExitCode}}' librefolio` lo muestra.

| Estado de salida | Qué ha pasado |
| --- | --- |
| `143` | Detenido a tiempo por SIGTERM: `docker stop`, `docker compose down` |
| `130` | Detenido a tiempo por SIGINT: Ctrl+C |
| `0` | Detenido con varios procesos del servidor (`--workers`) |
| `75` | Se agotó el presupuesto de apagado, en una parada o en el reinicio que aplica una restauración. No hay nada roto: vuelve a iniciarlo |
| `3`, `1` | El servidor no pudo iniciarse: el registro dice por qué |
| `137` | Matado: el contenedor tenía menos tiempo que el presupuesto, o se agotó la memoria |

??? info "Con varios procesos del servidor"

    Cada proceso tiene su propio presupuesto. El que lo agota se termina solo: el servidor se detiene igualmente con `0`,
    y solo el registro dice `Shutdown budget exhausted: ending the process`.
