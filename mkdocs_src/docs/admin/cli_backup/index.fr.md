# 💾 Outils d’administration en ligne de commande : sauvegardes

Cette page du guide des commandes couvre `dev.py backup` : créer, vérifier et restaurer une archive, suivre une restauration, travailler avec Docker.

Le reste du guide commence à [Outils en ligne de commande](../cli_tools/index.md).

!!! tip "🖱️ Vous préférez les boutons aux commandes ?"

    Une sauvegarde, ainsi que sa restauration, peuvent être effectuées depuis l’application : **Paramètres › Administration › Sauvegarde**. Voir le [démarrage rapide](../backup_restore/index.md#quick-start). La ligne de commande sert à ce que l’application ne fait pas, comme les sauvegardes planifiées.

---

## 💾 Sauvegarder l’instance {: #backup }

`backup create` place toute l’instance dans un seul zip, le serveur étant en cours d’exécution : base de données, fichiers téléversés, rapports de courtier, scénarios de stress. Pour copier le répertoire de données à la main, voir [Sauvegarde](../filesystem.md#backup).

| Tâche | Commande |
| --- | --- |
| Créer une archive | `backup create` ; avec `--encrypt` une [archive sécurisée](secure.md#backup-secure), avec `--sealed` ou `--recipient` une [archive scellée](sealed.md#backup-sealed) pour les sauvegardes qui tournent seules |
| Vérifier une archive et voir ce qu’elle contient | `backup inspect` |
| Essayer une restauration sur une copie, sans toucher à l’instance | `backup restore --dry-run` |
| Restaurer au prochain démarrage du serveur | `backup restore` |
| Suivre ou annuler une restauration | `backup pending` |
| Extraire le zip d’une archive sécurisée | `backup decrypt` |
| Générer la clé d’une archive scellée | `backup keygen` |

**Où s’exécutent les commandes :**

| Installation | Où | Commande |
| --- | --- | --- |
| Hôte | Terminal du serveur, dossier LibreFolio | `pipenv run ./dev.py backup …` |
| Docker | Terminal du serveur, dossier de `docker-compose.yml` : la commande s’exécute dans le conteneur | `docker compose exec librefolio python dev.py backup …`, avec les chemins du conteneur : [Sauvegarder avec Docker](docker.md#backup-docker) |
| Un de vos ordinateurs | `backup keygen`, et ouvrir une archive scellée là où se trouve la clé privée | [Une archive scellée](sealed.md#backup-sealed) |

Un chemin relatif (`-o`, archives, fichiers de mot de passe) part de la racine du projet, quel que soit l’endroit d’où vous lancez la commande : préférez les chemins absolus. `backup --test-db create` sauvegarde le répertoire de données de test : une option de développement.

---

## 🔗 Voir aussi

- 📄 **[Outils en ligne de commande](../cli_tools/index.md)** — Démarrer le serveur, gérer les utilisateurs, maintenir la base de données, …
