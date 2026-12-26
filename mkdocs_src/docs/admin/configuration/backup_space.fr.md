# 💾 Sauvegarde et espace {: #backup-and-space }

Les quatre sont lues uniquement depuis l'environnement.

## `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` {: #librefolio-backup-max-upload-mb }

Laissez-la non définie. La taille maximale, en mégaoctets, d'une archive qu'un administrateur peut téléverser pour la vérifier en vue d'une restauration ; `0` signifie aucune limite. Voir [La limite de téléversement d'une restauration](../backup_restore/restore_limits.md#restore-upload-limit).

**Valeur par défaut**: _non défini_ : aucune limite.

**`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`** avec une valeur qui n'est pas un nombre entier : le serveur ne s'arrête pas ; les téléversements répondent `503` et le journal contient une erreur, dès le démarrage ([Contrôles au démarrage](../configuration_security/startup_checks.md#startup-checks)) puis chaque fois que la limite est lue.

## `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` {: #librefolio-backup-max-restore-mb }

Laissez-la non définie. La taille maximale qu'une archive peut atteindre une fois décompressée pendant sa vérification en vue d'une restauration, en mégaoctets, d'après les tailles déclarées dans son manifeste ; `0` signifie aucune limite.

**Valeur par défaut**: _non défini_ : aucune limite.

Une valeur que vous définissez l'emporte toujours, `0` compris ; `backup restore` en ligne de commande la suit aussi. Une archive dépassant la limite est refusée avant toute décompression (`unpacked_too_large`).

**Une valeur qui n'est pas un nombre entier** n'arrête pas le serveur :

- les contrôles d'une restauration répondent `503` (`backup_restore_unavailable`) ;
- le journal contient une erreur dès le démarrage ([Contrôles au démarrage](../configuration_security/startup_checks.md#startup-checks)), puis à chaque contrôle ;
- l'onglet **Sécurité** de Paramètres › Administration le signale (`backup.restore_limit`).

## `LIBREFOLIO_BACKUP_RECIPIENTS` {: #librefolio-backup-recipients }

Une ou deux clés publiques age (`age1…`), séparées par des virgules : `backup create --sealed` crée alors une sauvegarde [scellée](../backup_sealed.md#sealed). Ce n'est pas un secret.

**Valeur par défaut**: _non défini_.

Les clés telles que les affichent `backup keygen` ou `age-keygen` ; deux uniquement pendant un changement de clé. La sauvegarde scellée est un `.tar` que seules les clés privées correspondantes ouvrent, jamais la clé d'instance.

Une valeur inutilisable (une clé qui n'est pas `age1…`, plus de deux, la même deux fois) n'arrête pas le serveur : le journal contient une erreur et l'onglet **Sécurité** de Paramètres › Administration le signale (`backup.recipients`).

## `LIBREFOLIO_STORAGE_LIMIT_MB` {: #librefolio-storage-limit-mb }

Laissez-la non définie sur votre propre installation : la limite se définit dans la barre d'occupation de l'espace de la page **Fichiers**. L'espace que l'instance peut occuper, en mégaoctets ; `0` signifie aucune limite. Voir [La barre d'occupation de l'espace](../backup_restore/space.md#space-used).

**Valeur par défaut**: _non défini_.

- **Définie** : elle l'emporte sur le paramètre **Espace total de LibreFolio (Mo)**, quelle que soit la valeur qu'un administrateur a enregistrée, et le verrouille : le champ de la barre d'occupation de l'espace est désactivé (grisé) et tout enregistrement est refusé.
- **Non définie** : le paramètre décide, `0` jusqu'à ce qu'un administrateur enregistre une autre valeur.
- **Pas un nombre entier** : ignorée, le paramètre s'applique.

Au-delà de la limite, LibreFolio refuse un fichier téléversé, un rapport de courtier, une sauvegarde lancée à la main et une restauration qui porterait les données au-delà ; il ne supprime rien. L'administrateur ne peut pas la relever d'ici : le message demande de le faire à qui héberge l'instance.

Sous la limite, ou sans limite, les mêmes ajouts, sauf une sauvegarde, sont refusés lorsque le disque garderait moins de 64 Mo libres : [La réserve du disque](../backup_restore/space.md#disk-reserve).
