# 📝 Frais liés dans le formulaire

Le [formulaire de transaction](../form.md) affiche les liens d'une transaction et d'un frais. Vous les modifiez dans
l'[espace de travail groupé](../bulk-workspace.md) ; **Enregistrer tout** les sauvegarde avec le reste. Une transaction ouverte depuis la liste
est en lecture seule : vous voyez ses liens et passez de l'un à l'autre.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-charges" alt="Le formulaire d'un Achat avec ses Frais et son Impôt listés sous Frais liés, et la ligne Total débité qui les ajoute au montant" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💳 Ajouter les frais d'une transaction {: #add }

Le formulaire d'un **Achat**, d'une **Vente**, d'un **Dividende**, d'un **Intérêt**, d'un **Dépôt** ou d'un **Retrait** comporte une section
**Frais liés**.

1. Cliquez sur **+ Frais** ou **+ Impôt**.
2. Saisissez le montant. Il est dans la devise de la transaction, sauf si vous en choisissez une autre.
3. Ajoutez une note si vous le souhaitez, par exemple *taxe Tobin*.
4. Cliquez sur **Appliquer**, puis sur **Enregistrer tout**.

Le nouveau frais reprend le courtier, l'actif et la date de la transaction. Un frais sans montant affiche *Saisissez le montant de
ce frais*, et **Appliquer** reste en attente.

Pour rattacher un frais que vous avez déjà, cliquez sur **Lier un frais existant…**. La liste présente les Frais et Impôts du même courtier
et du même actif qui ne sont pas encore liés. Dans l'espace de travail groupé, elle inclut aussi les lignes non encore enregistrées, désignées par leur numéro de ligne, et les frais
que vous y avez déliés ; elle exclut une ligne marquée pour suppression ou liée à une autre transaction. Choisir une ligne la déplace
sous cette transaction : elle n'est jamais copiée.

!!! example "Un achat avec une commission et un impôt"

    Vous achetez des actions pour 1 000,00 EUR. Le courtier facture une commission de 2,00 EUR et un impôt sur les transactions de 1,00 EUR.

    Ajoutez **+ Frais** avec *2,00* et **+ Impôt** avec *1,00*. Sous la liste, le formulaire affiche **Total débité 1 003,00 EUR**.

---

## 🧮 Lire le total {: #total }

Sous les frais, une ligne en lecture seule en fait la somme :

| Transaction | Ligne | Somme |
|---|---|---|
| **Achat**, **Retrait** | **Total débité** | le montant plus ses frais |
| **Vente**, **Dividende**, **Intérêt**, **Dépôt** | **Net encaissé** | le montant moins ses frais |

Il y a un chiffre par devise : un frais dans une autre devise n'est jamais converti. Dans l'exemple ci-dessus, un impôt de
1,00 USD afficherait **1 002,00 EUR** et **1,00 USD**.

---

## 🔗 Lier un frais à sa transaction {: #link }

Le formulaire d'un **Frais** ou d'un **Impôt** comporte une section **Liée à** : la transaction à laquelle elle appartient, avec son type, son numéro,
sa date et son montant.

- **Lier à une transaction…** apparaît sur un frais sans lien. Choisissez une transaction du même courtier et du même actif. La
  section affiche *Sera liée à l'enregistrement* ; **Annuler** abandonne le choix.
- Dans l'espace de travail groupé, la liste contient aussi les lignes non encore enregistrées, désignées par leur numéro de ligne, comme *ligne 3*. Elle exclut les
  transactions que vous avez marquées pour suppression ou modifiées à cet endroit. Une fois liés, le frais et cette nouvelle transaction conservent
  le même courtier et le même actif.

---

## ✂️ Délier ou supprimer un frais {: #unlink }

- **Délier** retire un frais de sa transaction. Il reste une transaction à part entière.
- **Supprimer** la supprime. Un frais en cours de saisie ne propose que **Supprimer**.

Les deux se trouvent dans **Frais liés** de la transaction, et **Délier** figure aussi dans **Liée à** du frais. Rien n'est
enregistré avant **Enregistrer tout**.

---

## 👁️ Naviguer entre une transaction et ses frais {: #open }

**Ouvrir** (l'œil) sur un frais, ou sur sa transaction dans **Liée à**, l'affiche dans la même fenêtre. Passer d'un frais
à sa transaction met le frais en évidence dans la liste. Si vous avez apporté des modifications, le formulaire demande d'abord si vous voulez
les abandonner.

Depuis la liste Transactions, la fenêtre reste en lecture seule. Dans l'espace de travail groupé, **Ouvrir** permet aussi de :

- ajouter cette transaction comme ligne, prête à être modifiée. L'ajout n'est pas une modification : fermer ensuite l'espace de travail groupé
  ne demande rien ;
- demander d'abord s'il faut restaurer une transaction marquée pour suppression ;
- passer d'une ligne non encore enregistrée à une autre.

---

## 🔗 Voir aussi

- 📎 **[Frais liés](index.md)** — ce qu'elles sont et pourquoi les lier
- 📋 **[Dans la liste et l'espace de travail groupé](list.md)** — lier et délier plusieurs lignes à la fois
- ⚠️ **[Quand une modification rompt un lien](changes.md)** — modifier le type, le courtier ou l'actif d'une ligne liée
