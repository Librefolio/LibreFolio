# 🔑 Obtenir et définir la clé CoinGecko

[CoinGecko](../assets/providers/coingecko.md) valorise vos cryptomonnaies et peut remplir son
[profil](../assets/providers/coingecko.md#profile). Il lui faut une clé API : une clé gratuite suffit. Cette
page vous guide de l'absence de compte jusqu'au premier cours, en cinq étapes. Pour configurer la clé, il faut un
**administrateur** de votre LibreFolio.

## 💶 Combien ça coûte {: #cost }

Rien. Un compte CoinGecko est gratuit et ne demande **aucune carte bancaire**. Son offre **Demo** autorise 10 000 appels par mois et
100 par minute ([les offres de CoinGecko](https://www.coingecko.com/en/api/pricing)). Avec un portefeuille habituel et les paramètres
par défaut, LibreFolio en utilise environ 2 700 par mois pour les cours, plus 4 à 5 pour chaque cryptomonnaie dont il lit
le profil : voir les [crédits](../assets/providers/coingecko.md#credits).

## 1️⃣ Créer le compte {: #account }

1. Ouvrez [les offres API de CoinGecko](https://www.coingecko.com/en/api/pricing).
2. Sous **Demo**, choisissez **Start for Free** et inscrivez-vous.

Le guide de CoinGecko, [Setting Up Your API Key](https://docs.coingecko.com/docs/setting-up-your-api-key), montre ses
écrans étape par étape.

## 2️⃣ Créer la clé {: #key }

1. Ouvrez le [Developer Dashboard](https://www.coingecko.com/en/developers/dashboard) de votre compte.
2. Choisissez **+ Add New Key**.
3. Copiez la clé. Gardez-la pour vous : c'est le mot de passe de l'API de votre compte CoinGecko.

## 3️⃣ La saisir dans LibreFolio {: #set }

En tant qu'administrateur :

1. Ouvrez **Paramètres › Plugins**.
2. Sous **Paramètres partagés**, trouvez la carte **CoinGecko** : c'est le compte CoinGecko que tous les plugins CoinGecko utilisent.
3. Collez la clé dans **Clé API**, laissez **Offre** sur «Demo (gratuite)», puis **Enregistrer**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko" alt="La carte CoinGecko sous Paramètres partagés, avant la saisie de la clé"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le badge de la carte passe de **À configurer** à **Configuré**, et la clé apparaît comme **Définie**. La clé est un
[secret](plugins/secrets.md#secrets) : une fois enregistrée, personne ne peut la relire, pas même un administrateur. Pour la changer, collez-en une
nouvelle.

!!! tip "Plutôt côté serveur"

    Celui qui exploite le serveur peut définir la clé dans l'environnement, `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY` (et
    `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_PLAN`, `demo` ou `pro`). Le champ ne peut alors plus être modifié depuis la page
    ([défini par le serveur](plugins/personal-and-instance.md#set-by-the-server)).

## 4️⃣ L'essayer {: #try }

1. Ouvrez **Actifs** et créez un nouvel actif.
2. Dans **Rechercher en Ligne**, tapez «bitcoin» : la pastille CoinGecko est désormais active, et ses résultats figurent parmi les autres.
3. Choisissez **Bitcoin**. LibreFolio renseigne le nom, le type et la devise, puis lance **Tester la Configuration** :
   un cours et quelques jours d'historique signifient que la clé fonctionne.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="coingecko-search" alt="Rechercher en ligne avec les résultats CoinGecko pour bitcoin"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Lorsque vous créez l'actif, LibreFolio charge son historique : la dernière année sur l'offre Demo
([pourquoi](../assets/providers/coingecko.md#one-year)).

## 5️⃣ Surveiller les crédits {: #credits }

- Le [Developer Dashboard](https://www.coingecko.com/en/developers/dashboard) de CoinGecko indique combien d'appels la clé
  a consommés ce mois-ci.
- LibreFolio les compte aussi : le bloc **Appels** de la carte **CoinGecko** sous **Paramètres partagés**, dans **Paramètres ›
  Plugins**, affiche les appels de cette instance pour la minute, l'heure, le jour, la semaine et le mois en cours, et un administrateur peut définir une limite
  pour chacun (voir [Appels et leurs limites](plugins/calls.md)). Le mois de CoinGecko peut commencer un autre jour que
  celui de LibreFolio (le 1er, UTC) : les deux décomptes peuvent différer, et le tableau de bord de CoinGecko affiche le décompte du compte.
- Vous êtes à court de crédits ? Un administrateur peut définir un intervalle de **Actualisation du prix** plus long (60, 120 ou 240 minutes) sur la carte CoinGecko
  sous **Prix** dans **Paramètres › Plugins** : les cours sont mis à jour moins souvent, et les crédits durent plus longtemps.

## ⚠️ Bon à savoir {: #limits }

- **Un an d'historique** sur l'offre gratuite : chargez les cours plus anciens avec **Importer CSV** dans l'[Éditeur de données](../assets/detail/data-editor.md#import-from-csv) de l'actif.
- **Pour les instances auto-hébergées** : CoinGecko est destiné aux instances que vous exploitez vous-même ; un service hébergé peut le désactiver.
  Celui qui l'active pour un service payant ou hébergé est responsable du respect des conditions de CoinGecko
  ([détails](../assets/providers/coingecko.md#self-hosted)).
- **Les données sont celles de CoinGecko**, sous [ses conditions d'utilisation de l'API](https://www.coingecko.com/en/api_terms) : celui qui crée la clé
  les accepte. LibreFolio attribue à CoinGecko la mention «Powered by CoinGecko», comme les conditions le demandent
  ([où](../assets/providers/coingecko.md#attribution)).
- **Une clé pour toute l'instance** : les actifs, les cours et le profil CoinGecko de chaque utilisateur consomment les crédits du même compte.

## 🔗 Voir aussi

- 🦎 **[CoinGecko](../assets/providers/coingecko.md)** — Ce que le fournisseur propose, l'année d'historique, les crédits
- 🧩 **[Paramètres des plugins](plugins/index.md)** — Secrets, paramètres définis par le serveur, «à configurer»
