# 🖼️ Protección de marcos {: #frame-protection }

Decide si una página en **otra dirección** puede mostrar LibreFolio en un marco. Otra dirección es otro nombre de
host, o el mismo en otro puerto: un panel de Home Assistant en `http://homeassistant.local:8123` que muestra
LibreFolio desde `http://homeassistant.local:6040`.

| `LIBREFOLIO_FRAME_PROTECTION` | Efecto |
| --- | --- |
| `false`, el valor predeterminado en una instalación propia | Cualquier página puede mostrar LibreFolio en un marco. |
| `true` | Solo las páginas propias de LibreFolio pueden mostrarlo en un marco; en cualquier otro sitio, el navegador se niega a mostrarlo. |

**Cuándo activarla:** en una instalación propia, déjala desactivada si alguna página tuya muestra LibreFolio en un
marco, como un panel de Home Assistant: con el interruptor activado, el navegador se negaría a mostrarlo ahí. Si
ninguna página tuya lo hace, actívala: ningún otro sitio podrá mostrar LibreFolio dentro de sus propias páginas.

1. **En el archivo `.env`**, añade:

    ```env
    LIBREFOLIO_FRAME_PROTECTION=true
    ```

2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
   Cada respuesta lleva ahora `X-Frame-Options: SAMEORIGIN` y `Content-Security-Policy: frame-ancestors 'self'`, la
   misma regla en la cabecera antigua y en la nueva.

Con el interruptor activado:

- el mismo `Content-Security-Policy` también lleva las tres reglas que [LibreFolio aplica en sus páginas](csp.md#csp) en
  todos los perfiles (`object-src 'none'`, `base-uri 'self'`, `form-action 'self'`): no dependen de este interruptor.
  Un PDF conserva solo `frame-ancestors 'self'`, de modo que el navegador aún puede mostrarlo;
- una respuesta `304 Not Modified` recibe solo `X-Frame-Options`, para que el navegador conserve la política de la
  copia que ya tiene.

Es la comprobación `platform.frame_protection` de las [comprobaciones al arrancar](startup_checks.md#startup-checks). Siempre pasa, y
el registro no dice nada al respecto; **Configuración › Administración › Seguridad** la incluye entre las
[comprobaciones superadas](../settings/security_tab.md#security-passed):

| Interruptor | La pestaña dice |
| --- | --- |
| Activado | *Solo las páginas propias de LibreFolio pueden mostrarlo en un marco.* |
| Desactivado, en una instalación propia | *Las páginas en otra dirección, como tus paneles, pueden mostrar LibreFolio en un marco: el valor predeterminado de una instalación propia.* |
