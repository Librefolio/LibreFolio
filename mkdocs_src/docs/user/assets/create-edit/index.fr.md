# ➕ Créer et modifier des actifs

Ajoutez un instrument que vous détenez ou suivez, connectez-le à un fournisseur de prix et maintenez ses informations à jour.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-create" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="create-modal" data-title="➕ Formulaire de création manuelle" alt="Modale de création manuelle">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="create-wizard-modal" data-title="🧙 Formulaire de création automatique de l'assistant d'importation" alt="Créer un actif depuis l'assistant">
</div>

## 🚀 Créer un actif {: #asset-creation-flows }

=== "Depuis la page Actifs"

    1. Sur la page **Actifs**, cliquez sur **+ Ajouter un actif**.
    2. Dans **Recherche en ligne**, saisissez un nom, un ticker ou un ISIN et choisissez un résultat : LibreFolio remplit le
       formulaire, connecte ce fournisseur et [vérifie ses données](provider.md#provider-data-comparison). Aucun résultat ?
       Remplissez le formulaire vous-même et signalez la recherche avec [**Signalez-le-nous**](#let-us-know).
    3. Vérifiez les champs ci-dessous, puis cliquez sur **Créer l'actif**.

=== "Depuis un import de courtier"

    1. Dans la section **Résoudre les actifs** de l'assistant d'importation, choisissez **Créer un nouvel actif** dans le
       sélecteur du titre.
    2. Le formulaire s'ouvre avec les codes et les noms du rapport. Si le rapport n'a pas de nom, **Nom**
       commence par l'ISIN (ou le ticker).
    3. Cliquez sur l'une des **Suggestions** sous **Recherche en ligne** pour rechercher le titre, ou remplissez
       le formulaire vous-même. Cliquez ensuite sur **Créer l'actif**.

    Si le résultat que vous choisissez porte le même nom que l'un de vos actifs, LibreFolio propose d'utiliser cet
    actif à la place ; **L'utiliser et ajouter la clé** enregistre aussi les codes du rapport sur cet actif.

Vérifiez ces champs avant d'enregistrer :

- **Nom** : obligatoire et unique ; un avertissement apparaît si un autre actif l'utilise déjà.
- **Type** : voir [Choisir le type d'actif](#choosing-the-asset-type).
- **Unités par prix unitaire** : à combien d'unités se rapporte un prix, généralement 1, et 100 pour la plupart
  des obligations. Choisir un résultat de **Recherche en ligne** définit cette valeur, comme il définit le nom :
  selon la suggestion du fournisseur s'il en fait une, avec une note sous le champ en expliquant la raison
  ([Yahoo Finance](../providers/yahoo-finance.md) suggère 100 pour une ligne londonienne cotée en pence, par
  exemple), sinon à 100 pour une **Obligation** et à 1 pour tout autre type. Il fait de même dans **Modifier l'actif**,
  par-dessus la valeur enregistrée, qui ne change qu'à l'enregistrement. La saisie dans le champ supprime la
  note. Choisir vous-même le **Type** laisse le champ tel quel ; pour une **Obligation**, une indication vous
  rappelle que les obligations sont généralement cotées par 100.
- **Devise** : la devise dans laquelle les prix sont cotés. Pour un fonds coté en euros, c'est l'EUR,
  même lorsque le fonds est libellé dans une autre devise.

Après un enregistrement depuis la page **Actifs**, la confirmation renvoie vers le nouvel actif. Si l'actif a un
fournisseur, l'historique de ses prix commence à se télécharger immédiatement.

## 🔎 Résultats de la recherche en ligne {: #search-online-results }

**Recherche en ligne** interroge les fournisseurs tous à la fois et trie leurs résultats à mesure qu'ils arrivent :
d'abord les sources **premium** (celles dont votre instance garantit la qualité, comme des données sous licence), puis
les sources **communautaires**, chaque groupe par priorité. Aucun des fournisseurs livrés avec LibreFolio n'est
premium, et tous ont la même priorité : les résultats apparaissent au fur et à mesure des réponses, sauf si votre
administrateur [modifie l'ordre](../../../admin/configuration_accounts/providers.md#provider-order).

Lorsque la recherche a inclus une source premium, la liste comporte deux parties :

- **Premium** : les résultats des sources premium, ou *Aucun résultat des sources premium.*
- **Sources non premium (communautaires) · N résultats**, repliées. L'ouvrir affiche d'abord un avertissement : ce
  sont des sources tierces, LibreFolio ne garantit ni leurs prix ni leurs données, et en choisir une ne s'applique
  qu'à cet actif. La section est de nouveau repliée à la prochaine ouverture du formulaire.

### 📨 Vous ne le trouvez pas ? Signalez-le-nous {: #let-us-know }

Une fois une recherche terminée, quel qu'en soit le résultat, même après une erreur ou un délai d'attente dépassé,
la liste propose *Vous ne le trouvez pas ?* **Signalez-le-nous** (entre les deux parties, lorsqu'il y en a deux),
tant que l'application sait où envoyer le rapport. Le rapport est adressé à qui assure le support de votre instance.
Si la liste s'est fermée, cliquez dans le champ de recherche pour la faire réapparaître ; vider le champ oublie la recherche.

La destination du lien dépend de l'adresse de support de votre instance ; son infobulle vous indique laquelle :

| Adresse de support | Ce que fait **Signalez-le-nous** |
|---|---|
| Une adresse e-mail | Votre application de messagerie ouvre un message avec l'objet et les détails préremplis |
| Une page web | La page s'ouvre dans un nouvel onglet avec l'objet et les détails dans son adresse, afin qu'un formulaire de support puisse se remplir tout seul. Les détails sont aussi copiés, prêts à être collés ; un message confirme la copie ou signale son échec |
| Aucune (par défaut), sur une instance auto-hébergée | Une nouvelle issue GitHub s'ouvre dans un nouvel onglet, préremplie. Elle est **publique** : relisez-la avant de l'envoyer |

Le lien est absent, même avec une adresse de support, lorsque l'application n'a pas pu lire la configuration de votre
instance ; recharger la page réessaie.

Les détails sont en anglais : le texte que vous avez recherché ; chaque fournisseur interrogé et son résultat (combien de
résultats, *aucune réponse*, ou une erreur, avec son code lorsqu'elle en a un ; jamais le message de l'erreur) ; les
identifiants déjà présents dans le formulaire, ainsi que sa devise et son type sauf s'il s'agit encore des valeurs par
défaut d'un formulaire vierge (votre devise de base et Action) ; votre version de LibreFolio, le profil de l'instance et
la langue de l'application. Lorsque vous modifiez un actif, les détails incluent donc les identifiants propres à l'actif
(ISIN, ticker…), sa devise et son type, tels que le formulaire les affiche. Ils n'incluent jamais qui vous êtes, une
adresse e-mail, l'adresse de votre instance ni aucune donnée de portefeuille. Vous envoyez le rapport vous-même, depuis
votre propre appareil : il ne passe jamais par le serveur LibreFolio.

## 🗂️ Choisir le type d'actif {: #choosing-the-asset-type }

Le champ **Type** ouvre un menu avec recherche des
[types d'actifs](../../../financial-theory/instruments/asset-types/index.md). **ETF** et
**Crowdfunding** sont des familles : ouvrez-en une pour voir d'abord son membre générique (**ETF**, **Crowdfund**),
puis des types spécifiques comme **ETF actions** ou **Crowdfunding immobilier**. Saisissez quelques lettres pour
chercher aux deux niveaux, par nom ou par code (par exemple `etf_bond`).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="type-picker-open" alt="Menu des types avec la famille ETF dépliée, chaque type d'ETF spécifique affichant son icône composite">
</div>

!!! note "Un actif comportant des transactions ne peut pas devenir un Indice"

    **Indice** sert pour un indice de référence que vous suivez, et non pour un instrument que vous négociez : une transaction ne peut pas être enregistrée
    sur un Indice. Un actif qui comporte déjà des transactions ne peut donc pas être changé vers ce
    type, dans ce formulaire ni dans [l'éditeur de plusieurs actifs](bulk-edit.md) : l'enregistrement est refusé et
    la raison est indiquée. Un Indice qui contient déjà des transactions n'est pas modifié.

**Recherche en ligne** définit généralement un type général tel que **ETF**. Si vous savez ce que détient le fonds,
affinez-le, par exemple vers **ETF actions** : son badge et son icône indiquent alors ce qu'il détient. Une
[vérification ultérieure des données du fournisseur](provider.md#provider-data-comparison) conserve votre choix.

## 🔌 Connecter un fournisseur de prix

Connecter un fournisseur, comparer ses données avec le formulaire, le changer ou le retirer : [Connecter un fournisseur de prix](provider.md#connecter-un-fournisseur-de-prix).

## 🛠️ Modifier un actif {: #editing-an-asset }

Changer les données d'un actif ou sa devise : [Modifier un actif](edit.md).

## 🏷️ Modifier les identifiants {: #one-instrument-several-codes }

Un seul actif avec tous ses codes : [Modifier les identifiants](edit.md#one-instrument-several-codes).

## 🗺️ Définir la description, les secteurs et les pays {: #set-sector-and-country-distributions }

La description et les répartitions par secteur et par pays : [Définir la description, les secteurs et les pays](profile-data.md).

### 📥 Importer une distribution depuis un CSV {: #importing-a-distribution-csv }

Charger une répartition depuis un fichier : [Importer une distribution depuis un CSV](profile-data.md#importing-a-distribution-csv).

## 🧺 Modifier plusieurs actifs à la fois {: #bulk-edit }

Donner le même type, statut ou lien à plusieurs actifs à la fois : [Modifier plusieurs actifs à la fois](bulk-edit.md).

## 🧲 Fusionner des actifs en double

Fondre un actif en double dans celui que vous gardez : [Fusionner des actifs en double](edit.md#fusionner-des-actifs-en-double).

## 🔗 Voir aussi

- 📊 **[Page de détail de l'actif](../detail/index.md)** — Consulter et analyser les données de l'actif
- 👤 **[Profil](../detail/profile/index.md)** — Le profil de l'actif et ses enrichisseurs
- 🔌 **[Fournisseurs](../providers/index.md)** — Les fournisseurs de prix disponibles
- 🧬 **[Identité de l'actif](../../../developer/frontend/components/features/asset-identity.md)** — Pour les développeurs : le fonctionnement des identifiants, des comparaisons de fournisseurs et des fusions
