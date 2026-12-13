# 🧮 La dérive est une estimation {: #the-drift-is-an-estimate }

Quel que soit le mode, le centre du cône repose sur la croissance moyenne de la fenêtre : le bootstrap tire chaque ligne avec la même probabilité, la courbe normale fixe sa dérive à partir de la même moyenne. Cette moyenne est une estimation d'échantillon, avec sa propre erreur type.

Le cône ne contient pas cette erreur : il est la dispersion des trajectoires *étant donné* la dérive. Aussi, à côté du résultat, une ligne énonce de combien cette erreur seule déplace la médiane.

---

## 📐 Le facteur à 95 % {: #the-95-factor }

Avec $\hat{\sigma}$ l'écart-type du rendement logarithmique du portefeuille par observation sur les $n$ observations que lit la simulation — liquidité comptée à son poids, ne rapportant rien — et $H$ l'horizon en pas, le facteur à 95 % est

$$
\varphi = \exp\left(z_{0.975} \, \frac{H \, \hat{\sigma}}{\sqrt{n}}\right), \qquad z_{0.975} \approx 1.96
$$

La médiane $M$ du dernier jour reçoit l'intervalle $\big[(1 + M)/\varphi - 1,\ (1 + M)\,\varphi - 1\big]$ : *La dérive provient de … observations : cela seul situe cette médiane entre … et ….*

Lorsque $\varphi$ dépasse la dispersion du cône lui-même, $(1 + P_{95})/(1 + P_{5})$, la ligne devient un avertissement ambre : l'incertitude sur la dérive seule est alors plus large que la bande tracée par la simulation.

!!! example "Un an d'historique, un an devant soi"

    Un portefeuille bouge de $\hat{\sigma} = 1\%$ par observation ; la simulation lit $n = 252$ observations et projette $H = 252$ pas. L'exposant vaut $1.96 \times 252 \times 0.01 / \sqrt{252} \approx 0.311$, donc $\varphi \approx 1.365$.

    Avec une médiane de +8,0 %, la dérive seule la situe entre $1.08 / 1.365 - 1 \approx -20.9\%$ et $1.08 \times 1.365 - 1 \approx +47.4\%$. Quatre ans d'historique ($n = 1\,008$) divisent l'exposant par deux : $\varphi \approx 1.168$.

L'exposant croît avec $H$ et ne décroît qu'avec $\sqrt{n}$ : doubler l'horizon le double, tandis que réduire l'exposant de moitié exige quatre fois plus d'historique. C'est le [rapport entre horizon et historique](index.md#horizon-against-history), écrit sous forme de nombre.
