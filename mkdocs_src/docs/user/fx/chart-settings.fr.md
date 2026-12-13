# ⚙️ Paramètres du graphique

La fenêtre **Paramètres du graphique** modifie l'apparence des graphiques et les superpositions qu'ils dessinent. Elle sert à la fois à la [liste FX](index.md) et à la [liste des actifs](../assets/index.md), et chaque liste conserve ses propres paramètres : modifier les graphiques FX ne touche jamais aux graphiques des actifs.

---

## 🔓 Ouvrir les paramètres du graphique

- 🌐 **Pour tous les graphiques** — cliquez sur **Paramètres** (⚙️) dans la barre d'outils de la liste. La fenêtre s'intitule **Paramètres du graphique**. Son application remplace les paramètres personnalisés de chaque graphique de la liste, pages de détail incluses, et la fenêtre vous en avertit.
- 🎯 **Pour un seul graphique** — cliquez sur ⚙️ sur une carte. La fenêtre s'intitule **Paramètres du graphique (locaux)**, et ses paramètres ne s'appliquent qu'à ce graphique.

!!! note "Les pages de détail utilisent des panneaux intégrés"

    Sur une [page de détail d'une paire](detail/index.md) (et sur une page de détail d'un actif), ⚙️ sur le graphique ouvre
    les mêmes paramètres d'apparence dans un panneau, et le panneau **Signaux** au-dessus du graphique contient les
    superpositions. Ce sont les mêmes paramètres que les paramètres locaux de la carte.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="chart-settings" alt="Fenêtre modale des paramètres du graphique" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 👀 Aperçu avant d'appliquer

La fenêtre affiche un graphique d'aperçu avec un sélecteur de vue. Il s'agit de la vue enregistrée du graphique, et **Appliquer** l'enregistre : **Abs**, **%** ou **Rendement glissant**. C'est le même graphique que sur les pages de détail d'une [paire](detail/index.md) et d'un [actif](../assets/detail/chart.md), simplement plus haut que le graphique d'une carte : une courbe (sans chandeliers), sans la barre d'outils, les marqueurs d'événements ni l'outil de mesure, et vous pouvez zoomer avec la molette de la souris comme sur la page de détail. Il se dessine avec l'apparence et les plages d'axes que vous êtes en train de modifier, et un signal de comparaison affiche l'icône et le type de son actif dans l'infobulle. Vos graphiques ne changent que lorsque vous cliquez sur **Appliquer** ; **Annuler** demande confirmation avant d'abandonner vos modifications.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="chart-settings" alt="Fenêtre modale des paramètres du graphique avec l'aperçu en direct">
</div>

- 🌐 **Pour tous les graphiques**, l'aperçu dessine une courbe de démonstration. Le serveur calcule les indicateurs dessus, pour qu'ils aient exactement l'aspect qu'ils auront sur vos graphiques réels.
- 🎯 **Pour un seul graphique**, l'aperçu utilise les données réelles de ce graphique. Les indicateurs restent basés sur les derniers paramètres appliqués jusqu'à ce que vous cliquiez sur **Appliquer**, et un bandeau vous le rappelle.

Un signal a le même aspect dans l'aperçu que sur la carte : ce que vous voyez ici est donc ce que la carte dessinera après **Appliquer**.

### 🔁 Vue Rendement glissant {: #rolling-return-view }

Sur **Rendement glissant**, l'aperçu dessine le rendement glissant du taux ou de l'actif, avec les rendements glissants de ses comparaisons. Pour un seul graphique, il utilise les données réelles de la carte et, sur un graphique FX, les paires FX qui y sont comparées ; pour tous les graphiques, il dessine une courbe de démonstration. Deux contrôles supplémentaires permettent de choisir la fenêtre glissante : **1 sem.**, **1 mois**, **3 mois**, **1 an** ou une durée personnalisée. Tant que vous n'en choisissez aucun, la fenêtre glissante est automatique : le préréglage le plus long compatible avec la période affichée dans la liste, ou **1 sem.** si aucun ne l'est. La liste Signaux n'affiche que les comparaisons que cette vue dessine, avec une autre paire FX sur un graphique FX et avec un autre actif sur un graphique d'actif ; les indicateurs techniques et les indices de référence restent enregistrés mais sont masqués jusqu'à ce que vous remettiez l'aperçu en **Abs** ou en **%**.

---

## 🎨 Apparence

| Paramètre | Effet | Par défaut |
|---------|--------------|---------|
| **Couleurs de la ligne de base** | Vert au-dessus, rouge en dessous du début de la période, avec une ligne de base en pointillés. S'applique aux cartes des listes, aux pages de détail et à l'aperçu | Activé |
| **Remplissage de l'aire** | Dégradé sous la courbe | Activé |
| **Lignes de grille** | Grille horizontale en pointillés | Activé |
| **Dégradé des valeurs obsolètes** | Estompe les jours sans nouvelle valeur, qui répètent une valeur antérieure | Activé |
| **Forme de la ligne** | Comment le graphique relie ses points : **Segments**, **Marches** ou **Courbe lissée**. Cette ligne se trouve dans le panneau d'apparence intégré des pages de détail, pour ce graphique uniquement ; la forme de chaque graphique est une préférence de vos paramètres utilisateur | **Segments** |

### 📏 Plages des axes

**Échelle de l'axe Y** comporte une ligne pour chaque axe du graphique : l'axe principal (le taux, ou le pourcentage en vue %) et une ligne pour chaque échelle d'indicateur, comme l'**axe RSI**. Les indicateurs qui partagent une échelle partagent une ligne.

- **Auto** ajuste les données sur cet axe. **Par défaut** sur l'axe principal dans la vue **Abs**.
- **Inclure 0** ajuste les données et affiche aussi zéro. **Par défaut** sur l'axe principal dans la vue **%**.
- **Personnalisé** utilise les valeurs **Min** et **Max** que vous saisissez.

Les vues **Abs** et **%** conservent des plages distinctes : basculez l'aperçu en **%** pour définir celle du pourcentage.

---

## 📈 Signaux superposés

Ajoutez des superpositions à partir de trois menus déroulants, les mêmes que dans le [panneau Signaux](detail/signals.md) de la page de détail :

- 🧮 **Indicateurs techniques** — 10 indicateurs fonctionnent sur les taux FX (les graphiques d'actifs en proposent davantage), regroupés par famille avec une zone de recherche. Les calculs sont décrits dans
  [Indicateurs techniques — Théorie financière](../../financial-theory/technical-analysis/indicators/index.md).
- ↔️ **Comparaison de données** — une autre paire FX ou un actif sur le même graphique. Sur une carte FX, la courbe d'un actif est son prix dans la devise propre de l'actif, sans conversion, exactement comme la dessine la [page de détail d'une paire](detail/index.md) : lisez-la en vue **%**, où elle part de sa propre première valeur comme le taux. En **Abs**, elle se place sur l'axe du taux. La liste charge une seule fois les cours quotidiens des actifs comparés pour toutes les cartes, et ne demande rien quand aucune carte ne compare d'actif. Dans la fenêtre ouverte pour **tous les graphiques**, une comparaison avec un actif n'est pas dessinée, car la courbe de démonstration n'a pas d'actif réel avec lequel la comparer (comme dans la [liste des actifs](../assets/index.md)).
  Un actif se choisit dans le même panneau que celui de la comparaison de risque : une zone de recherche, des filtres **Type** et **Devise**, chaque ligne affichant l'icône, le nom, le type et la devise de l'actif, les indices de référence étant listés en premier ; un clic suffit pour choisir et fermer le panneau. L'actif du graphique lui-même est grisé, et celui qu'une autre comparaison utilise déjà porte une marque d'avertissement mais peut tout de même être choisi.
- 📐 **Benchmarks synthétiques** — des courbes de référence construites à partir de paramètres seuls, sans données de marché :
  [Linéaire](../../financial-theory/technical-analysis/synthetic-benchmarks/linear.md),
  [Composé](../../financial-theory/technical-analysis/synthetic-benchmarks/compound.md) et
  [Sinusoïdale](../../financial-theory/technical-analysis/synthetic-benchmarks/sine-wave.md).

Chaque signal devient une carte avec ses paramètres, un lien 📖 vers sa page de théorie et, une fois calculé, une icône de diagnostics.

---

## 💾 Où sont enregistrés les paramètres

- Les paramètres du graphique sont enregistrés dans **ce navigateur**, pour votre utilisateur, séparément pour les listes FX et d'actifs. Les paramètres propres à un graphique se superposent à ceux de sa liste.
- Ils ne sont pas stockés sur le serveur : un autre navigateur ou appareil part des valeurs par défaut, et effacer les données de navigation de ce site les réinitialise. L'exception est la **Forme de la ligne** de chaque graphique : c'est une préférence utilisateur conservée par le serveur, avec la valeur par défaut de l'administrateur, qui vous suit donc dans les autres navigateurs. Seule la forme propre à un graphique reste dans ce navigateur.
- La période sélectionnée n'est pas un paramètre du graphique : les pages d'un même onglet de navigateur la partagent.
