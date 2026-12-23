# 🔎 Vérifier une sauvegarde {: #check }

Deux commandes vérifient une archive sans rien modifier : `backup inspect` dit si l'archive est intacte, `backup restore --dry-run` si cette installation peut la restaurer. Exécutez `inspect` de temps en temps sur les copies que vous conservez, et `--dry-run` avant un déplacement, sur l'installation qui recevra l'archive.

---

## ⌨️ Lancer les vérifications {: #run }

**Dans le terminal du serveur**, à l'intérieur du conteneur avec Docker : une archive dans `LibreFolio-data/backups/` se trouve là dans `/app/backend/data/prod-docker/backups/`, et une sauvegarde [conservée](kept.md#kept-backups) se trouve dans son propre dossier.

```bash
# Is the archive whole, and what does it hold?
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Can this installation restore it? A restore tried on a copy
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip --dry-run
```

Installation sur l'hôte : `pipenv run ./dev.py backup …` avec le chemin de l'archive sur l'hôte.

!!! tip "🖱️ La même vérification depuis l'application"

    **Restaurer une archive**, dans Paramètres › Administration › Sauvegarde, exécute la même vérification que `--dry-run` sur une archive provenant de votre ordinateur : lisez le rapport, puis **Abandonner cette archive**, et rien ne change ([Restaurer depuis l'application](restore_app.md#restore-settings)).

---

## 📋 Ce que dit chaque vérification {: #compare }

| | `backup inspect` | `backup restore --dry-run` |
| --- | --- | --- |
| Elle répond | Si l'archive est intacte : taille et SHA-256 de chaque entrée, comparés au manifeste | Si cette installation peut la restaurer : archive décompressée dans une copie, mise à jour et vérifiée |
| Elle affiche | Qui a créé l'archive et quand, la révision de la base de données, les lignes et les tables, les fichiers, la présence ou non de la clé d'instance | La même chose, plus : les migrations qu'une restauration appliquerait, les totaux du grand livre de la copie comparés à ceux de l'archive, les clés de fournisseur rechiffrées avec la clé de cette installation ou à saisir à nouveau, les administrateurs avec lesquels vous vous connecteriez |
| Elle nécessite | N'importe quel LibreFolio, serveur en marche ou arrêté ; aucun répertoire de données, sauf pour une sauvegarde sécurisée, qu'elle déchiffre dans son [dossier de travail](../filesystem.md#work-folder) | L'installation qui recevrait l'archive (le serveur peut continuer de fonctionner) et de l'espace libre dans son [dossier de travail](../filesystem.md#work-folder) : archive décompressée + deux fois sa base de données + 64 Mo |
| Elle se termine par | `✅ Every entry matches the manifest` | `✅ The archive can be restored. Dry run: the instance was left as it is, and the copy removed.` |

- 🗝️ `--dry-run` indique ce qu'il advient des clés enregistrées des fournisseurs de données : `Saved provider keys: 2 re-encrypted with this instance's key` si la sauvegarde transporte la clé qui les a chiffrées, `⚠️ 1 saved provider key cannot be read with this instance's key: enter it again after the restore` pour celles qu'elle ne peut pas lire ([La clé d'instance](instance_key.md#instance-key)).
- ❌ Un refus se termine par un code entre parenthèses : [Quand quelque chose ne va pas](../backup_moving.md#troubleshooting). Listes complètes dans « Vérifier une archive » et [Essayer une restauration sur une copie](../cli_backup/dry_run.md#backup-restore-dry-run), dans Outils d’administration en ligne de commande : sauvegardes.

---

## 🔐 Une sauvegarde sécurisée {: #check-secure }

Les deux commandes demandent d'abord le mot de passe d'un `.lfbk`, au terminal ou avec `--password-file FILE` / `--password-stdin`, comme `backup create` ; un `.zip` ignore les deux options.

```bash
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.lfbk
```

- 📂 Elles le déchiffrent dans un dossier privé du [dossier de travail](../filesystem.md#work-folder), en dehors du répertoire de données, que seul l'utilisateur du serveur peut ouvrir, et suppriment l'archive déchiffrée à la fin : il faut aussi de la place à cet endroit, environ la taille du `.lfbk`.
- ✅ Le rapport ajoute `Secure backup: decrypted with its password`. Mot de passe incorrect : `❌ The password does not open this backup (wrong_password)`.

??? info "⚡ Après une interruption brutale"

    Après une coupure de courant ou un `kill -9`, le prochain démarrage de LibreFolio supprime ce qui est resté en clair : l'archive de `--dry-run` aussitôt, le dossier de `inspect` au bout d'une heure, que le prochain `inspect` supprime aussi.

---

<nav class="lf-step-nav" markdown>
[← 1. Faire une sauvegarde](create_app.md){ .lf-step-nav__prev }
[3. Restaurer →](restore_app.md){ .lf-step-nav__next }
</nav>
