# ✏️ Corriger les données et revenir en arrière

Saisissez une valeur du profil à la main, voyez ce qui a changé récemment et retracez l’historique de chaque élément.

## ✏️ Modifier les données {: #edit-data }

**Modifier les données** ouvre la fenêtre **Données du profil**, pour saisir le profil à la main :

- **Chercher une donnée et l'ajouter**, puis saisissez sa valeur, ou choisissez **Laisser vide** pour le vider volontairement. **Ajouter une ligne** ajoute une ligne dans laquelle choisir son élément, avec une recherche : son champ est encadré en rouge jusqu’à ce que vous en choisissiez un.
- **Cochez plusieurs lignes** pour agir sur elles ensemble : **Demander**, **Laisser vide** ou **Retirer de la liste**. La ligne sous le titre compte les lignes, et combien d’entre elles sont nouvelles, issues de la source, du fichier ou laissées vides ; chaque type a sa propre couleur de ligne.
- Les secteurs et les pays disposent chacun de leur propre éditeur, dans un panneau qui reste fermé jusqu’à ce que l’un d’eux soit modifié : cliquez sur son titre pour l’ouvrir. Voir **Définir la description, les secteurs et les pays** dans [Créer et modifier](../../create-edit/index.md).
- Les éléments de la cryptomonnaie (comme ses catégories) ne sont proposés que sur un actif crypto ; l’élément qui a déjà une valeur est conservé.
- **Demander** (sur une ligne) et **Tout demander** interrogent les enrichisseurs de l’actif sans enregistrer : un élément vide est rempli *depuis la source*, un élément différent est envoyé vers **Comparaison avec les sources**, où vous choisissez la valeur à retenir. Une valeur issue d’une source est enregistrée au nom de cette source, et non au vôtre.
- **Tout enregistrer** enregistre tout en une seule fois.

La même fenêtre s’ouvre depuis la ligne **Données du profil** du formulaire de l’actif, juste sous la description ; là, **Garder les modifications** les transmet au formulaire, qui les enregistre avec l’actif.

## 📜 Dernières modifications {: #latest-changes }

Le panneau **Dernières modifications**, en bas de l’onglet, est fermé au départ : cliquez sur son titre pour l’ouvrir. Il liste les dernières modifications de l’actif, les plus récentes en premier, vingt par page (les pages se trouvent dans la barre au bas du tableau) :

- **Quand** — le jour de la modification ;
- **Données** — l’élément ;
- **Avant** et **Après** — les deux valeurs, côte à côte ; un tiret lorsqu’il n’y en a pas. Pour les pays et les secteurs, uniquement ceux dont le poids a changé, les trois plus fortes variations, puis combien d’autres, et **Afficher le graphique** fait apparaître, sous la ligne, le même graphique que dans l’[historique](#data-history). Une courte note sous **Après** précise ce que les deux valeurs ne disent pas : *Première valeur lue*, *Saisie à la main*, *Corrigée à la main*, *Laissée vide volontairement*, *Retour à la valeur de …*, *Confirmé par …* (une source lit la valeur que vous aviez saisie à la main), *Données de … (avant, de …)*. Une valeur saisie à la main un autre jour que celui à partir duquel elle vaut indique aussi *Saisi à la main le …* ;
- **Qui** — la personne qui l’a saisie à la main, ou la source qui l’a fournie, avec son icône ; une valeur déjà présente avant même l’existence du profil s’affiche comme **Système**.

Les valeurs qui changent à chaque lecture (encours du fonds, capitalisation boursière, rendements brut et net, duration modifiée, intérêts courus) n’apparaissent ici que lorsqu’elles ont été saisies à la main, et avec la lecture qui les a remplacées : leurs autres étapes figurent dans leur [historique](#data-history).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-changes" alt="Le panneau Dernières modifications : le coût annuel lu par justETF, corrigé à la main, puis lu de nouveau" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Oublier** supprime une modification comme si elle n’avait jamais eu lieu : l’élément revient à la valeur qu’il avait auparavant. Utilisez-le sur une ligne (son menu) ou sur les lignes que vous sélectionnez : la barre au-dessus du tableau affiche **Oublier** avec le nombre de lignes. LibreFolio demande d’abord confirmation, car l’action est irréversible.

## 🕘 Historique des données {: #data-history }

L’icône d’horloge 🕘 ouvre la fenêtre **Historique de** pour un élément. Vous la trouvez sur une carte de chiffre clé, à côté des titres de la distribution sectorielle, de la distribution géographique et de la description ; un clic sur une ligne de détail comportant une valeur l’ouvre aussi.

- Pour un **nombre** (un pourcentage, un montant, une durée…), un graphique depuis le premier jour de l’élément : un signe ouvre chaque nouvelle valeur : un cercle pour une source, un losange pour une valeur saisie à la main, un losange vide pour une valeur d’avant le profil.
- Pour les **pays** et les **secteurs**, un graphique d’une modification, la plus récente en premier ; cliquez sur une autre ligne du tableau pour voir celle-ci. **Barres** affiche uniquement les entrées dont le poids a changé, la plus forte variation en premier : le poids avant en gris, le poids après dans la couleur de l’entrée, et la différence en points de pourcentage. Dix au départ, puis **Afficher N de plus**. **Aires** affiche tout l’historique, empilé, comme sur le tableau de bord. Une entrée a la même couleur dans les deux graphiques. La fenêtre mémorise votre choix dans ce navigateur. Une part comportant un seul pays ou secteur n’a pas de graphique.
- En dessous, le même tableau que **Dernières modifications**, avec chaque modification de cet élément, dans l’ordre de **Vrai depuis** : une correction du passé reste à son jour. On y trouve le même **Oublier**.
- Un texte n’a pas de graphique.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-history" alt="L’historique du coût annuel : une ligne avec une bande par valeur dans la couleur de son auteur, un graphique en escalier avec un cercle pour chaque valeur d’une source et un losange pour celle saisie à la main, leur légende, et chaque modification en dessous" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-history-map" alt="L’historique des pays : la ligne de ses versions avec sa légende, les barres de la modification la plus récente, le poids de chaque pays avant en gris et après dans sa couleur, avec la différence en points, et chaque modification en dessous" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Pour saisir une nouvelle valeur, fermez la fenêtre et utilisez **Modifier les données**.

---

## 🔗 Voir aussi

- 🗂️ **[Classification](../classification.md)** — La distribution sectorielle et géographique en détail
- ➕ **[Créer et modifier](../../create-edit/index.md)** — Le formulaire de l’actif, où les enrichisseurs sont choisis
- 🔌 **[Fournisseurs](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko et les autres sources
- 🕐 **[Planificateur de données de marché](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Pour les administrateurs : le jour et l’heure de la lecture hebdomadaire
