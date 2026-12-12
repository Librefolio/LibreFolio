# 🧩 Votre proxy, pas à pas {: #per-proxy }

=== "Nginx"

    1. **Dans le fichier de configuration de Nginx, dans le bloc `location` qui transmet les requêtes à LibreFolio**, ajoutez :

        ```nginx
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        ```

        LibreFolio sait que le navigateur utilise HTTPS et obtient l’adresse du visiteur.

        Dans le même bloc, ajoutez aussi :

        ```nginx
        proxy_read_timeout 150s;
        ```

        Par défaut, Nginx ferme une connexion qui reste silencieuse pendant 60 s. Un calcul du Portfolio rebalancer
        envoie une ligne à chacune de ses étapes, au plus à environ une demi-minute d’intervalle, et dure au plus 135 s
        sur un serveur à un CPU : 150 s laissent une marge, et le proxy ne le coupe jamais.

    2. **Dans le `.env` de LibreFolio**, listez Nginx tel que LibreFolio le voit (avec Docker : son conteneur ou son
       réseau Docker) :

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

        Variante avec un en-tête de Nginx, uniquement si chaque requête passe par Nginx ([l'avertissement sur l'adresse du visiteur](visitor_address.md#client-address)) :
        dans le bloc `location`, ajoutez `proxy_set_header X-Real-IP $remote_addr;`, dans `.env`
        `LIBREFOLIO_CLIENT_IP_HEADER=X-Real-IP`.

    3. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
       Déconnectez-vous ensuite puis reconnectez-vous : le cookie de session est `Secure`.

=== "Caddy"

    Rien à ajouter à la configuration de Caddy : il envoie les deux en-têtes de lui-même.

    1. **Dans le `.env` de LibreFolio**, listez Caddy tel que LibreFolio le voit ([valeur](visitor_address.md#client-address) ; avec
       Docker, son réseau Docker) :

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

    2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

=== "Traefik"

    Rien à ajouter à la configuration de Traefik : il envoie les deux en-têtes de lui-même.

    1. **Dans le `.env` de LibreFolio**, listez Traefik tel que LibreFolio le voit ([valeur](visitor_address.md#client-address) ; avec
       Docker, son réseau Docker) :

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

    2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

=== "Tailscale Serve/Funnel"

    Rien à ajouter à la configuration de Tailscale : Serve et Funnel écrivent `X-Forwarded-For` d’eux-mêmes, à la
    place de tout en-tête envoyé par le visiteur (l’adresse Tailscale de l’appareil, `100.x.y.z` ; via
    Funnel, l’adresse du visiteur sur internet).

    En HTTPS (le choix par défaut de Serve, le seul mode de Funnel), aussi
    `X-Forwarded-Proto: https`. Avec `tailscale serve --http=…`, ni l’un ni l’autre, à juste titre : le navigateur est lui aussi en
    HTTP simple.

    | LibreFolio installé | Que faire |
    | --- | --- |
    | Sur l’hôte, sans Docker, avec `tailscale serve` ou `tailscale funnel` sur le même serveur | Rien : les requêtes proviennent de `127.0.0.1`, auquel uvicorn fait confiance par défaut. |
    | Avec l’image Docker | Suivez [Tailscale Serve et Funnel avec Docker](tailscale_docker.md#tailscale). |

=== "Fly.io"

    Le proxy de Fly écrit l’adresse du visiteur dans `Fly-Client-IP` : rien à configurer du côté de Fly.

    1. **Dans le `.env` de LibreFolio, ou dans l’environnement du conteneur**, uniquement si chaque requête passe par le proxy de Fly
       ([l'avertissement sur l'adresse du visiteur](visitor_address.md#client-address)) :

        ```bash
        LIBREFOLIO_CLIENT_IP_HEADER=Fly-Client-IP
        ```

    2. Redémarrez LibreFolio.

    Un autre proxy devant Fly.io, comme Cloudflare : `Fly-Client-IP` contient l’adresse de ce proxy, et non celle du
    visiteur.
