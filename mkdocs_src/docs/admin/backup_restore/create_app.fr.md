# 🖱️ Depuis Paramètres › Administration › Sauvegarde {: #settings-backup }

1. Ouvrez **Paramètres › Administration › Sauvegarde** (seuls les administrateurs disposent de cet onglet), section **Sauvegarder l'instance**.
2. Choisissez le type :
    - **En clair** (par défaut) : *Un simple .zip : quiconque possède le fichier voit toutes les données, et sur une autre instance, les clés des fournisseurs de données doivent être saisies à nouveau.*
    - **Sécurisée** : *Un .lfbk chiffré avec un mot de passe de votre choix : seul ce mot de passe l'ouvre, et un mot de passe perdu ne peut pas être récupéré. Il contient aussi les clés des fournisseurs de données.* Voir [Sauvegardes sécurisées](secure.md#secure).
3. Pour une sauvegarde sécurisée, saisissez le mot de passe dans **Mot de passe de la sauvegarde**, puis à nouveau dans **Le même mot de passe à nouveau**. Les règles d'un mot de passe de compte s'appliquent, telles qu'indiquées par le serveur : l'indicateur sous le premier champ les liste au fur et à mesure de la saisie (*Au moins 12 caractères*, *Une lettre majuscule*, *Une lettre minuscule*, *Un chiffre*, *Un caractère spécial*) et affiche sa robustesse. Tant que les deux champs diffèrent, *Les deux mots de passe diffèrent.* s'affiche et **Créer une sauvegarde** reste désactivé.
4. Cliquez sur **Créer une sauvegarde**. Les champs de mot de passe se vident aussitôt ; la carte suit la sauvegarde phase par phase (une sauvegarde sécurisée se termine par *Chiffrement avec votre mot de passe*).
5. Quand **Sauvegarde prête** s'affiche, cliquez sur **Télécharger**. Le navigateur enregistre `librefolio-backup-20261015-121500.zip` (date et heure de début, en UTC), ou `.lfbk` pour une sauvegarde sécurisée, que la carte marque *Chiffré avec votre mot de passe : conservez-le en sécurité, LibreFolio ne peut pas le récupérer.*

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-ready" alt="L'onglet Sauvegarde à l'état Sauvegarde prête : le nom, la taille et la date de l'archive, avec les boutons Télécharger et Supprimer du serveur" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Bon à savoir :

- 🔑 **Conservez le mot de passe d'une sauvegarde sécurisée** dans un gestionnaire de mots de passe, séparément de l'archive : LibreFolio n'en garde aucune copie, et sans lui, personne ne peut ouvrir l'archive, vous compris.
- 💾 Une copie reste sur le serveur, dans la liste des [sauvegardes conservées sur le serveur](kept.md#kept-backups), jusqu'à ce que vous la supprimiez ou que le [nettoyage automatique](kept.md#backup-cleanup) la retire : vous pourrez aussi la télécharger depuis là plus tard. Une copie sur le même disque que les données n'est pas une vraie sauvegarde : conservez-la ailleurs ([Conserver des copies hors du serveur](off_server.md#keep-copies)). **Supprimer du serveur** la retire aussitôt ; **Créer une nouvelle sauvegarde** en lance une autre.
- ⚠️ **La sauvegarde est complète, avec des avertissements** : la base de données n'a pas passé son contrôle d'intégrité ou contient des références cassées et a été archivée telle quelle ; ou certains fichiers ont été omis ; ou, pour une sauvegarde sécurisée, la clé d'instance n'a pas pu être utilisée et a été omise ([Créer une sauvegarde sécurisée](../backup_moving.md#secure-problems)). L'archive est écrite malgré tout : lisez les avertissements avant de vous y fier.
- 🚦 **Une autre sauvegarde est en cours** (depuis l'application ou la ligne de commande) : la carte l'indique, réessayez lorsqu'elle est terminée.

Ce que fait la carte lorsqu'une sauvegarde est déjà en cours :

| Sauvegarde en cours | La carte |
| --- | --- |
| En clair, lancée depuis cet onglet ou un autre onglet de l'application, dont la réponse n'est jamais arrivée (connexion interrompue au démarrage) | Pas perdue : le prochain **Créer une sauvegarde** la retrouve, la suit et propose son téléchargement |
| Sécurisée, non lancée depuis cet onglet | Jamais suivie : seul son mot de passe ouvre l'archive. La carte indique qu'une autre sauvegarde est en cours |
| N'importe laquelle, alors que la carte propose déjà une archive | Elle continue de proposer la sienne et indique seulement qu'une autre sauvegarde est en cours |
| Lancée depuis la ligne de commande | Non suivie : son archive va ailleurs |

La carte ne dit jamais quelle sauvegarde est en cours : la console du navigateur le fait (identifiant et origine).
