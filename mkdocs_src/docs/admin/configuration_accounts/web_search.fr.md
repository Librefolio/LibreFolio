# 🔎 Facultatif : recherche web pour les nouveaux actifs {: #optional-web-search-for-new-assets }

Lorsque vous créez un actif, y compris depuis l’assistant d’importation de courtiers, et que la recherche propre à un fournisseur ne trouve rien, LibreFolio peut trouver la page de l’actif au moyen d’une recherche web via la bibliothèque [`ddgs`](https://pypi.org/project/ddgs/). Elle est activée par défaut et n’est jamais utilisée pour les mises à jour de cours.

**Où** : dans le fichier `.env` de LibreFolio : décommentez une ligne de `.env.example` pour en modifier une. Toutes sont facultatives. Redémarrez ensuite LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

| Variable | Valeur par défaut | Ce qu’elle fait |
| --- | --- | --- |
| `LIBREFOLIO_WEB_LINK_FINDER_ENABLED` | `1` | `0` désactive la recherche web ; la recherche propre aux fournisseurs continue de fonctionner. |
| `LIBREFOLIO_WEB_LINK_FINDER_ENGINE` | `ddgs` | `ddgs` ne nécessite aucune configuration. `apikey` est réservé à un service de recherche payant et ne renvoie encore aucun résultat. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_REGION` | `wt-wt` | Région de recherche. `wt-wt` (monde entier) évite que les sites nationaux tels que Borsa Italiana soient relégués. Exemples : `it-it`, `us-en`. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND` | `auto` | Moteurs que `ddgs` interroge : `auto` les fait tourner pour une couverture maximale ; une liste comme `google,bing,duckduckgo` donne des résultats plus stables. |
| `LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT` | `6` | Limite de durée d’une recherche, en secondes : au moins `1`. Toute autre valeur signifie la valeur par défaut. |
| `LIBREFOLIO_WEB_LINK_FINDER_MAX` | `5` | Nombre maximal de liens renvoyés par une recherche : un nombre entier, au moins `1`. Toute autre valeur signifie la valeur par défaut. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | _vide_ | Clé pour le moteur `apikey`. `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` la lit plutôt dans un fichier : voir [Secrets](../configuration_secrets/secrets.md#secrets). |

??? tip "🔁 Les résultats changent d’une tentative à l’autre — lorsqu’un actif connu n’est parfois pas trouvé"

    Avec `auto`, chaque recherche peut atteindre des moteurs différents, donc la même requête peut donner de meilleurs ou de moins bons résultats d’une tentative à l’autre. Réessayez une fois, ou définissez `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND=google,bing,duckduckgo`.
