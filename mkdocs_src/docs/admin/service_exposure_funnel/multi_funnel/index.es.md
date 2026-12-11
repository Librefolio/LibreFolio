# 🥇 Nivel 4: Multi-Funnel con sidecars de Docker {: #level-4-multi-funnel-with-docker-sidecars }

**Ideal para usuarios de Docker que quieren una dirección pública por servicio.** Cada servicio recibe un pequeño contenedor de Tailscale (un *sidecar*), un nodo del tailnet por derecho propio con su propia dirección `https://<name>.your-tailnet.ts.net`. Un script de inicio instala **socat** en el sidecar, que reenvía el tráfico de Funnel a la IP estática de la LAN del servicio.

**Antes de empezar:** completa [Funnel y las ACL en la consola](../index.md#enabling-funnel-and-acls-on-the-console).

⚠️ **Límites:** requiere una terminal y editar algunos archivos Docker Compose.

??? info "🧰 ¿Qué es socat?"

    **socat** (SOcket CAT) retransmite datos entre dos conexiones: escucha en un puerto dentro del contenedor de Tailscale y pasa todo al puerto real del servicio en tu LAN.

Un sidecar por cada servicio que quieras publicar, en uno o varios hosts; el único límite es el número de dispositivos etiquetados de tu [plan de Tailscale](https://tailscale.com/pricing). Aquí dos hosts ejecutan dos sidecars cada uno:

```mermaid
graph LR
    User["👤 Usuario externo"] -->|HTTPS| Funnel1["☁️ Funnel 1<br>(librefolio.yourtailnet.ts.net)"]
    User -->|HTTPS| Funnel2["☁️ Funnel 2<br>(service1.yourtailnet.ts.net)"]
    User -->|HTTPS| Funnel3["☁️ Funnel 3<br>(service3.yourtailnet.ts.net)"]
    User -->|HTTPS| Funnel4["☁️ Funnel 4<br>(service4.yourtailnet.ts.net)"]
    
    Funnel1 -->|WireGuard| TSC1["🐳 Contenedor Tailscale 1<br>(100.101.x.x)"]
    Funnel2 -->|WireGuard| TSC2["🐳 Contenedor Tailscale 2<br>(100.102.x.x)"]
    Funnel3 -->|WireGuard| TSC3["🐳 Contenedor Tailscale 3<br>(100.103.x.x)"]
    Funnel4 -->|WireGuard| TSC4["🐳 Contenedor Tailscale 4<br>(100.104.x.x)"]
    
    subgraph LAN ["Red LAN local (192.168.1.0/24)"]
        subgraph Host2 ["Servidor 2 (p. ej. mini PC - 192.168.1.10)"]
            TSC3 -->|socat: TCP/8080| Service3["🔌 Servicio 3<br>(192.168.1.10:8080)"]
            TSC4 -->|socat: TCP/9000| Service4["🔌 Servicio 4<br>(192.168.1.10:9000)"]
        end
        subgraph Host1 ["Servidor 1 (p. ej. NAS - 192.168.1.20)"]
            TSC1 -->|socat: TCP/6040| LibreFolio["📊 LibreFolio<br>(192.168.1.20:6040)"]
            TSC2 -->|socat: TCP/80| Service1["🔌 Servicio 1<br>(192.168.1.20:80)"]
        end
    end
    style LibreFolio fill:#d4edda,color:#1b1b1b,stroke:#28a745,stroke-width:2px;
```

## 🧭 Los pasos {: #steps }

Tres pasos, en este orden:

1. [Preparar la carpeta y el script](prepare.md#step-1-prepare-the-folder-and-the-script): una carpeta para los nodos de Tailscale y el script de inicio.
2. [Configurar Docker Compose](compose.md#step-2-configure-docker-compose): el sidecar junto al servicio en su `docker-compose.yml`, con su clave de autenticación.
3. [Iniciar y aprobar Funnel](start.md#3-startup-and-approval): inicia la pila, aprueba el nodo, abre la dirección pública.

<nav class="lf-step-nav" markdown>
[1. Preparar la carpeta y el script →](prepare.md){ .lf-step-nav__next }
</nav>
