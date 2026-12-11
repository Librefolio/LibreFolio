# 🚀 3. Démarrer et approuver le Funnel {: #3-startup-and-approval }

1. **Sur le serveur, dans le dossier du `docker-compose.yml`** : démarrez la pile, service et sidecar ensemble.

    ```bash
    docker compose up -d
    ```

2. **Dans le journal du conteneur Tailscale** : au premier démarrage, le lien d’approbation du nouveau nœud apparaît.

    ```bash
    docker logs -f tailscale-librefolio
    ```

    ```text
    Funnel is enabled, but the list of allowed nodes in the tailnet policy file does not include the one you are using.
    To give access to this node you can edit the tailnet policy file, or visit:

             https://login.tailscale.com/f/funnel?node=nsKGo6k9ZF11CNTRL
    ```

3. **Dans le navigateur** : ouvrez le lien, connectez-vous à Tailscale et approuvez l’activation de Funnel. Juste après, le journal confirme l’URL publique et le proxy local :

    ```text
    Available on the internet:

    https://librefolio.yourtailnet.ts.net/
    |-- proxy http://127.0.0.1:6040

    Press Ctrl+C to exit.
    ```

4. **Depuis un réseau externe** : attendez quelques minutes que les enregistrements MagicDNS se propagent, puis ouvrez l’URL.

Résultat : le service est en ligne. Rien à configurer dans LibreFolio : Funnel envoie `X-Forwarded-Proto: https` et socat le transmet, donc le [cookie de session](../../configuration/sessions.md#session-cookie-secure) est `Secure` avec la valeur par défaut `SESSION_COOKIE_SECURE=auto` (voir niveau 3, étape 1).

Pour vérifier le résultat : [Vérification de la sécurité de la connexion](../../connection_checks.md#checklist).

??? question "🛠️ Le conteneur redémarre en boucle ou est marqué unhealthy"

    Un problème persistant est un conteneur qui ne cesse de redémarrer (Docker, Portainer ou CasaOS peuvent aussi le marquer *unhealthy*), et non un conteneur qui semble « en cours d’exécution » mais ne fonctionne pas.
    **Dans le journal**, `docker logs tailscale-librefolio` : avant chaque redémarrage, le script indique ce qui a échoué, généralement suivi de `Exiting so Docker restarts the container.` Les causes les plus courantes :

    * **Une option dans `TS_EXTRA_ARGS` n’a pas de valeur.** Cette variable facultative (absente du compose de l’[étape 2](compose.md#step-2-configure-docker-compose)) transmet des options supplémentaires à `tailscale up`, séparées par des espaces. Écrivez chaque valeur sous la forme `--flag=value` ou `--flag value` : `--advertise-tags=tag:container` et `--advertise-tags tag:container` fonctionnent tous les deux.

        Une option sans valeur fait échouer `tailscale up`. La raison apparaît sur la ligne juste après `Running 'tailscale up'`, au-dessus du texte d’aide qui commence par `USAGE` (par exemple `flag needs an argument: -advertise-tags`), suivie de `failed to auth tailscale: … tailscale up failed: exit status 2` et `containerboot exited before Tailscale was running.`
    * **Un panneau d’administration a tronqué la valeur.** L’éditeur de variables d’environnement de CasaOS (et de panneaux similaires) tronque une valeur à son deuxième `=` : `TS_EXTRA_ARGS=--advertise-tags=tag:container` devient `--advertise-tags`, ce qui échoue comme ci-dessus. Dans ces panneaux, écrivez les options avec un espace : `--advertise-tags tag:container`.
    * **Une variable requise est manquante** : le script s’arrête aussitôt avec `HOST_IP is not set` (ou le même message pour `HOST_PORT` ou `TAILSCALE_FUNNEL_PORT`).
    * **Pas d’internet au démarrage** : le conteneur redémarre jusqu’à ce que Tailscale démarre, puis fonctionne normalement. C’est attendu.
    * **Démarrage très lent** : le journal affiche `Tailscale is not running after 180s.` ; augmentez `STARTUP_TIMEOUT`.
    * **Unhealthy, mais sans redémarrage** : aucune réponse satisfaisante de `/healthz`. Si vous venez de l’ajouter, vérifiez que `TS_ENABLE_HEALTH_CHECK=true` est défini et que l’URL du test `healthcheck` correspond à `TS_LOCAL_ADDR_PORT` ; sinon, le nœud n’a pas d’adresse IP Tailscale pour le moment.

    Pour tracer chaque commande du script : **dans le `docker-compose.yml`**, ajoutez `DEBUG=1` à la section `environment`, recréez le conteneur et relisez le journal.

Comme sa clé d’authentification porte un tag, Tailscale désactive par défaut l’expiration de la clé pour le conteneur. Avec une clé non taguée, désactivez-la comme pour le serveur (astuce à la fin de l’[étape 0](../../service_exposure.md)).

<nav class="lf-step-nav" markdown>
[← 2. Configurer Docker Compose](compose.md){ .lf-step-nav__prev }
[Vérification de la sécurité de la connexion →](../../connection_checks.md){ .lf-step-nav__next }
</nav>
