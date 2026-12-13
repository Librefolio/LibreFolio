# ⏳ Comptes en attente {: #verification-waiting }

Un compte créé depuis la page d'inscription alors que **Exiger la vérification de l'e-mail** est activé attend que son propriétaire ouvre le lien qui lui a été envoyé : d'ici là, il ne peut pas se connecter ([qui attend](verification.md#verification)). Comment il devient actif, ou comment l'écarter :

**Vers Actif :**

```mermaid
flowchart TD
    W["En attente, lien valide<br>(place prise)"] -->|"clic sur Confirmer"| A["Actif"]
    W -->|"Réactiver, ou activation par l'utilisateur"| A
    W -->|"24 heures : le lien expire"| E["En attente, lien expiré<br>(place libre)"]
    E -->|"Renvoyer le lien"| W
    E -->|"Réactiver, ou activation par l'utilisateur"| A
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

**Pour l'écarter :**

```mermaid
flowchart TD
    W["En attente, lien valide<br>(place prise)"] -->|"Supprimer"| D["Supprimé"]
    E["En attente, lien expiré<br>(place libre)"] -->|"Supprimer"| D
    W -->|"désactivation par l'utilisateur, ou<br>PATCH is_active false"| X["Désactivé :<br>liens coupés, place libre"]
    E -->|"désactivation par l'utilisateur, ou<br>PATCH is_active false"| X
```

**Où :** dans **Paramètres › Administration › Utilisateurs**, un compte en attente affiche le badge **En attente de vérification**, et non **Désactivé**, même une fois son lien expiré.
Survolez le badge, ou ouvrez la ligne, pour obtenir l'indication : le propriétaire n'a pas encore ouvert le lien, la connexion en propose un nouveau, et **Réactiver** laisse entrer le compte immédiatement.

| Étape | Faits que le diagramme ne dit pas |
| --- | --- |
| La place de la limite d'utilisateurs (`LIBREFOLIO_MAX_USERS`) | Prise comme par une invitation ouverte. La place se libère lorsque le dernier lien envoyé expire, 24 heures plus tard ; sur une instance pleine, **Renvoyer le lien** dit au propriétaire de s'adresser à vous. |
| **Réactiver** ([Comptes en attente de leur e-mail](../users/waiting.md#waiting)), ou `user activate` en [ligne de commande](../cli_tools/index.md) | Laisse entrer le compte sans l'e-mail : il peut se connecter immédiatement, et les liens déjà envoyés cessent de fonctionner. Tant que le lien est valide, la place est déjà comptée, donc **Réactiver** fonctionne même sur une instance pleine et `user activate` n'affiche aucun avertissement de limite. Une fois le lien expiré, une place libre est nécessaire, comme pour tout compte désactivé. |
| **Supprimer** ([Supprimer un compte](../users/delete.md#delete)) | Pour l'écarter. L'onglet Utilisateurs n'offre lui-même pas de **Désactiver** pour un compte qui n'est pas actif : là, **Supprimer** est la façon de faire. |
| `user deactivate` en ligne de commande, ou l'API administrateur avec `is_active: false` | Pour l'écarter. Désactivé, il cesse d'attendre : ses liens cessent de fonctionner, sa place est libre, sa ligne affiche **Désactivé** à partir de là, et la connexion indique au propriétaire que le compte est désactivé. |

Le point de terminaison de l'API administrateur :

```text
PATCH /api/v1/users/{id}
```
