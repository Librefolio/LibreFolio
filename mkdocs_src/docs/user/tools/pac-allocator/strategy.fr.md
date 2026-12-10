# 🧠 Stratégie et calcul

## 🧠 Stratégie

La stratégie est **Proportionnelle** : uniquement des achats, elle ne vend rien.

Parmi tous les plans d'achat qui respectent vos paramètres, elle choisit le meilleur avec une
cascade de critères, chacun ne décidant qu'entre les plans encore à égalité sur les précédents :

1. **Proximité des cibles (distance L2)** : la plus petite distance

    $$
    D = \sum_i \big(V_i - w_i\,R\big)^2
    $$

    où $V_i$ est la valeur de l'actif $i$ après le plan, $w_i$ son poids cible,
    et $R$ la **Base des cibles** : les liquidités que vous avez choisies et qui peuvent atteindre
    un courtier où elles peuvent acheter (dans un PAC, rien n'est déjà investi). Donc
    $w_i\,R$ est la valeur idéale de l'actif $i$. Les valeurs sont dans la devise de
    valorisation, au prix de cotation, sans frais ni marge sur le prix. Le carré fait que les
    grands écarts pèsent davantage, et $D$ est mesuré en argent au carré, par exemple EUR².

2. **Liquidités non investies** : le moins d'argent possible laissé en dehors des actifs,
    $R - \sum_i V_i$.

3. **Priorité des courtiers et des sources** : la plus petite somme des numéros de
    **Priorité** des ordres et des sources de liquidités que le plan utilise.

4. **Coûts explicites (frais, spread, marge)** : le total le plus faible des frais,
    du spread de conversion et de la marge sur le prix, dans la devise de valorisation.

5. **Nombre d’ordres** : le moins d'ordres.

Un ordre fixe d'actifs et de courtiers départage toute égalité finale, donc une recherche qui
se termine donne toujours le même plan pour les mêmes données ; une recherche arrêtée par une
limite de temps ou de nœuds peut donner un plan différent sur une machine plus lente ou plus chargée.

## ✅ Récapitulatif {: #review }
Une dernière vérification avant le calcul. Elle liste la copie complète qui sera
envoyée (le backend reçoit cette copie, et uniquement celle-ci), signale les champs restant
à compléter, et propose **Calculer le plan**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-review" alt="L'étape Récapitulatif : le résumé de chaque étape, avec l'étape Cibles signalée ; le champ restant à compléter avant le calcul, avec un lien vers son étape ; Données de calcul repliées ; et Calculer le plan, désactivé jusqu'à ce que ce champ soit complété">
</div>

## ⏳ Pendant le calcul {: #while-it-calculates }
Pendant que la requête est active, le planificateur affiche **Calcul en cours** et
la configuration est verrouillée. **Arrêter l’attente** arrête seulement l'attente : le serveur
peut terminer malgré tout, et cette réponse est ignorée.

Si vous modifiez le brouillon après un résultat, une bannière **Résultat non à jour**
apparaît : les valeurs précédentes peuvent encore être consultées, mais elles ne décrivent
plus le brouillon actuel. Depuis la bannière, **Retour à Récapitulatif** revient à
la dernière étape, et **Abandonner le résultat précédent** supprime l'ancien résultat et vous y amène aussi.
