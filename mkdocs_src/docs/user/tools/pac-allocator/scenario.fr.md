# 🎬 1. Scénario, trésorerie, courtiers et actifs

Les quatre premières étapes du planificateur indiquent de quel argent vous disposez, où vous pouvez acheter et quoi acheter.

## 🎬 Scénario

Définissez la **Devise de valorisation** : la devise dans laquelle les montants sont comparés et additionnés. Elle correspond au départ à la **Devise par défaut** de vos préférences.

- L'argent reste dans sa propre devise : chaque change de devises dont le plan a besoin apparaît dans le plan.
- La date de référence est toujours aujourd'hui. Le planificateur la réinitialise avant chaque copie depuis LibreFolio et avant chaque calcul.

## 💰 Trésorerie

Choisissez l'origine de l'argent. Vous pouvez combiner plusieurs sources :

- **Depuis vos courtiers** : les liquidités déjà présentes sur vos courtiers dans LibreFolio. Vous choisissez la part à utiliser.
- **Nouveau versement** : de l'argent nouveau que vous ajoutez, comme le versement du PAC.
- **Compte externe** : un solde sur un compte non enregistré dans LibreFolio, par exemple à votre banque. Vous déclarez le montant présent et celui à utiliser.

Rien n'est acheté depuis un compte externe ni au moyen d'un nouveau versement : leur argent va à un courtier, que vous choisissez à l'étape **Courtiers**. Chaque montant reste dans sa propre devise.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-liquidity" alt="L'étape Trésorerie, à côté de la liste des étapes : des liquidités provenant d'un courtier, avec le montant à utiliser parmi celles disponibles ; un nouveau versement, avec son montant et sa devise ; et un compte externe, avec ses liquidités déclarées et le montant à utiliser">
</div>

## 🏦 Courtiers {: #brokers }
Ajoutez les courtiers où le plan peut acheter :

- **Choisir un courtier existant** copie l'un des vôtres, avec les modes d'ordre, les frais et la conversion de devise qui y sont enregistrés.
  **Restaurer les valeurs copiées** rétablit ce qui a été copié.
- **Courtier manuel** en ajoute un à la main.

Dans les deux cas, le courtier est une donnée du scénario : le modifier ici laisse votre courtier inchangé.

### 🛒 Comment vous achetez, devise par devise

- **Type d'ordre** : **Par nombre de titres** ou **Par montant**.
- **Incrément** $\Delta$ : chaque ordre est un multiple entier de celui-ci, $q = k\,\Delta$ avec $k = 0, 1, 2, \dots$. Par
  nombre d'unités, $\Delta = 1$ signifie des unités entières uniquement. Par montant, $\Delta$ est le plus petit montant que vous pouvez saisir,
  par exemple $0.01$, et les unités obtenues peuvent être fractionnaires.
- **Frais d'achat** : une **Partie fixe** $f$ plus un **Pourcentage** $r$ du montant de l'ordre $A$, marge sur le prix incluse.
  Le **Minimum** $f_{\min}$ et le **Maximum** $f_{\max}$ limitent uniquement la partie en pourcentage ; un **Maximum**
  vide n'impose aucune limite.

$$
\text{frais} = f + \min\big(\max(r\,A,\ f_{\min}),\ f_{\max}\big)
$$

Les frais sont prélevés sur vos liquidités, à chaque ordre ; pas d'ordre, pas de frais.

!!! example "Des frais avec un minimum et un maximum"

    Avec $r = 0.19\%$, $f_{\min} = 1.50$, $f_{\max} = 18$ et aucune partie fixe : un ordre de 500 paie 1,50, un de
    2 000 paie 3,80, un de 20 000 paie 18.

### 💶 Liquidités et conversion

- **Liquidités utilisables** : l'argent que le plan peut utiliser pour y acheter. Au départ, ce sont les liquidités propres du courtier
  auxquelles s'ajoutent chaque nouveau versement et chaque compte externe. Vous pouvez exclure une source, la plafonner et lui attribuer une **Priorité** ($0$ =
  préférée).
- **Conversion de devise** : **Vous convertissez avant d'acheter** ou **Le courtier convertit quand vous achetez**. Toutes deux utilisent le taux de change
  de l'étape **Change** diminué du spread de conversion, donc les chiffres du plan sont les mêmes : seule la façon dont le plan affiche la conversion
  change.

### 💾 Enregistrer sur votre courtier

Sur un courtier copié, **Enregistrer dans le courtier** réécrit dans votre courtier de LibreFolio le mode d'ordre, l'**Incrément**, les
**Frais d'achat** et la **Conversion de devise** pour les devises du scénario.

1. Cliquez sur **Enregistrer dans le courtier** : le planificateur liste ce qui changerait, devise par devise.
2. Cliquez sur **Confirmer** pour l'écrire.

Les autres devises du courtier et son régime fiscal restent inchangés. Des frais de vente configurés pour être identiques aux frais d'achat
suivent les nouveaux frais d'achat.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-brokers" alt="L'éditeur de courtier, en tant que données de scénario qui laissent le courtier inchangé : sous Comment vous achetez, devise par devise, le Type d'ordre Par montant, l'Incrément et les Frais d'achat avec leur minimum, leur pourcentage, leur maximum et leur partie fixe ; Conversion de devise avec l'option « Le courtier convertit lors de l'achat » sélectionnée ; Enregistrer sur le courtier et Appliquer au brouillon">
</div>

??? info "Non pris en charge : régime fiscal, pertes et frais de vente"

    Le régime fiscal, les pertes et les frais de vente d'un courtier concernent les ventes, tandis que le PAC ne fait qu'acheter.

## 💼 Actifs

Ajoutez les actifs que le plan peut acheter, dans n'importe quelle combinaison :

- rechercher les actifs enregistrés dans LibreFolio ;
- **Vos actifs** : ceux qui ont une position ouverte aujourd'hui sur vos courtiers, ajoutés uniquement sous forme de lignes, sans quantités ;
- **Actif manuel** : un actif que vous décrivez à la main.

Chaque prix peut être :

- **Auto** : le dernier prix stocké dans LibreFolio, relu juste avant le calcul. Aucun fournisseur de données n'est
  appelé.
- **Manuel** : votre propre prix, utilisé tel que saisi.

Un prix manquant reste dans le brouillon : le calcul le demande. La composition par pays, secteur et type, copiée
ou saisie, alimente uniquement les graphiques d'exposition du résultat, jamais le calcul.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-assets" alt="L'étape Actifs : Rechercher un actif, Vos actifs et Actif manuel, puis un actif de LibreFolio avec un prix Auto, un autre avec un prix Manuel, et un Actif manuel avec son badge Manuel, chacun avec son prix et sa composition">
</div>

---

<nav class="lf-step-nav" markdown>
[← Allocateur PAC](index.md){ .lf-step-nav__prev }
[2. Routes et cibles →](routing-targets.md){ .lf-step-nav__next }
</nav>
