# 🧰 Vérification de la sécurité de la connexion : derrière un proxy inverse

LibreFolio **derrière un proxy inverse** tel que Nginx, Caddy, Traefik ou Tailscale Serve : les en-têtes que le
proxy doit envoyer, ce que vous définissez dans le `.env` de LibreFolio et, proxy par proxy, où chaque chose s’écrit.

Pour voir ce que vos utilisateurs obtiennent (indicateur, vue du serveur, cookie de session), commencez par
[Vérification de la sécurité de la connexion](../connection_checks.md).

| Page | Ce qu’elle couvre |
| --- | --- |
| 🧭 [L'adresse du visiteur derrière un proxy](visitor_address.md) | Comment l’adresse du visiteur parvient à LibreFolio, pourquoi elle compte et les deux façons de la fournir |
| 🗺️ [Le chemin, installation par installation](paths.md) | Quelle adresse LibreFolio voit dans les quatre installations habituelles, avant et après le réglage |
| 🧩 [Votre proxy, pas à pas](per_proxy.md) | Ce qu’il faut écrire pour Nginx, Caddy, Traefik, Tailscale et Fly.io, et comment ajouter [HSTS](per_proxy.md#hsts) |
| 🕵️ [Quand LibreFolio ne fait pas confiance à votre proxy](untrusted_proxy.md) | L’avertissement dans le journal, ce qu’il change et comment le corriger |
| 🐳 [Tailscale Serve et Funnel avec Docker](tailscale_docker.md) | Les configurations Tailscale qui atteignent le conteneur de LibreFolio via Docker |

---

## 🧰 Derrière un proxy inverse {: #reverse-proxy }

Le proxy reçoit la connexion HTTPS et la transmet à LibreFolio en HTTP simple.
LibreFolio n’apprend le HTTPS, ainsi que l’identité du visiteur, qu’à partir de deux en-têtes du proxy :

| En-tête | Ce qu’il apprend à LibreFolio |
| --- | --- |
| `X-Forwarded-Proto: https` | Le navigateur utilise HTTPS. Avec `SESSION_COOKIE_SECURE=auto` (par défaut), le cookie de session est marqué `Secure`. |
| `X-Forwarded-For` | L’adresse du visiteur. L’indicateur voit depuis où les utilisateurs se connectent ([L'adresse du visiteur](visitor_address.md#client-address)). |

Tailscale Serve et Funnel, Caddy et Traefik envoient les deux d’eux-mêmes.
Nginx non : les deux lignes à ajouter se trouvent dans son onglet de [Votre proxy, pas à pas](per_proxy.md#per-proxy).

**Navigateur en HTTPS, mais cookie de session sans `Secure` ?**
Le proxy n’envoie pas `X-Forwarded-Proto`, ou `SESSION_COOKIE_SECURE` vaut `never`.
Les administrateurs voient une ligne de plus dans les détails de l’indicateur ; le niveau reste **Connexion : sécurisée**
(la connexion est chiffrée, seul le cookie n’a pas `Secure`) :

> Votre navigateur utilise HTTPS, mais le cookie de session n'est pas marqué Secure. Faites envoyer
> X-Forwarded-Proto par le reverse proxy (Nginx : `proxy_set_header X-Forwarded-Proto $scheme;`), ou
> remettez SESSION_COOKIE_SECURE sur auto s'il vaut never.

1. **Dans la configuration du proxy** : faites-lui envoyer `X-Forwarded-Proto` (Nginx : la première ligne de son onglet dans [Votre proxy, pas à pas](per_proxy.md#per-proxy)).
2. Rechargez LibreFolio : la ligne disparaît. Déconnectez-vous puis reconnectez-vous : le navigateur reçoit un cookie `Secure`.

??? tip "⚙️ Définir plutôt `SESSION_COOKIE_SECURE`"

    Envoyer l’en-tête est la meilleure solution.
    Si vous n’atteignez LibreFolio qu’en HTTPS, vous pouvez plutôt écrire **dans le `.env` de LibreFolio** :

    ```bash
    SESSION_COOKIE_SECURE=always
    ```

    Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
    Sur l’hôte, redémarrez `./dev.py server` (il lit aussi `.env`). Déconnectez-vous ensuite puis reconnectez-vous.

    N’utilisez `never` que pour le rare proxy qui prétend utiliser HTTPS alors que le navigateur est en HTTP simple.
    Toutes les options : [Configuration](../configuration/sessions.md#session-cookie-secure).

---

## 🔗 Voir aussi {: #related }

- 📄 **[Vérification de la sécurité de la connexion](../connection_checks.md)** — Liste de vérification, ce qu’affiche l’indicateur, la vue du serveur, …
