# 🩺 Une base de données endommagée {: #damaged-database }

Un disque défaillant peut abîmer une partie du fichier de la base de données. LibreFolio ne le répare jamais : une réparation supprimerait ce qu'il ne peut pas lire, et vos comptes seraient faux sans que rien ne le dise. La solution est votre dernière sauvegarde saine. C'est un cas rare : cette page est là pour le jour où vous en aurez besoin.

---

## 🔎 Comment cela se manifeste {: #damaged-signs }

- ⛔ Une sauvegarde échoue avec *La sauvegarde a échoué : la base de données est endommagée*, `(backup_database_damaged)` en ligne de commande : la base de données ne peut même pas être copiée.
- 💾 Une sauvegarde se termine par *La base de données a échoué au contrôle d'intégrité*.
- 📝 Le journal d'un démarrage indique `Post-migration fixes skipped`, ou LibreFolio ne démarre pas et le journal indique `Failed to apply database migrations` (une mise à jour peut aussi en être la cause).

Pour en être sûr, **dans le terminal du serveur** : `./dev.py db check --integrity` lit le fichier en entier, ne change rien et se termine avec le code de sortie `1` s'il trouve des dommages ([Appliquer les migrations](../cli_tools/database.md#apply-migrations)).

---

## 🛟 Avant de toucher à quoi que ce soit {: #damaged-before }

1. **Copiez votre dernière sauvegarde saine sur un autre disque** : celui où elle se trouve est peut-être celui qui lâche. LibreFolio ne conserve pas de sauvegarde d'une base de données endommagée, et son nettoyage ne supprime jamais la dernière saine ([Sauvegardes sur le serveur](kept.md#backup-cleanup)).
2. **Téléchargez aussi une sauvegarde d'aujourd'hui**, si l'on peut encore en faire une : elle peut contenir ce que vous avez saisi après la sauvegarde saine.
3. **Vérifiez le disque** : sur un disque défaillant, les dommages reviennent.

---

## ♻️ 1. Restaurer la sauvegarde saine {: #damaged-restore }

Restaurez-la comme n'importe quelle autre, [depuis l'application](restore_app.md#restore-settings) ou [depuis la ligne de commande](restore_cli.md#restore-command). Un dommage plus léger n'arrête pas une restauration : la sauvegarde de sécurité est faite malgré tout.

Si la restauration est annulée avec `(swap_failed)`, ou si LibreFolio ne démarre pas, la base de données ne peut même pas être copiée : passez à l'étape 2.

---

## 🧰 2. Mettre de côté la base de données endommagée {: #damaged-aside }

LibreFolio démarre sur une base de données vide, puis restaure la sauvegarde par-dessus. Les fichiers, les sauvegardes sur le serveur et `secrets/` restent à leur place.

!!! warning "Gardez LibreFolio hors d'Internet jusqu'à la restauration"

    Sur une base de données vide, la première personne qui s'inscrit est l'administrateur, et peut télécharger les sauvegardes présentes sur le serveur.

**Sur l'hôte, dossier de `docker-compose.yml`** (le nom de l'archive est un exemple : listez les vôtres avec `ls LibreFolio-data/backups/`) :

```bash
# 1. Arrêtez LibreFolio
docker compose stop librefolio

# 2. Sortez la base de données du dossier de données, avec les fichiers à côté d'elle
mkdir damaged-database
mv LibreFolio-data/sqlite/app.db* damaged-database/

# 3. Démarrez sur une base de données vide, puis restaurez la sauvegarde : LibreFolio redémarre pour l'appliquer
docker compose start librefolio
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

- 🖥️ Installation sur l'hôte : les mêmes étapes dans le [répertoire de données](../filesystem.md), avec `pipenv run ./dev.py backup restore <archive>`.
- 🔐 Si `mv` répond *Permission denied*, les fichiers appartiennent à l'utilisateur du conteneur : ajoutez `sudo` devant.
- 📁 Sortez les fichiers **hors** de `sqlite/` : la restauration remplace ce dossier, et s'arrête si elle y trouve des fichiers qui ne sont pas à LibreFolio.
- 🗃️ Conservez `damaged-database/` jusqu'à ce que vous ayez vérifié ce qui manque.

---

## 🏠 Ou une nouvelle installation {: #damaged-new }

Si le disque est en cause, installez LibreFolio sur un autre et restaurez-y la sauvegarde : [Rapatriez votre LibreFolio](../backup_moving.md#bring-home). Emportez aussi `secrets/`, sauf si la sauvegarde est une sauvegarde sécurisée : il contient la clé des secrets enregistrés ([La clé d'instance](instance_key.md#instance-key)).

---

## 🧾 Ce qui manque {: #damaged-missing }

Ce qui a été saisi après la sauvegarde n'y est pas : saisissez-le à nouveau, ou importez les relevés de vos courtiers à partir de la date de la sauvegarde.

!!! example "Une sauvegarde de dimanche"

    Les dommages apparaissent le mercredi, et la dernière sauvegarde saine est celle de dimanche. Après la restauration, les transactions de lundi et de mardi manquent : vous les importez à nouveau depuis le relevé de votre courtier.
