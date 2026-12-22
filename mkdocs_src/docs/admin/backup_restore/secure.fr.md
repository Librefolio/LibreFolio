# 🔐 Sauvegardes sécurisées {: #secure }

Une sauvegarde sécurisée est l'archive d'une sauvegarde en clair, chiffrée avec un mot de passe de votre choix, dans un fichier propre à LibreFolio : `.lfbk`. Vous la créez depuis [Paramètres › Administration › Sauvegarde](create_app.md#settings-backup) ou avec `backup create --encrypt` en [ligne de commande](create_cli.md#secure-cli) ; toutes les vérifications et restaurations l'acceptent, à condition de fournir son mot de passe.

!!! warning "🆘 Un mot de passe perdu ne peut pas être récupéré"

    LibreFolio n'en conserve aucune copie, et rien d'autre n'ouvre le fichier. Conservez-le dans un gestionnaire de mots de passe, séparément de l'archive.

---

## 🛡️ Ce qu'elle protège {: #protects }

- 💼 **Le fichier au repos.** Disque perdu, ordinateur portable volé, copie sur un cloud ou un NAS : sans le mot de passe, rien ne peut être lu, ni les données ni les noms des fichiers. Un fichier modifié ou tronqué est détecté à l'ouverture, et refusé.
- 🗝️ **Les clés des fournisseurs de données voyagent avec elle**, lorsque LibreFolio a généré la clé d'instance : la restauration les rechiffre avec la clé de l'installation qui reçoit la sauvegarde ([La clé d'instance](instance_key.md#instance-key)). Une clé que vous définissez vous-même (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) ne sort jamais.
- ⏳ **Long à deviner.** La clé du fichier est dérivée du mot de passe par scrypt : 32 MiB de mémoire et environ un dixième de seconde par essai, négligeable pour une seule sauvegarde, lent pour qui essaie les mots de passe les uns après les autres. D'où les règles : au moins 12 caractères, une majuscule, une minuscule, un chiffre et un symbole.

---

## 👁️ Ce qu'elle ne protège pas {: #does-not-protect }

Quiconque connaît le mot de passe lit tout : les données de chaque utilisateur et les clés des fournisseurs de données. Ne le donnez qu'à ceux qui sont autorisés à restaurer la sauvegarde, jamais en même temps que le fichier.

Pour les sauvegardes réalisées sans personne au clavier, sans mot de passe sur le disque du serveur, utilisez une [sauvegarde scellée](../backup_sealed.md#sealed) : seule une clé privée qui vous appartient l'ouvre.

??? info "💽 L'archive en clair sur le serveur, pendant la création de la sauvegarde"

    L'archive en clair est écrite d'abord, dans le [dossier de travail](../filesystem.md#work-folder) de la sauvegarde, en dehors du répertoire de données, que seul l'utilisateur du serveur peut ouvrir. Elle est supprimée dès que le fichier `.lfbk` est écrit, et en cas d'échec de la sauvegarde.

    Après une interruption brutale (coupure de courant, `kill -9`), le démarrage suivant de LibreFolio supprime ce qui a été laissé en clair, et la sauvegarde doit être refaite. Une vérification déchiffre la sauvegarde de la même manière : [Vérifier une sauvegarde](check.md#check).

La conception, pour les développeurs : [Sauvegardes sécurisées (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups).

---

<nav class="lf-step-nav" markdown>
[← Vue d'ensemble](index.md){ .lf-step-nav__prev }
[2. Vérifier une sauvegarde →](check.md){ .lf-step-nav__next }
</nav>
