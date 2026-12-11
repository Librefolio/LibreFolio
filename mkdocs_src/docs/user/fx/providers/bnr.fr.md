# <img src="https://www.bnr.ro/favicon.ico" alt="" width="32"> Banque nationale de Roumanie (BNR)

Le fournisseur **Banque nationale de Roumanie (BNR)** récupère les taux de référence quotidiens publiés par la banque centrale roumaine, cotés contre le leu roumain (RON), avec un historique remontant à 2005. Outre les principales devises, il fournit plusieurs devises d'Europe de l'Est et du Moyen-Orient : le leu moldave, la hryvnia ukrainienne, le dinar serbe, la livre égyptienne et le dirham des Émirats arabes unis.

## 📊 Fonctionnalités

- ✅ **Prix actuel** : taux de référence quotidien, jours ouvrés en Roumanie
- ✅ **Historique** : depuis janvier 2005 (certaines devises commencent plus tard)
- ❌ **Recherche** : aucune recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : RON 🇷🇴
- **Fréquence de mise à jour** : chaque jour ouvré en Roumanie
- **Clé API** : non requise

## 💰 Devises prises en charge

39 devises, toutes cotées contre le RON :

- **Principales** : EUR 🇪🇺, USD 🇺🇸, GBP 🇬🇧, CHF 🇨🇭, JPY 🇯🇵, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Europe** : PLN 🇵🇱, HUF 🇭🇺, CZK 🇨🇿, DKK 🇩🇰, SEK 🇸🇪, NOK 🇳🇴, ISK 🇮🇸, RSD 🇷🇸, MDL 🇲🇩, UAH 🇺🇦, TRY 🇹🇷, RUB 🇷🇺
- **Anciennes devises** : BGN 🇧🇬 (jusqu'en 2025), HRK 🇭🇷 (jusqu'en 2022), SKK 🇸🇰 (2007–2008)
- **Asie, Moyen-Orient et Afrique** : CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, INR 🇮🇳, IDR 🇮🇩, KRW 🇰🇷, MYR 🇲🇾, PHP 🇵🇭, THB 🇹🇭, ILS 🇮🇱, AED 🇦🇪, EGP 🇪🇬, ZAR 🇿🇦
- **Amériques** : BRL 🇧🇷, MXN 🇲🇽

## 📝 Notes importantes

- **Format des cotations** : le nombre de lei par unité de devise étrangère (par exemple 1 EUR = 5.3442 RON le 19 novembre 2026) ; le forint, le yen, le won, la roupie indonésienne et la couronne islandaise sont cotés pour 100 unités. LibreFolio normalise le taux en arrière-plan.
- **Dates de début plus tardives** : AED, BRL, CNY et d'autres commencent en 2009 ; HKD, IDR, ILS et d'autres en septembre 2024.
- **Rouble russe** : le taux RUB est celui publié par la Banque nationale de Roumanie, et non celui de la Banque centrale de Russie.
- **Le droit de tirage spécial (XDR) du FMI** : traité comme une devise. C'est l'unité de compte du FMI, un panier composé de USD, EUR, CNY, JPY et GBP.
- **Non fourni** : l'or (XAU).
- **Source et conditions d’utilisation** : les conditions d’utilisation n’ont pas pu être lues sur le site de la banque. LibreFolio télécharge les taux uniquement pour votre propre instance. La description du fournisseur indique la source : « Source : National Bank of Romania ».
