# 🗺️ Le chemin, installation par installation {: #paths }

Trouvez votre installation : par où passe la requête, et quelle adresse LibreFolio voit avant et après le réglage.
Les étapes pour chaque proxy sont dans [Votre proxy, pas à pas](per_proxy.md#per-proxy).

---

## 🖥️ Proxy et LibreFolio sur le même serveur, sans Docker {: #path-host }

```mermaid
flowchart LR
    V["👤 Visiteur<br>203.0.113.7"] --> P["🔀 Proxy sur le serveur<br>ajoute X-Forwarded-For"]
    P -->|"depuis 127.0.0.1"| U["📊 uvicorn"]
    U -->|"toujours"| A["voit 203.0.113.7"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

Le proxy (Nginx, Caddy, `tailscale serve`) se connecte à LibreFolio sur `127.0.0.1`.
uvicorn fait confiance à cette adresse par défaut, il lit donc `X-Forwarded-For` dès le départ.
Rien à régler dans `.env`. Nginx a quand même besoin de ses deux lignes ([son onglet](per_proxy.md#per-proxy)).

---

## 🐳 Proxy sur le serveur, LibreFolio dans Docker {: #path-docker-host }

```mermaid
flowchart LR
    V["📱 Appareil<br>100.x.y.z"] --> P["🔀 tailscale serve<br>ajoute X-Forwarded-For"]
    P -->|"port 6040"| G["🐳 Passerelle Docker<br>172.28.0.1"]
    G --> U["📊 uvicorn<br>dans le conteneur"]
    U -->|"avant"| B["voit 172.28.0.1"]
    U -->|"après"| A["voit 100.x.y.z"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Le proxy tourne sur le serveur et passe la requête au port que Docker publie.
Dans le conteneur, la connexion arrive de la passerelle du réseau Docker, comme `172.28.0.1`.

**Avant :** uvicorn ne fait pas confiance à la passerelle. Tous les visiteurs ont l’adresse `172.28.0.1`.

**Après :** la passerelle est dans `FORWARDED_ALLOW_IPS`. uvicorn lit `X-Forwarded-For` : l’adresse Tailscale de
l’appareil, `100.x.y.z` ; via Funnel, l’adresse publique du visiteur.

Même chemin pour Nginx ou Caddy installés sur le serveur, et pour les sidecars du niveau 4.
Étapes : [Tailscale Serve et Funnel avec Docker](tailscale_docker.md#tailscale).

---

## 📦 Conteneur proxy sur le réseau Docker {: #path-docker-network }

```mermaid
flowchart LR
    V["👤 Visiteur<br>203.0.113.7"] --> P["🔀 Conteneur proxy<br>172.18.0.2"]
    P -->|"ajoute X-Forwarded-For"| U["📊 uvicorn<br>dans le conteneur"]
    U -->|"avant"| B["voit 172.18.0.2"]
    U -->|"après"| A["voit 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Caddy, Nginx ou Traefik tournent dans un conteneur sur le réseau Docker de LibreFolio.
Ils joignent LibreFolio directement, sans le port publié.
La connexion arrive de l’adresse du conteneur proxy, comme `172.18.0.2`.

**Avant :** uvicorn ne fait pas confiance à cette adresse. Tous les visiteurs ont l’adresse du proxy.

**Après :** le réseau `172.18.0.0/16` est dans `FORWARDED_ALLOW_IPS`. uvicorn lit `X-Forwarded-For` et voit
chaque visiteur. Indiquer tout le réseau continue de fonctionner quand le conteneur proxy change d’adresse.

---

## 🏷️ Proxy avec son propre en-tête {: #path-own-header }

```mermaid
flowchart LR
    V["👤 Visiteur<br>203.0.113.7"] --> P["🔀 Proxy de Fly.io<br>écrit Fly-Client-IP"]
    P --> U["📊 uvicorn<br>consigne le proxy"]
    U --> L["⏱️ Limites de LibreFolio"]
    L -->|"avant"| B["comptent le proxy"]
    L -->|"après"| A["comptent 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Fly.io écrit l’adresse du visiteur dans `Fly-Client-IP`. Nginx peut l’écrire dans `X-Real-IP`.
uvicorn ne lit pas ces en-têtes : son journal continue d’afficher l’adresse du proxy.

**Après :** `LIBREFOLIO_CLIENT_IP_HEADER` nomme l’en-tête, et les limites de LibreFolio comptent avec l’adresse du visiteur.
Ne la définissez que si chaque requête traverse ce proxy ([l'avertissement sur l'adresse du visiteur](visitor_address.md#client-address)).
