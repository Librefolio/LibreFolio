# 💱 Change (uniquement si nécessaire)

Cette étape n'apparaît que lorsque le scénario nécessite des taux de change. Elle contient un
taux $x$ par paire de devises en jeu, chacun **Auto** ou **Manuel** :

- **Auto** : le dernier taux valide stocké dans LibreFolio, lu à l'ouverture de l'étape et
  à nouveau juste avant le calcul. Aucun fournisseur de données n'est appelé. Un taux
  stocké que le planificateur ne peut pas utiliser (0 ou infini, qu'une version
  précédente pouvait enregistrer) est ignoré au profit du précédent taux valide, avec
  un avertissement qui nomme la paire, le jour ignoré et le jour utilisé : corrigez ce
  jour dans **Modifier les taux** de la paire ; d'ici là, les résultats peuvent être
  légèrement approximatifs.
- **Manuel** : votre propre taux.

Elle contient aussi un **Spread de conversion** $s$ : un pourcentage de chaque montant converti,
conservé comme marge pour une variation du taux officiel ou pour les frais du courtier. Convertir un
montant $D$ au taux $x$ (unités reçues pour chaque unité convertie) donne

$$
D \cdot x\,(1 - s)
$$

au lieu de $D \cdot x$. La valorisation, qui compare et additionne les montants dans la
devise de valorisation, utilise le taux officiel $x$ sans spread ; les conversions utilisent
le taux avec le spread, $x\,(1 - s)$.

Les taux doivent également être cohérents entre eux, afin qu'aucune conversion ne crée
de valeur : avec des liquidités en CHF, un actif en USD et une valorisation en EUR, par exemple,
un CHF converti en USD après le spread ne peut pas valoir plus en EUR qu'un CHF,

$$
x_{\text{CHF} \to \text{USD}}\,(1 - s)\,x_{\text{USD} \to \text{EUR}}
\le x_{\text{CHF} \to \text{EUR}}
$$

et il en va de même pour chaque conversion dont le plan peut avoir besoin entre deux
devises autres que la devise de valorisation. Sinon, le calcul ne démarre pas et le résultat est
**Entrée non valide** (voir [Lire le résultat](result.md)) : la cause peut être un taux **Manuel**
ou des taux **Auto** provenant de jours ou de sources différents, donc alignez les taux ou définissez un
**Spread de conversion** qui couvre la différence. Seul un écart suffisamment petit pour
provenir du stockage des taux avec dix décimales est toléré : la conversion utilise alors le taux via
la devise de valorisation lorsqu'il est plus faible,

$$
\min\left(x_{\text{CHF} \to \text{USD}}\,(1 - s),\;
\frac{x_{\text{CHF} \to \text{EUR}}}{x_{\text{USD} \to \text{EUR}}}\right)
$$

donc il ne crée toujours pas de valeur. Lorsque les taux concordent, ce taux est le
$x\,(1 - s)$ habituel. Vos taux ne sont pas modifiés : chaque conversion du plan montre
le taux dont elle part comme *spot* et le taux qu'elle utilise comme *effectif*.

Chaque montant que le plan comptabilise est arrondi une fois, sur sa valeur finale exacte,
à la plus petite unité de sa devise (le centime pour EUR ou USD), et toujours en défaveur du
plan : les montants qu'il reçoit (ce qu'une conversion délivre) sont arrondis à l'inférieur,
les montants qu'il paie (le coût d'un ordre et ses frais) sont arrondis au supérieur. Ainsi,
l'arrondi n'améliore jamais un plan, découper une conversion en plus petites n'apporte rien,
et la part d'arrondi de **Non investi** n'est jamais négative. La colonne **Arrondi** de
**Soldes par courtier et devise** montre combien de chaque ligne provient de l'arrondi :
≈ marque un chiffre affiché arrondi, comme lorsque la différence exacte n'a pas de forme
décimale finie (par exemple après une conversion USD → EUR à $1/1.085$), et une différence
inférieure à la plus petite unité conserve les chiffres dont elle a besoin, comme ≈ −0,0022
plutôt que ≈ −0,00.

Lorsque LibreFolio n'a pas de taux pour une paire, l'étape propose **Ajouter la paire** ou
**Télécharger les taux** : chacun ouvre la fenêtre correspondante de la page Change, et rien
n'est ajouté ou téléchargé tant que vous ne confirmez pas là-bas.

Pas encore pris en charge : un taux de change ou un spread différent par courtier, une
marge de sécurité sur le taux, des frais de conversion en plus du spread, et des conversions
en plus d'une étape (par exemple EUR → USD → CHF).
