# 🗺️ El camino, instalación por instalación {: #paths }

Busca tu instalación: por dónde pasa la solicitud, y qué dirección ve LibreFolio antes y después del ajuste.
Los pasos de cada proxy están en [Tu proxy, paso a paso](per_proxy.md#per-proxy).

---

## 🖥️ Proxy y LibreFolio en el mismo servidor, sin Docker {: #path-host }

```mermaid
flowchart LR
    V["👤 Visitante<br>203.0.113.7"] --> P["🔀 Proxy en el servidor<br>añade X-Forwarded-For"]
    P -->|"desde 127.0.0.1"| U["📊 uvicorn"]
    U -->|"siempre"| A["ve 203.0.113.7"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

El proxy (Nginx, Caddy, `tailscale serve`) se conecta a LibreFolio en `127.0.0.1`.
uvicorn confía en esa dirección por defecto, así que lee `X-Forwarded-For` desde el principio.
Nada que ajustar en `.env`. Nginx sigue necesitando sus dos líneas ([su pestaña](per_proxy.md#per-proxy)).

---

## 🐳 Proxy en el servidor, LibreFolio en Docker {: #path-docker-host }

```mermaid
flowchart LR
    V["📱 Dispositivo<br>100.x.y.z"] --> P["🔀 tailscale serve<br>añade X-Forwarded-For"]
    P -->|"puerto 6040"| G["🐳 Puerta de enlace Docker<br>172.28.0.1"]
    G --> U["📊 uvicorn<br>en el contenedor"]
    U -->|"antes"| B["ve 172.28.0.1"]
    U -->|"después"| A["ve 100.x.y.z"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

El proxy se ejecuta en el servidor y pasa la solicitud al puerto que Docker publica.
Dentro del contenedor, la conexión llega desde la puerta de enlace de la red Docker, como `172.28.0.1`.

**Antes:** uvicorn no confía en la puerta de enlace. Todos los visitantes tienen la dirección `172.28.0.1`.

**Después:** la puerta de enlace está en `FORWARDED_ALLOW_IPS`. uvicorn lee `X-Forwarded-For`: la dirección de
Tailscale del dispositivo, `100.x.y.z`; a través de Funnel, la dirección pública del visitante.

Mismo camino para Nginx o Caddy instalados en el servidor, y para los sidecars del Nivel 4.
Pasos: [Tailscale Serve y Funnel con Docker](tailscale_docker.md#tailscale).

---

## 📦 Contenedor proxy en la red Docker {: #path-docker-network }

```mermaid
flowchart LR
    V["👤 Visitante<br>203.0.113.7"] --> P["🔀 Contenedor proxy<br>172.18.0.2"]
    P -->|"añade X-Forwarded-For"| U["📊 uvicorn<br>en el contenedor"]
    U -->|"antes"| B["ve 172.18.0.2"]
    U -->|"después"| A["ve 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Caddy, Nginx o Traefik se ejecutan en un contenedor en la red Docker de LibreFolio.
Llegan a LibreFolio directamente, sin el puerto publicado.
La conexión llega desde la dirección del contenedor proxy, como `172.18.0.2`.

**Antes:** uvicorn no confía en esa dirección. Todos los visitantes tienen la dirección del proxy.

**Después:** la red `172.18.0.0/16` está en `FORWARDED_ALLOW_IPS`. uvicorn lee `X-Forwarded-For` y ve
a cada visitante. Indicar toda la red sigue funcionando cuando el contenedor proxy cambia de dirección.

---

## 🏷️ Proxy con una cabecera propia {: #path-own-header }

```mermaid
flowchart LR
    V["👤 Visitante<br>203.0.113.7"] --> P["🔀 Proxy de Fly.io<br>escribe Fly-Client-IP"]
    P --> U["📊 uvicorn<br>registra el proxy"]
    U --> L["⏱️ Límites de LibreFolio"]
    L -->|"antes"| B["cuentan el proxy"]
    L -->|"después"| A["cuentan 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Fly.io escribe la dirección del visitante en `Fly-Client-IP`. Nginx puede escribirla en `X-Real-IP`.
uvicorn no lee estas cabeceras: su registro sigue mostrando la dirección del proxy.

**Después:** `LIBREFOLIO_CLIENT_IP_HEADER` nombra la cabecera, y los límites de LibreFolio cuentan con la dirección del visitante.
Establécela solo cuando cada solicitud atraviese ese proxy ([la advertencia sobre la dirección del visitante](visitor_address.md#client-address)).
