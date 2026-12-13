# 🧺 Modifier plusieurs actifs à la fois {: #bulk-edit }

Pour attribuer le même type, statut ou lien à tout un groupe d’actifs, sélectionnez-les au lieu d’ouvrir chacun d’eux.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="bulk-edit-modal" alt="La fenêtre Modifier la sélection ouverte au-dessus du tableau des actifs, avec plusieurs actifs cochés"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Sur la page **Actifs**, passez à la vue **tableau** et cochez les actifs. Ils peuvent se trouver dans n’importe lequel des trois tableaux (le vôtre, celui des autres utilisateurs et celui des actifs suivis) ; la sélection les additionne. La vue en cartes n’offre pas de sélection.
2. Dans la barre de sélection en bas de l’écran, cliquez sur **Modifier la sélection (N)** (sur un écran étroit, simplement
   **Modifier**).
3. La fenêtre **Modifier N actifs** s’ouvre à l’étape **Champs**.

---

## 🧩 Étape 1 : Champs {: #bulk-edit-fields }

Chaque champ commence sur **Laisser tel quel** et indique ce que contiennent actuellement les actifs sélectionnés, avec des décomptes : les types sous forme de badges
(*ETF ×3*, *ETF actions ×1*…), **Actif** et **Référence** sous la forme *Oui ×4* et *Non ×1*, et combien possèdent une icône.

| Zone | Champs |
|---|---|
| **Détails et classification** | **Icône** (cliquez sur le cercle pour en choisir une), **URL Utilisateur** et **Type**, le même menu que dans [le formulaire de l’actif](index.md#choosing-the-asset-type) |
| **Prix et statut** | **Unités par prix unitaire** (un nombre entier à partir de 1), **Actif** et **Référence** (**Laisser tel quel**, **Oui**, **Non**) |

Un champ que vous modifiez reçoit une étiquette **modifié** et une ligne indiquant le nombre d’actifs concernés par ce changement (*Change pour 4 sur 5 · 1
l’ont déjà*). Son bouton **Rétablir** le remet sur **Laisser tel quel** ; **Annuler Tout**, dans la barre de titre, le fait pour tous les
champs.

La valeur que vous choisissez est la même pour tous les actifs, et **seul ce qui change est envoyé** : un actif qui l’a déjà
est exclu. **Continuer vers le récapitulatif** s’active dès qu’au moins un actif serait modifié.

??? info "Supprimer une icône ou un lien"

    Une **URL Utilisateur** vide, ou aucune icône choisie, signifie **Laisser tel quel**. Pour retirer une icône ou un lien des actifs
    qui en ont, utilisez **Retirer l’icône** ou **Retirer l’URL**. Choisir une icône annule une suppression d’icône ; pour un lien,
    appuyez à nouveau sur le bouton ou utilisez **Rétablir**.

??? info "Ce qui ne figure pas dans cette fenêtre"

    Le nom, la devise, les identifiants, le fournisseur, la description ainsi que la distribution sectorielle et la distribution par pays :
    utilisez [le formulaire propre à l’actif](edit.md).

## ⚡ Valider maintenant {: #bulk-edit-validate }

**⚡ Valider maintenant** est facultatif : cela demande à LibreFolio ce qui se passerait, sans rien enregistrer. La réponse apparaît en
haut de la fenêtre ; lorsqu’il n’y a rien à signaler, rien n’apparaît.

- 🟥 Les **blocages** empêchent l’enregistrement. Le seul blocage est le message **« Indice » n’accepte pas de transactions**, avec les actifs concernés.
  Le champ reçoit une étiquette **bloqué**.
- 🟧 Les **avertissements** n’empêchent jamais l’enregistrement. Le seul avertissement est un **changement de famille**, par exemple crowdfunding → ETF :
  autorisé, mais inhabituel.

Chaque bannière propose **Retirer de la modification**, ce qui retire ces actifs de cette modification. Un avertissement propose aussi
**C’est bon**, ce qui ferme la bannière. Modifier un champ ou la sélection annule la réponse.

## 📋 Étape 2 : Récapitulatif {: #bulk-edit-summary }

**Continuer vers le récapitulatif** effectue automatiquement la même vérification et affiche ce qui va changer : combien d’actifs, combien par
champ, et un tableau avec une ligne par actif, **avant → après**. Un avertissement encore ouvert passe sa ligne en ambre ; un blocage
la passe en rouge et désactive **Enregistrer**. Sur un téléphone, chaque actif est une carte.

1. Lisez le résumé. **Retour** vous ramène aux champs tels que vous les avez laissés.
2. Cliquez sur **Enregistrer N actifs** : tout est envoyé en une fois, et l’enregistrement est **tout ou rien**.

!!! example "Un enregistrement qui s’arrête"

    Vous enregistrez 5 actifs, mais l’un d’eux a été supprimé entre-temps. **Rien n’est enregistré** : une bannière rouge indique qu’*aucun actif n’a été modifié*
    et nomme cet actif. Retirez-le de la modification et enregistrez les 4 autres.

Après un enregistrement réussi, un message indique combien d’actifs et de champs ont été mis à jour, et la liste se recharge. La fenêtre
reste ouverte sur le résumé avec un **✓ Enregistré** vert, et votre sélection est conservée, ce qui vous permet de revenir en arrière avec **Retour** et de modifier
à nouveau les mêmes actifs. Fermer la fenêtre sans enregistrer ne change rien et conserve votre sélection.

---

## 🔗 Voir aussi

- 🛠️ **[Modifier un actif](edit.md)** — les champs absents de cette fenêtre
- 🗂️ **[Choisir le type d’actif](index.md#choosing-the-asset-type)** — le menu des types
