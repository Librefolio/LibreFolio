# 🖱️ Faire une sauvegarde depuis Paramètres › Administration › Sauvegarde {: #settings-backup }

La carte **Sauvegarder l'instance** crée l'archive sur le serveur et la remet à votre navigateur. Seuls les administrateurs disposent de l'onglet **Sauvegarde**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Paramètres, Administration, onglet Sauvegarde : la carte Sauvegarder l'instance avec les types En clair et Sécurisée et le bouton Créer une sauvegarde" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ⬇️ La faire {: #make-it }

1. Ouvrez **Paramètres › Administration › Sauvegarde**, section **Sauvegarder l'instance**.
2. Choisissez le type : **En clair** (par défaut), un simple `.zip` que quiconque possède le fichier peut lire ; ou **Sécurisée**, un `.lfbk` que seul votre mot de passe ouvre et qui contient aussi les clés des fournisseurs de données ([Sauvegardes sécurisées](secure.md#secure)).
3. Pour une sauvegarde sécurisée, saisissez le mot de passe dans **Mot de passe de la sauvegarde**, puis à nouveau dans **Le même mot de passe, à nouveau**. L'indicateur sous le premier champ liste, au fur et à mesure de la saisie, les règles d'un mot de passe de compte ; **Créer une sauvegarde** reste désactivé tant que les deux champs diffèrent.
4. Cliquez sur **Créer une sauvegarde**. Les champs de mot de passe se vident aussitôt et la carte suit la sauvegarde phase par phase.
5. Quand **Sauvegarde prête** s'affiche, cliquez sur **Télécharger**.

Le navigateur enregistre `librefolio-backup-20261015-121500.zip` (date et heure de début, en UTC), ou `.lfbk` pour une sauvegarde sécurisée.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-ready" alt="L'onglet Sauvegarde à l'état Sauvegarde prête : le nom, la taille et la date de l'archive, avec les boutons Télécharger et Supprimer du serveur" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🔑 **Conservez le mot de passe d'une sauvegarde sécurisée** dans un gestionnaire de mots de passe, séparément de l'archive : LibreFolio n'en garde aucune copie, et sans lui, personne ne peut ouvrir l'archive, vous compris.
- 💾 Une copie reste sur le serveur, dans [Sauvegardes conservées sur le serveur](kept.md#kept-backups), jusqu'à ce que vous la supprimiez ou que le [nettoyage automatique](kept.md#backup-cleanup) la retire : vous pourrez aussi la télécharger depuis là plus tard. **Supprimer du serveur** la retire aussitôt ; **Créer une nouvelle sauvegarde** en lance une autre.
- 💽 Une copie sur le même disque que les données n'est pas une vraie sauvegarde : conservez-la ailleurs ([Conserver des copies hors du serveur](off_server.md#keep-copies)).

---

## ⚠️ Avertissements et sauvegarde déjà en cours {: #warnings }

- ⚠️ **Sauvegarde terminée, avec des avertissements** : la base de données contient des références cassées et a été archivée telle quelle ; ou certains fichiers ont été omis ; ou, pour une sauvegarde sécurisée, la clé d'instance n'a pas pu être utilisée ([Créer une sauvegarde sécurisée](../backup_moving.md#secure-problems)). L'archive est écrite malgré tout : lisez les avertissements avant de vous y fier.
- 🩺 **La base de données a échoué au contrôle d'intégrité**, trois copies sur trois : quelque chose dans la base de données est endommagé. Cette sauvegarde n'est pas conservée sur le serveur, elle ne prend donc jamais la place d'une sauvegarde saine. Téléchargez-la dans l'heure, avant que LibreFolio ne redémarre : elle peut contenir vos données les plus récentes. Que faire ensuite : [Une base de données endommagée](damaged_database.md#damaged-database).
- 🚦 **Une autre sauvegarde est en cours**, depuis l'application ou la ligne de commande : la carte l'indique ; réessayez lorsqu'elle est terminée.

??? info "🔄 Ce que fait la carte avec une sauvegarde déjà en cours"

    | Sauvegarde en cours | La carte |
    | --- | --- |
    | En clair, lancée depuis cet onglet ou un autre onglet de l'application, dont la réponse n'est jamais arrivée (connexion interrompue au démarrage) | Pas perdue : le prochain **Créer une sauvegarde** la retrouve, la suit et propose son téléchargement |
    | Sécurisée, non lancée depuis cet onglet | Jamais suivie : seul son mot de passe ouvre l'archive. La carte indique qu'une autre sauvegarde est en cours |
    | N'importe laquelle, alors que la carte propose déjà une archive | Elle continue de proposer la sienne et indique seulement qu'une autre sauvegarde est en cours |
    | Lancée depuis la ligne de commande | Non suivie : son archive va ailleurs |

    La carte ne dit jamais quelle sauvegarde est en cours : la console du navigateur le fait (identifiant et origine).

---

<nav class="lf-step-nav" markdown>
[← Vue d'ensemble](index.md){ .lf-step-nav__prev }
[2. Vérifier une sauvegarde →](check.md){ .lf-step-nav__next }
</nav>
