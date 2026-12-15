# 💻 Paramètres définis par les outils {: #parameters-set-by-the-tools }

`./dev.py` et Docker Compose les définissent pour vous : ne les modifiez que si vous savez pourquoi.

## `HOST` {: #host }

Adresse sur laquelle `./dev.py server` écoute ; `127.0.0.1` n'accepte que les connexions locales. Docker Compose utilise toujours `0.0.0.0`.

**Valeur par défaut**: `0.0.0.0`.

## `LIBREFOLIO_LOG_LEVEL` {: #librefolio-log-level }

Remplace `LOG_LEVEL` lorsqu'elle est définie ; `./dev.py server --debug` et `./dev.py server --test` la définissent à `DEBUG`.

**Valeur par défaut**: non définie : [`LOG_LEVEL`](server.md#log-level) décide.

## `LIBREFOLIO_API_DOCS` {: #api-docs-debug }

Définie à `1` par `./dev.py server --debug`, ce qui active les pages de documentation de l'API ([`LIBREFOLIO_API_DOCS`](protections.md#librefolio-api-docs)).

**Valeur par défaut**: `false`.

## `LIBREFOLIO_NO_SCHEDULER` {: #librefolio-no-scheduler }

Toute valeur non vide, `0` compris, désactive les synchronisations planifiées des prix et des taux de change. Définie par `./dev.py server --no-scheduler`.

**Valeur par défaut**: non définie : les synchronisations s'exécutent.

## `LIBREFOLIO_TEST_MODE` {: #librefolio-test-mode }

`1`, `true`, `on` ou `yes`, quelle que soit la casse et sans compter les espaces autour, bascule vers le dossier de données de test. Uniquement pour les exécutions de test de LibreFolio : `./dev.py server --test` et les lanceurs de test la définissent, `./dev.py server` la désactive.

**Valeur par défaut**: non définie : le dossier des données de production.

Un serveur démarré sans `./dev.py` (`uvicorn` directement, une unité de service) la prend dans son propre environnement. Sur une instance en cours d'utilisation, en dehors du lanceur de test, les [contrôles au démarrage](../configuration_security/startup_checks.md#startup-checks) la signalent comme une erreur.

## `LIBREFOLIO_TEST_DATA_DIR` {: #librefolio-test-data-dir }

Dossier des données de test ; il ne peut pas chevaucher celui de production.

**Valeur par défaut**: `./backend/data/test`.
