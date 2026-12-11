# 🧮 La dérive est une estimation {: #the-drift-is-an-estimate }

Quel que soit le mode, le centre du cône repose sur la croissance moyenne de la fenêtre — le bootstrap tire chaque ligne avec la même probabilité, la courbe normale fixe sa dérive à partir de la même moyenne — et cette moyenne est une estimation d'échantillon, avec sa propre erreur type. Le cône ne contient pas cette erreur : il est la dispersion des trajectoires *étant donné* la dérive. Aussi, à côté du résultat, une ligne énonce de combien cette erreur seule déplace la médiane.

Avec $\hat{\sigma}$ l'écart-type du rendement logarithmique du portefeuille par observation sur les $n$ observations que lit la simulation — liquidité comptée à son poids, ne rapportant rien — et $H$ l'horizon en pas, le facteur à 95 % est

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

et la médiane $M$ du dernier jour reçoit l'intervalle $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$ : *La dérive provient de … observations : cela seul situe cette médiane entre … et ….* Lorsque $\varphi$ dépasse la dispersion du cône lui-même, $(1 + P_{95})/(1 + P_{5})$, la ligne devient un avertissement ambre : l'incertitude sur la dérive seule est alors plus large que la bande tracée par la simulation.

L'exposant croît avec $H$ et ne décroît qu'avec $\sqrt{n}$ : doubler l'horizon le double, tandis que réduire l'exposant de moitié exige quatre fois plus d'historique. C'est le [rapport entre horizon et historique](index.md#why-beta), écrit sous forme de nombre.
