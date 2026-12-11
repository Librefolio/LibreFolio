# 🛠️ Correo electrónico: cuando no funciona

Página de diagnóstico: los correos electrónicos no salen.
Para cada error encontrarás **lo que ves**, **por qué** y **qué hacer**, con el lugar donde actuar.

Cómo configurar el correo electrónico y su correo de prueba: [Correo electrónico](../email/index.md).
Los mensajes que envía LibreFolio: [Correo electrónico: enlaces y mensajes](../email_flows/index.md).

---

## 🛠️ Cuando no funciona {: #troubleshooting }

Dos tipos de problema:

| Lo que ves | Por qué | Dónde mirar |
| --- | --- | --- |
| Estado **No funciona** en cuanto abres la pestaña **Correo electrónico** | Una variable que LibreFolio no puede usar | [Problemas de configuración](configuration.md#configuration-problems) |
| El error aparece solo al enviar un correo | El servidor SMTP rechaza el correo o no responde | [Errores de envío](sending.md#sending-errors) |

Una configuración que no se puede usar desactiva solo el correo: el servidor arranca como de costumbre y todo lo demás funciona.

Dónde actúas, en las tablas de esta página:

| Dónde | Qué | Después |
| --- | --- | --- |
| **`.env`** — el archivo `.env` de LibreFolio ([dónde se encuentra](../email/index.md#where-it-lives)) | Las variables `LIBREFOLIO_SMTP_…` y `LIBREFOLIO_PUBLIC_URL` | Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`. |
| **Servidor SMTP** — el servidor o el proveedor | Inicio de sesión, remitentes permitidos, certificado, servidor de retransmisión | Vuelve a enviar el correo de prueba. |
| **Interfaz** — **Configuración › Administración › Correo electrónico**, [Perfil](../../user/settings/profile/index.md), [Usuarios e invitaciones](../users/accounts.md#actions) | Estado, correo de prueba, tu dirección, las cuentas | Sin reinicio. |
| **Registro** | La respuesta exacta del servidor y el código | [Qué dice el registro](logs.md#logs): dónde leerlo. |

---

## 🔗 Relacionado {: #related }

- 📄 **[Correo electrónico](../email/index.md)** — Dónde se encuentra la configuración, Las variables, Ejemplos, …
- 📄 **[Correo electrónico: enlaces y mensajes](../email_flows/index.md)** — Correos con un enlace, Enlaces enviados por un administrador, Contraseñas olvidadas, …
