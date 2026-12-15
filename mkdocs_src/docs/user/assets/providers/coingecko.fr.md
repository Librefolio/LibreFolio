# <img src="https://www.coingecko.com/favicon.ico" alt=""> CoinGecko

CoinGecko fournit les prix des cryptomonnaies : bitcoin, ether, stablecoins et des milliers de jetons, dans votre propre devise. C'est aussi une source de leur [profil](#profile) : ce qu'est la pièce, son site web, sa capitalisation boursière. Les deux nécessitent un compte CoinGecko gratuit et sa clé API, qu'un administrateur configure une fois pour toute l'instance.

**[Powered by CoinGecko](https://www.coingecko.com/)**

## 🔍 Ce qu'il propose

- **Prix actuel** : le dernier prix de la pièce, dans la devise que vous avez choisie pour l'actif. LibreFolio le redemande toutes les 30 minutes par défaut.
- **Historique** : un cours de clôture par jour. Les cryptomonnaies se négocient 24 h/24 : la clôture de chaque jour est le prix à minuit UTC.
- **Recherche** : par nom ou symbole (« bitcoin », « BTC »), les plus grosses pièces en premier.
- **Détails** : le nom, le type (Crypto), le logo et le symbole comme ticker.
- **Profil** : la description, le site web et les autres données de l'onglet **Profil** ([ci-dessous](#profile)).

## 🔑 Ce qu'il vous faut

- **Un compte CoinGecko gratuit** avec une clé API **Demo** ([comment l'obtenir et la configurer](../../settings/coingecko-key.md)). Aucune carte bancaire n'est nécessaire. Le forfait Demo autorise 10 000 appels par mois et 100 par minute ([les forfaits de CoinGecko](https://www.coingecko.com/en/api/pricing)) : largement suffisant pour un portefeuille personnel (voir [Crédits](#credits)).
- **Un administrateur** saisit la clé dans **Paramètres › Plugins**, sur la carte **CoinGecko** sous **Paramètres partagés** : **Clé API**, et **Offre** « Demo (gratuite) ». L'environnement du serveur peut la définir à la place (`LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY`). La clé est un [secret](../../settings/plugins/secrets.md#secrets) : une fois enregistrée, personne ne peut la relire.
- **Un LibreFolio auto-hébergé.** CoinGecko est destiné aux instances que vous exploitez vous-même ([pourquoi](#self-hosted)) ; un service hébergé peut le désactiver.

Tant que la clé n'est pas configurée, CoinGecko est [à configurer](../../settings/plugins/status.md#configured) : sa pastille dans **Rechercher en ligne** est désactivée, vous ne pouvez pas l'affecter à un actif et aucun profil n'en est lu.

## ✏️ Le configurer

**Rechercher en ligne** le configure pour vous : recherchez « bitcoin » et choisissez le résultat CoinGecko. LibreFolio renseigne le nom, le type et la devise, ainsi que le symbole de la pièce comme ticker. L'identifiant CoinGecko (`coingecko:bitcoin`) rejoint les autres identifiants de l'actif.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="coingecko-search" alt="La fenêtre Ajouter un actif : Recherche en ligne de « bitcoin » avec trois résultats CoinGecko — Bitcoin, Wrapped Bitcoin et Bitcoin Cash — chacun avec son ID CoinGecko, sa devise et son type" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

À la main, dans **Affectation du fournisseur** :

1. Choisissez **CoinGecko** comme **Fournisseur**.
2. Saisissez l'**ID CoinGecko** de la pièce : le nom que CoinGecko lui donne, par exemple `bitcoin`, `ethereum` ou `usd-coin`. C'est la dernière partie de l'adresse de la pièce sur coingecko.com (`coingecko.com/en/coins/bitcoin`).
3. Dans **Devise du prix**, choisissez la devise propre à l'actif (EUR par défaut). Elle doit être la devise de l'actif : un prix dans une autre devise n'est pas enregistré.

### ⭐ Votre devise préférée {: #preferred-currency }

La recherche affiche chaque pièce dans une seule devise. Choisissez-la comme **Devise préférée** sur la carte **CoinGecko** sous **Prix** dans **Paramètres › Plugins**, ou avec **Configurer** à côté du fournisseur dans la boîte de dialogue de l'actif (EUR par défaut). C'est un réglage personnel : il ne modifie que vos propres recherches, jamais un prix ni un actif que vous possédez déjà.

## 👤 Le profil {: #profile }

CoinGecko est aussi un [enrichisseur](../detail/profile/enrichers.md) : une source qui remplit l'onglet **Profil** de la page d'un actif, **pour les cryptomonnaies uniquement**. Il lit :

| Élément | Ce que vous obtenez |
|---|---|
| **Description** | Le texte propre à CoinGecko, en anglais |
| **Site web** | La page d'accueil de la pièce, sous forme de lien |
| **Date de lancement** | Le jour du lancement de la pièce : le jour de son premier bloc. Beaucoup de jetons n'en ont pas |
| **Capitalisation boursière** | Dans la devise que vous choisissez ([ci-dessous](#market-cap-currency)), datée selon le jour de CoinGecko. Elle suit la lecture hebdomadaire, pas le prix. CoinGecko écrit 0 lorsqu'il ne la connaît pas : LibreFolio n'affiche alors rien |
| **Catégories** | Les termes propres à CoinGecko, tous, sous forme d'un seul texte. Ils mélangent différentes choses : les types de pièces, les écosystèmes dans lesquels elle évolue, les indices qui la détiennent |

Il ne remplit jamais la **forme juridique** ni l'offre de la pièce : CoinGecko n'indique pas la première, et le profil n'a pas d'emplacement pour la seconde. Ce que CoinGecko ne fournit pas reste vide.

### 🔎 Lier à une pièce

Ouvrez la fenêtre **Enrichisseurs** depuis le formulaire de l'actif ([Choisir les enrichisseurs](../detail/profile/enrichers.md#choose-enrichers)) :

- **Une pièce dont CoinGecko fournit déjà le prix** est reconnue immédiatement, à l'ouverture de la fenêtre. CoinGecko figure dans **Enrichisseurs choisis** déjà lié, avec la devise de ses prix ; sur un actif qui possède déjà d'autres enrichisseurs, il attend dans **Pas dans la liste**, avec **+**.
- **Toute autre pièce** (dont le prix provient d'un autre fournisseur ou est saisi à la main) : utilisez **Rechercher en ligne** et saisissez son nom ou son symbole. Beaucoup de pièces partagent un symbole : vérifiez le nom avant d'en ajouter une.
- **À la main** : l'identifiant est l'**ID CoinGecko**, le même que pour les prix (`bitcoin`). **Tester la liaison** indique quelle pièce il trouve.

Ensuite, choisissez **Utiliser ces enrichisseurs** et enregistrez l'actif. Dès lors, le profil est lu une fois par semaine, ainsi que lorsque vous appuyez sur **[Réaligner](../detail/profile/realign.md)**.

### 💶 Devise de la capitalisation boursière {: #market-cap-currency }

Ouvrez la ligne de CoinGecko dans la fenêtre **Enrichisseurs** (✏️, **Modifier la liaison**) et choisissez **Devise de la capitalisation**. Elle est en EUR par défaut, ou dans la devise des prix lorsque CoinGecko fournit le prix de la pièce. Elle ne modifie que la capitalisation boursière, jamais un prix.

## 📅 Un an d'historique {: #one-year }

Le forfait Demo gratuit donne les **365 derniers jours** de prix, pas plus. Lorsque vous demandez un point de départ plus ancien (un nouvel actif demande tout son historique), LibreFolio enregistre l'année qu'il obtient et le résultat de la synchronisation indique à partir de quel jour les prix commencent.

Les prix enregistrés par LibreFolio restent : l'historique s'allonge d'un jour chaque jour. Pour les années antérieures :

1. Trouvez les anciens cours quotidiens ailleurs, par exemple sur le site d'une plateforme d'échange ou dans un tableur que vous conservez.
2. Ouvrez l'actif, puis l'[Éditeur de données](../detail/data-editor.md).
3. Chargez-les avec **Importer CSV** ([comment](../detail/data-editor.md#import-from-csv)).

Un forfait CoinGecko payant donne plus d'historique : deux ans avec Basic, jusqu'en 2013 à partir d'Analyst. Renseignez sa clé et choisissez le forfait « Pro (payante) ».

## 🪙 Crédits {: #credits }

Chaque appel à CoinGecko consomme un crédit du compte. LibreFolio demande le prix actuel de **tous vos actifs CoinGecko en un seul appel**, de sorte que le coût dépend peu du nombre d'actifs que vous détenez. Avec l'actualisation par défaut de 30 minutes, un mois de prix coûte environ :

| Actifs CoinGecko | 5 | 20 | 50 |
|---|---|---|---|
| Crédits par mois | ~1 800 | ~2 700 | ~4 400 |

Pour en consommer moins, un administrateur peut définir une **Actualisation du prix** plus longue (60, 120 ou 240 minutes) sur la carte **CoinGecko** sous **Prix** dans **Paramètres › Plugins**. Le [tableau de bord développeur](https://www.coingecko.com/en/developers/dashboard) de CoinGecko indique l'utilisation exacte du compte.

LibreFolio tient son propre décompte : le bloc **Appels** de la carte **CoinGecko** sous **Paramètres partagés** affiche les appels de cette instance, et un administrateur peut plafonner chaque fenêtre, par exemple fixer le plafond mensuel sous les crédits du forfait (voir **Appels et leurs limites** dans [Paramètres des plugins](../../settings/plugins/index.md)). Le mois de CoinGecko peut recommencer un autre jour que celui de LibreFolio, les deux décomptes peuvent donc différer.

Le [profil](#profile) consomme les mêmes crédits, en dehors du tableau :

- **La lecture hebdomadaire : un crédit par pièce**, environ 4 à 5 par mois pour chaque pièce liée au profil CoinGecko. Une lecture que vous demandez (**Réaligner**, **Demander**) coûte autant, sauf si les mêmes données ont déjà été lues dans la dernière heure.
- **Un crédit chaque fois que LibreFolio demande à CoinGecko quelle est une pièce** : lorsque la fenêtre **Enrichisseurs** la reconnaît, pour chaque recherche et pour chaque **Tester la liaison**.

Les prix et le profil sont comptés ensemble dans ce bloc **Appels**. Lorsqu'une limite y est atteinte, LibreFolio n'effectue plus d'appels à CoinGecko, ni pour les prix ni pour le profil, jusqu'à ce que la fenêtre de la limite recommence : les recherches et les tests sont aussi refusés, et vous pouvez réessayer plus tard. Ce qui est déjà enregistré reste.

## 🏷️ Conditions et attribution {: #attribution }

Les prix et les données de profil appartiennent à CoinGecko, sous les [conditions d'utilisation de l'API de CoinGecko](https://www.coingecko.com/en/api_terms) : celui qui crée la clé les accepte. Lisez-les. Entre autres, elles déconseillent de conserver les données de CoinGecko, alors que LibreFolio enregistre chaque prix qu'il récupère et chaque valeur de profil qu'il lit, quelle qu'en soit la source. Elles demandent aussi que les données soient affichées avec la mention **«Powered by CoinGecko»** et un lien vers son site. LibreFolio l'affiche sur les pages propres à CoinGecko : en haut de cette page et sur la carte de CoinGecko sous **Prix** dans **Paramètres › Plugins**. Les pages de l'actif, y compris son onglet **Profil**, ne le répètent pas : un actif CoinGecko porte l'icône de CoinGecko, et sa page renvoie à la pièce sur coingecko.com.

### 🏠 Instances auto-hébergées {: #self-hosted }

Les prix et le profil de CoinGecko sont destinés aux instances auto-hébergées, celles que vous exploitez vous-même. Rien dans le code de LibreFolio ne les bloque ailleurs. L'administrateur qui active CoinGecko pour un service payant ou hébergé, ou qui utilise un forfait CoinGecko payant, est responsable du respect des conditions de CoinGecko.

## ⚠️ Limites

- **Un an d'historique** avec le forfait gratuit ([ci-dessus](#one-year)).
- **Pas de volume** : le volume de CoinGecko cumule celui de toutes les plateformes d'échange, c'est pourquoi LibreFolio ne l'utilise pas.
- **Les prix très faibles** conservent leurs 15 premiers chiffres significatifs, quel que soit le nombre de zéros après la virgule : une pièce valant 0,0000000000001234 est enregistrée telle quelle.
- **Le profil est réservé aux cryptomonnaies** : CoinGecko n'est proposé comme enrichisseur pour aucun autre type d'actif.
- **La clé est celle de l'instance** : les actifs CoinGecko, les prix et le profil de chaque utilisateur consomment les crédits du même compte.

## 🔗 Voir aussi

- 🔌 **[Fournisseurs d'actifs](index.md)** — Comparez les fournisseurs
- 👤 **[Profil](../detail/profile/index.md)** — L'onglet Profil, ses enrichisseurs et le moment où ils lisent
- 🔑 **[Obtenir et configurer la clé CoinGecko](../../settings/coingecko-key.md)** — De l'absence de compte au premier prix
- 🧩 **[Paramètres des plugins](../../settings/plugins/index.md)** — La clé, le forfait et votre devise préférée
- ✏️ **[Éditeur de données](../detail/data-editor.md)** — Importer les anciens prix
- 🛠️ **Pour les développeurs : [Fournisseur CoinGecko](../../../developer/backend/assets/provider_coingecko.md)** — Le SDK, les clôtures quotidiennes et les erreurs
- 🛠️ **Pour les développeurs : [l'enrichisseur CoinGecko](../../../developer/architecture/patterns/enricher_plugin_guide/core.md#coingecko)** — Le profil, sur le même compte
