# 📐 Mesures

Le panneau Mesures vous indique comment le taux a évolué entre deux points du graphique : la variation, la variation en % et le taux annuel.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-measures" alt="Panneau des mesures FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🖱️ Effectuez une mesure

### 📏 Étape 1 : Activez le mode mesure

Cliquez sur 📏 (**Ajouter une mesure**) en haut à droite du graphique. Le panneau **Mesures** sous le graphique s’ouvre et affiche **Actif — cliquez sur le graphique** ; au-dessus du graphique, le pointeur devient un réticule.

### 📍 Étape 2 : Cliquez sur le point de départ

Une indication affiche la date et le taux que vous avez choisis ; une ligne en pointillés suit le pointeur. Une mesure nécessite deux jours différents : lorsque le pointeur revient sur le jour de départ, la ligne disparaît et le pointeur affiche le signe *interdit* (🚫), et un second clic à cet endroit n’a aucun effet.

### 🏁 Étape 3 : Cliquez sur le point d’arrivée

Cliquez sur un point d’un autre jour. La mesure est ajoutée et le mode mesure se désactive. Les deux dates sont automatiquement remises dans l’ordre.

??? tip "➕ Toute la période en un clic — pratique sur un téléphone"

    **+ Ajouter une mesure** sur la barre **Mesures** (sur téléphone, seulement **+**) mesure la période sélectionnée depuis son premier taux jusqu’à son dernier, sans cliquer sur le graphique.

---

## 📊 Lire une mesure

Chaque mesure est une carte affichant ses dates, la variation en % et le nombre de jours calendaires ; vous pouvez également définir la couleur et le style de sa ligne. Développez-la pour modifier les dates, là encore deux jours différents, et pour voir **Début**, **Fin**, **Δ Abs**, **Δ %** et **Δ %/an** pour la paire et pour chaque courbe superposée sur le même axe.

**Δ %/an** est le taux annuel (CAGR), où $d$ est le nombre de jours calendaires entre les deux dates :

$$
\Delta\%_{yr} = \left(\frac{P_{end}}{P_{start}}\right)^{365/d} - 1
$$

Ce taux s’affiche à partir de 30 jours : une période plus courte affiche `—`, comme partout dans LibreFolio. Une ligne qui commence à 0 affiche `—` pour **Δ %** et **Δ %/an**, et une courbe superposée dont la valeur change de signe entre les deux dates affiche également `—` pour **Δ %/an**.

Voir [Rendements et taux de croissance — Théorie financière](../../../financial-theory/fundamentals/returns.md) pour les rendements logarithmiques et la capitalisation.

---

## 🔁 Plusieurs mesures

Chaque nouvelle mesure est ajoutée à côté des autres, dans sa propre couleur ; 🗑️ en supprime une. Elles restent jusqu’à ce que vous quittiez la page.

---

## 💡 Astuces

- 🔍 **Zoomez** avant de cliquer, pour viser les points exacts.
- 📰 Comparez l’évolution **avant et après un événement**, comme une annonce de banque centrale.
- ⚠️ **Δ %/an** attend 30 jours car la capitalisation amplifie les variations courtes : 1 % en 7 jours équivaudrait à environ 68 % par an.
