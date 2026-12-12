# <img src="https://www.bcb.gov.br/favicon.ico" alt=""> Banco Central do Brasil (BCB)

Le fournisseur **Banco Central do Brasil (BCB)** récupère le bulletin de clôture PTAX que la Banque centrale du Brésil publie chaque jour ouvrable au Brésil : environ 150 devises cotées face au dollar américain (USD), ainsi que le real brésilien (BRL). Comme la Banca d'Italia, il couvre presque toutes les devises du monde, de sorte qu'une devise comme le naira nigérian ou le shilling kényan parvient au dollar en une seule étape.

## 📊 Fonctionnalités

- ✅ **Cours actuel** : taux de clôture quotidien, chaque jour ouvrable au Brésil
- ✅ **Historique** : depuis le 1er février 1999
- ❌ **Recherche** : aucune recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : USD 🇺🇸
- **Fréquence de mise à jour** : chaque jour ouvrable au Brésil ; le bulletin de clôture paraît vers 13 h 10, heure de Brasília
- **Clé API** : non requise (données ouvertes publiques)

## 💰 Devises prises en charge

LibreFolio propose 152 devises issues du bulletin de la BCB, en plus du dollar américain et du real brésilien. Parmi elles :

- **Principales devises** : EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿, CNY 🇨🇳
- **Amérique latine et Caraïbes** : BRL 🇧🇷 (real brésilien), ARS 🇦🇷, CLP 🇨🇱, COP 🇨🇴, PEN 🇵🇪, MXN 🇲🇽, DOP 🇩🇴 (peso dominicain), VES 🇻🇪 (bolívar vénézuélien)
- **Afrique** : NGN 🇳🇬 (naira nigérian), KES 🇰🇪 (shilling kényan), UGX 🇺🇬 (shilling ougandais), GHS 🇬🇭 (cedi ghanéen), EGP 🇪🇬 (livre égyptienne), MAD 🇲🇦, ZAR 🇿🇦, XOF et XAF (francs CFA)
- **Asie et Moyen-Orient** : VND 🇻🇳 (dong vietnamien), PKR 🇵🇰 (roupie pakistanaise), BDT 🇧🇩, LKR 🇱🇰, AED 🇦🇪, SAR 🇸🇦, INR 🇮🇳, IDR 🇮🇩

Le naira, les shillings, le cedi, le dong, la roupie pakistanaise et le peso dominicain, entre beaucoup d'autres, ne sont pas publiés par la BCE.

## 📝 Notes importantes

- **Format des cotations** : la banque cote la plupart des devises en unités pour un dollar américain (par ex. 1 USD = 1 348,365 NGN le 16 novembre 2026), et quelques-unes, comme l'euro et la livre, en dollars pour une unité (1 EUR = 1,1007 USD). LibreFolio lit chaque cotation correctement et normalise le taux en arrière-plan.
- **Achat et vente** : la banque publie un taux d'achat et un taux de vente ; LibreFolio en stocke la moyenne des deux.
- **Via le dollar** : chaque taux BCB est coté contre le dollar américain, donc chaque route qui utilise la BCB passe par l'USD. Le real brésilien provient du taux USD/BRL publié par la banque elle-même.
- **Le leone de Sierra Leone** : la banque le publie en anciens leones (SLL). LibreFolio le stocke comme le leone actuel, SLE, divisé par 1 000.
- **Note dans les routes** : les routes qui utilisent la BCB affichent ces informations sous forme de note ℹ️.
- **Jours fériés** : aucun taux n'est publié le week-end ni les jours fériés brésiliens.
- **Historique** : les taux commencent le 1er février 1999 ; pour le bolívar vénézuélien (VES), à partir du 4 octobre 2021, après sa redénomination. Une première synchronisation de tout l'historique prend environ trois secondes par devise. Si vous synchronisez pour la première fois de nombreuses devises BCB en même temps (plus d'environ 35), certaines routes peuvent ne pas se terminer à temps : relancez la synchronisation quelques minutes plus tard, et les taux déjà téléchargés sont réutilisés.
- **Source et licence** : les taux proviennent du jeu de données PTAX de la banque, publié sous la [Licence Open Data Commons Open Database (ODbL)](https://dadosabertos.bcb.gov.br/dataset/taxas-de-cambio-todos-os-boletins-diarios). La description du fournisseur, affichée dans le sélecteur de route, indique la source : « Source : Banco Central do Brasil, PTAX, ODbL ». Les parités autres que USD/BRL proviennent de Refinitiv et ne sont pas garanties par la banque.
