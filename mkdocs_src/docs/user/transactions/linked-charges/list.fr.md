# 📋 Frais liés dans la liste et l'espace de travail groupé

La [liste des transactions](../index.md), l'onglet **Transactions** d'un courtier et l'[espace de travail groupé](../bulk-workspace.md) affichent les frais sous leur transaction, et permettent de les lier, délier et supprimer depuis la barre de sélection. Les gestes sont les mêmes ; ce qui change, c'est le moment de l'enregistrement :

| Geste | Liste des transactions, onglet **Transactions** du courtier | Espace de travail groupé |
|---|---|---|
| **Lier**, **Délier** | Immédiatement, après une fenêtre de confirmation | Avec **Enregistrer Tout** |
| **Supprimer** | Ouvre l'espace de travail groupé ; la suppression est enregistrée avec **Enregistrer Tout** | Avec **Enregistrer Tout** |

---

## 👁️ Voir les frais {: #see }

Cliquez sur le badge **N frais** d'une transaction pour ouvrir ou fermer ses frais. L'espace de travail groupé les regroupe de la même manière.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open" alt="La liste des transactions avec les frais d'un achat ouverts en dessous : le badge 2 frais après son type, ainsi que les frais et l'impôt en dessous, chacun marqué ↳" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Dans la liste :

- le 🔗 d'un frais vous amène à sa transaction ;
- le bouton dans l'en-tête de la colonne **Type** ouvre ou ferme les frais de toutes les transactions de la page ;
- les frais ouverts ne prennent pas de place sur la page : une page de 10 lignes affiche toujours 10 transactions ;
- triez le tableau, ou filtrez-le par type, et chaque frais devient une ligne à part entière, toujours marquée **↳**.

---

## 🔗 Lier des frais à une transaction {: #link }

1. Cochez **une** transaction et les frais qui lui appartiennent.
2. Cliquez sur **Lier** dans la barre de sélection.
3. Vérifiez ce que deviennent les lignes, puis cliquez sur **Lier**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="charges-link-modal" alt="La fenêtre Lier : l'achat et les frais non liés tels qu'ils sont, et en dessous l'achat avec les frais sous lui, tels qu'ils seront après la liaison" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Lorsque la sélection ne peut pas être liée, le bouton est grisé. Touchez-le, ou atteignez-le au clavier, pour lire pourquoi : un frais sur un autre courtier ou avec un autre actif, la moitié d'une paire, un frais déjà lié ailleurs, deux transactions.

Dans l'espace de travail groupé, vous pouvez également lier des lignes pas encore enregistrées ; la fenêtre les nomme par ligne, par exemple *ligne 3*.

---

## ✂️ Délier des frais {: #unlink }

1. Cochez les frais à séparer. Cocher une transaction ne coche pas ses frais.
2. Cliquez sur **Délier** dans la barre de sélection. Son nombre indique combien de lignes cochées sont des frais liés.
3. Dans la liste, une fenêtre affiche chaque frais et sa transaction : cliquez sur **Délier**. Dans l'espace de travail groupé, les frais sont déliés immédiatement, dans le brouillon.

Chaque frais reste une transaction distincte.

Dans l'espace de travail groupé, un frais enregistré que vous déliez affiche **était sous #id** : cliquez dessus pour accéder à son ancienne transaction. La ligne de cette transaction affiche **perd N frais**.

---

## 🗑️ Supprimer une transaction avec des frais {: #delete }

Lorsque vous supprimez une transaction dont les frais ne sont pas tous dans votre sélection, une fenêtre vous demande d'abord :

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="charges-delete-modal" alt="La fenêtre affichée avant de supprimer un achat avec deux frais : l'achat, ses frais et son impôt, avec Annuler, Garder les frais et Tout supprimer (3)" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Garder les frais** — ils restent, en tant que transactions distinctes ;
- **Tout supprimer (N)** — les frais sont supprimés avec elle ; N inclut la transaction et ses frais.

Depuis la liste, l'une ou l'autre option ouvre l'espace de travail groupé avec les lignes marquées, et rien ne change avant **Enregistrer Tout**. **Annuler** n'ouvre rien. Dans l'espace de travail groupé, **Restaurer** la transaction ramène aussi ses frais.

!!! example "Suppression d'un achat saisi deux fois"

    Vous avez enregistré deux fois le même achat de 1 000,00 EUR, chacun avec des frais de 2,00 EUR. Supprimez la copie et choisissez
    **Tout supprimer (2)** : la copie et ses frais disparaissent, l'original et ses frais restent.

---

## 🧬 Cloner une transaction avec des frais {: #clone }

**Cloner** copie aussi les frais d'une transaction, liés à la copie. Cloner un frais seul donne une copie non liée. Tant que la copie et ses frais sont tous nouveaux, ils partagent le courtier et l'actif : modifiez l'une d'elles et les autres suivent.

---

## 🔗 Voir aussi

- 📎 **[Frais liés](index.md)** — ce qu'elles sont et pourquoi les lier
- 📝 **[Dans le formulaire](form.md)** — les frais d'une transaction
- ⚠️ **[Quand une modification rompt un lien](changes.md)** — ce que l'espace de travail groupé demande avant qu'un lien soit perdu
