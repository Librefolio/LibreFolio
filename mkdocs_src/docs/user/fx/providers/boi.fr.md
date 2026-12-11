# <img src="https://www.boi.org.il/favicon.ico" alt="" width="32"> Banque d'Israël (BOI)

Le fournisseur **Banque d'Israël (BOI)** récupère les taux de change représentatifs publiés par la banque centrale d'Israël, cotés contre le nouveau shekel (ILS), avec un historique remontant à 1986. Outre les principales devises, il fournit le dinar jordanien et la livre égyptienne.

## 📊 Fonctionnalités

- ✅ **Cours actuel** : taux représentatif quotidien, jours ouvrés en Israël
- ✅ **Historique** : depuis janvier 1986 (EUR depuis janvier 1999)
- ❌ **Recherche** : aucune recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : ILS 🇮🇱
- **Fréquence de mise à jour** : jours ouvrés en Israël
- **Clé API** : non requise

## 💰 Devises prises en charge

13 devises, toutes cotées contre l'ILS :

- **Principales** : USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺
- **Nordiques** : SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰
- **Région** : JOD 🇯🇴, EGP 🇪🇬
- **Afrique** : ZAR 🇿🇦

## 📝 Remarques importantes

- **Format des cotations** : shekels pour une unité de la devise étrangère (par ex. 1 USD = 3,282 ILS le 19 novembre 2026) ; le yen est coté pour 100 yens. LibreFolio normalise le taux en interne.
- **Historique depuis 1986** : les séries de la banque remontent plus loin, mais entre 1980 et 1985, elles comportent des valeurs en anciens shekels pendant de nombreux jours ; LibreFolio commence donc en janvier 1986. Quelques jours erronés isolés peuvent encore apparaître (JOD le 4 mars 1991 et le 7 octobre 2002).
- **La livre libanaise n'est pas prise en charge** : la banque la publie pour 10 livres avec quatre décimales, de sorte que son taux bondit d'environ 30 % à chaque palier.
- **Conditions** : la Banque d'Israël n'autorise pas la copie ou la publication de ses données sans son consentement écrit. Le fournisseur est destiné à votre propre instance : LibreFolio télécharge les taux pour vous uniquement. La description du fournisseur indique la source : « Source : Bank of Israel ».
