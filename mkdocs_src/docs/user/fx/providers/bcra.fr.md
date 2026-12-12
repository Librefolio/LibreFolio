# <img src="https://www.bcra.gob.ar/wp-content/uploads/cropped-favicon-bcra-192x192.png" alt="" width="32"> Banco Central de la República Argentina (BCRA)

Le fournisseur **Banco Central de la República Argentina (BCRA)** récupère les taux de change quotidiens publiés par la banque centrale argentine, cotés par rapport au peso argentin (ARS), avec un historique remontant à 2002. Pour le dollar américain, il utilise le taux de référence officiel de « Comunicación A 3500 ».

## 📊 Capacités

- ✅ **Cours actuel** : taux quotidien, jours ouvrés argentins
- ✅ **Historique** : depuis le 4 mars 2002 (certaines devises commencent plus tard)
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : ARS 🇦🇷
- **Fréquence de mise à jour** : chaque jour ouvré argentin
- **Clé API** : non requise

## 💰 Devises prises en charge

Une liste fixe de 33 devises, toutes cotées par rapport à l'ARS :

- **Amériques** : USD 🇺🇸, BRL 🇧🇷, CLP 🇨🇱, UYU 🇺🇾, PYG 🇵🇾, BOB 🇧🇴, PEN 🇵🇪, COP 🇨🇴, MXN 🇲🇽, CAD 🇨🇦, NIO 🇳🇮, AWG 🇦🇼
- **Europe** : EUR 🇪🇺, GBP 🇬🇧, CHF 🇨🇭, SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰, CZK 🇨🇿, RSD 🇷🇸, RUB 🇷🇺, TRY 🇹🇷
- **Asie et Océanie** : JPY 🇯🇵, CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, INR 🇮🇳, VND 🇻🇳, ILS 🇮🇱, AUD 🇦🇺, NZD 🇳🇿
- **Afrique** : ZAR 🇿🇦
- **International** : XDR, le droit de tirage spécial (DTS) du FMI, une unité de compte fondée sur un panier composé de USD, EUR, CNY, JPY et GBP

## 📝 Notes importantes

- **Format des cotations** : pesos par unité de devise étrangère (par ex. 1 USD = 1562.99 ARS le 19 novembre 2026). LibreFolio normalise le taux en arrière-plan.
- **Le dollar américain** correspond au taux de référence de « Comunicación A 3500 », dont la méthode a changé le 1er janvier 2026 (moyennes pondérées des transactions réelles).
- **Les autres devises** sont cotées aux taux propres à la banque, calculés à partir d'un autre taux du dollar que la banque publie. La plupart des années, les deux taux du dollar restent à moins de 1 % l'un de l'autre, mais ils peuvent différer de quelques pour cent (jusqu'à 15 % en 2002, 6 % en 2018).
- **Conditions d'utilisation** : le BCRA autorise l'utilisation de ses données à des fins informatives, éducatives ou académiques, en citant la banque, et non à des fins commerciales sans autorisation. Le fournisseur est destiné à votre propre instance : LibreFolio ne télécharge les taux que pour vous. La description du fournisseur cite la source : « Source : Banco Central de la República Argentina ».
- **Rouble russe** : le taux RUB est celui publié par le BCRA, et non celui de la Banque centrale de Russie.
- **Données irrégulières** : certains jours, la banque indique deux fois une devise avec deux taux différents. LibreFolio exclut ce jour pour cette devise plutôt que de deviner.
- **L'historique complet prend environ 12 secondes par devise** lors du premier téléchargement.
