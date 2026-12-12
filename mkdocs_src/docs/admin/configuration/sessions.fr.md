# 🔑 Sessions de connexion et proxys inverses {: #sessions-and-proxies }

## `JWT_SECRET` {: #jwt-secret }

Clé qui signe les sessions de connexion. Voir [Garder les utilisateurs connectés](../index.md#session-persistence).

**Valeur par défaut**: _non défini_.

**`JWT_SECRET`** non défini, vide ou composé uniquement d'espaces : une nouvelle clé à chaque démarrage, donc tout le monde doit se reconnecter après un redémarrage. `JWT_SECRET_FILE` la lit plutôt depuis un fichier : voir [Secrets](../configuration_secrets/secrets.md#secrets).

## `SESSION_COOKIE_SECURE` {: #session-cookie-secure }

Quand le cookie de session de connexion est envoyé uniquement via HTTPS : `auto` (si le navigateur utilise HTTPS), `always` ou `never`. Voir [HTTPS et proxys inverses](#https-and-proxies).

**Valeur par défaut**: `auto`.

### 🔒 HTTPS et proxys inverses — le cookie de session {: #https-and-proxies }

`SESSION_COOKIE_SECURE` décide quand le cookie qui garde les utilisateurs connectés est `Secure` : le navigateur ne l'envoie alors que via HTTPS. La casse et les espaces autour de la valeur n'ont pas d'importance ; toute autre valeur arrête le serveur au démarrage avec une erreur.

| Valeur | Quand l'utiliser |
| --- | --- |
| `auto` (par défaut) | `Secure` lorsque le navigateur a atteint LibreFolio via HTTPS, c'est-à-dire lorsque le proxy inverse l'indique avec l'en-tête `X-Forwarded-Proto: https` (seule la première valeur compte). Aucune liste de proxys de confiance à configurer : l'en-tête peut seulement activer `Secure`, jamais le désactiver. En HTTP en clair (`http://localhost:6040`, une IP de réseau local, l'IP Tailscale des niveaux 1 et 2 dans [Exposer en toute sécurité](../service_exposure.md)), le cookie n'est pas `Secure` et la connexion fonctionne. |
| `always` | Toujours `Secure` : une installation accessible uniquement via HTTPS. En HTTP en clair, le navigateur supprime le cookie et la connexion ne tient pas : la page suivante vous renvoie à la page de connexion. |
| `never` | Jamais `Secure`. La solution de secours lorsqu'un proxy envoie `X-Forwarded-Proto: https` à un navigateur qui utilise du HTTP en clair, comme Nginx avec un `proxy_set_header X-Forwarded-Proto https;` codé en dur dans un bloc `server` en HTTP en clair : en `auto`, ce navigateur serait renvoyé à la page de connexion après chaque connexion. Mieux vaut corriger le proxy (`$scheme` au lieu de `https`) ; `never` est le recours. |

Avec `auto`, derrière un proxy inverse HTTPS, le proxy doit envoyer `X-Forwarded-Proto` :

- **Tailscale Serve et Funnel** (niveaux 3 et 4 dans [Exposer en toute sécurité](../service_exposure.md)), **Caddy** et **Traefik** l'envoient d'eux-mêmes : rien à configurer.
- **Nginx** ne le fait pas. **Dans la configuration de Nginx**, dans le bloc `location` qui fait proxy vers LibreFolio, ajoutez :

    ```nginx
    proxy_set_header X-Forwarded-Proto $scheme;
    ```

- **Tout autre proxy** : faites-lui envoyer l'en-tête. Ou, si LibreFolio n'est accessible qu'à travers lui, **dans `.env`** :

    ```bash
    SESSION_COOKIE_SECURE=always
    ```

Pour vérifier dans votre navigateur si le cookie de session est `Secure` : [Vérifier la sécurité de la connexion](../connection_checks.md#session-cookie).

## `LIBREFOLIO_CLIENT_IP_HEADER` {: #librefolio-client-ip-header }

Derrière un proxy inverse, l'en-tête dans lequel il transmet l'adresse du visiteur, comme `Fly-Client-IP` sur Fly.io. Voir [L'adresse du visiteur](../connection_proxy/visitor_address.md#client-address).

**Valeur par défaut**: _non défini_.

Ne le définissez que si chaque requête passe par ce proxy.
