# 🔤 Dos cuentas con la misma dirección de email {: #email-case-conflict }

Una dirección de email pertenece a una sola cuenta, sean cuales sean sus mayúsculas.

Si la base de datos de una versión anterior tiene dos cuentas con direcciones que solo difieren en mayúsculas (`Anna@example.com` y `anna@example.com`), la actualización se detiene en la migración que comprueba esto y el servidor no arranca.

Las migraciones anteriores quedan aplicadas, no se cambia ninguna cuenta y el siguiente arranque continúa desde ahí. El registro (o la salida de `db upgrade`) termina con un resumen entre dos líneas de separación: el motivo, qué escribir y la página de la guía sobre la base de datos. Nombra las cuentas por id y nombre de usuario, nunca por dirección; un `;` separa un grupo del siguiente:

```text
==============================================================================
LibreFolio did not start: its database could not be upgraded.

Email addresses must be unique regardless of case (release 1.3), and these
accounts share one apart from upper and lower case: #3 'anna', #8 'anna_work'.
…
```

LibreFolio nunca fusiona dos cuentas: da otra dirección a todas las cuentas de cada grupo menos a una y luego vuelve a iniciar LibreFolio.

=== "En el host"

    En la terminal del servidor, en la carpeta de LibreFolio:

    ```bash
    pipenv run ./dev.py user set-email <username> <new_email>
    ```

=== "Docker"

    En la carpeta de `docker-compose.yml`. El servidor es el proceso principal del contenedor, así que el contenedor no se mantiene en marcha y `docker compose exec` no sirve: usa un contenedor puntual.

    ```bash
    docker compose stop librefolio
    docker compose run --rm librefolio python dev.py user set-email <username> <new_email>
    docker compose start librefolio
    ```
