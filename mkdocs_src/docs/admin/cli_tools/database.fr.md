# 🗄️ Maintenir la base de données {: #maintain-the-database }

Les commandes qui maintiennent la base de données en bon état. Ce sur quoi une mise à niveau peut s’arrêter a sa propre page :

- [Deux comptes avec la même adresse e-mail](email_case_conflict.md) ;
- [Corrections post-migration](post_migration_fixes.md) ;
- [Codes de devise qui ne sont pas des codes ISO](currency_codes.md).

---

## ⬆️ Appliquer les migrations {: #apply-migrations }

Chaque démarrage du serveur applique lui-même les migrations en attente : vous devez rarement le faire à la main.

**Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio, **avec le serveur arrêté** : `db upgrade` refuse de s’exécuter tant que le serveur répond sur le port configuré. `db current`, `db check` et `db currencies` ne changent rien et s’exécutent aussi avec le serveur démarré.

```bash
# Appliquer les migrations en attente
pipenv run ./dev.py db upgrade

# Afficher la migration à laquelle se trouve la base de données
pipenv run ./dev.py db current

# Rechercher les contraintes CHECK manquantes : ne change rien, quitte avec le code de sortie 1 s’il y en a
pipenv run ./dev.py db check

# Vérifier que le fichier n’est pas endommagé, comme une restauration vérifie une archive (intégrité, clés étrangères,
# texte qui n’est pas en UTF-8, migration) : lecture seule, quitte avec le code de sortie 1 s’il trouve quelque chose
pipenv run ./dev.py db check --integrity

# Lister les codes de devise qui ne sont pas des codes ISO : ne change rien, quitte avec le code de sortie 1 s’il y en a
pipenv run ./dev.py db currencies

# Mettre à niveau et vérifier un autre fichier de base de données, par exemple une copie
pipenv run ./dev.py db upgrade /path/to/copy/app.db
pipenv run ./dev.py db check /path/to/copy/app.db
```

`db upgrade` amène la base de données à la dernière migration ; `db current` affiche celle où elle se trouve.

- 📄 Sans chemin, les commandes utilisent la base de données configurée : celle de test quand [`LIBREFOLIO_TEST_MODE`](../configuration/tool_parameters.md#librefolio-test-mode) est activée. Un chemin désigne un autre fichier SQLite : un chemin relatif part de la racine du projet, quel que soit le dossier depuis lequel vous exécutez la commande. Le fichier doit exister, sauf pour `db upgrade`, qui le crée (dossier compris) et le met à jour.
- 🐳 **Dans Docker**, le chemin se trouve à l’intérieur du conteneur : `LibreFolio-data/` correspond à `/app/backend/data/prod-docker`, la base de données est `sqlite/app.db` dans ce dossier.
    - `db current`, `db check` et `db currencies` : serveur en cours d’exécution, `docker compose exec librefolio python dev.py db current <path>`.
    - `db upgrade` et `db downgrade` : serveur arrêté (`docker compose stop librefolio`), puis un conteneur ponctuel, `docker compose run --rm librefolio python dev.py db upgrade <path>` ([détails](../docker_advanced/commands.md#docker-exec)).
- 🔒 Quand un serveur qui démarre ou une autre commande est déjà en train de créer ou de migrer la même base de données, `db upgrade` attend, puis continue (Ctrl+C l’interrompt) ; `db downgrade` refuse et ne change rien. Une copie reçoit à côté d’elle un fichier vide `.migrate.lock` : vous pouvez le supprimer dès qu’aucune commande ne s’exécute sur la copie.

---

## 🔧 Ajouter les paramètres globaux manquants {: #add-missing-global-settings }

**Sur l’hôte** ou **dans Docker avec le serveur en cours d’exécution** :

```bash
pipenv run ./dev.py user init-settings
```

Ajoute les [paramètres globaux](../settings/index.md) manquants avec leurs valeurs par défaut, comme le fait chaque démarrage, mais sans démarrer le serveur ; la commande ne modifie jamais une valeur déjà définie.

---

## 🧹 Réinitialiser la base de données {: #reset-the-database }

**Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio, **avec le serveur arrêté** :

```bash
pipenv run ./dev.py db create-clean
```

Avec `LIBREFOLIO_TEST_MODE` activée, la base de données supprimée et recréée est celle de test.

!!! warning "Toutes les données seront perdues"

    `db create-clean` supprime la base de données et en crée une vide. Comme `db upgrade`, elle refuse de s’exécuter tant que le serveur est démarré. Elle refuse aussi, sans rien supprimer, tant qu’un serveur qui démarre ou une autre commande crée ou migre la base de données. Les fichiers téléversés et les rapports de courtiers restent sur le disque : [Initialisation et réinitialisation de la base de données](../host_installation.md#database-reset).
