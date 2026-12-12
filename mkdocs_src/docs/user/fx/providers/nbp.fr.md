# <img src="https://nbp.pl/favicon.ico" alt="" width="32"> Narodowy Bank Polski (NBP)

Le fournisseur **Narodowy Bank Polski (NBP)** récupère les taux de change moyens publiés par la banque centrale de Pologne, cotés face au złoty (PLN), avec un historique remontant à 2002. Il couvre 148 devises : 32 devises chaque jour ouvrable, et 116 devises plus rares une fois par semaine, parmi lesquelles la plupart des devises d'Afrique, d'Asie et d'Amérique latine.

## 📊 Capacités

- ✅ **Cours actuel** : taux moyen quotidien pour 32 devises, hebdomadaire pour 116
- ✅ **Historique** : depuis le 2 janvier 2002
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : PLN 🇵🇱
- **Fréquence de mise à jour** : chaque jour ouvrable polonais (tableau A) ; une fois par semaine, généralement le mercredi (tableau B)
- **Clé API** : non requise

## 💰 Devises prises en charge

- **Quotidiennes (tableau A, 32)** : USD, EUR, GBP, CHF, JPY, CAD, AUD, NZD, SEK, NOK, DKK, ISK, CZK, HUF, RON, TRY, UAH, ILS, ZAR, BRL, MXN, CLP, CNY, HKD, SGD, INR, IDR, KRW, MYR, PHP, THB, XDR
- **Hebdomadaires (tableau B, 116)** : presque toutes les autres devises du monde, par exemple NGN, KES, EGP, MAD, SAR, AED, KZT, VND, PKR, ARS, COP, PEN, RUB

## 📝 Remarques importantes

- **Format des cotations** : złoty pour une unité de la devise étrangère (par ex. 1 USD = 4.0176 PLN le 19 novembre 2026). LibreFolio normalise le taux en arrière-plan.
- **Devises hebdomadaires** : les 116 devises du tableau B ont un taux par semaine. Entre deux publications, le dernier taux est le seul disponible. Certaines devises aujourd'hui quotidiennes (CNY, BRL, INR et d'autres) étaient hebdomadaires avant 2008 ou 2011.
- **Des sauts bien réels** : quelques taux connaissent un saut lorsque la NBP est passée d'une parité officielle à un taux de marché (le dollar libérien et le dinar irakien en 2004, le rial iranien en 2026).
- **Changements de devise** : le bolívar vénézuélien antérieur à octobre 2021 est converti en nouveau bolívar (1 nouveau = 1 000 000 anciens) ; la livre syrienne commence en janvier 2026, lorsque son échelle a changé.
- **Rouble russe** : le taux RUB est celui publié par la NBP, et non celui de la Banque centrale de Russie.
- **Le droit de tirage spécial (XDR) du FMI** : fourni parmi les devises quotidiennes. C'est l'unité de compte du FMI, un panier composé de USD, EUR, CNY, JPY et GBP.
- **Source et conditions** : la documentation de l'API de la NBP indique «All rights reserved». LibreFolio télécharge les taux uniquement pour votre propre instance. La description du fournisseur indique sa source : « Source : Narodowy Bank Polski ».
- **L'historique complet prend environ 40 secondes** lors du premier téléchargement.
