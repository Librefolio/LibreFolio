# 🗄️ Conserver des copies hors du serveur {: #keep-copies }

`backups/` se trouve dans le répertoire de données, sur le même disque : une sauvegarde qui y reste ne survit pas à la perte du disque. Une archive téléchargée depuis Paramètres est déjà hors du serveur ; depuis la ligne de commande, écrivez les archives sur un autre disque, un NAS ou hors site, selon un calendrier.

---

## 🌙 Chaque nuit avec cron {: #cron }

**Dans la `crontab` de l'utilisateur qui exécute LibreFolio** (`crontab -e`), chaque nuit à 03:30 :

=== "Installation sur l'hôte"

    `--output` écrit l'archive directement sur le NAS :

    ```text
    30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /mnt/nas/librefolio/
    ```

=== "Docker"

    Ajoutez `-T` : cron ne donne pas de terminal à la commande. L'archive arrive dans un dossier qui lui est propre dans `LibreFolio-data/backups/`, où le [nettoyage automatique](kept.md#backup-cleanup), une fois configuré, empêche le disque de se remplir : copiez-la ailleurs avec votre outil habituel.

    ```text
    30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create
    ```

**Archives [sécurisées](secure.md#secure)** : ajoutez `--password-file` avec un fichier contenant le mot de passe, puisque cron n'a pas de terminal pour le demander. Avec Docker, le secret de [Le mot de passe comme secret Docker](create_cli.md#docker-secret) :

```text
30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create --password-file /run/secrets/backup_password
```

- 📁 Le dossier de `--output` doit exister au moment où la commande s'exécute : montez d'abord le NAS. Un chemin qui ne correspond pas à un dossier existant devient le nom de l'archive.
- 🔢 La commande affiche ce qu'elle a fait et se termine avec le code `1` lorsque l'archive n'est pas à l'emplacement demandé : conservez la sortie, ou demandez à cron de vous l'envoyer par e-mail.
- 🧭 cron dispose d'un `PATH` court : s'il ne trouve pas `pipenv` ou `docker`, écrivez le chemin complet (`command -v pipenv` l'affiche).
- 🗑️ LibreFolio ne supprime aucune de ces archives : retirez vous-même les anciennes. Conservez-en plusieurs, et la dernière créée avant chaque mise à jour.
- 🔑 Conservez aussi une copie de `.env`, aussi privée que les archives : aucune archive ne la contient. Et une copie de `secrets/`, sauf si vos archives sont sécurisées : une archive en clair ou [scellée](../backup_sealed.md#sealed) laisse la clé d'instance de côté ([La clé d'instance](instance_key.md#instance-key)).
- 🔏 Des archives nocturnes que le serveur lui-même ne peut pas ouvrir, sans fichier de mot de passe sur son disque : [Chaque nuit avec cron](../backup_sealed.md#sealed-cron), dans Sauvegardes scellées.

---

## 🧰 Sauvegardes avec restic ou Backrest {: #restic }

LibreFolio écrit l'archive ; un outil de sauvegarde l'emporte hors site et en conserve un historique. [restic](https://restic.net/) copie un dossier vers S3, Backblaze B2, SFTP et d'autres, de manière chiffrée, et oublie les anciennes copies selon une règle de votre choix. [Backrest](https://github.com/garethgeorge/backrest) est une interface web pour restic, avec son propre planificateur ; les deux ne font que lire le dossier des archives.

Recette nocturne, installation sur l'hôte. **Dans un fichier privé** (`chmod 600`), les variables de restic :

```bash
# /etc/librefolio-restic.env: where the copies go, and the file with restic's password
RESTIC_REPOSITORY=sftp:backup@nas.example:/srv/restic/librefolio
RESTIC_PASSWORD_FILE=/root/.restic-librefolio-password
```

**Dans la `crontab`** :

```text
30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /var/backups/librefolio/ && . /etc/librefolio-restic.env && restic backup /var/backups/librefolio/ && restic forget --keep-daily 7 --keep-weekly 4 --prune && find /var/backups/librefolio/ -name 'librefolio-backup-*' -mtime +2 -delete
```

La ligne crée l'archive, envoie le dossier, conserve sept copies quotidiennes et quatre hebdomadaires dans le dépôt et supprime les archives locales de plus de deux jours.

- 🐳 **Avec Docker**, créez l'archive avec la ligne Docker de [Chaque nuit avec cron](#cron) et indiquez à restic le dossier de l'hôte `LibreFolio-data/backups/`.
- 🖥️ **Avec Backrest**, ajoutez un plan sur ce dossier, avec sa planification et sa rétention, et laissez `backup create` dans cron.
- 🔐 **Le mot de passe de restic est une clé pour toutes vos données** : quiconque le détient lit chaque copie. Aussi privé que le mot de passe d'une [sauvegarde sécurisée](secure.md#secure), avec une copie ailleurs : perdu, le dépôt ne peut plus être lu.
- 🔑 **Aucune clé publique.** restic utilise son mot de passe pour écrire comme pour lire : le serveur qui envoie les copies peut aussi les lire. Si cela pose problème, envoyez des [sauvegardes scellées](../backup_sealed.md#sealed-cron) (`--sealed`), que seule votre clé privée ouvre. Les [sauvegardes sécurisées](secure.md#secure) (`--password-file`) fonctionnent aussi, mais leur mot de passe réside dans un fichier sur le même serveur.
- 📦 **Peu de déduplication possible.** Chaque archive est compressée, une archive sécurisée est chiffrée : restic stocke chaque archive presque intégralement. Prévoyez l'espace du dépôt pour les copies que vous conservez.
- 🧪 **Essayez une restauration avant d'en avoir besoin.** `restic restore latest --target /tmp/librefolio-check`, puis vérifiez l'archive avec [`backup restore --dry-run`](check.md#check).
