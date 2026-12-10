# 🖥️ Serveur, données et journaux {: #server-and-logs }

## `PORT` {: #port }

Port du serveur web. Avec Docker Compose, le port ouvert sur l'hôte : le conteneur écoute toujours sur `6040`.

**Valeur par défaut**: `6040`.

## `TEST_PORT` {: #test-port }

Port du serveur de test (`./dev.py server --test`).

**Valeur par défaut**: `6041`.

## `LIBREFOLIO_DATA_DIR` {: #librefolio-data-dir }

Dossier de la base de données, des fichiers téléversés, des rapports de courtiers et des journaux ; un chemin relatif part du dossier du projet.

**Valeur par défaut**: `./backend/data/prod`.

**`LIBREFOLIO_DATA_DIR` avec Docker** : fixé à `/app/backend/data/prod-docker`. Pour déplacer les données sur l'hôte, **dans `docker-compose.yml`**, modifiez la partie gauche du volume `./LibreFolio-data`.

## `LOG_LEVEL` {: #log-level }

Ce que le serveur écrit dans les journaux : `TRACE`, `DEBUG`, `INFO`, `WARNING`, `ERROR` ou `CRITICAL`.

**Valeur par défaut**: `INFO`.

À `DEBUG` ou `TRACE`, l'application web écrit aussi dans la console du navigateur chaque appel au serveur ayant échoué, y compris un appel refusé (une réponse `4xx`) ; aux autres niveaux, seulement les erreurs du serveur, les appels restés sans réponse et les réponses qu'elle ne peut pas lire.

## `PREVIEW_CACHE_MAX_MB` {: #preview-cache-max-mb }

Mémoire, en Mo, du cache d'aperçus d'images, pour chaque processus serveur.

**Valeur par défaut**: `50`.
