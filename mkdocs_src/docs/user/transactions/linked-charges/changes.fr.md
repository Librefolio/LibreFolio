# ⚠️ Quand un changement casse un lien

Des frais et leur transaction partagent le même courtier et le même actif, et seuls certains types peuvent être liés
([ce qui peut être lié](index.md#what-fits)). Ainsi, changer le type, le courtier ou l’actif d’une ligne liée
peut rendre le lien invalide. L’espace de travail groupé déplace alors le groupe ensemble ou vous interroge, en une seule fois, dans une
fenêtre.

Quelle que soit la fenêtre, rien ne change avant **Appliquer** dans le formulaire, et rien n’est enregistré avant **Tout enregistrer**.

---

## 🧭 Ce qui se passe {: #overview }

| Vous modifiez | Sur | Résultat |
|---|---|---|
| Date, devise, montant, note | N’importe quelle ligne | Le lien reste |
| Le type, vers un autre pouvant être lié : Frais ↔ Impôt, Achat ↔ Vente… | N’importe quelle ligne (une ligne enregistrée ne propose que ceux-ci) | Le lien reste |
| Courtier ou actif | Une nouvelle transaction dont tous les frais sont nouveaux | [Le groupe se déplace ensemble](#group) |
| Courtier ou actif | Une nouvelle ligne liée à une ligne enregistrée | [« Délier une transaction enregistrée ? »](#unlink-saved) |
| Le type, vers un type qui ne peut pas être lié | Une nouvelle ligne | [« Ce lien ne peut pas rester »](#cannot-stay) |
| Courtier ou actif | Une ligne enregistrée | Impossible : une ligne enregistrée conserve son courtier et son actif |

---

## 🧩 Le groupe se déplace ensemble {: #group }

Tant qu’une transaction et ses frais sont tous de nouvelles lignes, elles partagent le courtier et l’actif. Modifiez l’un ou l’autre dans le formulaire de la
transaction ou de l’un de ses frais, et chaque ligne du groupe change aussi. Chacune conserve sa propre date. Le formulaire l’indique sous le courtier.

!!! example "Correction de l’actif d’un nouvel achat"

    Vous ajoutez un nouvel Achat d’*ACME* pour 1 000,00 EUR avec de nouveaux Frais de 2,00 EUR. Vous remarquez que l’actif est *ACME B*, et non
    *ACME*. Modifiez-le sur l’Achat : les Frais deviennent *ACME B* eux aussi.

Un Achat qui devient un **Dépôt** ou un **Retrait**, lesquels n’ont pas d’actif, retire aussi l’actif de ses nouveaux frais.

---

## 🔓 « Délier une transaction enregistrée ? » {: #unlink-saved }

Elle s’ouvre lorsque vous modifiez le courtier ou l’actif d’une ligne **nouvelle** liée à une ligne **enregistrée**. Une ligne enregistrée ne peut pas suivre, le lien serait donc rompu.

- **Annuler** — l’ancienne valeur revient.
- **Délier** — le changement s’applique ; les lignes enregistrées sont déliées et restent telles quelles.

La fenêtre indique aussi comment les garder ensemble : clonez les lignes enregistrées avec les nouvelles valeurs, puis supprimez les originales.

!!! example "Une nouvelle commission sous un achat enregistré"

    Votre Achat enregistré d’*ACME* comporte de nouveaux Frais de 2,00 EUR que vous venez d’ajouter. Vous changez l’actif des Frais en *BETA*. La fenêtre
    indique le nom de l’Achat enregistré : **Délier** laisse l’Achat tel quel et conserve les Frais sur *BETA*, comme une ligne à part.

---

## 🚫 « Ce lien ne peut pas rester » {: #cannot-stay }

Elle s’ouvre lorsqu’une ligne **nouvelle** prend un type qui met fin au lien :

- des frais liés prennent un autre type que Frais ou Impôt, par exemple Dépôt ;
- une transaction avec des frais liés devient un type qui ne peut pas en avoir, par exemple un Ajustement ;
- de nouveaux frais reçoivent un actif alors que leur transaction, un Dépôt ou un Retrait, n’en a pas.

Les choix :

- **Annuler** — l’ancien type ou actif revient.
- **Délier** — le changement s’applique ; les lignes à l’autre extrémité restent comme des lignes distinctes, avec leur courtier, leur actif et
  leur date.
- **Supprimer…** — uniquement lorsque tout ce qui se trouve à l’autre extrémité est nouveau. Le bouton indique ce qu’il supprime, par exemple **Supprimer l’achat**
  ou **Supprimer les frais (2)**.

---

## 🔁 Transferts et échanges {: #pairs }

Une transaction avec des frais liés ne peut pas devenir la moitié d’un transfert ou d’un échange. **Promouvoir la paire** et les suggestions de fusion restent désactivés pour elle, et expliquent pourquoi. Déliez ses frais, ou marquez-les pour suppression, et l’offre réapparaît.

---

## 🔗 Voir aussi

- 📎 **[Frais liés](index.md)** — ce qui peut être lié à quoi
- 📋 **[Dans la liste et l’espace de travail](list.md)** — délier et supprimer depuis la barre de sélection
- 🧰 **[L’espace de travail groupé](../bulk-workspace.md)** — brouillons, vérifications et **Tout enregistrer**
