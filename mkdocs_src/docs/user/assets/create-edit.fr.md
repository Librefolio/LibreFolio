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
       formulaire, connecte ce fournisseur et [vérifie ses données](#provider-data-comparison). Aucun résultat ?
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
  ([Yahoo Finance](providers/yahoo-finance.md) suggère 100 pour une ligne londonienne cotée en pence, par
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
administrateur [modifie l'ordre](../../admin/configuration_accounts.md#provider-order).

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
[types d'actifs](../../financial-theory/instruments/asset-types/index.md). **ETF** et
**Crowdfunding** sont des familles : ouvrez-en une pour voir d'abord son membre générique (**ETF**, **Crowdfund**),
puis des types spécifiques comme **ETF actions** ou **Crowdfunding immobilier**. Saisissez quelques lettres pour
chercher aux deux niveaux, par nom ou par code (par exemple `etf_bond`).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="type-picker-open" alt="Menu des types avec la famille ETF dépliée, chaque type d'ETF spécifique affichant son icône composite">
</div>

!!! note "Un actif comportant des transactions ne peut pas devenir un Indice"

    **Indice** sert pour un indice de référence que vous suivez, et non pour un instrument que vous négociez : une transaction ne peut pas être enregistrée
    sur un Indice. Un actif qui comporte déjà des transactions ne peut donc pas être changé vers ce
    type, dans ce formulaire ni dans [l'éditeur de plusieurs actifs](#bulk-edit) : l'enregistrement est refusé et
    la raison est indiquée. Un Indice qui contient déjà des transactions n'est pas modifié.

**Recherche en ligne** définit généralement un type général tel que **ETF**. Si vous savez ce que détient le fonds,
affinez-le, par exemple vers **ETF actions** : son badge et son icône indiquent alors ce qu'il détient. Une
[vérification ultérieure des données du fournisseur](#provider-data-comparison) conserve votre choix.

## 🔌 Connecter un fournisseur de prix

Choisir un résultat de **Recherche en ligne** connecte son fournisseur pour vous. Pour en configurer un à la main,
dépliez **Affectation du fournisseur** (décochez d'abord **Aucun fournisseur** s'il est coché) :

1. Choisissez le **Fournisseur**, puis saisissez l'**Identifiant**, son **Type d'identifiant** et les éventuels
   paramètres demandés par le fournisseur.
2. Cliquez sur **Tester la configuration** : LibreFolio récupère un **Prix actuel** et quelques jours
   d'**Historique**. ⚠️ signifie que le fournisseur ne propose pas ces données ou n'en a aucune pour l'instant (CSS Scraper
   n'a pas d'historique, par exemple) ; le test réussit tout de même. ❌ est une erreur : vérifiez l'identifiant et
   les paramètres. Lorsque l'**Historique** répond, ⚠️ compris, une note rappelle que le test ne lit que
   les derniers jours : un nouvel actif obtient tout son historique de prix à sa création.

⚠️ *En pause pour trop de requêtes jusqu'à …* signifie que le fournisseur a refusé les requêtes de LibreFolio
parce qu'elles étaient trop nombreuses : LibreFolio ne l'interroge plus jusqu'à l'heure indiquée, en heure locale,
avec la date lorsque la pause se termine un autre jour. Vos paramètres peuvent très bien être corrects, et le test
réussit donc quand même. Lorsque la fin de la pause n'est pas connue, vous voyez *Trop de requêtes : réessayez plus tard*.
Pendant ce temps, la liste des Actifs et la page de l'actif continuent d'afficher le dernier prix enregistré.

Un actif a au plus un fournisseur ; cochez **Aucun fournisseur** si vous saisirez vous-même ses prix. Voir
[Fournisseurs](providers/index.md) pour ce que propose chacun.

## ⚖️ Vérifier les données du fournisseur {: #provider-data-comparison }

LibreFolio compare les informations du fournisseur avec votre formulaire après que vous avez choisi un résultat de
**Recherche en ligne**, et lorsque vous cliquez sur **Interroger le fournisseur** : en haut de **Détails de l'actif**
pour tout, ou à côté d'**Identifiants** pour les codes uniquement. Il faut un fournisseur et un identifiant.

- Les champs vides sont remplis, et les codes supplémentaires du fournisseur rejoignent **Autres identifiants**.
- *Toutes les données correspondent au fournisseur* signifie qu'il n'y a rien à vérifier.
- Tout élément différent ouvre la fenêtre **Comparaison des données du fournisseur**.

La description, les secteurs et les pays ne sont pas comparés ici : ils font partie du profil de l'actif, que ses
enrichisseurs remplissent (voir [Définir la description, les secteurs et les pays](#set-sector-and-country-distributions)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="La fenêtre de comparaison des données du fournisseur par-dessus le formulaire d'ajout d'actif : la ligne TICKER demandant quel code est le principal, avec le code du fournisseur choisi à la place de celui déjà enregistré, conservé comme alternatif ; la ligne Type avec ses valeurs actuelle et fournisseur sous forme de badges d'icônes ; et Tout sélectionner, Tout désélectionner, Annuler et Appliquer la sélection">
</div>

Chaque ligne de la fenêtre affiche votre **Valeur actuelle** à côté de la **Valeur du fournisseur**, et est cochée
au départ :

1. Décochez les lignes dont vous voulez conserver votre valeur (**Tout sélectionner** et **Tout désélectionner** aident).
2. Sur une ligne d'identifiant, choisissez le code principal ; l'autre est conservé sous **Autres identifiants** (voir
   [Modifier les identifiants](#one-instrument-several-codes)). Le code du fournisseur est proposé, car c'est
   normalement celui qui est coté.
3. Cliquez sur **Appliquer la sélection**, qui compte les lignes retenues (par exemple *Appliquer la sélection (2/3)*),
   ou sur **Annuler** pour ne rien changer.

Les valeurs acceptées ne font que remplir le formulaire : elles sont enregistrées lorsque vous sauvegardez l'actif.

- **Votre type affiné est conservé.** Borsa Italiana, par exemple, déclare chaque instrument ETFplus comme un
  simple **ETF** : si vous avez choisi **ETF actions**, cela compte comme un accord et aucune ligne n'apparaît (idem
  pour **Crowdfunding**). Un type *plus spécifique* que le vôtre est tout de même proposé.
- **Chaque question n'est posée qu'une fois.** Lorsqu'un résultat de recherche apporte un ISIN (ou un autre code)
  différent de celui du formulaire, LibreFolio demande d'abord lequel est le principal, et la comparaison ne le
  redemande pas.
- **Les unités par prix unitaire sont proposées, jamais remplies.** Une vérification complète (après le choix
  d'un résultat de recherche, ou avec **Interroger le fournisseur** en haut de **Détails de l'actif**) les compare
  à la suggestion du fournisseur ou, à défaut, à 100 pour une obligation et à 1 pour tout autre type (le type que
  propose le fournisseur, s'il en propose un autre). Une différence donne une ligne cochée sous **Détails de
  l'actif**, avec une note en donnant la raison : la suggestion du fournisseur, ou le fait que les obligations sont
  généralement cotées par 100 (une ligne proposant le 1 habituel n'en a pas). Décochez-la pour conserver votre
  valeur. Si une vérification revient sans la suggestion du fournisseur (elle a mis trop de temps, par exemple),
  celle qu'il a donnée auparavant pour le même fournisseur et le même identifiant, dans le résultat de recherche ou
  lors d'une vérification antérieure, compte toujours : LibreFolio ne propose pas de l'annuler.

## 🛠️ Modifier un actif {: #editing-an-asset }

Sur la [page de détail](detail/index.md) de l'actif, cliquez sur **Modifier** (✏️), changez ce qu'il faut dans le
formulaire **Modifier l'actif**, puis cliquez sur **Enregistrer les modifications**.

### 💱 Changer la devise {: #changing-the-currency }

Une nouvelle **Devise** est toujours autorisée, mais les prix et les événements sont stockés dans la devise dans
laquelle ils ont été cotés, de sorte que les anciens ne peuvent pas rester à côté des nouveaux. Changer la devise
supprime une partie de ce qui est stocké pour l'actif, et conserve le reste :

| Stocké pour l'actif | Après le changement |
|----------------------|------------------|
| Son **historique de prix** | Supprimé |
| Ses **dividendes, intérêts et autres événements**, ceux que vous avez saisis et ceux générés par le fournisseur | Supprimés |
| Vos **transactions** | Toujours **conservées**. Celles liées à un événement supprimé restent, mais perdent ce lien |
| Ses **divisions** | **Conservées**, ainsi que les transactions qui y sont liées : les ajustements d'une division gardent leur lien et leur coût |

Une division est un ratio, et non une somme d'argent ; elle a donc la même signification dans toute devise.

Avant tout enregistrement, le formulaire demande au serveur ce qui serait supprimé. Si la réponse ne peut pas être lue, le
formulaire affiche l'erreur et n'enregistre rien. Si rien ne serait supprimé (l'actif n'a encore ni prix, ni événements,
ni transactions liées), le changement est simplement enregistré. Si quelque chose le serait, une fenêtre **Changer la
devise de l'actif** le liste :

- les **points de prix** qui seront supprimés, avec la période qu'ils couvrent ;
- les **événements manuels** et les **événements générés par le fournisseur** qui seront supprimés ;
- les transactions qui **perdent leur lien avec un événement supprimé** (les transactions elles-mêmes sont conservées) ;
- les **événements de division** qui restent, avec les transactions qui y sont liées.

Rien n'est supprimé avant que vous cliquiez sur **Supprimer et changer la devise** ; **Annuler** laisse l'actif tel
qu'il était. La fenêtre vous permet aussi de télécharger d'abord une **sauvegarde** des prix et des événements (CSV ou
JSON), lorsqu'il y en a.

Après le changement, si l'actif a un fournisseur et qu'il avait des prix, ceux-ci sont téléchargés à nouveau depuis le
fournisseur, à partir de la date la plus ancienne que vous aviez, dans la nouvelle devise. Sans fournisseur, vous
importez vous-même les prix à nouveau. Les transactions qui ont perdu le lien avec un événement peuvent être reliées à
nouveau en une seule fois : voir [Relier à nouveau les événements](../transactions/index.md#relink-events).

Changer ou retirer le fournisseur obéit à ses propres règles, ci-dessous.

### 🔄 Changer ou retirer le fournisseur {: #changing-or-removing-the-provider }

Certains changements de fournisseur suppriment des données que LibreFolio avait stockées. Avant d'enregistrer, le
formulaire demande au serveur ce qui serait supprimé et, si quelque chose le serait, il affiche **une** confirmation qui
en donne les chiffres. Rien n'est supprimé avant votre confirmation ; **Annuler** laisse l'actif tel qu'il était.

| Ce que vous changez | Ce qui est supprimé |
|-----------------|-----------------|
| De nouveaux paramètres pour un plan d'[investissement programmé](providers/scheduled-investment.md) | Tous les prix de l'actif, et les événements générés par le plan : ils sont générés à nouveau à partir des nouveaux paramètres |
| Un autre fournisseur, alors que l'actif suivait un plan d'investissement programmé | La même chose : tous les prix et les événements générés par le plan ; le nouveau fournisseur fournit ensuite l'historique |
| **Aucun fournisseur** | Les événements générés par le fournisseur (ses dividendes, divisions ou coupons). Les prix que vous avez déjà sont **conservés** |
| Un autre fournisseur en ligne, ou de nouveaux paramètres pour un fournisseur en ligne (Yahoo Finance, justETF…) ; un premier fournisseur pour un actif qui n'en avait pas | Rien, et aucune question n'est posée |

Par exemple, passer d'un plan à Yahoo Finance demande :

> L'historique de cet actif a été généré par le plan d'investissement programmé. Passer à Yahoo Finance
> supprime 1 240 points de prix et 6 événements générés par le fournisseur. 3 transactions perdent leur
> lien avec un événement supprimé (les transactions elles-mêmes sont conservées). […] Les événements manuels sont conservés.
> Cette action est irréversible. Continuer ?

Ce que signifie la fenêtre :

- Les **points de prix et les événements** sont comptés tels que stockés à l'instant présent. Les prix incluent ceux
  que vous avez saisis vous-même lorsque les paramètres ou le fournisseur d'un plan changent ; avec **Aucun fournisseur**,
  ils restent.
- **Les transactions ne sont jamais supprimées.** Une transaction que vous avez enregistrée sur un événement supprimé,
  comme un dividende ou un coupon, reste dans votre portefeuille mais perd son lien : son champ **Événement lié**
  est vide. La fenêtre compte toutes ces transactions, y compris celles de courtiers
  que vous ne voyez pas, et ne les nomme pas.
- **Les événements que vous avez ajoutés vous-même restent**, avec leurs liens.
- Si rien ne serait perdu, ou si le décompte n'a pas pu être obtenu, le formulaire enregistre sans fenêtre.

⚠️ **Un cas est refusé.** Si une division générée par le fournisseur comporte des ajustements liés sans
[coût d'achat](../transactions/form.md), le changement ou le retrait n'est pas effectué : une fois la division supprimée,
ces unités compteraient comme achetées à un prix inconnu. Le formulaire affiche le message au lieu de la
fenêtre, nomme la division par sa date, et le reste de votre modification est enregistré. Attribuez un coût d'achat
à ces ajustements, puis changez à nouveau le fournisseur.

## 🏷️ Modifier les identifiants {: #one-instrument-several-codes }

Un même titre peut avoir plusieurs codes. LibreFolio conserve **un seul actif** qui les regroupe tous, sous
**Plus d'informations** dans le formulaire de l'actif :

- **Identifiants** : les codes principaux, un par type (ISIN, ticker…). **Ajouter un identifiant** ajoute une ligne et
  **Interroger le fournisseur** les récupère. Cochez plusieurs lignes et **Supprimer**, avec leur nombre, apparaît à côté
  du titre de la section ; ce bouton demande confirmation avant de les retirer.
- **Autres identifiants** : tout code supplémentaire ou libellé de courtier. Saisissez-en un et appuyez sur Entrée,
  virgule, point-virgule ou Tabulation. Ces codes sont recherchables et aident à reconnaître l'actif lors d'imports
  ultérieurs.

!!! tip "Gardez le code coté comme ISIN principal"

    Un prix est la valeur de la dernière transaction ; seul un code négociable a donc un prix. Placez ce code dans
    **ISIN** et tout le reste dans **Autres identifiants**, sinon aucun fournisseur ne peut valoriser l'actif.

### 🏛️ Obligations d'État italiennes pour particuliers (BTP Valore, BTP Più, BTP Italia)

Ces obligations sont souscrites sous un ISIN et négociées sous un autre :

| Phase | Code | Ce qu'il permet |
|---|---|---|
| Souscription à l'émission | l'ISIN « CUM » | Ouvre droit à la **prime de fidélité** si vous conservez jusqu'à l'échéance. **Non négociable**, donc aucun fournisseur ne le cote |
| Marché secondaire | un ISIN différent | Négocié librement et **coté** : c'est celui qui a un prix |

Pour vendre avant l'échéance, l'obligation est convertie vers le code de marché. Conservez les deux codes sur un seul
actif :

1. Placez l'**ISIN de marché** dans **ISIN**.
2. Placez l'**ISIN CUM** dans **Autres identifiants**.
3. Enregistrez la **prime de fidélité**, lorsqu'elle est versée, comme une transaction **Intérêt** sur cet actif.
   Cela fonctionne aussi après l'échéance : un actif désactivé reste sélectionnable.

Lorsqu'un import apporte le code CUM pour un actif qui porte celui du marché, LibreFolio demande quel code doit
être principal et conserve l'autre sous **Autres identifiants**.

## 🗺️ Définir la description, les secteurs et les pays {: #set-sector-and-country-distributions }

La description ainsi que les distributions sectorielle et géographique font partie du **profil** de l'actif. Les
enrichisseurs de l'actif les remplissent lorsqu'ils le peuvent ; pour les autres actifs, définissez-les vous-même. Les
distributions alimentent les graphiques d'allocation du tableau de bord et l'export IA. Pour choisir les enrichisseurs (le
bouton **Enrichisseurs** à côté d'**Interroger le fournisseur**) et pour le reste du profil, voir
[Profil](detail/profile.md).

- **La description** est le champ **Description** du formulaire de l'actif. Ce que vous y saisissez est
  enregistré avec l'actif, comme une modification de son profil.
- **Les secteurs et les pays** se trouvent dans la fenêtre **Données du profil** :
    - dans le formulaire de l'actif, cliquez sur la ligne **Données du profil**, sous la description. La fenêtre s'ouvre par-dessus le formulaire ;
      **Conserver les modifications** renvoie vos modifications au formulaire, qui les enregistre avec l'actif,
      et la ligne les compte d'ici là ;
    - sur la page de l'actif, cliquez sur **Modifier les données** dans l'onglet **Profil**. Là, **Tout enregistrer** les enregistre
      en une fois.

Dans la fenêtre, **Distribution sectorielle** et **Distribution géographique** listent chacune une ligne par secteur
ou pays, avec son poids en pourcentage.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Distribution sectorielle" alt="Éditeur de distribution sectorielle dans la fenêtre Données du profil">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Distribution géographique" alt="Éditeur de distribution géographique dans la fenêtre Données du profil">
</div>

- **Ajouter un secteur** / **Ajouter un pays** ajoute une ligne : choisissez l'entrée, puis saisissez son poids.
- Le **Total** passe au vert à 100 %, à l'ambre lorsqu'il manque quelque chose, au rouge lorsque vous dépassez.
- **Équilibrer à 100 %**, une action de ligne, reporte tout l'écart sur cette ligne. Cochez plusieurs lignes et la
  barre de la ligne de titre de la section propose **Équilibrer** avec leur nombre : elle répartit l'écart entre
  elles, proportionnellement à leurs poids. À un total de 100 %, il n'y a pas d'écart, et l'action n'apparaît pas.
  **Supprimer** dans la même barre retire les lignes cochées, après confirmation.
- **Retirer** supprime une ligne, **Interroger la source** récupère la distribution des enrichisseurs, et **Importer un CSV**
  en charge une depuis un fichier. Retirer la dernière ligne efface la distribution à l'enregistrement.

### 📥 Importer une distribution depuis un CSV {: #importing-a-distribution-csv }

**Importer un CSV** attend un en-tête `name,weight`, puis une ligne par pays ou secteur, avec des poids en
pourcentage :

```csv
name,weight
USA,60
Italy,40
```

- Les **noms** doivent correspondre exactement, sans tenir compte de la casse ni des espaces environnants. Pays : un code ISO
  (`IT`, `ITA`) ou le nom dans votre langue. Secteurs : la clé du secteur (comme `Government Bonds`)
  ou le nom dans votre langue.
- Les **poids** vont de `0` à `100` et doivent totaliser 100 (à 0,005 point près) ; chaque nom apparaît
  une fois.
- L'import est **tout ou rien** : une seule ligne erronée le bloque. En cas de succès, il **remplace** toute la
  distribution.

!!! warning "Virgules décimales"

    Le séparateur, `,` ou `;`, est lu dans l'en-tête. Avec `,`, la ligne `Italy,12,5` est lue
    silencieusement comme `12`. Utilisez `;` partout (`name;weight`, puis `Italy;12,5`), mettez la valeur entre guillemets
    (`Italy,"12,5"`), ou écrivez `Italy,12.5`.

## 🧺 Modifier plusieurs actifs à la fois {: #bulk-edit }

Pour attribuer le même type, le même statut ou le même lien à tout un groupe d'actifs, sélectionnez-les au lieu de les
ouvrir un par un.

1. Sur la page **Actifs**, passez à la vue **tableau** et cochez les actifs. Ils peuvent se trouver dans n'importe lequel
   des trois tableaux (les vôtres, ceux des autres utilisateurs et ceux que vous suivez) ; la sélection les additionne. La vue
   en cartes n'a pas de sélection.
2. Dans la barre de sélection qui apparaît en bas de l'écran (elle reste là tant que des lignes sont sélectionnées, y compris après un enregistrement), cliquez sur **Modifier la sélection (N)** (sur un écran étroit, le bouton affiche simplement **Modifier**). La fenêtre **Modifier N actifs**
   s'ouvre à l'étape **Champs**.

### 🧩 Étape 1 : Champs {: #bulk-edit-fields }

Chaque champ démarre sur **Laisser tel quel** et indique ce que détiennent actuellement les actifs sélectionnés, avec des
décomptes : les types sous forme de badges (*ETF ×3*, *ETF actions ×1*…, les trois premiers et **+N** quand il y en a plus de
quatre), les unités, **Actif** et **Indice de référence** sous la forme *Oui ×4* et *Non ×1*, combien d'actifs ont une
icône et combien de liens différents. Les champs sont répartis en deux zones :

- **Détails et classification** : **Icône** (cliquez sur le cercle pour en choisir une), **URL utilisateur** et **Type**, le même menu que dans [le formulaire de l'actif](#choosing-the-asset-type).
- **Prix et statut** : **Unités par prix unitaire** (un nombre entier à partir de 1), **Actif** et
  **Indice de référence**, ces deux derniers avec trois choix : **Laisser tel quel**, **Oui**, **Non**.

Un champ que vous modifiez reçoit une puce **modifiée**, une ligne indiquant pour combien d'actifs il change (*Modification
pour 4 sur 5 · 1 l'a déjà*) et son propre **Annuler**, qui le remet sur **Laisser tel quel** ; **Tout annuler**, dans la barre
de titre, le fait pour tous les champs. La valeur que vous choisissez est la même pour tous les actifs, et **seul ce
qui change est envoyé** : un actif qui l'a déjà est laissé de côté.

!!! note "Retirer une icône ou un lien"

    Un champ **URL utilisateur** vide, ou aucune icône choisie, signifie **Laisser tel quel**. Pour retirer une icône ou un lien
    aux actifs qui en ont un, utilisez **Retirer l'icône** ou **Retirer l'URL** : un actif qui n'en a pas est
    laissé tel quel, et le résumé ne liste que les actifs qui changent. Choisir une icône annule un
    retrait d'icône ; pour un lien, appuyez à nouveau sur le bouton (le champ est désactivé entre-temps) ou utilisez
    **Annuler**. Le nom, la devise, les identifiants et le fournisseur ne figurent pas dans cette fenêtre, pas plus
    que la description et les distributions sectorielle et géographique : utilisez le
    [formulaire propre à l'actif](#editing-an-asset).

**Continuer vers le résumé** s'active dès qu'au moins un actif changerait. Une valeur d'unités qui n'est pas un nombre
entier à partir de 1 affiche une erreur et maintient le bouton désactivé.

### ⚡ Valider maintenant {: #bulk-edit-validate }

**⚡ Valider maintenant** est facultatif : il demande à LibreFolio ce qui se passerait, sans rien enregistrer, et
affiche la réponse en haut de la fenêtre. Lorsqu'il ne trouve rien, rien n'apparaît.

- 🟥 Les **blocages** viennent d'abord. Celui qui existe aujourd'hui : **« Indice » n'accepte pas de transactions**,
  avec les actifs qui en ont et leur nombre. Le champ reçoit une puce **bloquée**. Tant qu'un blocage
  subsiste, rien ne peut être enregistré.
- 🟧 Les **avertissements** n'empêchent jamais l'enregistrement. Celui qui existe aujourd'hui est un **changement de
  famille**, par exemple crowdfunding → ETF : il est autorisé, mais inhabituel. Un actif bloqué ne reçoit pas non plus
  d'avertissement.

Chaque bannière propose **Retirer de la modification**, qui sort ces actifs de ce changement (leurs puces restent dans la
liste, barrées, et le tableau derrière la fenêtre n'est pas touché), et un avertissement propose aussi **C'est bon**, qui
le ferme définitivement. Modifier un champ, ou les actifs, écarte la réponse, car elle portait sur autre chose.

### 📋 Étape 2 : Résumé {: #bulk-edit-summary }

**Continuer vers le résumé** lance la même vérification de lui-même et montre ce qui va changer : combien d'actifs
changent, combien par champ, et un tableau, une ligne par actif, **avant → après**, avec *déjà …*
là où l'actif a déjà la valeur. Un avertissement encore ouvert colore sa ligne en ambre ; un blocage, en rouge,
et désactive **Enregistrer**. Sur un téléphone, chaque actif est une carte au lieu d'une ligne de tableau.

**Retour** revient aux champs tels que vous les avez laissés. **Enregistrer N actifs** envoie tout en une fois, et
l'enregistrement est **tout ou rien** :

- Si tous les actifs passent, un message indique combien d'actifs et quels champs ont été mis à jour, et la
  liste se recharge. La fenêtre reste ouverte sur le résumé avec un **✓ Enregistré** vert à côté des boutons
  (**Annuler** devient **Fermer**) et votre sélection est conservée, de sorte que vous pouvez revenir en arrière avec **Retour** et modifier à nouveau
  les mêmes actifs ; la vérification disparaît dès que vous le faites.
- Si un actif ne passe pas (il a été supprimé entre-temps, par exemple), **rien n'est enregistré** : le résumé reste,
  une bannière rouge indique *aucun actif n'a été modifié* et nomme celui qui a tout arrêté. Retirez-le de la modification
  et enregistrez le reste, ou revenez en arrière.

Fermer la fenêtre sans enregistrer ne change rien et conserve votre sélection.

## 🧲 Fusionner des actifs en double

Si le même instrument a fini par donner deux actifs, chacun détient une partie de son historique. Pour en replier un
dans l'autre :

1. Sur la page **Actifs**, utilisez **Fusionner avec…** sur l'actif qui doit disparaître : le bouton de
   sa carte, ou le menu contextuel dans le tableau.
2. Choisissez l'actif à conserver (y compris les actifs inactifs) et cliquez sur **Continuer**. Pour un jour où les deux ont un prix,
   c'est le prix de l'actif conservé qui l'emporte ; de même pour son fournisseur de prix, s'il en a un.
3. Lisez **Ce qui est transféré** : les décomptes exacts de transactions, de prix et d'événements. Lorsque les deux actifs
   ont un code différent du même type, choisissez celui qui prévaut.
4. Cliquez sur **Fusionner et supprimer**. L'actif à fusionner est supprimé ; cette action est irréversible.

Aucun identifiant n'est perdu : chaque code de l'actif supprimé remplit un champ vide de l'actif conservé ou rejoint
ses **Autres identifiants**. Les événements identiques sont fusionnés.

Pendant un import, lorsque deux de vos actifs portent l'ISIN d'un titre, la carte **Résoudre les actifs** de l'assistant d'importation indique *Deux
actifs enregistrés correspondent à ce titre* et propose **Fusionner**. La seule correspondance des noms ne déclenche jamais cette proposition de fusion.

## 🔗 Voir aussi

- 📊 **[Page de détail de l'actif](detail/index.md)** — Consulter et analyser les données de l'actif
- 👤 **[Profil](detail/profile.md)** — Le profil de l'actif et ses enrichisseurs
- 🔌 **[Fournisseurs](providers/index.md)** — Les fournisseurs de prix disponibles
- 🧬 **[Identité de l'actif](../../developer/frontend/components/features/asset-identity.md)** — Pour les développeurs : le fonctionnement des identifiants, des comparaisons de fournisseurs et des fusions
