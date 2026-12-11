# 🚦 Límites en los correos de activación y restablecimiento de contraseña {: #activation-limits }

Los correos que activan una cuenta y los que restablecen una contraseña están frenados por **dos contadores**, los mismos para cada forma de solicitarlos.
Cada uno cuenta lo enviado en los últimos 60 minutos, en la memoria de cada proceso del servidor.

| Contador | Variable | Predeterminado | Qué cuenta |
| --- | --- | --- | --- |
| **Por dirección** | `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` | 20 por hora | Los correos que salen para una dirección de cliente (una dirección IPv6 por su /64), en un solo recuento: los registros, cada **Enviar el enlace de nuevo** con la contraseña correcta y cada **¿Olvidaste tu contraseña?** para una cuenta que existe. Los intentos no cuentan (diagrama de abajo). |
| **Por instancia** | `LIBREFOLIO_SMTP_MAX_PER_HOUR` | 50 por hora | Cada correo que envía la instancia: activaciones, restablecimientos, invitaciones, avisos. |

**El contador por dirección cuenta los correos que salen, no los intentos:**

```mermaid
flowchart TD
    REQ["Registro, Enviar el enlace de nuevo,<br>¿Olvidaste tu contraseña?"] --> FULL{"¿Contador por<br>dirección lleno?"}
    FULL -->|"sí, registro"| HELD["Cuenta creada,<br>correo retenido"]
    FULL -->|"sí, las otras dos"| REJ["Rechazado de inmediato,<br>antes de la contraseña"]
    FULL -->|"no"| NEXT["Las demás comprobaciones<br>(diagrama de abajo)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REJ no
```

**Cuando el contador no está lleno**, el lugar solo se gasta si pasan las demás comprobaciones:

```mermaid
flowchart TD
    OTHER{"Las demás comprobaciones: contraseña,<br>nombre existente, cuenta, bandeja de entrada, instancia"} -->|"rechazado"| FREE["No se gasta ningún lugar"]
    OTHER -->|"pasa"| SEND["Gasta un lugar, ahora"]
    SEND --> SMTP{"¿El servidor SMTP<br>lo acepta?"}
    SMTP -->|"no"| CNT["Sigue contado:<br>se intentó"]
    SMTP -->|"sí"| OK["Enviado"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class OK ok
```

Estas solicitudes no le cuestan nada al contador:

- una contraseña incorrecta: tiene su propio límite;
- una solicitud para un nombre que ninguna cuenta tiene (para **¿Olvidaste tu contraseña?**, la respuesta es la misma coincida o no una cuenta);
- una solicitud rechazada por otro límite, como un **Enviar el enlace de nuevo** rechazado por el límite por cuenta o por bandeja de entrada.

Otros tres límites se quedan como están. No son contadores de correos de activación, y rara vez importan para una cuenta cuyo correo quedó retenido: todavía no ha llegado nada a su bandeja de entrada.

| Límite | Se aplica a |
| --- | --- |
| El límite de inicio de sesión sobre **contraseñas incorrectas** ([Inicios de sesión fallidos](../configuration_accounts/login_limit.md#login-limit)) | **Enviar el enlace de nuevo**, que lo comparte con la página de inicio de sesión. |
| **3 correos por hora a la misma bandeja de entrada** | No se puede usar LibreFolio para inundar la dirección de otra persona. |
| **1 correo cada 5 minutos, y 3 por hora, para la misma cuenta** | **Enviar el enlace de nuevo**. |

**Cuánto esperar.** La respuesta indica cuántos segundos esperar, y ese tiempo es exacto: el **mayor** de las esperas de los contadores que frenaron la solicitud.
La misma solicitud hecha en ese momento pasa, a menos que otros de la misma red hayan usado el lugar mientras tanto: entonces la respuesta indica el nuevo tiempo.

**Un ejemplo.** Una oficina con una dirección de internet y un límite de 20.

| Hora | Qué ocurre |
| --- | --- |
| 9:00 – 9:40 | Veinte compañeros se registran: salen sus veinte correos. |
| 9:45 | El vigésimo primero, Mario, se registra. Su cuenta se crea, pero su correo queda retenido: la página le dice que lo intente de nuevo en unos 15 minutos, el tiempo hasta que el correo de las 9:00 salga del recuento a las 10:00. |
| 9:46 | Mario inicia sesión y pide el enlace de nuevo: el mismo contador lo rechaza, durante 14 minutos. |
| 10:00 | Vuelve a pedirlo con nombre de usuario y contraseña: el enlace sale. |

El contador por dirección se comparte a propósito, con una consecuencia que conviene saber: cuando una red ha agotado su recuento con registros, **¿Olvidaste tu contraseña?** desde esa red también espera, hasta que se libere un lugar.

Para una red donde muchas personas se registran a la vez, como una escuela o una oficina, aumenta `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` **en el archivo `.env`**.
Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
