# 📈 Fournisseurs de prix et imports de courtiers {: #providers-and-imports }

**Pauses des fournisseurs**, les deux premières options : pendant une pause, aucune requête n'atteint le fournisseur. Activées par défaut. Un `Retry-After` d'un fournisseur peut encore demander davantage, jusqu'à un jour. Une valeur inutilisable dans l'une ou l'autre variable n'arrête pas le serveur : le journal contient une erreur et les deux valeurs par défaut s'appliquent.

## `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` {: #librefolio-provider-cooldown-base-seconds }

La première pause d'un fournisseur de prix qui répond « trop de requêtes » (HTTP 429) ; chaque refus consécutif double la pause suivante. Un nombre entier de secondes de `0` à `86400` ; `0` désactive les pauses. Voir [Pauses des fournisseurs](../settings/provider_pauses.md#provider-pauses).

**Valeur par défaut**: `60`.

## `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` {: #librefolio-provider-cooldown-max-seconds }

La pause la plus longue que le doublement atteint : un nombre entier de secondes de `1` à `86400`, pas inférieur à la première pause tant que les pauses sont activées. Un `Retry-After` d'un fournisseur peut encore demander davantage, jusqu'à un jour. Voir [Combien de temps dure une pause](../settings/provider_pauses.md#provider-pauses-length).

**Valeur par défaut**: `3600`.

## `LIBREFOLIO_PROBE_RATE_LIMIT` {: #librefolio-probe-rate-limit }

Combien de fois par minute un utilisateur peut tester les paramètres d'un fournisseur de prix (**Tester la Configuration** dans le formulaire d'actif ; **Demander au Fournisseur** compte aussi). Un nombre entier de `0` à `10000` ; `0` désactive la limite.

**Valeur par défaut**: `30`.

Les tests peuvent appeler le fournisseur ; au-delà de la limite, le formulaire indique à l'utilisateur quand réessayer.

`0` uniquement pour une instance de test (`./dev.py server --test` le fait) : le journal contient un avertissement à chaque démarrage. Lue à chaque test : une modification s'applique sans redémarrage. Une valeur inutilisable n'arrête pas le serveur : le journal contient une erreur et `30` s'applique.

## `LIBREFOLIO_BRIM_PREWARM` {: #librefolio-brim-prewarm }

Facultative. `true` prépare les workers d'import de rapports de courtiers au démarrage, avec les plugins d'import chargés. Voir [Architecture BRIM → Préchargement et préchauffage](../../developer/backend/brim/architecture/concurrency.md#parse-pool-warm-up).

**Valeur par défaut**: `false` (`true` en mode test).

Le premier import de courtier après un démarrage est environ 4 secondes plus rapide, pour environ 80 Mo de mémoire dès le démarrage et environ 1,4 seconde de CPU à chaque démarrage ; sur une petite machine cloud, ils coûtent plus que les secondes qu'ils font gagner, donc elle est désactivée.

Valeurs valides : `true` ou `false` ; `1`/`0`, `yes`/`no` et `on`/`off` fonctionnent aussi, quelle que soit la casse. Toute autre valeur n'arrête pas le serveur, contrairement aux options principales : le journal contient un avertissement au démarrage et l'option reste désactivée.
