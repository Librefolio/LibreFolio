# 🖱️ Restaurer depuis Paramètres › Administration › Sauvegarde {: #restore-settings }

La carte **Restaurer une archive**, sous **Sauvegarder l'instance**, remet une sauvegarde à la place des données de chaque utilisateur. Le serveur vérifie d'abord l'archive sur une copie, vous montre un rapport et ne change rien tant que vous n'avez pas confirmé : si vous voulez pouvoir retrouver les données d'aujourd'hui, [faites d'abord une sauvegarde](create_app.md#settings-backup).

---

## ♻️ Restaurer une archive {: #restore-steps }

1. **Choisissez l'archive.** Cliquez sur **Choisir une archive…** et sélectionnez un `.zip` ou un `.lfbk` sécurisé, créés par LibreFolio, ici ou ailleurs. La fenêtre **Restaurer une archive** s'ouvre, et les étapes suivantes s'y déroulent. Un `.zip` part au serveur immédiatement, avec une barre de progression : **Arrêter l'envoi** l'interrompt, rien n'est conservé.
2. **Saisissez le mot de passe**, pour une sauvegarde sécurisée : la fenêtre le demande avant d'envoyer quoi que ce soit. Renseignez **Mot de passe de la sauvegarde** et cliquez sur **Vérifier la sauvegarde**. Un mot de passe erroné répond *Mot de passe erroné, ou le fichier a été modifié : saisissez à nouveau le mot de passe.* ; l'archive reste sur le serveur, et l'essai suivant ne la renvoie pas. **Annuler** oublie le fichier.
3. **Laissez la vérification se faire.** Le serveur vérifie l'archive sur une copie, comme le fait `backup restore --dry-run` ([Vérifier une sauvegarde](check.md#check)), phase par phase. **Arrêter la vérification** l'abandonne ; une vérification encore en cours est abandonnée dès qu'elle se termine.
4. **Lisez le rapport**, dans la fenêtre **Ce que ferait cette restauration** ([ci-dessous](#what-the-report-says)). Fermer la fenêtre, pendant ou après la vérification, conserve la vérification pour plus tard.
5. **Saisissez le mot.** La fenêtre affiche un vrai mot, tiré au hasard, de 6 à 10 lettres dans la langue de l'interface : saisissez-le à la main, car le champ refuse le texte collé ou déposé. Au-dessus, lorsqu'il y a des données à protéger, la fenêtre indique la place maximale que prend la sauvegarde de sécurité du démarrage. Pour une archive qui ne peut pas être restaurée, ni le mot ni **Restaurer et redémarrer** n'apparaissent : seul le bouton permettant de l'abandonner. Si la fenêtre liste des sauvegardes à supprimer, [cochez la case](#allow-removing) aussi.
6. **Restaurer et redémarrer.** Sur une instance gérée, une fenêtre demande d'abord [qui est le propriétaire](#restore-owner). LibreFolio redémarre immédiatement, pour tout le monde, et une fenêtre recouvre la page : **LibreFolio redémarre**. Ce démarrage fait la sauvegarde de sécurité, puis applique la restauration ([Le démarrage après une restauration](next_start.md#next-start)).

!!! tip "🗃️ Restaurer une sauvegarde que le serveur conserve"

    **Restaurer**, sur une ligne de [Sauvegardes sur le serveur](kept.md#kept-backups) (ici ou dans **Fichiers › Sauvegardes**), ouvre la fenêtre **Restaurer une sauvegarde** : le serveur prend cette sauvegarde comme archive, sans téléchargement ni envoi, et les étapes reprennent à partir du mot de passe. Une sauvegarde scellée d'un panneau d'hébergement ne s'ouvre qu'avec la clé privée de ses destinataires : elle n'est pas restaurée ici.

!!! info "🔤 Pourquoi un mot à saisir"

    Le mot protège contre un clic hâtif, pas contre un administrateur : l'API et la ligne de commande s'en passent.

---

## 📋 Ce que dit le rapport {: #what-the-report-says }

La vérification s'exécute sur une copie et ne change rien : la fenêtre montre ce que la restauration ferait, partie par partie.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-report" alt="La fenêtre Ce que ferait cette restauration : l'archive, la base de données, les totaux du grand livre, les administrateurs de la sauvegarde et le mot à saisir"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🏷️ **L'archive** : qui l'a créée, avec quelle version de LibreFolio et quand.
- 🗄️ **La base de données** : à la version de ce LibreFolio, ou amenée à cette version sur la copie, avec les migrations listées et les corrections appliquées à la copie.
- 📦 **La taille** : les fichiers et leur taille, la taille de la base de données, les tables dont la mise à jour a modifié des lignes, et une barre de ce que contient la sauvegarde.
- 🗝️ **Les clés** : si la sauvegarde porte la clé d'instance de son origine (dans les deux cas, ce LibreFolio garde la sienne), et combien de clés enregistrées des fournisseurs de données sont re-chiffrées ou doivent être saisies à nouveau ([La clé d'instance](instance_key.md#instance-key)).
- 🧮 **Les totaux du grand livre** : les mêmes qu'au moment de la sauvegarde, différents sur les lignes listées ([comment les lire](../backup_moving.md#check-refused)), non enregistrés, enregistrés par une autre version de la méthode ou illisibles.
- 👑 **Les administrateurs de la sauvegarde** : après la restauration, vous vous connectez avec l'un d'eux, avec le mot de passe de l'époque ; toutes les sessions actuellement ouvertes prennent fin, et les invitations et les liens envoyés auparavant expirent.
    - 🗝️ Sur une instance gérée, le propriétaire fait exception : vous le [choisissez quand vous confirmez](#restore-owner).
- 🔑 **Vérifiez un mot de passe avant de restaurer** : choisissez un administrateur dans **Administrateur de la sauvegarde**, saisissez **Son mot de passe** et cliquez sur **Vérifier**. Le mot de passe est comparé uniquement à la sauvegarde : jamais stocké, écrit dans le journal ni renvoyé. Sur une instance gérée, le rapport n'a pas cet encadré : qui devient le propriétaire, et avec quel mot de passe, se décide [quand vous confirmez](#restore-owner).
    - 🪪 Un administrateur qui se connecte uniquement avec le [fournisseur](../configuration_accounts/sso.md#sso) n'a pas de mot de passe à essayer. Après la restauration, il se connecte de la même façon, si ce LibreFolio utilise le même fournisseur : sinon, [créez un lien sur le serveur](../users/command_line/reset_link.md#reset-link).
- 🚫 **Avertissements et blocages** : les avertissements laissent la restauration se poursuivre ; une sauvegarde sans administrateur actif, ou une restauration qui dépasserait la [limite d'espace](space.md#past-the-limit), l'interdit. Une telle vérification libère immédiatement l'espace qu'elle occupe, et le rapport reste à l'écran jusqu'à ce que vous le fermiez.
- ⏰ **Jusqu'à quand** l'archive envoyée est conservée : 24 heures après la vérification.

Sous le rapport : **Abandonner cette archive** supprime la vérification et sa copie, rien n'est restauré. **Je déciderai plus tard** ferme la fenêtre et conserve la vérification : la carte affiche *Une restauration attend votre décision jusqu'à…*, avec **Reprendre**, qui rouvre le même rapport, et **Écarter**, depuis n'importe quel onglet ou appareil d'un administrateur.

### 🗝️ Le propriétaire d'une instance gérée {: #restore-owner }

Sur une instance gérée, **Restaurer et redémarrer** ouvre la fenêtre **Qui est le titulaire de cette instance ?**. Choisissez le compte de la sauvegarde qui devient celui du propriétaire, puis cliquez sur **Confirmer et restaurer**. Le compte prend l'adresse e-mail du propriétaire ; si un compte l'a déjà, c'est le seul choix.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-owner" alt="La fenêtre Qui est le titulaire de cette instance ? : trois administrateurs de la sauvegarde avec leur adresse e-mail, le premier choisi, le champ de son mot de passe, le lien Je n'ai pas ce mot de passe et la note sur ce que fera la restauration"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Dans la fenêtre | Après la restauration |
| --- | --- |
| Saisissez son mot de passe, celui qu'il avait dans la sauvegarde | Le propriétaire se connecte avec ce mot de passe. Un e-mail à l'adresse du propriétaire dit qu'une sauvegarde a été restaurée |
| Cliquez sur **Je n'ai pas ce mot de passe** | Le mot de passe de l'époque cesse de fonctionner : le propriétaire en choisit un nouveau depuis le lien envoyé à son adresse |

- 👤 **Seul le propriétaire actuel peut saisir le mot de passe.** Pour tout autre administrateur, et pour un compte qui se connecte uniquement avec le [fournisseur](../configuration_accounts/sso.md#sso), le lien est le seul moyen.
- ❌ **Un mot de passe incorrect ne confirme rien** : saisissez-le de nouveau, ou utilisez le lien. Après dix erreurs en quinze minutes, la fenêtre vous fait attendre.
- 🪪 **Les associations du compte avec le fournisseur sont supprimées**, dans les deux cas.
- ✉️ **Si le lien n'est pas arrivé**, l'hébergeur de l'instance [en envoie un nouveau](../users/command_line/owner_link.md#owner-link).

### 🧹 Quand des sauvegardes peuvent être supprimées {: #allow-removing }

Si le serveur risque de manquer de place pour la sauvegarde de sécurité, un encadré jaune au-dessus du mot liste les sauvegardes conservées sur le serveur que la restauration peut supprimer.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-allow" alt="La fin de la fenêtre de restauration : un encadré jaune avec deux sauvegardes qui peuvent être supprimées, chacune avec sa taille et un bouton Télécharger, la case à cocher et le mot à saisir"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Cliquez sur **Télécharger**, sur la ligne de chaque sauvegarde dont vous avez besoin.
2. Cochez **J'ai compris : les sauvegardes listées peuvent être supprimées**. **Restaurer et redémarrer** exige à la fois la case cochée et le mot.

Quand la fenêtre dit que la place devrait suffire, la case est facultative. Sans elle, aucune sauvegarde n'est supprimée, et la restauration reste en attente si la place ne suffit pas.

La restauration ne supprime que le nombre de sauvegardes nécessaire, d'abord celles dont la base de données est endommagée, puis les plus anciennes ([Quand la sauvegarde de sécurité n'a pas la place](next_start.md#safety-room)).

---

## 🏁 Comment cela s'est passé

Quand LibreFolio répond de nouveau, la page affiche le résultat.

<div class="lf-screenshot-carousel" data-carousel="restore-outcome" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="restore-rolled-back" data-title="La restauration n'a pas abouti" alt="La fenêtre qui recouvre la page après une restauration annulée, avec la raison et le bouton Retour à la sauvegarde">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="restore-last-result" data-title="Le dernier résultat sur la carte de restauration" alt="La carte Restaurer une archive avec le dernier résultat : les données sont telles qu'avant, avec quand et pourquoi">
</div>

| Résultat | Ce que vous voyez | Que faire |
| --- | --- | --- |
| ✅ **Cela a fonctionné** | La page de connexion, sans message : toutes les sessions ont pris fin | Connectez-vous avec un administrateur de la sauvegarde, avec le mot de passe qu'il avait au moment de la sauvegarde. Le propriétaire d'une instance gérée : [selon votre choix](#restore-owner) |
| ↩️ **Cela n'a pas abouti** | **La restauration n'a pas abouti**, avec la raison. *Les données sont comme avant : …* signifie que la restauration a été annulée, *… remises depuis la sauvegarde de sécurité faite avant la restauration* lorsque les données en sont revenues | **Retour à la sauvegarde**, puis [Ce que dit Paramètres › Administration › Sauvegarde](../backup_moving.md#restore-settings-problems) |
| ⏳ **Elle attend encore** | **La restauration attend encore**, avec *LibreFolio a redémarré, mais la restauration n'a pas été appliquée.* et la raison : ce démarrage l'a laissée en attente | **Retour à la sauvegarde** : la carte dit ce qu'il lui faut ([Une restauration en attente](#a-restore-waiting)) |
| ⏳ **Cela prend du temps** | Au bout d'une minute : *LibreFolio n'est pas encore revenu…* ou, s'il ne s'est jamais arrêté, *LibreFolio ne s'est pas arrêté…*, avec **Retour à la sauvegarde** | Démarrez ou redémarrez LibreFolio vous-même : la restauration est appliquée lors de ce démarrage ([Ce que dit Paramètres › Administration › Sauvegarde](../backup_moving.md#restore-settings-problems)) |

??? info "🎟️ Comment la page connaît le résultat"

    La page lit le résultat grâce à un ticket à usage unique reçu de la requête de redémarrage, valable une heure et conservé uniquement dans la mémoire de l'onglet : aucune session n'est nécessaire.

    Sans le ticket (page rechargée, plus d'une heure d'attente, redémarrage depuis la ligne de commande), la page se fie à sa session. Sans `JWT_SECRET`, qui déconnecte tout le monde à chaque démarrage ([Garder les utilisateurs connectés après un redémarrage](../index.md#session-persistence)), elle va à la page de connexion quel que soit le résultat ; une fois connecté, **Paramètres › Administration › Sauvegarde** indique si la restauration a abouti.

    **Retour à la sauvegarde** passe par la page de connexion si le redémarrage a mis fin à votre session, ou par la page de blocage sur une instance bloquée entre-temps.

---

## ⏳ Une restauration en attente {: #a-restore-waiting }

Une restauration confirmée et pas encore appliquée prend la place de **Choisir une archive…** : une restauration confirmée depuis la ligne de commande, ou ici quand LibreFolio ne s'est pas arrêté ou qu'un démarrage l'a laissée en attente. La carte indique **Une restauration attend le prochain démarrage de LibreFolio**, avec la sauvegarde, qui l'a confirmée (`cli` depuis la ligne de commande), quand, et la raison si un démarrage l'a laissée en attente.

Elle attend au plus 24 heures à partir de sa confirmation, et seulement dans le même conteneur : passé ce délai, ou dans un conteneur recréé entre-temps, aucun démarrage ne l'applique et les données restent telles quelles ([Le démarrage après une restauration](next_start.md#next-start)).

| Bouton | Ce qu'il fait |
| --- | --- |
| **Redémarrer et restaurer** | Redémarre LibreFolio, comme le fait **Restaurer et redémarrer** ; la page l'attend de la même manière |
| **Annuler la restauration** | L'abandonne avec sa copie vérifiée, comme le fait `backup pending --cancel` : les données restent telles quelles |

Pendant qu'un démarrage applique la restauration, la carte indique *Un démarrage de LibreFolio applique la restauration.*

### 🧹 Quand la place a manqué {: #restore-waiting-room }

Un démarrage sans place pour la [sauvegarde de sécurité](next_start.md#safety-room) laisse la restauration en attente. La carte dit alors ce qu'il lui faut maintenant :

| La carte | Que faire |
| --- | --- |
| Liste les sauvegardes conservées qui devraient partir, avec une case à cocher | Téléchargez celles dont vous avez besoin, cochez la case, puis **Redémarrer et restaurer** : le bouton reste désactivé jusque-là. Ou libérez autrement l'espace indiqué |
| Liste les mêmes sauvegardes, avec l'autorisation déjà donnée | **Redémarrer et restaurer** |
| Indique l'espace à libérer | Libérez-le sur le disque des données, puis redémarrez |
| Dit qu'il y a de la place maintenant | **Redémarrer et restaurer** |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-waiting" alt="La carte Restaurer une archive avec une restauration qui attend de la place : un encadré jaune avec deux sauvegardes qui devraient être supprimées, chacune avec sa taille et un bouton Télécharger, la case à cocher et le bouton de redémarrage encore désactivé"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💡 Bon à savoir {: #restore-app-notes }

- 👑 **Une vérification à la fois**, où qu'elle ait commencé : ici, dans un autre onglet ou sur la ligne de commande (*Une autre archive est en cours de vérification : réessayez quand elle sera terminée.*).
- 🔄 **Un rechargement continue de suivre** la vérification et le rapport, et tout autre onglet ou appareil d'un administrateur la reprend depuis l'onglet Sauvegarde. Après 24 heures, la confirmation répond *La vérification est trop ancienne : vérifiez de nouveau l'archive.*
- ⏻ **Un redémarrage de LibreFolio abandonne une vérification pas encore confirmée**, avec sa copie : vérifiez de nouveau l'archive. Une restauration confirmée garde sa copie jusqu'à son démarrage.
- 📏 **Limites de taille.** Si l'installation limite la taille des archives, la carte le dit (*Archives jusqu'à 500 Mo.*) et refuse un fichier plus gros avant d'envoyer quoi que ce soit : [Limites de taille d'une restauration](restore_limits.md#restore-upload-limit).
- 💽 **De la place sur le disque** du [dossier de travail](../filesystem.md#work-folder) pour l'archive, sa copie pendant la vérification et, pour une sauvegarde sécurisée, l'archive déchiffrée : combien, dans [Vérifier une sauvegarde](check.md#compare). Une vérification qui s'arrête faute de place indique combien en libérer à cet endroit. La vérification bloque aussi une restauration dont le démarrage ne trouverait pas de place pour sa sauvegarde de sécurité ([Le démarrage après une restauration](next_start.md#what-changes)).
- 🔑 **Le mot de passe** d'une sauvegarde sécurisée ne parvient au serveur qu'avec la requête qui lance la vérification, laquelle l'essaie aussitôt : jamais stocké, écrit dans le journal ni renvoyé. Le champ se vide dès que vous l'envoyez.
- ❌ **Un refus** de l'envoi, de la vérification ou de la confirmation, ou un serveur qui ne répond pas, s'affiche sur la carte avec la raison. **Réessayer** relit l'état de la restauration ; pour envoyer à nouveau une archive, **Choisir une archive…** ([La vérification refuse l'archive](../backup_moving.md#check-refused)).
- 🖥️ **Un serveur lancé directement avec uvicorn** ne fait que s'arrêter : [démarrez le serveur](../cli_tools/server.md#start-the-server) vous-même une fois qu'il s'est arrêté ; la page l'attend ([Qui redémarre LibreFolio](next_start.md#supervisors)).

---

<nav class="lf-step-nav" markdown>
[← 2. Vérifier une sauvegarde](check.md){ .lf-step-nav__prev }
[Ce qui suit →](index.md#what-follows){ .lf-step-nav__next }
</nav>
