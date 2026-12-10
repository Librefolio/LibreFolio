# 📤 La limite de taille d'envoi d'une restauration {: #restore-upload-limit }

Un administrateur téléverse l'archive depuis Paramètres › Administration › Sauvegarde ([Restaurer depuis Paramètres › Administration › Sauvegarde](restore_app.md#restore-settings)), via `PUT /api/v1/backup/restore/upload`, et l'instance la vérifie sur une copie, comme le fait `backup restore --dry-run` sur la [ligne de commande](../cli_backup/dry_run.md#backup-restore-dry-run). Deux variables limitent sa taille maximale.

**`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`** limite l'archive telle qu'elle est envoyée, compressée :

| Valeur | Archive la plus volumineuse acceptée |
| --- | --- |
| Non définie, ou vide | Aucune limite |
| `0` | Aucune limite |
| Un nombre entier, tel que `2048` | Ce nombre de mégaoctets, de 1024 × 1024 octets chacun |

1. **Dans `.env`**, ou dans l'environnement du conteneur :

    ```bash
    LIBREFOLIO_BACKUP_MAX_UPLOAD_MB=2048
    ```

2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
3. **Dans la configuration du proxy** en amont de LibreFolio, laissez passer au moins autant : Nginx avec `client_max_body_size`, dont la valeur par défaut n'est que de 1 Mo (`client_max_body_size 2048m;` correspond à l'exemple), et votre CDN, s'il limite la taille d'une requête.

La limite en vigueur se lit dans `upload_limit_mb` de `GET /api/v1/backup/restore/status` : `0` pour aucune limite, `null` pour une valeur illisible. Paramètres › Administration › Sauvegarde l'affiche sur la carte de restauration (*Archives jusqu'à 500 Mo.*) et refuse un fichier plus volumineux avant de l'envoyer.

| Le téléversement répond | Code | Quand |
| --- | --- | --- |
| `413` | `backup_too_large`, avec la limite dans `limit_mb` | Archive au-delà de la limite : avant d'écrire quoi que ce soit si la requête annonce sa taille, sinon dès que le téléversement dépasse la limite. Rien n'est conservé |
| `413` sans `backup_too_large` | — | Il provient du proxy, pas de LibreFolio |
| `503` | `backup_upload_unavailable` | Valeur qui n'est pas un nombre entier (`500MB`, `-1`) : le serveur ne s'arrête pas, mais le journal de démarrage contient déjà `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: …` (`check` vaut `backup.upload_limit`) et chaque téléversement ajoute au journal une erreur qui nomme la variable : `The upload limit of a restore cannot be read` |
| `507` | `backup_no_space` | Le disque du répertoire de données n'a pas de place pour l'archive et, pendant la vérification, pour sa copie décompressée (de combien : [Essayer une restauration sur une copie](../cli_backup/dry_run.md#backup-restore-dry-run)) ; également lorsque le disque ne se déclare plein qu'à la fin du fichier, comme peuvent le faire un système de fichiers réseau ou un quota. La vérification a son propre code, `no_space` : `507` si elle ne peut même pas démarrer, refus de l'archive une fois lancée |
| `500` | `backup_upload_failed` | Le téléversement ne peut pas être écrit pour une autre raison ; le journal en contient la cause |

**`LIBREFOLIO_BACKUP_MAX_RESTORE_MB`** limite la taille décompressée, d'après les tailles déclarées dans le manifeste, avant que la vérification ne décompresse quoi que ce soit : un zip peut se décompresser en bien plus que sa taille, sur le disque du répertoire de données.
{: #restore-size-limit }

| Valeur | Taille décompressée maximale d'une archive |
| --- | --- |
| Non définie, ou vide | Aucune limite |
| `0` | Aucune limite |
| Un nombre entier, tel que `16384` | Ce nombre de mégaoctets, de 1024 × 1024 octets chacun |

- Une archive au-delà de la limite est refusée avant toute décompression : la vérification échoue avec le code `unpacked_too_large`, rien de la copie ne subsiste. Une archive sécurisée est d'abord déchiffrée (environ sa taille), puis mesurée de la même manière.
- Une valeur que vous définissez l'emporte toujours, `0` compris. `backup restore` sur la ligne de commande suit la même limite ; la personne qui exécute le serveur la lève pour une commande avec `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` placé devant ([Essayer une restauration sur une copie](../cli_backup/dry_run.md#backup-restore-dry-run)).
- Une valeur qui n'est pas un nombre entier n'arrête pas le serveur : le journal de démarrage contient déjà `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: …` (`check` vaut `backup.restore_limit`), puis chaque vérification, `POST /api/v1/backup/restore/stage`, répond `503` avec le code `backup_restore_unavailable`, l'archive est conservée et le journal contient une erreur.
