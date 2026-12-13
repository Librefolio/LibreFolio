# 🔄 Le démarrage après une restauration {: #next-start }

Une restauration confirmée attend le prochain démarrage de LibreFolio, depuis l'application comme depuis la ligne de commande. Ce démarrage échange les données et ne conserve l'échange que s'il aboutit : jusque-là, les anciennes données sont toujours là.

```mermaid
flowchart LR
    A[Restauration confirmée] --> B[Démarrage suivant : échange]
    B --> C{Le premier démarrage aboutit ?}
    C -- oui --> D[Restauration conservée, anciennes données supprimées]
    C -- non --> E[Le démarrage suivant rétablit les anciennes données]
```

---

## 🔀 Ce qui change {: #what-changes }

- 🔀 **L'échange.** La base de données et les trois dossiers de fichiers sont échangés avec la copie vérifiée, en un instant quelle que soit leur taille. `secrets/`, `logs/`, `scheduler_state.json` et `backups/` restent tels quels : l'installation conserve sa propre clé d'instance, et les clés des fournisseurs de données ont déjà été rechiffrées avec elle sur la copie.
- 🚪 **Toutes les sessions prennent fin.** Chacun se reconnecte, sur chaque appareil, avec un compte de la sauvegarde et le mot de passe qu'il avait alors.
- 🔗 **Les liens à usage unique sont révoqués.** Aucun lien d'invitation, de réinitialisation de mot de passe ou de vérification d'e-mail envoyé auparavant ne fonctionne plus, pas même ceux de la sauvegarde : renvoyez-en.
- ✅ **Le premier démarrage doit aboutir.** S'il échoue (migration échouée, fichier endommagé), le démarrage suivant rétablit tout seul les anciennes données, et `backup pending`, comme la carte dans Paramètres › Administration › Sauvegarde, indique que le retour en arrière a été effectué, avec la raison.

??? info "👤 Un compte en attente de la vérification de son e-mail"

    Il cesse d'attendre : lorsque son propriétaire demande un nouveau lien à la page de connexion, la page répond que le compte est désactivé. Un administrateur le réactive avec **Réactiver** ([Ce que fait chaque action](../users/accounts.md#actions)) ou le supprime ([Supprimer un compte](../users/delete.md#delete)) afin que son propriétaire s'inscrive à nouveau.

---

## 🔌 Qui redémarre LibreFolio {: #supervisors }

Vous lancez la restauration : avec le redémarrage de la ligne de commande, ou avec **Restaurer et redémarrer** dans Paramètres › Administration › Sauvegarde, qui arrête LibreFolio. Rien dans LibreFolio ne redémarre le serveur : ce qui le supervise le fait, après cet arrêt et après un premier démarrage qui échoue.

| Superviseur | Redémarre LibreFolio tout seul |
| --- | --- |
| Docker Compose | Avec `restart: unless-stopped`, dans les deux fichiers compose fournis par LibreFolio |
| systemd | Avec `Restart=always` |
| Aucun | Non : démarrez LibreFolio vous-même, et la restauration, ou le retour en arrière, se produit à ce démarrage |

!!! warning "🔁 Une politique qui ne redémarre qu'après un échec"

    **Restaurer et redémarrer** arrête LibreFolio proprement : une politique comme `on-failure` ne le démarre pas après cet arrêt.

---

<nav class="lf-step-nav" markdown>
[← 2. Vérifier une sauvegarde](check.md){ .lf-step-nav__prev }
[Ce qui suit →](index.md#what-follows){ .lf-step-nav__next }
</nav>
