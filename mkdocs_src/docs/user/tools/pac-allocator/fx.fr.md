# 💱 3. Change (uniquement lorsque nécessaire)

Cette étape n'apparaît que lorsque le scénario nécessite des taux de change : lorsque des liquidités ou un prix sont exprimés dans une devise autre que la devise de valorisation.

## 💱 Taux et spread

L'étape contient un taux $x$ par paire de devises concernée, chacun étant **Auto** ou **Manuel** :

- **Auto** : le dernier taux valide enregistré dans LibreFolio, lu dès que le plan en a besoin et de nouveau juste avant le calcul. Aucun fournisseur de données n'est appelé.
- **Manuel** : votre propre taux.

Elle contient également un **spread de conversion** $s$ : un pourcentage de chaque montant converti, retenu comme marge pour une variation du taux ou pour les frais de courtage. Convertir un montant $D$ au taux $x$ donne $D \cdot x\,(1 - s)$.

La valorisation, qui compare et additionne les montants dans la devise de valorisation, utilise le taux $x$ sans le spread.

!!! example "Une conversion avec un spread de 0,5 %"

    Vous convertissez 1 000,00 EUR en USD à un taux de 1,10. Sans spread, vous obtiendriez 1 100,00 USD ; avec $s = 0{,}5\,\%$, le plan compte 1 094,50 USD.

Lorsque LibreFolio n'a pas de taux pour une paire, l'étape propose **Ajouter la paire** ou **Télécharger les taux**. Chaque option ouvre la fenêtre correspondante de la page FX ; rien n'est ajouté ni téléchargé tant que vous ne confirmez pas dans cette fenêtre.

??? info "Un taux enregistré que le planificateur ne peut pas utiliser"

    Un taux enregistré égal à 0, ou infini, est ignoré au profit du taux valide précédent. Un avertissement indique la paire, le jour ignoré et le jour utilisé. Corrigez ce jour dans **Modifier les taux** de la paire : jusque-là, les résultats peuvent être légèrement approximatifs.

## ⚖️ Des taux cohérents entre eux

Aucune conversion ne peut créer de valeur. Avec des liquidités en CHF, un actif en USD et une valorisation en EUR, un CHF converti en USD, après le spread, ne peut pas valoir plus en EUR qu'un CHF :

$$
x_{\text{CHF} \to \text{USD}}\,(1 - s)\,x_{\text{USD} \to \text{EUR}}
\le x_{\text{CHF} \to \text{EUR}}
$$

Il en va de même pour toute conversion entre deux devises autres que la devise de valorisation. Sinon, le résultat est **Entrée non valide** ([Lire le résultat](result.md)).

- La cause peut être un taux **Manuel**, ou des taux **Auto** provenant de jours ou de sources différents.
- Pour corriger cela, alignez les taux ou définissez un **spread de conversion** qui couvre la différence.

??? info "Un écart minime est toléré"

    Un écart suffisamment faible pour résulter d'un enregistrement des taux avec dix décimales est toléré. La conversion utilise alors le taux obtenu via la devise de valorisation lorsque celui-ci est inférieur :

    $$
    \min\left(x_{\text{CHF} \to \text{USD}}\,(1 - s),\;
    \frac{x_{\text{CHF} \to \text{EUR}}}{x_{\text{USD} \to \text{EUR}}}\right)
    $$

    Vos taux ne sont pas modifiés : chaque conversion du plan affiche le taux de départ comme *spot* et le taux qu'elle utilise comme *effectif*.

## 🪙 L'arrondi est toujours défavorable au plan

Chaque montant comptabilisé par le plan est arrondi une seule fois, à la plus petite unité de sa devise (le cent pour EUR ou USD) :

- les montants qu'il reçoit, comme ce que produit une conversion, sont arrondis **à l'inférieur** ;
- les montants qu'il paie, comme un ordre et ses frais, sont arrondis **au supérieur**.

Ainsi, l'arrondi n'améliore jamais un plan, et diviser une conversion en conversions plus petites n'apporte aucun gain. La colonne **Arrondi** de **Soldes par courtier et devise** indique la part de chaque ligne qui provient de l'arrondi ; ≈ signale un chiffre affiché arrondi.

??? info "Non pris en charge"

    Un taux ou un spread différent par courtier, une marge de sécurité sur le taux, des frais de conversion en plus du spread et des conversions en plusieurs étapes (par exemple EUR → USD → CHF).

---

<nav class="lf-step-nav" markdown>
[← 2. Routes et cibles](routing-targets.md){ .lf-step-nav__prev }
[4. Stratégie et calcul →](strategy.md){ .lf-step-nav__next }
</nav>
