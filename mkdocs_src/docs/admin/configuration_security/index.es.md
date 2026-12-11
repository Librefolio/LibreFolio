# 🛡️ Configuración: comprobaciones y protecciones

Esta página cubre:

- las **comprobaciones al arrancar**: qué significa cada hallazgo, dónde corregirlo y con qué valor;
- las **protecciones del navegador**: la Content-Security-Policy y la protección de marcos;
- **detener el servidor**.

Las opciones que examinan estas comprobaciones se explican en [Configuración](../configuration/index.md); los secretos, en
[Configuración: secretos y configuración de plugins](../configuration_secrets/index.md).

---

## 🛡️ Protecciones del navegador {: #browser-protections }

Todas las respuestas de LibreFolio llevan cabeceras que indican al navegador cómo proteger sus páginas.

| Cabecera | ¿Hay que configurarla? | Qué hace |
| --- | --- | --- |
| `X-Content-Type-Options: nosniff` | No, siempre presente | El navegador usa el tipo que envía LibreFolio: un archivo subido nunca se ejecuta como script ni se muestra como página. |
| `Referrer-Policy: strict-origin-when-cross-origin` | No, siempre presente | Otro sitio aprende como mucho la dirección de LibreFolio (`https://librefolio.example.com`), nunca la página de la que vino una petición. |
| `Content-Security-Policy` | No, en cada página de cada perfil, sin interruptor | [La Content-Security-Policy](csp.md#csp). |
| `X-Frame-Options` + `frame-ancestors` | `LIBREFOLIO_FRAME_PROTECTION` en `.env`, desactivada en una instalación propia | [Protección de marcos](frame_protection.md#frame-protection). |
| `Content-Security-Policy-Report-Only` | `LIBREFOLIO_CSP_REPORT_ONLY` en `.env`, desactivada en una instalación propia | [La política de solo informe](report_only.md#csp-report-only). |

Los dos interruptores se leen al arrancar: después de un cambio, reinicia LibreFolio. Con Docker Compose, ejecuta
`docker compose up -d`. Para desarrolladores: [Cabeceras de respuesta](../../developer/architecture/security/response-headers.md#response-headers).

---

## 🔗 Relacionado {: #related }

- 📄 **[Configuración](../configuration/index.md)** — Crear el archivo `.env`, opciones principales, parámetros establecidos por las herramientas, …
- 📄 **[Configuración: secretos y configuración de plugins](../configuration_secrets/index.md)** — Secretos, configuración de plugins
- 📄 **[Configuración: cuentas y búsqueda de activos](../configuration_accounts/index.md)** — Cuentas y registros, el orden de los proveedores de precios en la búsqueda, opcional: búsqueda web de nuevos activos
- 📄 **[Configuración global](../settings/security_tab.md#security-tab)** — La pestaña Seguridad
