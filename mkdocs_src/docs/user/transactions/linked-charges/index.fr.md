# 📎 Frais liés

Un **frais lié** est un **Frais** ou un **Impôt** ; il précise à quelle transaction il se rapporte : la commission sur un
achat, la retenue à la source sur un dividende. Il reste une transaction à part entière, avec sa propre date, son propre montant et sa propre devise ;
le lien indique seulement ce à quoi il appartient.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open" alt="La liste des Transactions avec les frais d’un Achat dépliés en dessous : le badge « 2 frais » après son type, et le Frais et l’Impôt en dessous, chacun marqué ↳" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🎯 Pourquoi lier un frais {: #why }

LibreFolio place un frais lié là où il appartient, quelle que soit la date du frais :

- liée à un **Achat** ou à une **Vente**, sur les lots que cette opération a ouverts ou fermés ;
- liée à un **Dividende** ou à un **Intérêt**, sur les lots qui l’ont généré.

Vous le voyez dans les **Frais**, les **Taxes** et le **P&L net** du lot ([Positions](../../dashboard/positions/index.md)). Sur un
**Dépôt** ou un **Retrait**, qui n’ont aucun actif, le lien conserve le frais avec sa transaction et l’ajoute
au total du formulaire ([Lire le total](form.md#total)).

Un frais sans lien est placé en fonction de sa date : sur les opérations de ce jour-là ou de la veille, ou bien réparti sur
les lots de cet actif que vous détenez chez ce courtier.

!!! example "Une commission prélevée deux jours plus tard"

    Vous achetez 10 actions le 3 mars pour 1 000,00 EUR. Le courtier prélève la commission de 2,00 EUR le 5 mars.

    - **Lié** à l’Achat : les 2,00 EUR vont sur le lot du 3 mars. Son P&L net correspond au gain moins 2,00 EUR.
    - **Non lié** : aucune opération le 4 ni le 5 mars, les 2,00 EUR sont donc répartis sur tous les lots de cet actif que vous détenez
      chez ce courtier.

---

## 🧩 Qu’est-ce qui peut être lié à quoi {: #what-fits }

| | |
|---|---|
| **Frais liés** | **Frais** et **Impôt** |
| **Transactions pouvant porter des frais** | **Achat**, **Vente**, **Dividende**, **Intérêt**, **Dépôt**, **Retrait**, **Récompense** |
| **Doivent correspondre** | Le courtier, et l’actif (ou l’absence d’actif, quand la transaction n’en a pas) |
| **Libres** | La date, la devise, le montant et la note |

Une transaction peut porter un nombre quelconque de frais, des deux types. Un frais n’appartient qu’à une seule transaction.

??? info "Les lignes qui ne peuvent pas être liées"

    - **Un côté d’un transfert ou d’un échange** ne peut ni porter de frais ni en être un. Séparez d’abord la paire
      ([Lier ou délier une paire](../index.md#link-pairs)).
    - **Un frais sans actif** ne peut pas rejoindre une transaction qui en a un. Clonez le frais avec cet actif, puis
      liez la copie.

---

## 📥 Les frais issus d’un import {: #import }

La plupart des importateurs lient eux-mêmes tous les frais et impôts à l’opération, au dividende ou à l’intérêt correspondant. Dans la revue d’importation, un frais
affiche **↳** avant son type, et sa transaction affiche **N frais**
([Comment importer](../import/how-to/index.md)).

Quand le fichier du courtier n’indique pas à quelle transaction appartient un frais, celui-ci arrive séparément. Liez-le
depuis la liste ([Dans la liste et l’espace de travail](list.md#link)). La page de chaque courtier précise ce que son importateur lie.

Réimporter un fichier retrouve ses lignes enregistrées comme déjà importées et ne leur ajoute aucun lien : liez ces frais depuis
la liste de la même manière. Quand une paire ne peut pas être liée, le bouton **Lier** grisé indique pourquoi.

---

## 📚 Dans cette section

- 📝 **[Dans le formulaire](form.md)** — ajouter, lier et délier les frais d’une transaction, et lire son total.
- 📋 **[Dans la liste et l’espace de travail](list.md)** — voir les frais sous leur transaction, lier, délier, supprimer.
- ⚠️ **[Quand une modification rompt un lien](changes.md)** — les fenêtres qui demandent confirmation avant qu’une modification ne laisse un frais
  sans sa transaction.
