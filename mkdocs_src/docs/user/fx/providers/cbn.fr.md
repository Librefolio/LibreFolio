# <img src="https://www.cbn.gov.ng/favicon.ico" alt="" width="32"> Banque centrale du Nigeria (CBN)

Le fournisseur **Banque centrale du Nigeria (CBN)** récupère les taux de change centraux publiés par la banque centrale du Nigeria, cotés par rapport au naira (NGN), avec un historique remontant à 2001. Il donne le taux officiel en naira du dollar américain, des principales devises et du franc CFA d'Afrique de l'Ouest.

## 📊 Fonctionnalités

- ✅ **Cours actuel** : taux central quotidien, jours ouvrés au Nigeria
- ✅ **Historique** : depuis le 10 décembre 2001
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : NGN 🇳🇬
- **Fréquence de mise à jour** : chaque jour ouvré au Nigeria
- **Clé API** : non requise

## 💰 Devises prises en charge

Une liste fixe de 12 devises, toutes cotées par rapport au NGN :

- **Principales** : USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, DKK 🇩🇰
- **Autres** : CNY 🇨🇳, ZAR 🇿🇦, SAR 🇸🇦, AED 🇦🇪 (à partir de janvier 2026), XOF (franc CFA d'Afrique de l'Ouest), XDR (le droit de tirage spécial du FMI, que la banque appelle SDR : une unité de compte fondée sur un panier composé de USD, EUR, CNY, JPY et GBP)

## 📝 Remarques importantes

- **Format des cotations** : les taux sont exprimés en naira par unité de devise étrangère (par ex. 1 USD = 1 353,4741 NGN le 13 novembre 2026). LibreFolio normalise le taux en interne.
- **Quel taux** : le taux central, entre les taux d'achat et de vente de la banque.
- **Source non documentée** : les taux proviennent des données sous-jacentes à la page web de la banque ; ces données ne sont pas documentées et peuvent changer sans préavis. Si elles changent, la mise à jour échoue avec une erreur claire au lieu d'enregistrer des valeurs erronées. Les routes qui utilisent CBN affichent cet avertissement sous forme de note ⚠️.
- **Données irrégulières** : certains jours, la banque liste une devise deux fois avec deux taux différents. LibreFolio écarte ce jour-là pour cette devise plutôt que de deviner.
- **Source et conditions d'utilisation** : aucune condition d'utilisation n'a été trouvée sur le site de la banque. LibreFolio télécharge les taux uniquement pour votre propre instance. La description du fournisseur indique la source : «Source : Central Bank of Nigeria».
