# 🕵️ Quand LibreFolio ne fait pas confiance à votre proxy {: #untrusted-proxy }

Cela arrive lorsque le proxy est sur une **adresse locale** (`loopback`, `lan` ou `vpn` dans
[La vue du serveur](../connection_checks.md#server-view), comme `172.18.0.2` sur un réseau Docker) et que LibreFolio
n’apprend l’adresse du visiteur ni par `FORWARDED_ALLOW_IPS` ni par `LIBREFOLIO_CLIENT_IP_HEADER`.

Il ne peut pas distinguer les visiteurs derrière le proxy : les limites par adresse de visiteur excluent ces
requêtes, afin qu’un seul visiteur ne puisse pas bloquer tout le monde ; les limites par compte ou par adresse e-mail
continuent de les compter.

**Comment le remarquer**

- **Dans le journal**, un avertissement par processus serveur, la première fois qu’une telle requête rencontre une limite
  par adresse de visiteur :

    ```text
    Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER
    ```

    Avec les noms des en-têtes dans `headers`, par exemple `X-Forwarded-For, X-Real-IP` ; jamais une adresse.

- **Dans les contrôles de sécurité**, sous forme d’avertissement de `platform.client_address`.
  Le contrôle indique ce que le serveur a rencontré depuis son dernier démarrage : après un redémarrage, il affiche `ok` jusqu’à ce qu’une telle
  requête se reproduise. Il n’apparaît donc jamais parmi les
  [vérifications au démarrage](../configuration_security/startup_checks.md#startup-checks).

**Comment corriger.** Dans le `.env` de LibreFolio, `FORWARDED_ALLOW_IPS` si le proxy transmet `X-Forwarded-For`,
`LIBREFOLIO_CLIENT_IP_HEADER` s’il définit un en-tête qui lui est propre et que chaque requête le traverse : valeurs et redémarrage dans
[L’adresse du visiteur](visitor_address.md#client-address), étapes dans [l’onglet de votre proxy](per_proxy.md#per-proxy).

Tailscale Serve ou Funnel avec l’image Docker : [Tailscale Serve et Funnel avec Docker](tailscale_docker.md#tailscale).

**Pas de proxy à vous devant LibreFolio ?** Alors l’en-tête de transfert (`X-Forwarded-For`, `Forwarded` ou `X-Real-IP`)
qui a déclenché l’avertissement a été envoyé par :

- un visiteur de votre réseau ou de votre VPN ;
- avec Docker Desktop exposé directement, n’importe quel visiteur ;
- tout visiteur IPv6 que le proxy de Docker transmet ([Limites](../connection_checks.md#limits)).

Ne listez rien.

**En-têtes de transfert provenant d’une adresse publique.** Ils ne reçoivent qu’un `info` :

- dans le journal, une fois par processus serveur, avec `headers` aussi :

    ```text
    Forwarding headers from a public address were ignored: if a proxy on a public address forwards the requests, list it in FORWARDED_ALLOW_IPS
    ```

- dans les contrôles de sécurité, où `platform.client_address` reste un avertissement si un proxy
  comme ci-dessus a aussi été rencontré.

Ces requêtes continuent d’être comptées avec l’adresse de la connexion.
Elles sont sans danger lorsqu’aucun proxy à vous n’a d’adresse publique : un visiteur, ou un proxy à lui, peut ajouter de tels
en-têtes.
