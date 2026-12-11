# <img src="https://ecos.bok.or.kr/favicon.ico" alt="" width="32"> Banque de Corée (BOK)

Le fournisseur **Banque de Corée (BOK)** récupère les taux de change quotidiens publiés par la banque centrale de Corée, cotés contre le won (KRW) : les taux de base du dollar américain et du yuan, ainsi que les taux de 41 autres devises, dont beaucoup en Asie et au Moyen-Orient. Il nécessite une clé API gratuite fournie par la banque : [voir ci-dessous](#key).

## 📊 Capacités

- ✅ **Prix actuel** : taux quotidien, jours ouvrés coréens
- ✅ **Historique** : USD depuis 1964 ; la plupart des principales devises depuis les années 1970–1990 ; 22 devises depuis 2015 ; CNY depuis 2016
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : KRW 🇰🇷
- **Fréquence de mise à jour** : chaque jour ouvré coréen
- **Clé API** : requise (gratuite) : [Obtenir la clé API](#key)

## 💰 Devises prises en charge

43 devises, toutes cotées contre le KRW :

- **Principales** : USD 🇺🇸, EUR 🇪🇺, JPY 🇯🇵, GBP 🇬🇧, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿, CNY 🇨🇳, HKD 🇭🇰
- **Asie** : TWD 🇹🇼, SGD 🇸🇬, THB 🇹🇭, MYR 🇲🇾, IDR 🇮🇩, PHP 🇵🇭, VND 🇻🇳, BND 🇧🇳, INR 🇮🇳, PKR 🇵🇰, BDT 🇧🇩, MNT 🇲🇳, KZT 🇰🇿
- **Europe** : SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰, HUF 🇭🇺, PLN 🇵🇱, CZK 🇨🇿, RUB 🇷🇺, TRY 🇹🇷
- **Moyen-Orient et Afrique** : SAR 🇸🇦, QAR 🇶🇦, AED 🇦🇪, KWD 🇰🇼, BHD 🇧🇭, JOD 🇯🇴, ILS 🇮🇱, EGP 🇪🇬, ZAR 🇿🇦
- **Amériques** : MXN 🇲🇽, BRL 🇧🇷, ARS 🇦🇷

## 📝 Remarques importantes

- **Format des cotations** : won par unité de devise étrangère (par ex. 1 USD = 1331,1 KRW le 19 novembre 2026) ; le yen, la roupie indonésienne et le dong sont cotés pour 100 unités. LibreFolio normalise le taux en arrière-plan.
- **Quels taux** : les taux de l'USD et du CNY sont les taux de base de la banque ; les autres sont des taux d'arbitrage que la banque construit à partir de ceux-ci.
- **Deux décimales** : les petites devises évoluent par paliers grossiers : le tögrög mongol (0,37 KRW) par paliers d'environ 3 %, le peso argentin par paliers d'environ 1 %.
- **Rouble russe** : le taux RUB est celui publié par la Banque de Corée, et non celui de la Banque centrale de Russie.
- **Source et conditions** : les conditions d'utilisation sont acceptées au moment de la demande de clé et ne pouvaient pas être consultées au préalable. LibreFolio télécharge les taux pour votre propre instance uniquement. La description du fournisseur nomme la source : « Source : Bank of Korea (ECOS) ».

## 🔑 Obtenir la clé API {: #key }

Le service de données de la banque, ECOS, exige une clé, et celle-ci est gratuite.

1. Ouvrez le site ECOS Open API : [ecos.bok.or.kr/api](https://ecos.bok.or.kr/api/), et inscrivez-vous pour demander une clé d'authentification. Gardez-la privée : elle vous appartient.
2. Un **administrateur** de votre LibreFolio la définit, de l'une ou l'autre manière :
    - dans les paramètres des plugins de l'instance, pour le fournisseur FX **BOK**, le champ **Clé API** ;
    - ou avec la variable d'environnement `LIBREFOLIO_PLUGIN_FX_BOK_API_KEY`, qui **verrouille** alors le champ.

   Fonctionnement des paramètres des plugins et des variables : [Paramètres des plugins](../../settings/plugins/index.md) (manuel utilisateur) et [Paramètres des plugins](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings) (administrateur). La clé est un [secret](../../settings/plugins/secrets.md#secrets).

Tant que la clé n'est pas définie, BOK est [à configurer](../../settings/plugins/status.md#configured) : dans la fenêtre des routes d'une paire
(par exemple KRW → USD), sa route est grisée, et un clic dessus indique que la clé API ECOS de la Banque de Corée est manquante ;
le bouton **Configurer** dont dispose un administrateur y ouvre le même champ **Clé API**. La synchronisation n'appelle pas la banque.
