# 🗑️ Supprimer le compte

Le bouton **Supprimer le compte** supprime définitivement votre compte et ses paramètres. Sa boîte de dialogue montre d'abord ce que votre suppression emporterait avec elle, puis vous demande de saisir votre **nom d'utilisateur**. **Supprimer définitivement** agit immédiatement : vous êtes déconnecté et renvoyé à la page de connexion.

Vos courtiers suivent la même règle que [quitter un courtier partagé](../../brokers/sharing.md), et la boîte de dialogue les liste avant que vous ne confirmiez :

- **Supprimés, avec toutes leurs transactions et fichiers** : les courtiers dont vous êtes le **seul propriétaire**, chacun avec son nombre de transactions. Leurs fichiers de rapport importés disparaissent aussi, et ils disparaissent également pour les utilisateurs avec qui vous les avez partagés. S'il n'y en a aucun, la boîte de dialogue indique *Aucun courtier n'est supprimé* ;
- **Courtiers partagés qui restent (seul l'accès disparaît)** : tous les autres courtiers que vous pouvez ouvrir, avec votre rôle sur chacun. Ils restent pour leurs autres utilisateurs : seul votre accès est supprimé ;
- un avertissement lorsque des transactions sur d'autres courtiers constituent les moitiés de transferts avec les courtiers qui disparaissent : elles restent, sans leur autre moitié. Un transfert reçu devient un ajustement à son coût, et un transfert envoyé vers l'un de ces courtiers un ajustement qui sort les actifs du courtier qui les a envoyés, sans valeur : leur coût y compte comme une perte réalisée (voir [Modifier ou supprimer un courtier](../../brokers/index.md)).

Si la boîte de dialogue ne peut pas charger cette liste, elle ne vous laisse pas supprimer : fermez-la et réessayez. Si la suppression échoue pour une raison technique, rien n'est supprimé.

!!! warning "Irréversible"

    La suppression de votre compte est irréversible. Si vous êtes le **seul administrateur actif** de l'instance, la suppression est refusée : commencez par faire d'un autre compte un administrateur, depuis l'onglet [Utilisateurs](../../../admin/users/index.md).
