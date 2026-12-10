# 🔄 Ce que fait le prochain démarrage {: #next-start }

- 🔀 **L'échange.** La base de données et les trois dossiers de fichiers sont échangés avec la copie vérifiée, en un instant quelle que soit leur taille. `secrets/`, `logs/`, `scheduler_state.json` et `backups/` restent tels quels : l'installation conserve sa propre clé d'instance. La clé que transporte une sauvegarde sécurisée n'est jamais mise à sa place : la vérification a déjà rechiffré les clés des fournisseurs de données sur la copie, avec la clé de cette installation.
- 🚪 **Toutes les sessions prennent fin.** Chacun se reconnecte, sur chaque appareil, avec un compte de la sauvegarde et le mot de passe qu'il avait alors.
- 🔗 **Les liens à usage unique sont révoqués.** Aucun lien d'invitation, de réinitialisation de mot de passe ou de vérification d'e-mail envoyé auparavant ne fonctionne plus, pas même ceux de la sauvegarde : renvoyez-en. Un compte encore en attente de sa vérification d'e-mail cesse d'attendre : lorsque son propriétaire demande un nouveau lien à la page de connexion, la page répond que le compte est désactivé. Un administrateur le réactive avec **Réactiver** ([Ce que fait chaque action](../users/accounts.md#actions)) ou le supprime ([Supprimer un compte](../users/delete.md#delete)) afin que son propriétaire s'inscrive à nouveau.
- ✅ **Le premier démarrage doit aboutir.** C'est seulement alors que la restauration est conservée et que les anciennes données sont supprimées. S'il échoue (migration échouée, fichier endommagé), le démarrage suivant rétablit tout seul les anciennes données, et `backup pending`, comme la carte dans Paramètres › Administration › Sauvegarde, indique que le retour en arrière a été effectué, avec la raison.

## 🔌 Qui redémarre LibreFolio {: #supervisors }

Vous lancez la restauration : avec le redémarrage de la ligne de commande, ou avec **Restaurer et redémarrer** dans Paramètres › Administration › Sauvegarde, qui arrête LibreFolio. Rien dans LibreFolio ne redémarre le serveur : ce qui le supervise le fait, après cet arrêt et après un premier démarrage qui échoue, afin que le démarrage suivant rétablisse les données.

| Superviseur | Redémarre LibreFolio tout seul |
| --- | --- |
| Docker Compose | Avec `restart: unless-stopped`, dans les deux fichiers compose fournis par LibreFolio |
| systemd | Avec `Restart=always` |
| Aucun | Non : démarrez LibreFolio vous-même, et la restauration, ou le retour en arrière, se produit à ce démarrage |

**Restaurer et redémarrer** arrête LibreFolio proprement : une politique qui ne redémarre qu'après un échec, comme `on-failure`, ne le démarre pas après cet arrêt.
