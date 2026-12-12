# ⚙️ Problemas de configuración {: #configuration-problems }

**Dónde: el archivo `.env` de LibreFolio.** La pestaña **Correo electrónico** indica el nombre de la variable; el código está en el registro, justo después de `Starting LibreFolio`.
Después de cada corrección: reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

| Lo que ves (pestaña) | Código | Por qué | Qué hacer |
| --- | --- | --- | --- |
| `LIBREFOLIO_SMTP_HOST` no es un nombre de servidor válido… | `SMTP_HOST_INVALID` | No es un nombre de servidor ni una dirección IP sin más | `smtp.example.com`, no `smtp://smtp.example.com`, `smtp.example.com:587` o `user@smtp.example.com`. El puerto va en `LIBREFOLIO_SMTP_PORT`; una dirección IPv6 sin corchetes. |
| `LIBREFOLIO_SMTP_TLS` debe ser starttls, tls o none. | `SMTP_TLS_INVALID` | Palabra no permitida | Una de las tres. Cifrado desde el primer byte, puerto 465: `tls`. |
| `LIBREFOLIO_SMTP_PORT` debe ser un número entero de 1 a 65535. | `SMTP_PORT_INVALID` | Fuera de rango o no numérico | Solo dígitos, o elimina la línea: se aplica el puerto del modo. |
| No se puede leer el archivo de contraseña indicado por `LIBREFOLIO_SMTP_PASSWORD_FILE`. | `SMTP_PASSWORD_UNREADABLE` | El archivo no existe en esa ruta (con Docker, la ruta dentro del contenedor), el usuario que ejecuta LibreFolio no puede leerlo, está vacío o en blanco, no es UTF-8, o es mayor de 64 KiB | El registro indica cuál: el sistema de archivos o la ruta. |
| `LIBREFOLIO_SMTP_USER` está definido solo… (o `LIBREFOLIO_SMTP_PASSWORD`) | `SMTP_CREDENTIALS_INCOMPLETE` | Usuario sin contraseña o al revés. Una contraseña de `LIBREFOLIO_SMTP_PASSWORD_FILE` cuenta como `LIBREFOLIO_SMTP_PASSWORD` | Ambos, o ninguno. |
| `LIBREFOLIO_SMTP_FROM` falta… | `SMTP_FROM_MISSING` | Obligatorio en cuanto configuras un servidor | Añade el remitente. |
| `LIBREFOLIO_SMTP_FROM` debe ser una sola dirección… | `SMTP_FROM_INVALID` | Lista o salto de línea | Una dirección, con o sin nombre: `LibreFolio <noreply@example.com>`. |
| `LIBREFOLIO_SMTP_REPLY_TO` debe ser una sola dirección. | `SMTP_REPLY_TO_INVALID` | La misma regla que para el remitente | Una dirección, o elimina la línea. |
| `LIBREFOLIO_SMTP_MAX_PER_HOUR` debe ser un número entero de al menos 1. | `SMTP_MAX_PER_HOUR_INVALID` | No es un número entero ≥ 1 | Solo dígitos, al menos `1`. Para dejar de enviar, elimina `LIBREFOLIO_SMTP_HOST` en su lugar. |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` debe ser un número entero de al menos 1. | `SIGNUP_EMAILS_PER_ADDRESS_INVALID` | No es un número entero ≥ 1. Como las demás variables, desactiva el correo hasta que la corrijas; el servidor arranca igualmente | Solo dígitos, al menos `1`, o elimina la línea: valor predeterminado `20`. |
