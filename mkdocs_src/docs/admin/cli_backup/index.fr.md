# 💾 Outils d’administration en ligne de commande : sauvegardes

`dev.py backup` crée, vérifie et restaure les archives de l’instance depuis un terminal : une page par commande ci-dessous. Le reste du guide des commandes commence à [Outils en ligne de commande](../cli_tools/index.md).

!!! tip "🖱️ Vous préférez les boutons aux commandes ?"

    Une sauvegarde, ainsi que sa restauration, peuvent être effectuées depuis l’application : **Paramètres › Administration › Sauvegarde**. Voir le [démarrage rapide](../backup_restore/index.md#quick-start). La ligne de commande sert à ce que l’application ne fait pas, comme les sauvegardes planifiées.

---

## 💾 Sauvegarder l’instance {: #backup }

`backup create` place toute l’instance dans un seul zip, le serveur étant en cours d’exécution : base de données, fichiers téléversés, rapports de courtier, scénarios de stress. Pour copier le répertoire de données à la main, voir [Sauvegarde](../filesystem.md#backup).

| Tâche | Commande | Page |
| --- | --- | --- |
| Créer une archive | `backup create` | [Créer une archive](create.md#create-an-archive) |
| La chiffrer avec un mot de passe, ou la remettre en zip | `backup create --encrypt`, `backup decrypt` | [Une archive sécurisée](secure.md#backup-secure) |
| La sceller pour une clé à vous, pour les sauvegardes qui tournent seules | `backup keygen`, `backup create --sealed` | [Une archive scellée](sealed.md#backup-sealed) |
| Vérifier une archive et voir ce qu’elle contient | `backup inspect` | [Vérifier une archive](inspect.md#check-an-archive) |
| Essayer une restauration sur une copie, sans toucher à l’instance | `backup restore --dry-run` | [Essayer une restauration sur une copie](dry_run.md#backup-restore-dry-run) |
| Restaurer : LibreFolio redémarre pour l’appliquer | `backup restore` | [Restaurer une archive](restore.md#backup-restore) |
| Restaurer avec la clé d’instance d’une autre installation | `backup restore --instance-key-file` | [La clé d’une autre installation](instance_key.md#backup-restore-instance-key) |
| Suivre ou annuler une restauration | `backup pending` | [Suivre ou annuler une restauration](pending.md#backup-pending) |
| Lire l’état d’une restauration depuis un script | `backup pending --json`, `--recover` | [L’état de la restauration pour les scripts](pending_scripts.md#backup-pending-json) |
| Démarrer à la main une autre installation sur une archive | — | [Utiliser une archive ailleurs](other_installation.md#use-an-archive-on-another-installation) |

---

## 📍 Où s’exécutent les commandes {: #where }

| Installation | Où | Commande |
| --- | --- | --- |
| Hôte | Terminal du serveur, dossier LibreFolio | `pipenv run ./dev.py backup …` |
| Docker | Terminal du serveur, dossier de `docker-compose.yml` : la commande s’exécute dans le conteneur | `docker compose exec librefolio python dev.py backup …`, avec les chemins du conteneur : [Sauvegarder avec Docker](docker.md#backup-docker) |
| Un de vos ordinateurs | `backup keygen`, et ouvrir une archive scellée là où se trouve la clé privée | [Une archive scellée](sealed.md#backup-sealed) |

- 📁 Un chemin relatif (`-o`, archives, fichiers de mot de passe) part de la racine du projet, quel que soit l’endroit d’où vous lancez la commande : préférez les chemins absolus.
- 🧪 `backup --test-db create` sauvegarde le répertoire de données de test : une option de développement.

---

## 🔗 Voir aussi

- 📄 **[Outils en ligne de commande](../cli_tools/index.md)** — Démarrer le serveur, gérer les utilisateurs, maintenir la base de données, …
- 💾 **[Sauvegarder, restaurer et déplacer votre instance](../backup_restore/index.md)** — Les mêmes sauvegardes depuis l’application, et ce qu’on en fait
