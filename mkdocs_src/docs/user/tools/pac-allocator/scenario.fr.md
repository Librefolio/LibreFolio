# 🎬 Scénario, liquidités, courtiers et actifs

## 🎬 Scénario

Vous planifiez un nouvel investissement, un « PAC pur » : le calcul part d'un
portefeuille vide, donc ce que vous détenez déjà n'est pas compté, et il répartit
les liquidités que vous choisissez entre les actifs, aussi près que possible
des poids cibles.

Ici, vous définissez la **Devise de valorisation**, dans laquelle les montants sont comparés et
synthétisés. Au départ, c'est la **Devise par défaut** de vos préférences. L'argent
reste dans sa propre devise : chaque change nécessaire apparaît dans le plan.

La date de référence est toujours aujourd'hui : le planificateur la redéfinit avant chaque
copie depuis LibreFolio et avant chaque calcul.

## 💰 Liquidités

D'où vient l'argent ? Vous pouvez combiner plusieurs sources :

- **Depuis vos courtiers** : liquidités déjà présentes sur vos courtiers dans
  LibreFolio. Vous choisissez combien en utiliser.
- **Nouveau versement** : argent nouveau que vous ajoutez, comme le versement PAC.
- **Compte externe** : un solde sur un compte non enregistré dans LibreFolio,
  par exemple à votre banque. Vous déclarez combien s'y trouve et combien en utiliser.
  Rien n'est acheté depuis un compte externe : son argent est envoyé à un courtier.

Le courtier qui reçoit un nouveau versement ou l'argent d'un compte externe est
choisi à l'étape **Courtiers**. Chaque montant reste dans sa propre devise.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-liquidity" alt="L'étape Liquidités, à côté de la liste des étapes : des liquidités provenant d'un courtier, avec le montant à utiliser sur ce qui est disponible ; un nouveau versement, avec son montant et sa devise ; et un compte externe, avec ses liquidités déclarées et le montant à utiliser">
</div>

## 🏦 Courtiers {: #brokers }
Ajoutez les courtiers où le plan peut acheter : **Choisir un courtier existant** copie l'un
des vôtres, et **Courtier manuel** en ajoute un à la main. Dans les deux cas, ce sont des
données de scénario : le courtier lui-même n'est jamais modifié. Les frais et modes d'ordre ne sont pas
enregistrés dans LibreFolio, c'est pourquoi vous les définissez ici.

Pour chaque devise dans laquelle vous achetez, définissez :

- Le mode d'ordre : **Par nombre de titres** ou **Par montant**.
- L'**Incrément** $\Delta$ : chaque ordre proposé est un multiple entier de celui-ci.
  Avec $q$ la taille d'un ordre, en unités ou en montant :

    $$
    q = k\,\Delta, \qquad k = 0, 1, 2, \dots
    $$

    Par nombre d'unités, $\Delta$ est un nombre entier : $\Delta = 1$ signifie des unités
    entières uniquement. Par montant, $\Delta$ est le plus petit montant que vous pouvez saisir, comme
    $\Delta = 0.01$, et les unités obtenues peuvent être des fractions d'unité.

- Les **Frais d’achat** : une **Partie fixe** $f$ plus un **Pourcentage** $r$ du
  montant de l'ordre $A$, marge sur le prix incluse. Le **Minimum** $f_{\min}$ et le
  **Maximum** $f_{\max}$ limitent uniquement la part en pourcentage, et un **Maximum** vide
  ne fixe aucune limite supérieure :

    $$
    \text{fee} = f + \min\big(\max(r\,A,\ f_{\min}),\ f_{\max}\big)
    $$

    Les frais sont prélevés sur chaque ordre, et aucun ordre signifie aucun frais. Ils sont payés
    depuis vos liquidités et ne sont pas investis. Par exemple, avec $r = 0.19\%$,
    $f_{\min} = 1.50$, $f_{\max} = 18$ et aucune part fixe, un ordre de $500$
    paie $1.50$, un de $2\,000$ paie $3.80$, et un de $20\,000$ paie $18$.

Chaque courtier a aussi deux réglages qui lui sont propres :

- **Liquidités utilisables** : l'argent que le plan peut utiliser pour acheter là-bas, c'est-à-dire
  les liquidités propres du courtier plus les nouveaux versements et autres comptes que vous autorisez. Tous
  sont autorisés au départ : vous pouvez exclure une source, plafonner combien en est utilisé là-bas,
  et lui donner une **Priorité** ($0$ = préféré).
- **Conversion de devise** : **Vous convertissez avant d’acheter** ou
  **Le courtier convertit à l’achat**. Les deux convertissent au taux de l'étape **Change**
  moins le spread, donc le calcul est identique dans les deux cas : seule la
  façon dont le plan montre la conversion change.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-brokers" alt="L'éditeur de courtier, en tant que données de scénario qui laissent le courtier inchangé : sous Comment vous achetez, devise par devise, le Type d'ordre Par montant, l'Incrément et les Frais d'achat avec leur minimum, pourcentage, maximum et part fixe ; Conversion de devise avec Le courtier convertit lors de l'achat sélectionné ; et Appliquer au brouillon">
</div>

Pas encore pris en charge : un régime fiscal, les pertes, et les frais de vente pour un courtier.

## 💼 Actifs

Ajoutez les actifs que le plan peut acheter, dans n'importe quel mélange :

- recherchez les actifs enregistrés dans LibreFolio ;
- ajoutez **Vos actifs** : ceux avec une position ouverte aujourd'hui chez vos courtiers,
  ajoutés en tant que lignes uniquement, sans quantités ;
- ajoutez un **Actif manuel**.

Chaque prix est soit :

- **Auto** : le dernier prix stocké dans LibreFolio, relu juste avant le
  calcul. Aucun fournisseur de données n'est appelé.
- **Manuel** : votre propre prix, utilisé tel que saisi et jamais relu.

Un prix manquant reste dans le brouillon : le calcul le réclame.

La composition par pays, secteur et type, copiée depuis l'actif ou saisie,
alimente uniquement les cartes et barres d'exposition du résultat, pas le calcul.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-assets" alt="L'étape Actifs : Rechercher un actif, Vos actifs et Actif manuel, puis un actif de LibreFolio avec un prix Auto, un autre avec un prix Manuel, et un Actif manuel avec son badge Manuel, chacun avec son prix et sa composition">
</div>
