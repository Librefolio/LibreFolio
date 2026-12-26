# 🔄 Le démarrage après une restauration {: #next-start }

Une restauration confirmée est appliquée par un démarrage de LibreFolio, celui que demande **Restaurer et redémarrer** ou `backup restore`. Ce démarrage fait d'abord une sauvegarde de sécurité des données telles qu'elles sont, puis remplace les données, et ne conserve la restauration que si elle aboutit : jusque-là, la sauvegarde de sécurité contient les anciennes données.

```mermaid
flowchart LR
    A[Restauration confirmée] --> S[Démarrage suivant : sauvegarde de sécurité]
    S --> B[Données remplacées]
    B --> C{Le premier démarrage aboutit ?}
    C -- oui --> D[Restauration conservée, sauvegarde de sécurité supprimée]
    C -- non --> E[Le démarrage suivant la remet en place]
```

??? info "⏰ Une restauration confirmée qui a expiré, ou perdu sa copie"

    Dans les deux cas, les données restent telles quelles, et l'archive doit être à nouveau vérifiée et confirmée :

    - **Expirée** (`stage_expired`) : 24 heures ont passé depuis la confirmation sans qu'un démarrage ne l'applique. Appliquée plus tard, la restauration remplacerait ce qui a été saisi depuis.
    - **Copie disparue** (`stage_missing`) : le conteneur a été recréé avant le redémarrage, par `docker compose down`, une nouvelle image ou un `up -d` qui le modifie. La copie vérifiée attend à l'intérieur du conteneur : redémarrez-le, ne le recréez jamais.

---

## 🔀 Ce qui change {: #what-changes }

- 🛟 **D'abord une sauvegarde de sécurité.** Avant de supprimer quoi que ce soit, le démarrage fait une sauvegarde ordinaire des données telles qu'elles sont, sans mot de passe, et la vérifie. Elle apparaît parmi les [sauvegardes sur le serveur](kept.md#kept-backups) sous le nom **Avant une restauration**. Un dossier de données qui n'a jamais contenu de données, ou une instance qui attend sa première restauration sans aucun compte, n'a rien à protéger : pas de sauvegarde de sécurité.
- 🔀 **Les données remplacées.** La base de données et les trois dossiers de fichiers sont remplacés par la copie vérifiée, l'un après l'autre. `secrets/`, `logs/`, `scheduler_state.json` et `backups/` restent tels quels : l'installation conserve sa propre clé d'instance, et les clés des fournisseurs de données ont déjà été rechiffrées avec elle sur la copie.
- 🚪 **Toutes les sessions prennent fin.** Chacun se reconnecte, sur chaque appareil, avec un compte de la sauvegarde et le mot de passe qu'il avait alors.
- 🪪 **Le fournisseur de connexion est celui de ce serveur**, pas celui de la sauvegarde. Les comptes associés à un autre, et sans mot de passe, restent dehors tant que vous ne leur donnez pas un [lien pour revenir](../configuration_accounts/sso_people.md#change-provider). Une **Connexion par mot de passe** enregistrée sur **Personne** le reste : [Revenir](../configuration_accounts/password_login.md#way-out).
- 🔗 **Les liens à usage unique sont révoqués.** Aucun lien d'invitation, de réinitialisation de mot de passe ou de vérification d'e-mail envoyé auparavant ne fonctionne plus, pas même ceux de la sauvegarde : renvoyez-en.
- ✅ **Le premier démarrage doit aboutir.** S'il échoue (migration échouée, fichier endommagé) ou est interrompu, le démarrage suivant remet tout seul les anciennes données en place depuis la sauvegarde de sécurité. `backup pending`, comme la carte dans Paramètres › Administration › Sauvegarde, indique que le retour en arrière a été effectué, avec la raison.
- 🗑️ **La sauvegarde de sécurité est supprimée** une fois la restauration réglée : quand elle est conservée, et après un retour en arrière une fois les données remises en place. Pour garder les données d'avant, [faites une sauvegarde](create_app.md#settings-backup) avant de confirmer.

!!! example "La place dont a besoin une restauration"

    Les données font 400 Mo et, une fois l'archive vérifiée, le disque a 600 Mo libres. Le démarrage a besoin de la place de la sauvegarde de sécurité, au plus 400 Mo, plus les 64 Mo que LibreFolio garde toujours libres : 464 Mo, ce qui tient. Avec 400 Mo libres, ce ne serait pas le cas, et la vérification bloque la restauration ([La réserve du disque](space.md#disk-reserve)).

??? info "👤 Un compte en attente de la vérification de son e-mail"

    Il cesse d'attendre : lorsque son propriétaire demande un nouveau lien à la page de connexion, la page répond que le compte est désactivé. Un administrateur le réactive avec **Réactiver** ([Ce que fait chaque action](../users/accounts.md#actions)) ou le supprime ([Supprimer un compte](../users/delete.md#delete)) afin que son propriétaire s'inscrive à nouveau.

---

## 🧹 Quand la sauvegarde de sécurité n'a pas la place {: #safety-room }

Sur un disque presque plein, les [sauvegardes conservées sur le serveur](kept.md#kept-backups) peuvent céder leur place à la sauvegarde de sécurité. Le démarrage ne supprime que le nombre de sauvegardes nécessaire, d'abord celles dont la base de données est endommagée, puis les plus anciennes, et aucune si cela ne suffisait pas :

1. **Les sauvegardes que le [nettoyage automatique](kept.md#backup-cleanup) supprimerait de toute façon** partent sans rien demander.
2. **Toute autre ne part qu'avec votre autorisation**, la plus récente comprise. Vous la donnez avant la restauration, sur une liste depuis laquelle vous pouvez télécharger : dans [la fenêtre de confirmation](restore_app.md#allow-removing), ou en tapant `delete` pour [`backup restore`](../cli_backup/restore.md#restore-allow).

Ne sont jamais supprimées : la sauvegarde que vous restaurez, et celles faites après que vous avez donné l'autorisation.

| Au démarrage | Ce qui se passe |
| --- | --- |
| Pas d'autorisation, et il faut plus de place | Rien n'est supprimé et la restauration attend (`no_space`) : libérez de l'espace et redémarrez LibreFolio, ou donnez l'autorisation maintenant, [sur la carte de restauration](restore_app.md#restore-waiting-room) ou [en ligne de commande](../cli_backup/pending.md#pending-allow) |
| Avec l'autorisation, les sauvegardes listées suffisent | Les plus anciennes partent, autant que nécessaire, et la restauration continue |
| Avec l'autorisation, même toutes ensemble elles ne suffisent pas, ou l'une d'elles ne peut pas être supprimée | La restauration s'annule d'elle-même (`allowed_backups_not_enough`) : les données restent telles quelles |

!!! warning "Vous pouvez vous retrouver sans sauvegarde"

    Après une restauration qui les a supprimées, **Paramètres › Administration › Sauvegarde** vous indique qu'il ne reste aucune sauvegarde sur le serveur, ou aucune saine : faites-en une nouvelle aussitôt.

!!! example "Deux anciennes sauvegardes pour une restauration"

    La sauvegarde de sécurité pèse 400 Mo et le disque a 200 Mo libres ; 64 Mo doivent rester libres. Trois sauvegardes conservées pèsent 150 Mo chacune, et vous avez autorisé leur suppression. Le démarrage supprime les deux plus anciennes : 500 Mo sont libres, assez pour les 464 nécessaires. La troisième reste.

---

## 🔌 Qui redémarre LibreFolio {: #supervisors }

**Restaurer et redémarrer**, dans Paramètres › Administration › Sauvegarde, et [`backup restore`](../cli_backup/restore.md#backup-restore) en ligne de commande redémarrent LibreFolio tout seuls, dans l'image Docker et avec `dev.py server` : le même processus repart, et le conteneur n'est pas redémarré.

Un premier démarrage qui échoue met fin à LibreFolio : ce qui le supervise le relance, et ce démarrage remet les anciennes données en place.

| Superviseur | Relance LibreFolio après un démarrage échoué |
| --- | --- |
| Docker Compose | Oui, avec `restart: unless-stopped`, dans les deux fichiers compose fournis par LibreFolio |
| systemd | Avec `Restart=always` |
| Aucun | Non : démarrez LibreFolio vous-même, et le retour en arrière se produit à ce démarrage |

!!! warning "🔁 Un serveur lancé directement avec uvicorn"

    Un serveur que vous lancez vous-même avec `uvicorn`, sans passer par l'image, ne fait que s'arrêter à **Restaurer et redémarrer** ou à `backup restore`. Son superviseur doit le relancer aussi après un arrêt propre : `on-failure` ne le fait pas.

---

<nav class="lf-step-nav" markdown>
[← 2. Vérifier une sauvegarde](check.md){ .lf-step-nav__prev }
[Ce qui suit →](index.md#what-follows){ .lf-step-nav__next }
</nav>
