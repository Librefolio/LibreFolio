# 🔎 Facultatif : recherche web pour les nouveaux actifs {: #optional-web-search-for-new-assets }

Lorsque vous créez un actif, y compris depuis l’assistant d’importation de courtiers, et que la recherche propre à un fournisseur ne trouve rien, LibreFolio peut trouver la page de l’actif au moyen d’une recherche web via la bibliothèque [`ddgs`](https://pypi.org/project/ddgs/). Elle est activée par défaut et n’est jamais utilisée pour les mises à jour de cours.

**Où** : dans le fichier `.env` de LibreFolio : décommentez une ligne de `.env.example` pour en modifier une. Toutes sont facultatives. Redémarrez ensuite LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

## `LIBREFOLIO_WEB_LINK_FINDER_ENABLED` {: #librefolio-web-link-finder-enabled }

`0` désactive la recherche web ; la recherche propre aux fournisseurs continue de fonctionner.

**Valeur par défaut** : `1`.

## `LIBREFOLIO_WEB_LINK_FINDER_ENGINE` {: #librefolio-web-link-finder-engine }

Le moteur de recherche. `ddgs` ne nécessite aucune configuration. `apikey` est réservé à un service de recherche payant et ne renvoie encore aucun résultat.

**Valeur par défaut** : `ddgs`.

## `LIBREFOLIO_WEB_LINK_FINDER_DDGS_REGION` {: #librefolio-web-link-finder-ddgs-region }

Région de recherche. `wt-wt` (monde entier) évite que les sites nationaux tels que Borsa Italiana soient relégués.

**Valeur par défaut** : `wt-wt`.

Exemples : `it-it`, `us-en`.

## `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND` {: #librefolio-web-link-finder-ddgs-backend }

Moteurs que `ddgs` interroge : `auto` les fait tourner pour une couverture maximale ; une liste comme `google,bing,duckduckgo`
donne des résultats plus stables.

**Valeur par défaut** : `auto`.

??? tip "🔁 Les résultats changent d’une tentative à l’autre — lorsqu’un actif connu n’est parfois pas trouvé"

    Avec `auto`, chaque recherche peut atteindre des moteurs différents, donc la même requête peut donner de meilleurs ou de moins bons résultats d’une tentative à l’autre. Réessayez une fois, ou définissez `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND=google,bing,duckduckgo`.

## `LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT` {: #librefolio-web-link-finder-timeout }

Limite de durée d’une recherche, en secondes.

**Valeur par défaut** : `6`.

Au moins `1`. Toute autre valeur signifie la valeur par défaut.

## `LIBREFOLIO_WEB_LINK_FINDER_MAX` {: #librefolio-web-link-finder-max }

Nombre maximal de liens renvoyés par une recherche.

**Valeur par défaut** : `5`.

Un nombre entier, au moins `1`. Toute autre valeur signifie la valeur par défaut.

## `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` {: #librefolio-web-link-finder-api-key }

Clé pour le moteur `apikey`. Voir [Secrets](../configuration_secrets/secrets.md#secrets).

**Valeur par défaut** : vide.

`LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` la lit plutôt dans un fichier.
