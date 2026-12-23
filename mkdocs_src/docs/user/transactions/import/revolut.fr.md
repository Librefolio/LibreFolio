# <img src="https://assets.revolut.com/assets/favicons/favicon-32x32.png" alt=""> Revolut

## 📥 Comment exporter

Pour exporter l’historique de vos transactions d’actions/crypto depuis l’application Revolut (pour Revolut X, voir [Revolut X](#revolut-x) plus bas) :

1. Ouvrez votre **application mobile Revolut** ou connectez-vous via le client web.
2. Accédez à l’onglet **Invest** (ou Actions/Crypto).
3. Appuyez sur **... (Plus)** à côté du solde de votre portefeuille, puis sélectionnez **Relevés**.
4. Sélectionnez le compte souhaité (par exemple, un compte Actions) et appuyez sur **Relevé des transactions**.
5. Définissez la période, choisissez **CSV** comme format, puis exportez. Transférez le fichier sur votre ordinateur.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <!-- [Screenshot Placeholder: Revolut App - Invest Statements selection and CSV export] -->
</div>

## ⚠️ Pièges courants

!!! warning "Compte de trading vs compte principal"

    Assurez-vous d’exporter le relevé depuis le sous-compte **Invest/Trading**. Le relevé principal de la carte de débit Revolut utilise un format de fichier totalement différent et ne peut pas être analysé par ce plugin. Le **Relevé de compte** de Revolut X est en revanche un fichier différent, et il est pris en charge : voir [Revolut X](#revolut-x).

## 📝 Remarques

- Prend en charge les opérations sur actions, les achats et ventes de crypto, les récompenses de staking de crypto (voir [Revolut X](#revolut-x)), les dividendes versés, les frais de conservation et les virements.
- Gère automatiquement les montants en plusieurs devises dans un même fichier.
- **Frais.** Dans un fichier crypto (celui de l’application Revolut ou de Revolut X), des frais non nuls sont des **Frais**
  [liés](../form.md#linked-charges) à leur achat ou à leur vente. Des frais de conservation dans un relevé Invest forment une ligne à part, des
  **Frais** non liés à une opération.
- Les virements entre vos propres comptes sont écartés discrètement, car ils ne changent rien.

## 🔀 Divisions d’actions {: #stock-splits }

Dans un fichier **Invest**, une ligne **STOCK SPLIT** avec une **Quantity** positive est importée comme un **Ajustement** entrant portant sur les actions ajoutées (la **Quantity** de la ligne correspond au nombre de nouvelles actions, et non au total après la division), sans coût.

L’importateur ne pouvant pas distinguer une division d’un don ou d’une scission, il signale donc la ligne. La fin de l’assistant d’importation (l’étape **Vérification**) vous indique combien de lignes ressemblent à des divisions, et l’éditeur groupé affiche une bannière, *N lignes peuvent être des divisions d’actions*. Pour chaque ligne, il liste le ticker, les actions ajoutées et la date. Lorsque les lignes situées au-dessus dans le fichier indiquent combien d’actions vous déteniez avant la division, il affiche aussi le **ratio** obtenu (par exemple 3 pour une division 3 pour 1) et les actions détenues.

Deux boutons vous permettent de régler cela :

- **Créer l’événement DIVISION et le lier** ouvre le petit formulaire d’événement avec le type déjà défini sur **Division** et le ratio prérempli avec la valeur suggérée. Vous pouvez le modifier : saisissez `3` pour une division 3 pour 1, `0.25` pour un regroupement 1 pour 4.
- **Lier à un événement existant** vous permet de choisir l’un des événements de l’actif, si vous avez déjà créé la division.

Une fois la ligne liée, l’entrée de la bannière disparaît. Elle réapparaît si la ligne perd cet événement, par exemple quand vous changez son actif. Si l’actif de la ligne n’est pas encore choisi, la bannière vous demande de le choisir d’abord. Pour en savoir plus sur les événements, consultez [Événements d’actif](../../assets/detail/events.md).

!!! note "🔢 Quand le courtier arrondit la quantité"

    Les courtiers arrondissent parfois les actions qu’ils inscrivent (par exemple 0,1643 au lieu de 0,16431924). Si la quantité de la ligne diffère de votre position multipliée par (le ratio moins un), la bannière le signale et indique la différence en nombre d’actions. La vue **Lots** suit le ratio de l’événement, tandis que le **Tableau de bord** et le coût moyen suivent la quantité de la ligne. L’écart est faible, mais après la vente de toute la position, un minuscule lot qui ne peut pas être vendu peut subsister.

!!! warning "Liez la division à un événement Division"

    Tant que la ligne n’est pas liée à un événement **Division**, les nouvelles actions entrent sans coût et diluent le coût moyen de l’actif. La vue **Lots** affiche un lot avec un coût de 0. Si vous vendez une partie de la position, LibreFolio vend d’abord les anciens lots coûteux au prix après la division, de sorte que vous voyez une perte, puis un gain lorsque le lot à coût nul est épuisé. Un actif sans cotation reste également surévalué : les nouvelles actions comptent à leur pleine valeur, même si le prix n’a pas été divisé. Lier l’événement aligne le coût sur les anciennes actions, ce qui est correct pour une division. Le fichier ne précise pas si les actions proviennent d’une division, d’un don ou d’une scission ; le choix vous revient donc.

## 🪙 Revolut X {: #revolut-x }

Revolut X, la plateforme d’échange de cryptomonnaies de Revolut, fournit un **Relevé de compte** sous forme de fichier CSV. LibreFolio le lit avec le même plugin : vous le téléversez comme n’importe quel autre fichier Revolut.

### 📥 Comment exporter depuis Revolut X {: #revolut-x-export }

1. Ouvrez **Revolut X**.
2. Ouvrez **Compte** en haut à droite, puis **Documents et relevés**.
3. Choisissez **Relevé de compte**.
4. Choisissez la période et le format **CSV**.
5. De retour sur cet onglet, ouvrez le fichier depuis le lien affiché et enregistrez-le.

Les libellés peuvent différer légèrement selon la langue de votre Revolut X. Le nom du fichier ressemble à `revx-account-statement_<from>_<to>_<lang>_….csv`. Quelle que soit la langue, ses colonnes (`Symbol`, `Type`, `Quantity`, `Price`, `Value`, `Fees`, `Date`) et ses types restent en anglais.

### 📝 Ce qui est importé {: #revolut-x-imported }

| Type dans le fichier | Dans LibreFolio |
|---|---|
| `Buy`, `Sell` | Un **Achat** ou une **Vente** de la cryptomonnaie, pour les liquidités de la colonne `Value`. Des frais non nuls deviennent des **Frais** liés à leur opération. |
| `Staking reward` | Une **Récompense** : les cryptomonnaies que vous avez reçues, sans liquidités. |
| `Stake`, `Unstake` | Non importés, listés dans une note d’information. |
| Tout autre type (`Send`, `Receive`…) | Pas encore importé, listé dans un avertissement avec un lien pour ouvrir une issue sur GitHub. |

**Récompenses de staking.** Le fichier n’en donne pas la valeur, et LibreFolio n’en invente jamais : chaque récompense demande sa valeur à la réception, la valeur d’une seule unité le jour où elle a été reçue (et non le total), avant de pouvoir être importée. Dans l’espace de travail groupé, **Remplir depuis l’historique des prix** inscrit la clôture de l’actif ce jour-là, par unité, dans la devise du prix. Un jour sans prix enregistré est laissé à remplir ; les valeurs peuvent toujours être modifiées.

**Stake et Unstake.** Ces lignes placent des cryptomonnaies en staking ou les en retirent : aucune cryptomonnaie n’est achetée, vendue ou reçue, et elles restent à vous ; vos avoirs ne changent donc pas. La note d’information les compte et montre les lignes du fichier. Les récompenses que rapporte le staking sont importées sur leurs propres lignes.

### 🕛 Dates et fuseaux horaires {: #revolut-x-dates }

Revolut X écrit la date avec le jour en premier, avec une heure sur 24 heures (par exemple `22 Nov 2026, 01:12:50`), dans votre fuseau horaire local, sans le nommer. LibreFolio utilise le jour écrit dans le fichier, sans le convertir.

Une ligne datée à moins de deux heures de minuit pourrait tomber la veille ou le lendemain dans un autre fuseau horaire. Ces lignes sont listées dans une note d’information : si votre compte Revolut est réglé sur un autre fuseau horaire, vérifiez leurs dates. L’export crypto de l’application Revolut écrit lui aussi des heures locales ; la même note peut donc apparaître pour lui.

## 🚧 Limites connues

- **Les regroupements d’actions ne sont pas importés.** Une ligne **STOCK SPLIT** avec une **Quantity** négative, nulle ou absente (ou sans ticker) est listée dans un avertissement ambré, avec un lien pour ouvrir une issue sur GitHub : ajoutez-la manuellement.
- **Fichiers Invest uniquement.** Les divisions d’actions sont lues dans les relevés Invest, et non dans les relevés Crypto.
- **Les transferts crypto ne sont pas encore importés.** Dans un fichier crypto (celui de l’application Revolut ou de Revolut X), `Send`, `Receive` et tout autre type non listé dans [Ce qui est importé](#revolut-x-imported) sont listés dans un avertissement avec un lien pour ouvrir une issue sur GitHub : ajoutez-les manuellement.
- **Quelque chose ne va pas ?** Veuillez [ouvrir une issue](https://github.com/Librefolio/LibreFolio/issues) avec un fichier d’exemple anonymisé.

## 🔗 Référence développeur

→ [Fournisseur Revolut — Détails d’implémentation](../../../developer/backend/brim/providers_list.md)
