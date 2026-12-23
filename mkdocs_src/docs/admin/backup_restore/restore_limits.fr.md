# 📤 Limites de taille d'une restauration {: #restore-upload-limit }

Un administrateur téléverse l'archive depuis [Paramètres › Administration › Sauvegarde](restore_app.md#restore-settings), via `PUT /api/v1/backup/restore/upload`, et l'instance la vérifie sur une copie, comme le fait `backup restore --dry-run` sur la [ligne de commande](../cli_backup/dry_run.md#backup-restore-dry-run). Deux variables limitent la taille maximale d'une archive ; les deux sont désactivées par défaut.

| Variable | Ce qu'elle limite | Désactivée |
| --- | --- | --- |
| `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` | L'archive telle qu'elle est envoyée, compressée | Non définie, vide ou `0` |
| `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` | L'archive une fois décompressée, d'après les tailles déclarées dans son manifeste | Non définie, vide ou `0` |

Un nombre entier, tel que `2048`, correspond à ce nombre de mégaoctets, de 1024 × 1024 octets chacun.

---

## 📤 Limiter le téléversement {: #upload-limit }

1. **Dans `.env`**, ou dans l'environnement du conteneur :

    ```bash
    LIBREFOLIO_BACKUP_MAX_UPLOAD_MB=2048
    ```

2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
3. **Dans la configuration du proxy** en amont de LibreFolio, laissez passer au moins autant : Nginx avec `client_max_body_size`, dont la valeur par défaut n'est que de 1 Mo (`client_max_body_size 2048m;` correspond à l'exemple), et votre CDN, s'il limite la taille d'une requête.

Paramètres › Administration › Sauvegarde affiche la limite sur la carte de restauration (*Archives jusqu'à 500 Mo.*) et refuse un fichier plus volumineux avant de l'envoyer. L'API la lit dans `upload_limit_mb` de `GET /api/v1/backup/restore/status` : `0` pour aucune limite, `null` pour une valeur illisible.

??? info "📡 Ce que répond le téléversement"

    | Le téléversement répond | Code | Quand |
    | --- | --- | --- |
    | `413` | `backup_too_large`, avec la limite dans `limit_mb` | Archive au-delà de la limite : avant d'écrire quoi que ce soit si la requête annonce sa taille, sinon dès que le téléversement dépasse la limite. Rien n'est conservé |
    | `413` sans `backup_too_large` | — | Il provient du proxy, pas de LibreFolio |
    | `503` | `backup_upload_unavailable` | Valeur qui n'est pas un nombre entier (`500MB`, `-1`) : le serveur ne s'arrête pas, mais le journal de démarrage contient déjà `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: …` (`check` vaut `backup.upload_limit`), et chaque téléversement écrit dans le journal `The upload limit of a restore cannot be read` |
    | `507` | `backup_no_space` | Le disque du [dossier de travail](../filesystem.md#work-folder) n'a pas de place pour l'archive, ou, pendant la vérification, pour sa copie décompressée (de combien : [Vérifier une sauvegarde](check.md#compare)) ; également lorsque le disque ne se déclare plein qu'à la fin du fichier, comme peuvent le faire un système de fichiers réseau ou un quota. La vérification a son propre code, `no_space` : `507` si elle ne peut même pas démarrer, refus de l'archive une fois lancée |
    | `500` | `backup_upload_failed` | Le téléversement ne peut pas être écrit pour une autre raison ; le journal en contient la cause |

---

## 📦 Limiter la taille décompressée {: #restore-size-limit }

Un zip peut se décompresser en bien plus que sa taille, sur le disque du dossier de travail. `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` fixe le maximum auquel il peut se décompresser, contrôlé d'après les tailles déclarées dans le manifeste avant que quoi que ce soit ne soit décompressé :

```bash
LIBREFOLIO_BACKUP_MAX_RESTORE_MB=16384
```

- 🚫 Une archive au-delà de la limite est refusée avant toute décompression : la vérification échoue avec le code `unpacked_too_large`, et rien de la copie ne subsiste. Une archive sécurisée est d'abord déchiffrée (environ sa taille), puis mesurée de la même manière.
- ⌨️ `backup restore` sur la ligne de commande suit la même limite. Une valeur que vous définissez l'emporte toujours, `0` compris : la personne qui exécute le serveur lève la limite pour une commande avec `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` placé devant ([Essayer une restauration sur une copie](../cli_backup/dry_run.md#backup-restore-dry-run)).

??? info "⚠️ Une valeur qui n'est pas un nombre entier"

    Elle n'arrête pas le serveur : le journal de démarrage contient déjà `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: …` (`check` vaut `backup.restore_limit`). Ensuite, chaque vérification, `POST /api/v1/backup/restore/stage`, répond `503` avec le code `backup_restore_unavailable` ; l'archive est conservée et le journal contient une erreur.

---

<nav class="lf-step-nav" markdown>
[← 2. Vérifier une sauvegarde](check.md){ .lf-step-nav__prev }
[Ce qui suit →](index.md#what-follows){ .lf-step-nav__next }
</nav>
