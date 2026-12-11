# 👥 Configuración: Cuentas y búsqueda de activos

Quién puede **registrarse** en tu LibreFolio, cuántas cuentas puede alojar, el límite de inicios de sesión fallidos y
el **administrador inicial**; después, dos opciones de la búsqueda de activos: el orden de los proveedores de precios en
los resultados y la búsqueda web opcional.

- **Dónde escribirlo**: en el archivo `.env` de LibreFolio ([Configuración](../configuration/index.md), la primera página de la guía,
  explica el archivo y sus otras opciones). Después, reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
- **Desde dentro de la aplicación**: las opciones correspondientes están en la [Configuración global](../settings/index.md)
  (**Configuración › Administración**). Una variable definida prevalece: cada página indica cómo.

---

## 🔗 Relacionado {: #related }

- 📄 **[Configuración](../configuration/index.md)** — Crear el archivo `.env`, opciones principales, parámetros definidos por las herramientas, …
- 📄 **[Configuración: secretos y configuración de plugins](../configuration_secrets/index.md)** — Secretos, configuración de plugins
- 📄 **[Configuración: comprobaciones y protecciones](../configuration_security/index.md)** — Comprobaciones de inicio, protecciones del navegador, detener el servidor
