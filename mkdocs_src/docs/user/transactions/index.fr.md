# 💸 Transactions

Les transactions représentent tous les mouvements de votre portefeuille : achats, ventes, dividendes, frais, transferts et entrées ou sorties de liquidités.
LibreFolio calcule vos positions, vos performances et vos coûts à partir de celles-ci ; un registre complet permet donc de garder chaque chiffre exact.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list"
         alt="La page Transactions : Relier les événements, Importer et Ajouter une transaction au-dessus de la liste, une ligne par transaction avec sa date, son type, sa quantité, ses liquidités, son prix unitaire, ses liens et son actif, et la pagination en bas">
</div>

La page **Transactions** liste les transactions de tous les courtiers auxquels vous avez accès, les plus récentes en premier. Chaque courtier
affiche aussi les siennes dans son [onglet Transactions](../brokers/import.md).

---

## 🔎 Trouver et ouvrir une transaction

- **Trier** : cliquez sur l'en-tête d'une colonne.
- **Filtrer** : ouvrez le filtre d'une colonne (date, type, actif, courtier, étiquettes, description…). Vos filtres sont conservés dans
  l'adresse de la page, donc un signet rouvre la même vue.
- **Ouvrir** : double-cliquez sur une ligne (sur un téléphone, maintenez-la enfoncée et choisissez **Voir**) pour la consulter en lecture seule ; le crayon
  bascule en modification.

Dans le filtre de date, une date dans **Du** n'affiche que les transactions à partir de ce jour, et une date dans **Au** uniquement celles
jusqu'à ce jour. Les deux bornes d'une plage doivent correspondre à des jours différents.

La colonne **Prix unitaire**, à côté du montant, indique le prix par unité qu'implique une opération : le montant divisé par la
quantité, selon la base de cotation de l'actif. Elle est en lecture seule, et vide pour les éléments d'une paire liée ou une ligne sans
quantité ni montant.

Sans filtre ni tri, les deux lignes d'une paire liée (un transfert ou un change de devises) restent côte à côte,
et l'icône de lien mène directement à la ligne partenaire.

---

## ➕ Ajouter ou importer des transactions

- **Ajouter une transaction** ouvre l'[espace de travail groupé](bulk-workspace.md) sur un formulaire **Nouvelle transaction** : remplissez-le
  ([Formulaire de transaction](form.md)), cliquez sur **Appliquer**, puis sur **Tout enregistrer**.
- **Importer** ouvre l'espace de travail avec l'**Assistant d'importation**, qui lit les fichiers exportés par votre courtier.

<div class="lf-screenshot-carousel" data-carousel="transactions-add" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title="Achat"
         alt="Le formulaire Nouvelle transaction pour un achat">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="transactions" data-name="form-modal-dividend" data-title="Dividende"
         alt="Le formulaire Nouvelle transaction pour un dividende">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="transactions" data-name="form-modal-transfer" data-title="Transfert d'actif"
         alt="Le formulaire Nouvelle transaction pour un transfert d'actif">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-step1" data-title="Importer"
         alt="Importer des transactions à l'étape Téléverser : la zone de dépôt pour les rapports du courtier et Suivant : Sélectionner les fichiers">
</div>

→ **[Formulaire de transaction](form.md)** · **[Importer depuis un courtier](import/index.md)**

---

## ✏️ Modifier, cloner ou supprimer des transactions

- **Une ligne** : faites un clic droit dessus (sur un téléphone, maintenez-la enfoncée), ou utilisez les actions de sa ligne : **Voir**, **Modifier**, **Cloner**,
  **Séparer la paire** ou **Supprimer**. Le même menu permet d'ouvrir le guide du type de la transaction, de sélectionner la ligne et de copier
  la cellule ou la ligne.
- **Plusieurs lignes** : cochez-les, puis choisissez **Modifier**, **Cloner** ou **Supprimer** dans la barre de sélection au-dessus du tableau.
  Lorsque vous faites défiler vers le bas, la barre passe en bas, au-dessus de la pagination.

Vous ne voyez que les actions que votre rôle sur ce courtier autorise. Chaque action indique sur combien de lignes elle agit : **Modifier** et
**Supprimer** excluent les lignes des courtiers où vous n'êtes que lecteur.

Chacune de ces actions ouvre l'espace de travail groupé, et rien ne change avant **Tout enregistrer**. Modifier ou supprimer un côté d'une
paire liée entraîne son partenaire. Supprimer une transaction qui a des frais liés demande d'abord ce qu'il faut en faire :
voir [Frais liés](#linked-charges).

**Cloner** conserve la date d'origine : c'est ainsi que vous réenregistrez une ligne historique, par exemple sous un autre type. Cloner une
transaction copie aussi ses frais liés ([Cloner](linked-charges/list.md#clone)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="Espace de travail groupé avec une ligne de transaction clonée">
</div>

### 📋 Copier des lignes

Cochez les lignes et ouvrez **Copier** dans la barre de sélection : **Copier N lignes** ou **Copier N lignes avec en-tête**. Cela copie chaque
ligne que vous avez cochée, y compris sur d'autres pages, sous forme de texte pour un tableur, avec les valeurs telles que l'écran les affiche, sauf
les nombres : le tableau les affiche courts (les montants avec les décimales de leur devise, les autres nombres avec 2,
et les 2 premiers chiffres significatifs d'un nombre plus petit : 0,026 pour 0,02600996), et **Copier** copie tous les chiffres.

Sur un téléphone, **Copier** se trouve dans la barre en bas, et le menu d'une ligne cochée le propose aussi.

---

## 🔗 Lier ou dissocier une paire {: #link-pairs }

Certaines opérations consistent en deux transactions liées : voir [Transactions appariées](form.md#composite-transactions). Les deux actions
demandent une confirmation, puis enregistrent immédiatement, sans passer par l'espace de travail.

- **Lier** : cochez deux lignes individuelles qui vont ensemble et cliquez sur **🔗 Promouvoir la paire**. Deux **Ajustements** deviennent un
  **Transfert d'actif** (même actif, deux courtiers, quantités opposées) ; un **Retrait** et un **Dépôt** deviennent un **Change de devises** (même courtier, deux devises)
  ou un **Virement** (deux courtiers, même devise et même montant).
- **Dissocier** : **Séparer la paire** sur une ligne liée la transforme à nouveau en deux lignes individuelles.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="promote-merge-modal" alt="La boîte de dialogue Promouvoir en virement : les descriptions des deux lignes côte à côte, le texte combiné en dessous avec son décompte sur 500, et les boutons Tout à gauche, Combiner et Tout à droite" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Lorsque les deux lignes diffèrent, la boîte de dialogue demande ce qu'il faut conserver ; chaque ligne conserve sa propre date. **Confirmer la promotion** attend
que la description tienne dans 500 caractères.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="action-modal" alt="La boîte de dialogue Dissocier cette paire ? : la paire Transfert d'actif avant, puis les deux Ajustements qu'elle devient après, avec leurs dates, quantités, courtiers, étiquettes et descriptions" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Les deux moitiés d'un **Transfert d'actif** scindé n'ont pas le même poids. L'**Ajustement** de réception conserve son coût ; celui
d'envoi retire les unités sans valeur, donc leur coût est comptabilisé comme une moins-value réalisée chez son courtier (voir
[Ajustements sortants](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments)).

---

## 📎 Frais liés {: #linked-charges }

Des **Frais** ou un **Impôt** peuvent être liés à la transaction pour laquelle ils ont été payés. Dans la liste, les frais d'une transaction se replient sous
elle, derrière le badge **N frais** ; la barre de sélection permet de les lier, de les dissocier et de les supprimer.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open"
         alt="La liste Transactions avec les frais d'un achat dépliés en dessous : le badge 2 frais après son type, et les Frais et l'Impôt en dessous, tous deux marqués ↳">
</div>

→ **[Frais liés](linked-charges/index.md)** · les gestes de la liste : **[Dans la liste et l'espace de travail](linked-charges/list.md)**

---

## 🔁 Relier les événements {: #relink-events }

Trouvez les dividendes, les paiements d'intérêts et les ajustements qui ont perdu leur événement, et rattachez-les.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="relink-events-modal"
         alt="La fenêtre Relier les événements avec ses trois groupes, Avec un événement, Sans événement et Plusieurs événements : chaque ligne contient la transaction, sa date et son mouvement, l'événement trouvé et l'action">
</div>

→ **[Relier les événements](relink-events.md)**

---

## 🧰 L'espace de travail groupé {: #bulk-workspace }

Préparez de nombreuses modifications dans une grille de lignes brouillon et enregistrez-les ensemble.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-todo-banner"
         alt="Espace de travail groupé avec la bannière ambre des champs à vérifier dépliée, une entrée par ligne avec sa raison, au-dessus des lignes importées">
</div>

→ **[L'espace de travail groupé](bulk-workspace.md)**

---

## 🧭 Guides contextuels

La page Transactions, le formulaire **Ajouter une transaction**, l'espace de travail groupé et
l'[Assistant d'importation](import/how-to/index.md#guided-first-import) disposent chacun d'un court guide. Un guide ne démarre que lorsque son écran est
prêt, et ne modifie jamais un brouillon ni n'appuie sur un bouton à votre place. Dans l'espace de travail, il affiche un message à la fois, qui se ferme
avec **Compris**.

Relancez n'importe quel guide depuis [Paramètres → Préférences → Prise en main et guides](../settings/preferences.md#onboarding-and-guides).

---

## 🔗 Voir aussi

* 📝 **[Formulaire de transaction](form.md)** — champs et types de transaction
* 📥 **[Importer depuis un courtier](import/index.md)** — le processus d'importation BRIM
* 📖 **[Types de transaction](../../financial-theory/instruments/transaction-types/index.md)** — la théorie financière derrière chaque type
