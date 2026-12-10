# 💸 Transactions

Les transactions correspondent à chaque mouvement de votre portefeuille : achats, ventes, dividendes, frais, transferts et entrées ou sorties de liquidités. LibreFolio calcule vos positions, votre performance et vos coûts à partir de celles-ci, si bien qu'un registre complet garantit l'exactitude de chaque chiffre.

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="list" alt="Liste des transactions">
</div>

La page **Transactions** liste les transactions de tous les courtiers auxquels vous avez accès, les plus récentes en premier. Chaque courtier affiche également les siennes dans son [onglet Transactions](../brokers/import.md).

---

## 🔎 Trouver et ouvrir une transaction

- **Trier** — cliquez sur un en-tête de colonne.
- **Filtrer** — ouvrez le filtre d'une colonne (date, type, actif, courtier, étiquettes, description…). Dans le filtre de date, saisissez une date dans **Du** uniquement pour voir les transactions à partir de ce jour, ou dans **Au** uniquement pour celles jusqu'à ce jour ; les deux bornes d'une plage doivent être des jours différents. Vos filtres sont conservés dans l'adresse de la page, si bien qu'un signet rouvre la même vue.
- **Ouvrir** — double-cliquez sur une ligne pour la voir en lecture seule ; le crayon bascule en édition.
- **Prix unitaire** — une colonne à côté du montant indique le prix par unité qu'implique une opération (le montant divisé par la quantité, selon la base de cotation de l'actif) ; elle est en lecture seule et vide pour une ligne sans quantité ni montant, ainsi que pour les deux côtés d'une paire liée. Masquez-la depuis le menu des colonnes si vous n'en avez pas besoin. L'éditeur groupé possède la même colonne.

Sans filtre ni tri, les deux lignes d'une paire liée (un transfert ou un change de devises) restent côte à côte, et l'icône de lien saute vers la ligne partenaire.

---

## ➕ Ajouter ou importer des transactions

- **Ajouter une transaction** ouvre l'[espace de travail groupé](bulk-workspace.md) sur un formulaire **Nouvelle transaction** : remplissez-le ([Formulaire de transaction](form.md)), cliquez sur **Appliquer**, puis sur **Tout enregistrer**.
- **Importer** ouvre l'espace de travail groupé avec l'**Assistant d'importation**, qui lit les fichiers exportés par votre courtier — voir [Importer depuis un courtier](import/index.md).

---

## ✏️ Modifier, cloner ou supprimer des transactions

- **Une ligne** — faites un clic droit dessus, ou utilisez ses actions de ligne : **Voir**, **Modifier**, **Cloner**, **Séparer la paire** ou **Supprimer**. Vous ne voyez que les actions que votre rôle sur ce courtier autorise.
- **Plusieurs lignes** — cochez-les, puis choisissez **Modifier**, **Cloner** ou **Supprimer** dans la barre de sélection. **Modifier** et **Supprimer** excluent les lignes des courtiers où vous n'êtes que Lecteur.

Chacune de ces actions ouvre l'espace de travail groupé, et rien ne change avant **Tout enregistrer**. Modifier ou supprimer un côté d'une paire liée entraîne son partenaire.

**Cloner** conserve la date d'origine : c'est ainsi que vous réenregistrez une ligne historique, par exemple sous un autre type. Cloner une transaction avec des frais liés copie aussi ses frais, liés à la copie ; cloner des frais seuls donne une copie libre, liée à rien, et leur transaction n'est pas clonée. Si vous retirez du lot la copie d'une transaction, les copies de ses frais que vous n'avez pas modifiées partent avec elle. Tant que la copie et ses frais sont tous nouveaux, ils partagent courtier et actif : corrigez l'actif de la copie, ou de l'un de ses frais, et les autres suivent, chacun gardant sa date.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="Espace de travail groupé avec une ligne de transaction clonée">
</div>

---

## 🔗 Lier ou délier une paire {: #link-pairs }

Certaines opérations consistent en deux transactions liées — voir [Transactions appariées](form.md#composite-transactions).

- **Lier** — cochez deux lignes simples qui vont ensemble et cliquez sur **🔗 Promouvoir en paire**. Deux **Ajustements** deviennent un **Transfert d'actif** ; un **Retrait** et un **Dépôt** deviennent un **Change de devises** (même courtier, deux devises) ou un **Virement** (deux courtiers, même devise et même montant). Si les lignes ont une description ou des étiquettes différentes, vous choisissez ce qu'il faut conserver ; chaque ligne garde sa propre date. Une description contient au maximum 500 caractères : la boîte de dialogue les compte et garde **Confirmer la promotion** désactivé jusqu'à ce que la description tienne.
- **Délier** — **Séparer la paire** sur une ligne liée la retransforme en deux lignes simples. Un **Transfert d'actif** devient deux **Ajustements** : celui qui reçoit conserve son coût, et celui qui envoie sort les unités sans valeur : chez son courtier, elles ne font que diminuer la quantité, et leur coût compte comme une moins-value réalisée (voir [Ajustements sortants](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments)).

Les deux demandent une confirmation, puis enregistrent immédiatement, sans passer par l'espace de travail groupé.

---

## 🔁 Relier les événements {: #relink-events }

Trouvez les dividendes, intérêts et ajustements qui ont perdu leur événement, et reliez-les : [Relier les événements](relink-events.md).

---

## 🧰 L'espace de travail groupé {: #bulk-workspace }

Préparez de nombreuses modifications dans une grille de lignes brouillon et enregistrez-les ensemble : [L'espace de travail groupé](bulk-workspace.md).

---

## 🧭 Guides contextuels

La page Transactions, le formulaire **Ajouter une transaction**, l'espace de travail groupé et l'[Assistant d'importation](import/how-to/index.md#guided-first-import) disposent chacun d'un court guide. Un guide ne démarre que lorsque son écran est prêt et ne modifie jamais un brouillon ni n'appuie sur un bouton à votre place ; dans l'espace de travail groupé, il affiche une notice à la fois, fermée par **Compris**.

Relancez n'importe quel guide depuis [Paramètres → Préférences → Prise en main et guides](../settings/preferences.md#onboarding-and-guides).

---

## 🔗 Voir aussi

* 📝 **[Formulaire de transaction](form.md)** — champs et types de transactions
* 📥 **[Importer depuis un courtier](import/index.md)** — le flux d'import BRIM
* 📖 **[Types de transactions](../../financial-theory/instruments/transaction-types/index.md)** — la théorie financière derrière chaque type
