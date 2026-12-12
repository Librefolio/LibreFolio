# 🗑️ Supprimer le compte

Le bouton **Supprimer le compte** de l'onglet [Profil](index.md) supprime définitivement votre compte et ses paramètres.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="delete-account-modal"
         alt="La boîte de dialogue Supprimer le compte par-dessus l'onglet Profil : la liste des courtiers supprimés avec toutes leurs transactions et fichiers, chacun avec son nombre de transactions, la liste des courtiers partagés qui restent avec votre rôle sur chacun, le champ pour saisir votre nom d'utilisateur, et les boutons Annuler et Supprimer définitivement">
</div>

1. Cliquez sur **Supprimer le compte**. La boîte de dialogue indique ce que votre suppression emporte.
2. Saisissez votre **nom d'utilisateur**.
3. Cliquez sur **Supprimer définitivement** : l'action est immédiate, et vous êtes déconnecté et redirigé vers la page de connexion.

!!! warning "Irréversible"

    La suppression de votre compte ne peut pas être annulée. Si vous êtes le **seul administrateur actif** de
    l'instance, la suppression est refusée : commencez par donner le rôle d'administrateur à un autre compte, depuis
    l'onglet [Utilisateurs](../../../admin/users/index.md).

---

## 🏦 Qu'advient-il de vos courtiers {: #brokers }

Vos courtiers suivent la même règle que pour [quitter un courtier partagé](../../brokers/sharing.md). La boîte de
dialogue les liste avant que vous ne confirmiez :

- **Supprimés, avec toutes leurs transactions et fichiers** : les courtiers dont vous êtes le **seul Propriétaire**,
  chacun avec son nombre de transactions. Leurs rapports importés disparaissent aussi, et ils disparaissent pour les
  utilisateurs avec qui vous les avez partagés. S'il n'y en a aucun, la boîte de dialogue indique *Aucun broker
  n'est supprimé.*
- **Courtiers partagés qui restent (seul l'accès disparaît)** : tous les autres courtiers que vous pouvez ouvrir, avec
  votre rôle sur chacun.
- **Un avertissement** lorsque des transactions sur d'autres courtiers sont les moitiés de transferts avec les
  courtiers qui disparaissent : elles restent, sans leur autre moitié.

??? info "Un transfert qui perd son autre moitié"

    Un transfert reçu devient un ajustement à son coût. Un transfert envoyé vers un courtier supprimé devient un
    ajustement sans valeur qui retire les actifs du courtier qui les a envoyés : leur coût y est compté comme une
    perte réalisée (voir [Modifier ou supprimer un courtier](../../brokers/index.md)).

Si la boîte de dialogue ne parvient pas à charger cette liste, elle ne vous laisse pas supprimer : fermez-la et
réessayez. Si la suppression échoue pour une raison technique, rien n'est supprimé.

---

## 🔗 Voir aussi

- 🤝 **[Partage de courtiers](../../brokers/sharing.md)** — Propriétaires, rôles et sortie d'un courtier partagé
