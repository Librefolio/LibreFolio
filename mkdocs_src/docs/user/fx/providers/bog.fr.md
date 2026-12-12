# <img src="https://www.bog.gov.gh/wp-content/uploads/2020/08/logo-150x150.png" alt="" width="32"> Bank of Ghana (BOG)

Le fournisseur **Bank of Ghana (BOG)** récupère les taux de change interbancaires quotidiens publiés par la banque centrale du Ghana, cotés par rapport au cedi (GHS). Outre les principales devises, il fournit les devises des voisins ouest-africains du Ghana : le naira, le franc CFA ouest-africain, le dalasi et le leone.

## 📊 Capacités

- ✅ **Cours actuel** : taux médian quotidien, jours ouvrés au Ghana
- ✅ **Historique** : depuis janvier 2020
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : GHS 🇬🇭
- **Fréquence de mise à jour** : chaque jour ouvré au Ghana
- **Clé API** : non requise

## 💰 Devises prises en charge

Une liste fixe de 17 devises, toutes par rapport au GHS :

- **Principales** : USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Nordiques** : SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰
- **Autres** : CNY 🇨🇳, ZAR 🇿🇦
- **Afrique de l'Ouest** : NGN 🇳🇬, XOF (franc CFA ouest-africain), GMD 🇬🇲, SLE 🇸🇱

## 📝 Notes importantes

- **Format des cotations** : la plupart des taux sont exprimés en cedis pour une unité de devise étrangère (par ex. 1 USD = 11,77 GHS le 19 novembre 2026) ; le naira, le franc CFA, le dalasi et le leone sont cotés dans l'autre sens, en unités pour un cedi (1 GHS = 117,50 NGN). LibreFolio normalise le taux en arrière-plan.
- **Taux retenu** : le taux médian, entre les taux d'achat et de vente de la banque.
- **Historique depuis 2020** : le tableau de la banque remonte à 1996, mais ses premières années contiennent d'anciens cedis (avant la redénomination de 2007) et de nombreux jours où la valeur indiquée est celle d'une autre devise. LibreFolio commence en janvier 2020. Un seul jour erroné peut encore apparaître (CNY le 28 février 2025).
- **Le leone** : jusqu'au 10 septembre 2026, la banque cote d'anciens leones ; LibreFolio les convertit en nouveaux leones (SLE, 1 SLE = 1 000 anciens leones).
- **Le yen** a quatre décimales (0,0736 GHS) ; son taux évolue donc par paliers d'environ 0,14 %.
- **Non pris en charge** : l'ouguiya mauritanien, dont le taux dans le tableau de la banque est une parité fixe plutôt qu'un taux de marché, et l'unité de compte de la CEDEAO.
- **Source non documentée** : les taux proviennent des données qui se trouvent derrière la page web de la banque ; cette source n'est pas documentée et peut changer sans préavis. Si elle change, la mise à jour échoue avec une erreur explicite au lieu d'enregistrer des valeurs erronées. Les routes qui utilisent BOG l'affichent sous forme de note ⚠️.
- **Source et conditions** : la banque fournit ces informations à titre indicatif général. LibreFolio télécharge les taux uniquement pour votre propre instance. La description du fournisseur indique la source : « Source : Bank of Ghana ».
