# 🛠️ Outils en ligne de commande

`dev.py` exécute les tâches d’administration : démarrer le serveur, gérer les utilisateurs et les invitations, maintenir la base de données, sauvegarder l’instance. Chaque page indique **où** exécuter la commande et quand le serveur doit être arrêté.

!!! tip "Où exécuter les commandes"

    | Installation | Où | Forme de la commande |
    | --- | --- | --- |
    | **Sur l’hôte** | Terminal sur le serveur, dans le dossier LibreFolio (la racine du projet), environnement Pipenv | `pipenv run ./dev.py <command>` — ou `./dev.py <command>` après `pipenv shell` |
    | **Docker, serveur en cours d’exécution** | Terminal sur l’hôte, dans le dossier de `docker-compose.yml` | `docker compose exec librefolio python dev.py <command>` |
    | **Docker, serveur arrêté** | Même terminal | `docker compose stop librefolio`, puis `docker compose run --rm librefolio python dev.py <command>` (conteneur ponctuel), puis `docker compose start librefolio` |

    - Il n’y a pas de `pipenv run` dans le conteneur : l’image installe les dépendances globalement.
    - `docker compose exec` démarre la commande en tant que root, puis `dev.py` passe tout seul à l’utilisateur du serveur, si bien que les fichiers qu’il crée restent modifiables par le serveur ; `LIBREFOLIO_ALLOW_ROOT=1` garde root ([détails](../docker_advanced/commands.md#docker-exec)).
    - Les commandes `user`, `db current`, `db check`, `db currencies`, `backup create`, `backup inspect`, `backup restore`, `backup decrypt` et `backup pending` fonctionnent dans l’image ([Sauvegarder avec Docker](../cli_backup/docker.md#backup-docker)). `db upgrade` et `db downgrade` nécessitent l’arrêt du serveur, donc la troisième forme ([Appliquer les migrations](database.md#apply-migrations)). Les commandes de développement telles que `test` ne font pas partie de l’image.

!!! info "📚 Ce guide est réparti sur plusieurs pages"

    | Page | Commandes |
    | --- | --- |
    | [Démarrer le serveur](server.md) | `server` et ses options |
    | [Maintenir la base de données](database.md) | `db upgrade`, `db current`, `db check`, `db currencies`, `user init-settings`, `db create-clean` |
    | [Utilisateurs en ligne de commande](../users/command_line/index.md) | `user …` : comptes, invitations, liens de réinitialisation |
    | [Outils d’administration en ligne de commande : sauvegardes](../cli_backup/index.md) | `backup …` |

    Ce sur quoi une mise à niveau peut s’arrêter : [Deux comptes avec la même adresse e-mail](email_case_conflict.md),
    [Corrections post-migration](post_migration_fixes.md), [Codes de devise qui ne sont pas des codes ISO](currency_codes.md).

---

## 📋 Arborescence complète des commandes {: #full-command-tree }

```bash
# Toutes les commandes, par catégorie
pipenv run ./dev.py --help

# Les options d’une commande
pipenv run ./dev.py server --help
```

??? info "👩‍💻 Commandes pour les développeurs et la documentation"

    - **Frontend** : `pipenv run ./dev.py front build`, `front dev`, `front check` — [Développement du frontend](../../developer/frontend/index.md)
    - **Tests** : `pipenv run ./dev.py test all` — [Parcours de test](../../developer/test-walkthrough/index.md)
    - **Client API** : `pipenv run ./dev.py api sync` — [Vue d’ensemble de l’API](../../developer/api/overview.md)
    - **i18n** : `pipenv run ./dev.py i18n audit` — [Internationalisation](../../developer/frontend/i18n/index.md)
    - **Documentation** : `pipenv run ./dev.py mkdocs deploy` publie cette documentation sur GitHub Pages ; `pipenv run ./dev.py mkdocs gallery` régénère les captures d’écran avec Playwright sur un serveur de test (`--no-populate` conserve les données de test actuelles).

    La boîte à outils complète du développeur : [Guide du flux de travail du développeur](../../developer/dev_workflow.md).

---

## 🔗 Voir aussi {: #related }

- 📄 **[Outils d’administration en ligne de commande : sauvegardes](../cli_backup/index.md)** — Sauvegarder l’instance
