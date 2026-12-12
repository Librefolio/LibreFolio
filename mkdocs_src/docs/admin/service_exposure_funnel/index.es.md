# 🌍 Exponer de forma segura: acceso público con Funnel

LibreFolio en internet con Tailscale Funnel, en una dirección HTTPS pública, sin abrir ningún puerto en tu router:

- la configuración única de **Funnel y las ACL** en la consola de Tailscale;
- **Nivel 3**: una dirección para LibreFolio, con un solo comando en el servidor;
- **[Nivel 4](multi_funnel/index.md)**: una dirección por servicio, cada uno con su propio contenedor Docker.

Tailscale ya debe estar instalado en el servidor: el porqué de Tailscale, el **Paso 0** (la instalación) y los Niveles 1 y 2 privados están en [Exponer de forma segura](../service_exposure.md).
`6040` es el puerto predeterminado de LibreFolio: si estableces un `PORT` diferente en tu `.env`, usa ese número.

---

## 🔑 Habilitar Funnel y las ACL en la consola {: #enabling-funnel-and-acls-on-the-console }

**Configuración única, necesaria para los Niveles 3 y 4.** Permite Funnel en las reglas de control de acceso (ACL) de todo tu tailnet.

!!! warning "🔐 Antes de hacer público el servicio"

    Con Funnel, cualquiera en internet puede abrir la página de inicio de sesión de LibreFolio.

    - Crea primero tu propia cuenta: hasta que exista una, cualquiera puede registrarse, y la primera cuenta registrada pasa a ser administradora.
    - Después, una instancia nueva solo deja entrar a las personas con un enlace de invitación (**Registro** está en **Por invitación** de forma predeterminada): envía uno a cada persona.
    - Si **Registro** en **Configuración Global** está en **Abierto**, cámbialo a **Por invitación**, o a **Cerrado** si nadie más debe unirse ([Quién puede registrarse](../settings/registration.md)).

**Dónde: en la consola de administración de Tailscale, página [Access Controls](https://login.tailscale.com/admin/acls).**

1. Haz clic en **Add node attribute**.
2. Rellena el formulario:

    | Campo | Valor |
    |---|---|
    | **Targets** | Los nodos a los que se permite usar Funnel. **Sugerimos `tag:external_access`** (se lo darás a los contenedores del Nivel 4) o `autogroup:member` (todos los dispositivos de tu cuenta). |
    | **Attributes** | `funnel` |
    | **Note** | Unas palabras sobre por qué existe la regla. |
    | **IP Pools, App, Capability, etc.** | Déjalos vacíos o con sus valores predeterminados. |

![Formulario Add node attribute](../../static/tailscale-guide/TailscaleNodeAttribute.png)

Resultado: los nodos indicados pueden activar Funnel. Esta regla no es una clave de autenticación: las claves de autenticación (Nivel 4) solo registran un nuevo dispositivo o contenedor en el tailnet.

??? example "📄 Ver la configuración JSON completa de las ACL para habilitar Funnel"

    **Dónde: en el archivo de políticas del tailnet**, si prefieres editarlo directamente. Habilita Funnel para tus propios dispositivos y para los contenedores etiquetados `tag:external_access`:

    ```json
    {
      // Declaration of authorized tags
      "tagOwners": {
        "tag:external_access": ["autogroup:admin"]
      },

      // Standard access rules
      "acls": [
        // Allows all nodes in your private network to communicate
        {"action": "accept", "src": ["*"], "dst": ["*:*"]}
      ],

      "ssh": [
        {
          "action": "check",
          "src":    ["autogroup:member"],
          "dst":    ["autogroup:self"],
          "users":  ["autogroup:nonroot", "root"]
        }
      ],

      // Enabling Funnel on specific nodes or tags
      "nodeAttrs": [
        {
          "target": ["autogroup:member"],
          "attr":   ["funnel"]
        },
        {
          "target": ["tag:external_access"],
          "attr":   ["funnel"]
        }
      ]
    }
    ```

---

## 🥈 Nivel 3: dirección HTTPS pública con Tailscale Funnel {: #level-3-public-https-address-with-tailscale-funnel }

**Ideal para una dirección pública, sin VPN en el cliente.** Funnel publica LibreFolio en `https://<server-name>.your-tailnet.ts.net`, que cualquiera abre **sin instalar Tailscale**.
HTTPS también es lo que te permite [instalar LibreFolio como aplicación (PWA)](../../user/pwa.md) en tu teléfono.

**Antes de empezar:** completa [Funnel y las ACL en la consola](#enabling-funnel-and-acls-on-the-console).

```mermaid
graph LR
    User["👤 Usuario (sin VPN)"] -->|Solicitud HTTPS| Funnel["☁️ Entrada de Tailscale Funnel<br>(servidor público de Tailscale)"]
    Funnel -->|Tunelización WireGuard| Server["🖥️ Servidor local (tailscaled)<br>(100.a.b.c)"]
    subgraph LAN ["Red LAN local"]
        Server -->|Reenvío local| LibreFolio["📊 LibreFolio (puerto 6040)"]
        Server -.->|"<font color='red'><b>No se puede exponer</b></font>"| Other["🔌 Otros servicios locales (puertos diferentes)"]
    end
    style LibreFolio fill:#d4edda,color:#1b1b1b,stroke:#28a745,stroke-width:2px;
    style Other fill:#f8d7da,color:#1b1b1b,stroke:#dc3545,stroke-width:2px;
    linkStyle 3 stroke:#dc3545,stroke-width:2px;
```

### ▶️ Paso 1: Iniciar Funnel en el servidor {: #step-1-start-the-funnel-on-the-server }

**Dónde: en el servidor, en una terminal.** Publica el puerto local de LibreFolio:

```bash
tailscale funnel --bg 6040
```

Resultado: LibreFolio se sirve en `https://<server-name>.your-tailnet.ts.net` en el puerto 443. `--bg` lo mantiene en ejecución después de cerrar la terminal; `tailscale funnel reset` lo detiene.

- Sin clave de autenticación: el servidor ya se unió al tailnet en el [Paso 0](../service_exposure.md).
- Nada que configurar en LibreFolio: Funnel envía `X-Forwarded-Proto: https`, así que, con el valor predeterminado `SESSION_COOKIE_SECURE=auto`, la [cookie de sesión](../configuration/sessions.md#session-cookie-secure) se marca como `Secure`. `never` solo es para un proxy que declara HTTPS a un navegador que usa HTTP simple, sin cifrar.

### ✅ Paso 2: Aprobar y esperar la propagación {: #step-2-approve-and-wait-for-propagation }

La primera vez, la terminal advierte de que Funnel aún no está permitido para este nodo:

```text
Funnel is enabled, but the list of allowed nodes in the tailnet policy file does not include the one you are using.
To give access to this node you can edit the tailnet policy file, or visit:

         https://login.tailscale.com/f/funnel?node=xxxxxx
```

1. **En el navegador**: abre el enlace, inicia sesión en Tailscale y aprueba Funnel para este nodo.
2. **En la terminal del servidor**: aparece tu URL pública.
3. **Desde una red externa**: espera unos minutos a que se propaguen los registros de MagicDNS y luego abre la URL.

Para comprobar el resultado: [Comprobación de la seguridad de la conexión](../connection_checks.md#checklist).

⚠️ **Límites:** una máquina tiene un solo nombre público, compartido por todos los servicios que publica. El Nivel 4 da a cada servicio el suyo.

---

## 🔗 Relacionado {: #related }

- 📄 **[Exponer de forma segura](../service_exposure.md)** — ¿Por qué no un simple reenvío de puertos?, Paso 0: Instalar Tailscale en tus dispositivos, Nivel 1: VPN privada punto a punto, …
- 🔗 **[Enlaces útiles](../service_exposure.md)** — La consola de Tailscale, las ACL y las guías oficiales de Funnel y Docker
