# ⏱️ Effet timing

## 💡 Qu'est-ce que c'est ?

L'**effet timing** mesure dans quelle mesure le moment et la taille de vos dépôts et retraits (flux de trésorerie) ont influencé votre rendement personnel en tant qu'investisseur par rapport au rendement de la stratégie sous-jacente, en neutralisant l'effet des flux de trésorerie externes.

Il est calculé comme la différence entre votre rendement cumulé pondéré par le capital et votre rendement cumulé pondéré par le temps :

$$
\text{Effet timing} = \text{MWRR}_{\text{cumulé}} - \text{TWRR}_{\text{cumulé}}
$$

Il est exprimé en **points de pourcentage (pp)**.

---

## 🧮 Comment interpréter l'effet timing

En comparant le [MWRR cumulé](mwrr.md#cumulative-mwrr) (qui inclut le moment des flux de trésorerie) avec le [TWRR cumulé](twrr.md) (qui neutralise le moment des flux de trésorerie), l'effet timing met en évidence la différence entre le rendement personnel de l'investisseur et le rendement de la stratégie, attribuable au moment et à la taille des flux de trésorerie :

- **Effet timing positif ($> 0$ pp) :** Vos flux de trésorerie se sont produits à des moments favorables (par exemple, acheter des actifs à prix réduit pendant une baisse du marché). Votre rendement personnel (MWRR) est supérieur au rendement de la stratégie pure (TWRR).
- **Effet timing négatif ($< 0$ pp) :** Vos flux de trésorerie se sont produits à des moments défavorables (par exemple, déposer des sommes importantes au sommet du marché juste avant une correction). Votre rendement personnel (MWRR) est inférieur au rendement de la stratégie pure (TWRR).
- **Effet timing quasi nul ($\approx 0$ pp) :** Vos flux de trésorerie ont eu peu ou pas d'impact sur la performance (par exemple, si vous avez effectué de très petits dépôts ou si le marché est resté stable pendant vos transactions).

Les deux mesures utilisent le même flux de NAV du moteur de portefeuille et le même modèle de flux de capital de référence. Les ajustements de capital en nature affectent donc de manière cohérente les bornes du MWRR et du TWRR.

---

## 🔢 Exemples numériques

### 📈 Exemple 1 : Effet timing positif (entrées favorables)
* **TWRR cumulé (performance de la stratégie) :** $+20\%$
* **MWRR cumulé (performance de l'investisseur) :** $+28\%$

$$
\text{Effet timing} = 28\% - 20\% = +8\text{ pp}
$$

* **Interprétation :** La stratégie d'actifs sous-jacente a généré un rendement de $+20\%$. Toutefois, comme vous avez ajouté une quantité significative de capital au portefeuille avant la flambée du marché, votre rendement personnel pondéré par le capital est passé à $+28\%$. Le moment et la taille de vos entrées ont apporté **$+8$ points de pourcentage** de performance supplémentaire.

### 📉 Exemple 2 : Effet timing négatif (entrées défavorables)
* **TWRR cumulé (performance de la stratégie) :** $+20\%$
* **MWRR cumulé (performance de l'investisseur) :** $+12\%$

$$
\text{Effet timing} = 12\% - 20\% = -8\text{ pp}
$$

* **Interprétation :** La stratégie d'actifs sous-jacente a généré un rendement de $+20\%$. Toutefois, vous avez ajouté un capital important près du sommet du marché juste avant une baisse. Cela a concentré une plus grande partie de votre capital pendant une période de faible performance, faisant chuter votre rendement personnel pondéré par le capital à $+12\%$. Le moment de vos flux de trésorerie a réduit votre rendement de **$-8$ points de pourcentage**.

---

## ⚖️ Ce qu'il capture vs ce qu'il ne capture pas

### 🎯 Ce qu'il capture
- **Impact du moment des dépôts/retraits :** Que vous ayez ajouté des liquidités pendant les creux de marché (en achetant bas) ou les sommets (en achetant haut).
- **Impact de la taille des flux :** Les flux de trésorerie plus importants ont une pondération plus forte et un impact plus important sur le MWRR, ce que reflète l'effet timing.
- **L'« écart investisseur » :** la distance entre le rendement de la stratégie et le rendement réellement obtenu par l'investisseur, due au moment et à la taille des flux de trésorerie.

### 🚫 Ce qu'il ne capture pas
- **Profit monétaire absolu :** Un effet timing positif de $+5$ pp peut exister même si le portefeuille est en perte nette (par exemple, le TWRR est de $-20\%$ et le MWRR de $-15\%$). Utilisez le [P&L période](period-pnl/index.md) pour évaluer les gains monétaires.
- **Risque et volatilité :** Il n'indique pas le profil de risque ou la volatilité des actifs.
- **Impact désagrégé des impôts et des coûts :** l'effet timing ne détaille pas les impôts et les coûts ; les éventuels coûts et impôts peuvent être présentés séparément dans le P&L période.
- **Qualité intrinsèque des actifs :** Un effet timing élevé peut se produire sur un actif médiocre si vous achetez juste avant un rebond temporaire. Vérifiez toujours le [TWRR](twrr.md) pour juger de la qualité de l'actif.

---

## 🖥️ Intégration UI et utilisation du tableau de bord
LibreFolio affiche l'effet timing sur la carte **Rendements** du tableau de bord. Cette carte regroupe les indicateurs clés de votre performance d'investissement :

- **Effet timing :** Différence entre le MWRR cumulé et le TWRR cumulé, montrant comment vos flux de trésorerie ont affecté vos rendements.
- **ROI simple :** rendement en pourcentage intuitif pour la période. Il est utile pour une vérification rapide de la performance, mais ne tient pas compte du moment des flux de trésorerie avec la même précision que le MWRR.
- **TWRR cumulé :** Rendement de la stratégie sous-jacente, neutralisant l'impact des flux de trésorerie.
- **MWRR cumulé :** Rendement de votre capital réel, tenant compte des flux de trésorerie.
- **MWRR annualisé :** Le taux de croissance composé annualisé de votre capital.

!!! note "Aide de l'infobulle"

    Si positif, les dépôts et retraits se sont produits à des moments favorables et ont amélioré votre rendement par rapport à la stratégie pure. Si négatif, ils se sont produits à des moments défavorables.

---

## 🔗 Mesures de performance connexes

- **[ROI simple](roi.md) :** Mesure le gain ou la perte en pourcentage absolu par rapport au capital investi.
- **[TWRR](twrr.md) :** Mesure le rendement de la stratégie ou des actifs sous-jacents, en ignorant le moment des flux de trésorerie de l'investisseur.
- **[MWRR](mwrr.md) :** Mesure le rendement du capital de l'investisseur, en tenant compte à la fois de la performance des actifs et du moment des flux de trésorerie.
- **[P&L période](period-pnl/index.md) :** Mesure le profit ou la perte en montant absolu en monnaie fiduciaire généré(e) par le portefeuille dans la fenêtre temporelle sélectionnée.
- **[Vue d'ensemble des mesures de performance](../index.md) :** toutes les mesures de performance en un coup d'œil.
