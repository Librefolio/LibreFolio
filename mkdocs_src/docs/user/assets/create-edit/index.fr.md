# ➕ Créer et modifier des actifs

Ajoutez un instrument que vous détenez ou suivez, connectez-le à un fournisseur de prix et maintenez ses informations à jour.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-create" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="create-modal" data-title="➕ Formulaire de création manuelle" alt="Modale de création manuelle">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="create-wizard-modal" data-title="🧙 Formulaire de création automatique de l'assistant d'importation" alt="Créer un actif depuis l'assistant">
</div>

## 🚀 Créer un actif {: #asset-creation-flows }

=== "Depuis la page Actifs"

    1. Sur la page **Actifs**, cliquez sur **+ Ajouter un Actif**.
    2. Dans **Rechercher en Ligne**, saisissez un nom, un ticker ou un ISIN et choisissez un résultat : LibreFolio remplit le
       formulaire, connecte ce fournisseur et [vérifie ses données](provider.md#provider-data-comparison).
    3. Aucun résultat ? Remplissez le formulaire vous-même et signalez la recherche avec [**Signalez-le-nous**](#let-us-know).
    4. Vérifiez les champs ci-dessous, puis cliquez sur **Créer l'Actif**.

=== "Depuis un import de courtier"

    1. Dans la section **Résoudre les actifs** de l'assistant d'importation, choisissez **Créer un nouvel actif** dans le
       sélecteur du titre.
    2. Le formulaire s'ouvre avec les codes et les noms du rapport. Si le rapport n'a pas de nom, **Nom**
       commence par l'ISIN (ou le ticker).
    3. Cliquez sur l'une des **Suggestions** sous **Rechercher en Ligne**, ou remplissez le formulaire vous-même.
    4. Cliquez sur **Créer l'Actif**.

    Si le résultat que vous choisissez porte le même nom que l'un de vos actifs, LibreFolio propose d'utiliser cet
    actif à la place ; **L'utiliser et ajouter la clé** enregistre aussi les codes du rapport sur cet actif.

Vérifiez ces champs avant d'enregistrer :

- **Nom** : obligatoire et unique ; un avertissement apparaît si un autre actif l'utilise déjà.
- **Type** : voir [Choisir le type d'actif](#choosing-the-asset-type).
- **Unités par prix unitaire** : à combien d'unités se rapporte un prix, généralement 1, et 100 pour la plupart
  des obligations (ci-dessous).
- **Devise** : la devise dans laquelle les prix sont cotés. Pour un fonds coté en euros, c'est l'EUR,
  même lorsque le fonds est libellé dans une autre devise.

Après un enregistrement depuis la page **Actifs**, la confirmation renvoie vers le nouvel actif. Si l'actif a un
fournisseur, l'historique de ses prix commence à se télécharger immédiatement.

??? info "Comment Unités par prix unitaire est renseigné"

    Choisir un résultat de **Rechercher en Ligne** définit cette valeur : selon la suggestion du fournisseur s'il en
    fait une, avec une note sous le champ en expliquant la raison, sinon à 100 pour une **Obligation** et à 1 pour tout
    autre type. [Yahoo Finance](../providers/yahoo-finance.md), par exemple, suggère 100 pour une ligne londonienne
    cotée en pence.

    - Dans **Modifier l'Actif**, il fait de même par-dessus la valeur enregistrée, qui ne change qu'à l'enregistrement.
    - La saisie dans le champ supprime la note. Choisir vous-même le **Type** laisse le champ tel quel.

---

## 🔎 Résultats de la recherche en ligne {: #search-online-results }

**Rechercher en Ligne** interroge les fournisseurs tous à la fois et trie leurs résultats à mesure qu'ils arrivent :
d'abord les sources **premium** (celles dont votre instance garantit la qualité, comme des données sous licence), puis
les sources **communautaires**.

Aucun des fournisseurs livrés avec LibreFolio n'est premium, et tous ont la même priorité : les résultats apparaissent
au fur et à mesure des réponses, sauf si votre administrateur [modifie
l'ordre](../../../admin/configuration_accounts/providers.md#provider-order).

Lorsque la recherche a inclus une source premium, la liste comporte deux parties :

- **Premium** : les résultats des sources premium, ou *Aucun résultat des sources premium.*
- **Sources non premium (communauté) · N résultats**, repliées. L'ouvrir affiche d'abord un avertissement :
  LibreFolio ne garantit ni leurs prix ni leurs données, et en choisir une ne s'applique qu'à cet actif.

### 📨 Vous ne le trouvez pas ? Signalez-le-nous {: #let-us-know }

Une fois une recherche terminée, quel qu'en soit le résultat, la liste propose *Vous ne le trouvez pas ?*
**Signalez-le-nous**. Le rapport est adressé à qui assure le support de votre instance ; l'infobulle du lien vous
indique où.

| Adresse de support | Ce que fait **Signalez-le-nous** |
|---|---|
| Une adresse e-mail | Votre application de messagerie ouvre un message avec l'objet et les détails préremplis |
| Une page web | La page s'ouvre dans un nouvel onglet avec les détails dans son adresse ; ils sont aussi copiés, prêts à être collés |
| Aucune (par défaut), sur une instance auto-hébergée | Une nouvelle issue GitHub s'ouvre dans un nouvel onglet, préremplie. Elle est **publique** : relisez-la avant de l'envoyer |

Vous envoyez le rapport vous-même, depuis votre propre appareil : il ne passe jamais par le serveur LibreFolio.

??? info "Ce que contient le rapport"

    Les détails sont en anglais : le texte que vous avez recherché, chaque fournisseur interrogé et son résultat
    (résultats, *aucune réponse* ou un code d'erreur), les identifiants, la devise et le type du formulaire, votre
    version de LibreFolio, le profil de l'instance et la langue de l'application.

    Ils n'incluent jamais qui vous êtes, une adresse e-mail, l'adresse de votre instance ni aucune donnée de portefeuille.

??? info "Quand le lien est absent"

    Le lien n'apparaît que lorsque l'application sait où envoyer le rapport. Il est absent lorsque l'application n'a
    pas pu lire la configuration de votre instance : recharger la page réessaie. Si la liste s'est fermée, cliquez dans
    le champ de recherche pour la faire réapparaître ; vider le champ oublie la recherche.

---

## 🗂️ Choisir le type d'actif {: #choosing-the-asset-type }

Le champ **Type** ouvre un menu avec recherche des
[types d'actifs](../../../financial-theory/instruments/asset-types/index.md). **ETF** et
**Crowdfunding** sont des familles : ouvrez-en une pour voir d'abord son membre générique, puis des types spécifiques
comme **ETF actions** ou **Crowdfunding immobilier**. Saisissez quelques lettres pour chercher, par nom ou par code
(par exemple `etf_bond`).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="type-picker-open" alt="Menu des types avec la famille ETF dépliée, chaque type d'ETF spécifique affichant son icône composite">
</div>

**Rechercher en Ligne** définit généralement un type général tel que **ETF**. Si vous savez ce que détient le fonds,
affinez-le, par exemple vers **ETF actions** : son badge et son icône l'indiquent alors. Une
[vérification ultérieure des données du fournisseur](provider.md#provider-data-comparison) conserve votre choix.

!!! note "Un actif comportant des transactions ne peut pas devenir un Indice"

    **Indice** sert pour un indice de référence que vous suivez, et non pour un instrument que vous négociez. Un actif
    qui comporte déjà des transactions ne peut pas être changé vers ce type, dans ce formulaire ni dans
    [l'éditeur de plusieurs actifs](bulk-edit.md) : l'enregistrement est refusé et la raison est indiquée.

---

## 🔌 Connecter un fournisseur de prix

Connecter un fournisseur, comparer ses données avec le formulaire, le changer ou le retirer : [Fournisseur de prix](provider.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="La boîte de dialogue Comparaison des données du fournisseur au-dessus du formulaire Ajouter un actif : la ligne TICKER demande quel code est le principal, avec le code du fournisseur choisi à la place de celui déjà enregistré, conservé comme alternatif ; la ligne Type avec ses valeurs actuelle et du fournisseur sous forme de badges à icône ; et Tout sélectionner, Tout désélectionner, Annuler et Appliquer la sélection" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🛠️ Modifier un actif {: #editing-an-asset }

Changer les données d'un actif ou sa devise : [Modifier un actif](edit.md).

## 🏷️ Modifier les identifiants {: #one-instrument-several-codes }

Un seul actif avec tous ses codes : [Modifier les identifiants](edit.md#one-instrument-several-codes).

## 🗺️ Définir la description, les secteurs et les pays {: #set-sector-and-country-distributions }

La description et les répartitions par secteur et par pays : [Description, secteurs et pays](profile-data.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="distribution-editor-sector" alt="Éditeur de la répartition par secteur dans la fenêtre Données de profil" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📥 Importer une distribution depuis un CSV {: #importing-a-distribution-csv }

Charger une répartition depuis un fichier : [Importer une distribution depuis un CSV](profile-data.md#importing-a-distribution-csv).

## 🧺 Modifier plusieurs actifs à la fois {: #bulk-edit }

Donner le même type, statut ou lien à plusieurs actifs à la fois : [Modifier plusieurs actifs à la fois](bulk-edit.md).

## 🧲 Fusionner des actifs en double

Fondre un actif en double dans celui que vous gardez : [Fusionner des actifs en double](edit.md#merge-duplicate-assets).

---

## 🔗 Voir aussi

- 📊 **[Page de détail de l'actif](../detail/index.md)** — Consulter et analyser les données de l'actif
- 👤 **[Profil](../detail/profile/index.md)** — Le profil de l'actif et ses enrichisseurs
- 🔌 **[Fournisseurs](../providers/index.md)** — Les fournisseurs de prix disponibles
- 🧬 **[Identité de l'actif](../../../developer/frontend/components/features/asset-identity.md)** — Pour les développeurs : le
  fonctionnement des identifiants, des comparaisons de fournisseurs et des fusions
