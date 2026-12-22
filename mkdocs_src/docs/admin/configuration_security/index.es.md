# 🛡️ Configuración: comprobaciones y protecciones

Qué comprueba LibreFolio y cómo protege sus páginas:

| Página | Qué contiene |
| --- | --- |
| [Comprobaciones al arrancar](startup_checks.md) | Qué significa cada hallazgo, dónde corregirlo y con qué valor |
| [La Content-Security-Policy](csp.md) | La política que lleva cada página, y qué hacer cuando el navegador bloquea algo |
| [Protección de marcos](frame_protection.md) | Quién puede mostrar LibreFolio en un marco |
| [La política de solo informe](report_only.md) | Una segunda política, más amplia, que solo informa |
| [Detener el servidor](shutdown.md) | Cómo se detiene LibreFolio y cuánto espera |

Las protecciones del navegador se resumen más abajo.

Las opciones que examinan estas comprobaciones se explican en [Configuración](../configuration/index.md); los secretos, en
[Configuración: secretos y configuración de plugins](../configuration_secrets/index.md).

---

## 🛡️ Protecciones del navegador {: #browser-protections }

Todas las respuestas de LibreFolio llevan cabeceras que indican al navegador cómo proteger sus páginas.

| Cabecera | ¿Hay que configurarla? | Qué hace |
| --- | --- | --- |
| `X-Content-Type-Options: nosniff` | No, siempre presente | El navegador usa el tipo que envía LibreFolio: un archivo subido nunca se ejecuta como script ni se muestra como página. |
| `Referrer-Policy: strict-origin-when-cross-origin` | No, siempre presente | Otro sitio aprende como mucho la dirección de LibreFolio (`https://librefolio.example.com`), nunca la página de la que vino una petición. |
| `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()` | No, siempre presente | Las páginas de LibreFolio no pueden usar la cámara, el micrófono, la ubicación, el pago ni USB. Subir una foto desde el móvil sigue funcionando, igual que la pantalla completa y los botones de copiar. |
| `Content-Security-Policy` | No, en cada página de cada perfil, sin interruptor | [La Content-Security-Policy](csp.md#csp). |
| `X-Frame-Options` + `frame-ancestors` | Activada de forma predeterminada. `LIBREFOLIO_FRAME_ANCESTORS` en `.env` permite otras páginas | [Protección de marcos](frame_protection.md#frame-protection). |
| `Content-Security-Policy-Report-Only` | `LIBREFOLIO_CSP_REPORT_ONLY` en `.env`, desactivada en una instalación propia | [La política de solo informe](report_only.md#csp-report-only). |

Los dos interruptores se leen al arrancar: después de un cambio, reinicia LibreFolio. Con Docker Compose, ejecuta
`docker compose up -d`. Para desarrolladores: [Cabeceras de respuesta](../../developer/architecture/security/response-headers.md#response-headers).

---

## 🔗 Relacionado {: #related }

- 📄 **[Configuración](../configuration/index.md)** — Crear el archivo `.env`, opciones principales, parámetros establecidos por las herramientas, …
- 📄 **[Configuración: secretos y configuración de plugins](../configuration_secrets/index.md)** — Secretos, configuración de plugins
- 📄 **[Configuración: cuentas y búsqueda de activos](../configuration_accounts/index.md)** — Cuentas y registros, el orden de los proveedores de precios en la búsqueda, opcional: búsqueda web de nuevos activos
- 📄 **[Configuración global](../settings/security_tab.md#security-tab)** — La pestaña Seguridad
