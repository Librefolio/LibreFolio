# 🛡️ Protections du navigateur et documentation de l'API {: #protections-and-api-docs }

## `LIBREFOLIO_FRAME_PROTECTION` {: #librefolio-frame-protection }

Laissez-la non définie sur votre propre installation. `true` permet uniquement aux pages de LibreFolio de l'afficher dans un cadre. Voir [Protection contre l'encadrement](../configuration_security/frame_protection.md#frame-protection).

**Valeur par défaut**: `false`.

**`LIBREFOLIO_FRAME_PROTECTION`** non définie : des tableaux de bord à une autre adresse, comme les panneaux Home Assistant, peuvent afficher LibreFolio dans un cadre. `true` ajoute `X-Frame-Options: SAMEORIGIN` et `Content-Security-Policy: frame-ancestors 'self'` à chaque réponse.

Les trois règles `object-src 'none'; base-uri 'self'; form-action 'self'` ne dépendent pas de cette option : les pages de LibreFolio les portent toujours ([La Content-Security-Policy](../configuration_security/csp.md#csp)).

Valeurs valides : `true` ou `false` ; `1`/`0`, `yes`/`no` et `on`/`off` fonctionnent aussi, quelle que soit la casse ; toute autre valeur arrête le serveur au démarrage.

## `LIBREFOLIO_CSP_REPORT_ONLY` {: #librefolio-csp-report-only }

Laissez-la non définie sur votre propre installation. `true` ajoute une seconde Content-Security-Policy, plus large, aux pages de l'application web, en mode report-only. Voir [La politique en mode report-only](../configuration_security/report_only.md#csp-report-only).

**Valeur par défaut**: `false`.

Uniquement les pages de l'application web, pas la documentation ni l'API. Elle ne bloque rien : le navigateur liste dans sa console de développeur ce que cette politique bloquerait, sans envoyer de rapport nulle part. La [Content-Security-Policy](../configuration_security/csp.md#csp) appliquée reste toujours active. Mêmes valeurs que `LIBREFOLIO_FRAME_PROTECTION`.

## `LIBREFOLIO_API_DOCS` {: #librefolio-api-docs }

Laissez-la non définie. `true` sert les pages de documentation de l'API : Swagger UI à `/api/v1/docs`, ReDoc à `/api/v1/redoc`, schéma à `/api/v1/openapi.json`.

**Valeur par défaut**: `false`.

**`LIBREFOLIO_API_DOCS`** désactivée : les pages répondent `404`, dans tous les profils et avec Docker aussi (une instance en cours d'utilisation ne publie pas la cartographie de sa propre API).

- **Un navigateur** qui ouvre l'une de ces adresses, une autre adresse sous `/api/` ou une page de documentation qui n'existe pas sous `/mkdocs/` est redirigé vers l'application (`/`).
- **Un programme** reçoit toujours `404` avec `{"detail": "Not Found"}`.
- **Dans l'application web**, une page qui n'existe pas vous ramène à la page d'où vous venez, ou au tableau de bord.

`./dev.py server --debug` l'active ; les exécutions de test de LibreFolio la gardent activée. Valeurs valides : `true` ou `false` ; `1` et `0` fonctionnent aussi. La politique propre à ces pages : [La Content-Security-Policy](../configuration_security/csp.md#csp).
