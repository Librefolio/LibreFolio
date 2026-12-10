# 🧺 Modifier plusieurs actifs à la fois {: #bulk-edit }

Pour attribuer le même type, le même statut ou le même lien à tout un groupe d'actifs, sélectionnez-les au lieu de les
ouvrir un par un.

1. Sur la page **Actifs**, passez à la vue **tableau** et cochez les actifs. Ils peuvent se trouver dans n'importe lequel
   des trois tableaux (les vôtres, ceux des autres utilisateurs et ceux que vous suivez) ; la sélection les additionne. La vue
   en cartes n'a pas de sélection.
2. Dans la barre de sélection qui apparaît en bas de l'écran (elle reste là tant que des lignes sont sélectionnées, y compris après un enregistrement), cliquez sur **Modifier la sélection (N)** (sur un écran étroit, le bouton affiche simplement **Modifier**). La fenêtre **Modifier N actifs**
   s'ouvre à l'étape **Champs**.

## 🧩 Étape 1 : Champs {: #bulk-edit-fields }

Chaque champ démarre sur **Laisser tel quel** et indique ce que détiennent actuellement les actifs sélectionnés, avec des
décomptes : les types sous forme de badges (*ETF ×3*, *ETF actions ×1*…, les trois premiers et **+N** quand il y en a plus de
quatre), les unités, **Actif** et **Indice de référence** sous la forme *Oui ×4* et *Non ×1*, combien d'actifs ont une
icône et combien de liens différents. Les champs sont répartis en deux zones :

- **Détails et classification** : **Icône** (cliquez sur le cercle pour en choisir une), **URL utilisateur** et **Type**, le même menu que dans [le formulaire de l'actif](index.md#choosing-the-asset-type).
- **Prix et statut** : **Unités par prix unitaire** (un nombre entier à partir de 1), **Actif** et
  **Indice de référence**, ces deux derniers avec trois choix : **Laisser tel quel**, **Oui**, **Non**.

Un champ que vous modifiez reçoit une puce **modifiée**, une ligne indiquant pour combien d'actifs il change (*Modification
pour 4 sur 5 · 1 l'a déjà*) et son propre **Annuler**, qui le remet sur **Laisser tel quel** ; **Tout annuler**, dans la barre
de titre, le fait pour tous les champs. La valeur que vous choisissez est la même pour tous les actifs, et **seul ce
qui change est envoyé** : un actif qui l'a déjà est laissé de côté.

!!! note "Retirer une icône ou un lien"

    Un champ **URL utilisateur** vide, ou aucune icône choisie, signifie **Laisser tel quel**. Pour retirer une icône ou un lien
    aux actifs qui en ont un, utilisez **Retirer l'icône** ou **Retirer l'URL** : un actif qui n'en a pas est
    laissé tel quel, et le résumé ne liste que les actifs qui changent. Choisir une icône annule un
    retrait d'icône ; pour un lien, appuyez à nouveau sur le bouton (le champ est désactivé entre-temps) ou utilisez
    **Annuler**. Le nom, la devise, les identifiants et le fournisseur ne figurent pas dans cette fenêtre, pas plus
    que la description et les distributions sectorielle et géographique : utilisez le
    [formulaire propre à l'actif](edit.md).

**Continuer vers le résumé** s'active dès qu'au moins un actif changerait. Une valeur d'unités qui n'est pas un nombre
entier à partir de 1 affiche une erreur et maintient le bouton désactivé.

## ⚡ Valider maintenant {: #bulk-edit-validate }

**⚡ Valider maintenant** est facultatif : il demande à LibreFolio ce qui se passerait, sans rien enregistrer, et
affiche la réponse en haut de la fenêtre. Lorsqu'il ne trouve rien, rien n'apparaît.

- 🟥 Les **blocages** viennent d'abord. Celui qui existe aujourd'hui : **« Indice » n'accepte pas de transactions**,
  avec les actifs qui en ont et leur nombre. Le champ reçoit une puce **bloquée**. Tant qu'un blocage
  subsiste, rien ne peut être enregistré.
- 🟧 Les **avertissements** n'empêchent jamais l'enregistrement. Celui qui existe aujourd'hui est un **changement de
  famille**, par exemple crowdfunding → ETF : il est autorisé, mais inhabituel. Un actif bloqué ne reçoit pas non plus
  d'avertissement.

Chaque bannière propose **Retirer de la modification**, qui sort ces actifs de ce changement (leurs puces restent dans la
liste, barrées, et le tableau derrière la fenêtre n'est pas touché), et un avertissement propose aussi **C'est bon**, qui
le ferme définitivement. Modifier un champ, ou les actifs, écarte la réponse, car elle portait sur autre chose.

## 📋 Étape 2 : Résumé {: #bulk-edit-summary }

**Continuer vers le résumé** lance la même vérification de lui-même et montre ce qui va changer : combien d'actifs
changent, combien par champ, et un tableau, une ligne par actif, **avant → après**, avec *déjà …*
là où l'actif a déjà la valeur. Un avertissement encore ouvert colore sa ligne en ambre ; un blocage, en rouge,
et désactive **Enregistrer**. Sur un téléphone, chaque actif est une carte au lieu d'une ligne de tableau.

**Retour** revient aux champs tels que vous les avez laissés. **Enregistrer N actifs** envoie tout en une fois, et
l'enregistrement est **tout ou rien** :

- Si tous les actifs passent, un message indique combien d'actifs et quels champs ont été mis à jour, et la
  liste se recharge. La fenêtre reste ouverte sur le résumé avec un **✓ Enregistré** vert à côté des boutons
  (**Annuler** devient **Fermer**) et votre sélection est conservée, de sorte que vous pouvez revenir en arrière avec **Retour** et modifier à nouveau
  les mêmes actifs ; la vérification disparaît dès que vous le faites.
- Si un actif ne passe pas (il a été supprimé entre-temps, par exemple), **rien n'est enregistré** : le résumé reste,
  une bannière rouge indique *aucun actif n'a été modifié* et nomme celui qui a tout arrêté. Retirez-le de la modification
  et enregistrez le reste, ou revenez en arrière.

Fermer la fenêtre sans enregistrer ne change rien et conserve votre sélection.
