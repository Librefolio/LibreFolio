# 🐳 Tailscale Serve et Funnel avec Docker {: #tailscale }

Les deux configurations Tailscale de [Exposer en toute sécurité](../service_exposure.md) atteignent le conteneur de LibreFolio
via Docker ; leurs requêtes proviennent donc de la passerelle du réseau Docker du conteneur, comme
`172.28.0.1`, à laquelle uvicorn ne fait pas confiance ([Quand LibreFolio ne fait pas confiance à votre proxy](untrusted_proxy.md#untrusted-proxy)) :

- **Sur le serveur** : `tailscale serve --bg 6040` (l’adresse HTTPS du niveau 1) ou `tailscale funnel --bg 6040`
  (niveau 3) transmet les requêtes à `http://127.0.0.1:6040`, et le proxy de Docker les remet au conteneur.
- **Dans les [conteneurs sidecar](../service_exposure_funnel/multi_funnel/index.md#level-4-multi-funnel-with-docker-sidecars)** (niveau 4) : socat
  les transmet à l’adresse LAN du serveur et au port publié de LibreFolio.

**Procédure**, **sur le serveur, depuis un terminal, dans le dossier qui contient `docker-compose.yml` et `.env`** :

1. **Trouvez la passerelle** du réseau Docker de LibreFolio :

    ```bash
    docker inspect --format '{{range .NetworkSettings.Networks}}{{.Gateway}}{{end}}' librefolio
    ```

    Elle affiche une adresse comme `172.28.0.1`. `librefolio` est le nom que `docker-compose.yml` donne au conteneur
    (`container_name`).

    ??? tip "🔎 Autrement, avec `docker network inspect`"

        `docker network ls` liste les réseaux ; celui d’un projet Compose est `<project>_default`.
        `docker network inspect <network>` montre la même passerelle sous `IPAM` → `Config` → `Gateway`, à côté du
        `Subnet` du réseau.

2. **Vérifiez que les requêtes de Tailscale proviennent de la passerelle.** Ouvrez LibreFolio à son adresse Tailscale, puis
   lisez les dernières lignes de son journal :

    ```bash
    docker compose logs --tail 20 librefolio
    ```

    uvicorn consigne chaque requête sur une ligne ([comment la lire](visitor_address.md#address-path)). Via Tailscale,
    l’adresse est celle de la passerelle :

    ```text
    172.28.0.1:<port> - "GET … HTTP/1.1" 200 OK
    ```

3. **Dans le `.env` de LibreFolio**, listez la passerelle dans `FORWARDED_ALLOW_IPS`, avec votre propre valeur :

    ```bash
    FORWARDED_ALLOW_IPS=172.28.0.1
    ```

    Si `.env` définit déjà la variable, pour un autre proxy, ajoutez la passerelle à la fin de sa liste, après une
    virgule.

    Par exemple, avec un autre proxy sur le réseau `172.18.0.0/16` et la passerelle de Tailscale :

    ```bash
    FORWARDED_ALLOW_IPS=172.18.0.0/16,172.28.0.1
    ```

4. **Redémarrez LibreFolio**, pour que son conteneur reçoive le nouvel environnement :

    ```bash
    docker compose up -d
    ```

5. **Vérifiez.** Ouvrez de nouveau LibreFolio à son adresse Tailscale, puis lisez le journal comme à l’étape 2 :

    ```bash
    docker compose logs --tail 20 librefolio
    ```

    Les lignes de vos requêtes affichent maintenant l’adresse de l’appareil (via Funnel, l’adresse publique du
    visiteur), suivie du port `0` :

    ```text
    100.x.y.z:0 - "GET … HTTP/1.1" 200 OK
    ```

    L’avertissement de `platform.client_address` cesse de revenir ; mais après le redémarrage, il affiche `ok` dans les deux cas, donc
    la ligne du journal est la vraie preuve.

**Quelle valeur mettre dans `FORWARDED_ALLOW_IPS`.**

| Valeur | Avantages | Inconvénients |
| --- | --- | --- |
| La passerelle exacte, comme `172.28.0.1` | Le choix le plus étroit. | Compose peut donner un autre sous-réseau au réseau lorsqu’il le recrée (`docker compose down`, puis `docker compose up -d`) : revérifiez la passerelle après un tel changement. |
| `172.16.0.0/12` | Survit à ce changement : couvre tous les réseaux Docker de `172.16` à `172.31`. | Fait confiance à tous les réseaux Docker du serveur. Ne couvre pas les réseaux `192.168.x.x` que Docker attribue une fois ceux-là épuisés. |

!!! warning "⚠️ La passerelle n’est pas propre à Tailscale"

    C’est aussi l’adresse de chaque connexion établie sur le serveur lui-même via le port publié, et des
    visiteurs IPv6 que le proxy de Docker transmet ([Limites](../connection_checks.md#limits)).
    Lui faire confiance leur permet de choisir l’adresse que comptent les limites.

    Atteignez-vous LibreFolio **uniquement** via `tailscale serve` ou `tailscale funnel` sur le serveur ?
    Publiez le port sur la boucle locale seulement, afin que rien d’extérieur au serveur ne puisse l’atteindre.
    **Dans `docker-compose.yml`, sous `ports:`**, remplacez :

    ```yaml
    - "${PORT:-6040}:6040"
    ```

    par :

    ```yaml
    - "127.0.0.1:${PORT:-6040}:6040"
    ```

    Exécutez ensuite `docker compose up -d`.

    Pas avec le niveau 4, ni avec les adresses en HTTP simple des niveaux 1 et 2 : elles atteignent le port via
    l’adresse LAN ou Tailscale du serveur.
