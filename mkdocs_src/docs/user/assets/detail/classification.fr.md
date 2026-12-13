# 🗂️ Classification

L'onglet **Profil** de la page d'un actif s'ouvre sur la distribution **sectorielle** et **géographique** de l'actif, lorsque ces données figurent dans son profil (saisies à la main ou lues par ses enrichisseurs). Viennent ensuite la description, les chiffres clés et les détails : l'ensemble de l'onglet est expliqué dans [Profil](profile/index.md). L'horloge 🕘 à côté du titre de chaque graphique, et de la description, ouvre son [historique](profile/changes.md#data-history) : chaque modification de ces données, avec son auteur.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="Panneau de classification de l'actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📊 Distribution sectorielle

Un **diagramme circulaire** présentant la ventilation par secteur d'activité (par ex. Technologie 35 %, Santé 20 %, Finance 15 %...). Il est particulièrement utile pour les ETF et les fonds diversifiés afin de comprendre l'allocation sectorielle sous-jacente.

## 🌍 Distribution géographique

### Carte mondiale

Une **carte mondiale interactive** dont les pays sont colorés selon leur poids d'allocation. Survolez un pays pour voir son pourcentage. La géographie n'est représentée que par cette carte, sans diagramme circulaire séparé ; les pays sans données ne sont pas dessinés.

---

## 🛠️ Comment l'utiliser

1. Ouvrez l'onglet **Profil**, entre **Vue d'ensemble** et **Risque et scénarios**
2. La classification se trouve en haut, avec la date de ses données (« données au … », ou « depuis … » lorsque la source n'en fournit aucune)
3. Lorsque la composition a changé au cours de la période choisie en haut de la page, sélectionnez une autre date pour voir la composition de ce jour-là. Chaque date de la source (« données au … ») n'est listée qu'une fois, avec sa dernière lecture
4. Survolez les secteurs du diagramme circulaire ou les régions de la carte pour obtenir des détails

---

## ⚙️ Configurer la classification

Les données de classification font partie du profil de l'actif et peuvent être définies de deux manières :

1. **Depuis ses sources** : les [enrichisseurs](profile/enrichers.md) de l'actif (justETF, Yahoo Finance, Borsa Italiana…) lisent les données sectorielles et géographiques et remplissent le profil. Ils les relisent chaque semaine, et **[Réaligner](profile/realign.md)** les lit immédiatement. Un actif sans enrichisseurs affiche à la place l'encadré **[Aucun enrichisseur configuré](profile/realign.md#no-enricher)**
2. **À la main** : **Modifier les données** dans l'onglet **Profil**, ou la ligne **Données du profil** du formulaire de l'actif (✏️) ouvre la fenêtre **Données du profil**, où chaque distribution dispose de son propre éditeur

---

## 🔗 Voir aussi

- 👤 **[Profil](profile/index.md)** — Tout l'onglet Profil : enrichisseurs, Actualiser, dernières modifications et historique
- ➕ **[Créer & Modifier](../create-edit/profile-data.md)** — Définir la description, les secteurs et les pays à la main
