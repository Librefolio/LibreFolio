# 📋 La política de solo informe {: #csp-report-only }

`LIBREFOLIO_CSP_REPORT_ONLY` añade a las páginas de la aplicación web una segunda política, **más amplia** que la
[Content-Security-Policy](csp.md#csp) aplicada: también dice de dónde puede cargar una página imágenes, estilos, fuentes y
marcos. Es de solo informe: el navegador no bloquea nada y enumera lo que queda fuera de ella en su consola de
desarrollador, y en ningún otro lugar. La política aplicada sigue activa sea cual sea el valor.

| `LIBREFOLIO_CSP_REPORT_ONLY` | Efecto |
| --- | --- |
| `false`, el valor predeterminado en una instalación propia | Ninguna política de solo informe. |
| `true` | Las páginas de la aplicación web llevan `Content-Security-Policy-Report-Only`. |

**Cuándo activarla:** en una instalación propia no hace falta: tus usuarios no ven ninguna diferencia. Actívala para
ver, en la consola de desarrollador del navegador, qué bloquearía una política de este tipo en tu instancia.

1. **En el archivo `.env`**, añade:

    ```env
    LIBREFOLIO_CSP_REPORT_ONLY=true
    ```

2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
   Las páginas de la aplicación web llevan ahora la cabecera `Content-Security-Policy-Report-Only`.

Con el interruptor activado:

- la documentación (`/mkdocs`), todo lo que hay bajo `/api/`, incluidas las páginas de documentación de la API, los
  archivos que cargan las páginas y una respuesta `304 Not Modified` no la llevan;
- la política permite lo que viene de la dirección propia de LibreFolio y unas pocas excepciones que la aplicación
  necesita: imágenes de cualquier dirección `https://` (los iconos de activos y brókers son un enlace), estilos en
  línea y el WebAssembly del lector de PDF. Para desarrolladores, directiva por directiva:
  [La Content-Security-Policy y la protección de marcos](../../developer/architecture/security/response-headers.md#managed-headers);
- los scripts en línea de la aplicación web se permiten por sus hashes, como en la política aplicada: después de
  recompilar la aplicación web desde las fuentes, no necesitas reiniciar LibreFolio;
- cada línea que esta política añade a la consola dice lo que **habría** bloqueado: no se bloqueó nada. Un script que
  bloquea la política aplicada tiene su propia línea: [Un script que no enviaste](csp.md#csp-blocked-script).

Es la comprobación `platform.csp_report_only` de las [comprobaciones al arrancar](startup_checks.md#startup-checks). Siempre pasa, y
el registro no dice nada al respecto; **Configuración › Administración › Seguridad** la incluye entre las
[comprobaciones superadas](../settings/security_tab.md#security-passed):

| Interruptor | La pestaña dice |
| --- | --- |
| Activado | Una línea que dice que las páginas de la aplicación web llevan una política de solo informe. |
| Desactivado, en una instalación propia | *Sin Content-Security-Policy de solo informe: el valor predeterminado de una instalación propia.* |
