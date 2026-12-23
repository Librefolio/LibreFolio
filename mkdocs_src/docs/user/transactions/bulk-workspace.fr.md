# 🧰 L'espace de travail groupé {: #bulk-workspace }

L'espace de travail est une grille de lignes en brouillon, marquées **nouveau**, **modif.** ou **suppr.**, dans laquelle vous préparez les modifications avant de les écrire. Rien n'est enregistré tant que vous n'avez pas cliqué sur **Enregistrer Tout**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="L'espace de travail contenant une nouvelle ligne, un transfert d'actif avec ses moitiés De et Vers, sous la barre d'outils avec Chercher et ajouter, Max Δ jours, Importer et Ajouter une ligne, et Valider maintenant, valide et Enregistrer Tout en bas" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ✍️ Préparer et enregistrer

1. Ajoutez des lignes avec **Ajouter une ligne** ou **Importer**, ajoutez des lignes déjà enregistrées avec **Chercher et ajouter**, ou modifiez les lignes que vous avez ouvertes depuis la liste.
2. Corrigez les problèmes listés en haut sous *Des erreurs de validation ont été détectées* : un clic vous amène à la ligne. Avec de nombreuses lignes, la vérification automatique est suspendue : appuyez sur **⚡ Valider maintenant**.
3. Cliquez sur **Enregistrer Tout** : tout est écrit d'un seul coup.

**Tout réinitialiser** rétablit chaque ligne modifiée dans son état enregistré. **Annuler** ferme l'espace de travail, en demandant d'abord si vous avez des modifications non enregistrées.

### 🔍 Chercher et ajouter {: #search-add }

**Chercher et ajouter** ouvre vos transactions enregistrées, avec les filtres de la liste, ce qui vous permet de modifier plusieurs lignes trouvées à différents endroits en un seul **Enregistrer Tout**. Une paire est ajoutée en entier : cochez une moitié et sa partenaire suit.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="picker-modal" alt="La fenêtre Sélectionner les transactions à ajouter par-dessus l'espace de travail : les transactions enregistrées avec leurs cases à cocher et leurs filtres, et Ajouter 0 en bas" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## ✏️ Agir sur une ligne

Chaque ligne a ses propres actions :

- **Modifier la ligne** et **Cloner la ligne** ;
- **Marquer pour suppression** : une ligne enregistrée est supprimée lors de **Enregistrer Tout**, et **Restaurer** la récupère ; une nouvelle ligne quitte simplement l'espace de travail ;
- sur une ligne enregistrée, **Retirer du lot** la retire de l'espace de travail, et **Réinitialiser la ligne** annule vos modifications.

**Séparer la paire** sur une ligne liée sépare la paire. Sur une paire enregistrée, la séparation est différée jusqu'à **Enregistrer Tout** : l'espace de travail la comptabilise (*1 dissociation en file*), et **Annuler** sur la ligne l'annule.

Une paire est une seule ligne dans l'espace de travail, et elle est supprimée en entier. Pour ne supprimer qu'un seul côté, séparez d'abord la paire.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-delete-pair-modal" alt="L'espace de travail avec une paire de transferts d'actif en une seule ligne marquée pour suppression, ses moitiés De et Vers empilées dans chaque cellule, et l'avertissement « Pour ne supprimer qu'un seul côté, utilisez d'abord Scinder pour dissocier la paire »" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## ☑️ Agir sur les lignes cochées

Cochez des lignes pour faire apparaître la barre de sélection en haut du tableau ; elle passe en bas lorsque vous faites défiler. Elle propose **Réinitialiser la sélection**, **Lier les frais**, **Délier les frais**, **Supprimer sélectionnées** et, pour une paire correspondante, **🔗 Promouvoir la paire**, chacune avec le nombre de lignes concernées.

- Une action qui ne s'applique pas aux lignes cochées n'est pas affichée.
- Une action qui s'applique mais qui est bloquée apparaît grisée et indique pourquoi : **Promouvoir la paire**, par exemple, lorsque l'une des deux lignes a encore des frais liés.

---

## 🔀 Fusionner les deux moitiés d'un transfert

Lorsque deux lignes ressemblent aux deux moitiés d'un même transfert ou échange, une bannière verte propose de les fusionner avec **Fusionner**. Lorsqu'elle propose plus d'une paire, **Tout fusionner (N)** les fusionne en une seule fois.

La bannière propose des moitiés séparées d'au plus **Max Δ jours** : le curseur au-dessus de la grille va de 0 à 14 jours, 3 au départ, et conserve votre choix jusqu'à ce que vous fermiez l'onglet du navigateur.

Lorsque les deux lignes ont une description différente ou des étiquettes différentes, un choix s'applique à chaque paire :

- **Tout à gauche** : la description et les étiquettes de la première ligne, telle qu'elle est listée dans la bannière ;
- **Tout à droite** : celles de la seconde ligne ;
- **Combiner** (par défaut) : les deux descriptions et les étiquettes des deux lignes.

!!! example "Combiner"

    Le retrait indique *Monthly savings* avec l'étiquette `pac` ; le dépôt indique *From bank* avec l'étiquette `transfer`. Avec **Combiner**, le transfert conserve les deux descriptions et les deux étiquettes.

Lorsque l'autre moitié est déjà enregistrée mais absente de l'espace de travail, le bouton 💡, au-dessus de la grille et dans le menu de la ligne, propose de l'ajouter. Une fois qu'elle y est, la bannière propose la paire.

??? info "Une description combinée de plus de 500 caractères"

    Une description contient au maximum 500 caractères. Avec **Combiner**, une paire dont les deux descriptions réunies dépassent cette limite n'est pas fusionnée, et un message indique combien de paires n'ont pas été fusionnées. Fusionnez-les une par une avec **Fusionner**, où vous pouvez raccourcir la description.

??? info "Des suggestions que vous n'avez pas consultées"

    Si vous n'avez jamais ouvert la liste 💡 ni cliqué sur la bannière verte, **Enregistrer Tout** demande d'abord : **Afficher les suggestions** les fait apparaître, **Enregistrer quand même** continue. Une fois que vous les avez consultées, il ne vous le demande plus jusqu'à ce que vous fermiez l'espace de travail.

---

## 🚦 Bannières après un import

Après un import, des bannières au-dessus de la grille listent ce qu'il faut vérifier avant **Enregistrer Tout** :

| Bannière | Ce que cela signifie | Ce que fait **Enregistrer Tout** |
|---|---|---|
| **Rouge** | Lignes que l'importateur n'a pas entièrement comprises | Reste désactivé jusqu'à ce que vous les complétiez |
| **Ambre** | Champs déduits automatiquement, à vérifier | Demande de choisir **Vérifier** ou **Enregistrer quand même** |
| **Ambre, dates** | Lignes datées avant le 1er janvier 1900, généralement une faute de frappe. Elle liste aussi les lignes saisies à la main | Demande une seule fois pour toutes ces lignes (*Oui, les dates sont correctes*) |
| **Ambre, divisions** | Lignes pouvant être des divisions d'actions (Revolut et Trading212) | Lier un événement de division à chacune, ou le créer depuis la bannière ([Revolut](import/revolut.md#stock-splits)) |

Cliquez sur une bannière pour déplier sa liste, puis sur une entrée : la grille passe à la page de cette ligne et la met en évidence. Si vos filtres de colonnes masquent la ligne, un message vous en informe.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-todo-banner" alt="Espace de travail groupé avec la bannière ambre des champs à vérifier dépliée, une entrée par ligne avec sa raison, au-dessus des lignes importées" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📎 Frais liés dans l'espace de travail {: #bulk-linked-charges }

Les frais d'une transaction se trouvent sous elle et sont enregistrés avec elle, dans le même **Enregistrer Tout**. La liaison, la déliaison et la suppression fonctionnent comme dans la liste ([Dans la liste et l'espace de travail](linked-charges/list.md)). Un changement de type, de courtier ou d'actif qui romprait un lien demande d'abord confirmation ([Quand un changement rompt un lien](linked-charges/changes.md)).

---

## ↩️ Après l'enregistrement

Après un enregistrement, un **Promouvoir la paire** ou un **Séparer la paire**, la page Transactions vide sa sélection, car ces lignes ont pu changer ; la fermeture ou l'annulation la conserve. Si un **Promouvoir la paire** ou un **Séparer la paire** est refusé, rien ne change : un message d'erreur en explique la raison, et la confirmation reste ouverte.

---

## 🔗 Voir aussi

- 💸 **[Transactions](index.md)** — la liste et ses actions
- 🔗 **[Lier ou délier une paire](index.md#link-pairs)** — promouvoir ou séparer une paire depuis la liste
- 📥 **[Comment importer](import/how-to/index.md)** — l'assistant d'importation qui remplit l'espace de travail
