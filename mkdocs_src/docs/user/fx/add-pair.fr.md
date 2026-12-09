# ➕ Ajouter une paire de devises

Une paire indique à LibreFolio l'origine du taux de change entre deux devises : un fournisseur de taux de banque centrale,
une chaîne de fournisseurs ou des taux que vous saisissez vous-même.

Cliquez sur **Ajouter une paire** sur la [page FX](index.md). La même fenêtre s'ouvre depuis le tableau de bord, depuis la page d'un actif et depuis l'étape Change de l'allocateur PAC.

---

## 🧭 Ajouter une paire étape par étape

### 💱 Étape 1 : Choisir les deux devises

Dans **Ajouter une nouvelle paire de devises**, choisissez la **Devise de base** et la **Devise de cotation**. Chaque liste masque les devises déjà associées à l'autre devise, de sorte qu'une paire ne puisse pas être ajoutée deux fois.

### 🛤️ Étape 2 : Choisir une route

Cliquez sur **Ajouter une route de conversion** pour voir toutes les façons dont les fournisseurs peuvent produire ce taux :

- 🔗 **Conversion directe (1 étape)** — un fournisseur publie la paire ;
- 🔀 **Conversion en chaîne** — passe par d'autres devises ; les routes sont regroupées par nombre d'étapes ; un groupe important affiche ses 200 premières routes et un bouton **Afficher plus** pour les autres. La fenêtre propose les routes les plus courtes et celles de la longueur immédiatement supérieure : avec une route directe, les chaînes de 2 étapes ; si les chaînes les plus courtes comptent 2 étapes, celles de 3 ; et ainsi de suite, jusqu'à 4 étapes. Chaque étape supplémentaire est une conversion de plus et une source de plus qui doit publier le même jour ;
- 🚫 **Non utilisable** — les fournisseurs qui ne peuvent pas atteindre cette paire.

Filtrez avec la zone de recherche (fournisseur, devise ou pays), puis cliquez sur une route pour l'ajouter.

<div class="lf-screenshot-carousel" data-carousel="carousel-fx-routes" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="fx" data-name="add-pair-routes" data-title="🔗 Routes directes" alt="Ajouter une paire — Routes directes">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="fx" data-name="add-pair-chain" data-title="🔀 Routes en chaîne (multi-sauts)" alt="Ajouter une paire — Routes en chaîne">
</div>

??? tip "🛟 Routes de secours — lorsque vous en ajoutez plusieurs"

    LibreFolio utilise d'abord la route **#1** et essaie la route **#2** si elle échoue pendant une synchronisation, et ainsi de suite. Faites glisser
    les routes pour les réordonner ; 🗑️ en supprime une, et ⚠️ affiche une note de son fournisseur.

??? note "🔀 Créer aussi les paires intermédiaires — lorsque vous choisissez une route en chaîne"

    Cochez **Créer aussi les paires intermédiaires** pour enregistrer chaque étape comme une paire à part entière. Vous pouvez ensuite
    synchroniser chaque étape séparément et convertir aussi vers la devise intermédiaire : une chaîne ne stocke que
    le taux de sa propre paire.

??? note "✏️ Aucune route — taux manuels uniquement"

    Vous pouvez enregistrer sans route, puis saisir vous-même les taux dans l'[Éditeur de données](detail/data-editor.md) de la paire.

### 💾 Étape 3 : Enregistrer

Cliquez sur **Enregistrer la configuration** ; la fenêtre se ferme immédiatement.

- **Avec un fournisseur**, LibreFolio télécharge **tout l'historique** de la paire jusqu'à aujourd'hui, quelle que soit
  la période affichée par la page, paires intermédiaires comprises. Un message indique le résultat, en vert uniquement
  si tout a fonctionné.
- **Sans fournisseur**, un message confirme que la paire a été créée.

Cliquez sur le nom de la paire dans le message pour ouvrir sa page.

---

## 🛤️ Routes directes et en chaîne

Une **route directe** utilise un seul fournisseur qui publie les deux devises, comme l'ECB pour
EUR 🇪🇺 / USD 🇺🇸. Lorsqu'aucun fournisseur ne publie la paire, une **route en chaîne** multiplie les taux de
ses étapes. Une paire X / Y, par exemple, peut passer par X → EUR → Y, chaque étape étant fournie par un fournisseur qui publie la paire correspondante :

$$
r_{X\to Y} = r_{X\to\text{EUR}} \times r_{\text{EUR}\to Y}
$$

- Une chaîne n'a un taux que les jours où **chaque étape** en a un.
- Si une étape échoue pendant une synchronisation, toute la chaîne échoue : les chaînes plus courtes sont plus fiables.
- Le taux d'une chaîne peut différer légèrement d'une cotation directe du marché.

---

## 🔗 Voir aussi

- 🔄 **[Synchronisation](sync.md)** — Télécharger à nouveau les taux plus tard
- 🔌 **[Configuration du fournisseur](detail/provider.md)** — Modifier les routes d'une paire après sa création
- 🧑‍💻 Pour les développeurs : **[Configuration et routage FX](../../developer/backend/fx/configuration/index.md)** et **[Algorithme de chaîne FX](../../developer/frontend/fx-chain-algorithm.md)**
