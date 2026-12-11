# <img src="https://www.rbi.org.in/favicon.ico" alt="" width="32"> Reserve Bank of India (RBI)

Le fournisseur **Reserve Bank of India (RBI)** récupère le taux de référence de la roupie indienne (INR) à partir des archives de la RBI. Depuis juillet 2018, le taux de référence est calculé par la FBIL (Financial Benchmarks India), et c'est le taux utilisé par les comptes et les déclarations fiscales indiens.

## 📊 Capacités

- ✅ **Prix actuel** : taux de référence quotidien, jours ouvrés à Mumbai
- ✅ **Historique** : depuis le 25 août 1998, avec une lacune de juillet 2018 à avril 2022
- ❌ **Recherche** : pas de recherche d'actifs (taux de change uniquement)

## 🔧 Spécifications

- **Devise de base** : INR 🇮🇳
- **Fréquence de mise à jour** : chaque jour ouvré à Mumbai
- **Clé API** : non requise

## 💰 Devises prises en charge

7 devises, toutes cotées contre l'INR :

- USD 🇺🇸, GBP 🇬🇧, EUR 🇪🇺 (depuis janvier 1999), JPY 🇯🇵
- AED 🇦🇪 et IDR 🇮🇩 (depuis janvier 2026), RUB 🇷🇺 (depuis septembre 2026)

## 📝 Remarques importantes

- **Format des cotations** : roupies pour une unité de la devise étrangère (par ex. 1 USD = 93.3461 INR le 19 novembre 2026) ; le yen est coté pour 100 yens et la roupie indonésienne pour 10 000 roupies indonésiennes. LibreFolio normalise le taux en arrière-plan.
- **La lacune** : les archives de la RBI ne contiennent aucun taux du 25 juillet 2018 au 11 avril 2022, ni du 10 au 23 juillet 2018. La RBI n'a pas de taux pour ces jours : un autre fournisseur pour la même paire FX peut les couvrir.
- **Formulaire de la page web** : les taux sont lus à partir d'un formulaire sur le site web de la RBI, formulaire susceptible de changer sans préavis. S'il change, la mise à jour échoue avec une erreur explicite au lieu d'enregistrer des valeurs erronées. Les routes qui utilisent la RBI affichent une note ⚠️ à ce sujet.
- **Conditions d'utilisation** : la FBIL n'autorise pas l'usage commercial de ses données sans autorisation écrite. Le fournisseur est destiné à votre propre instance : LibreFolio ne télécharge les taux que pour vous. La description du fournisseur indique la source : « Source : Reserve Bank of India (taux de référence FBIL) ».
- **Rouble russe** : le taux RUB est celui publié par la RBI, et non celui de la Banque centrale de Russie.
- **L'historique complet met environ une minute** à se télécharger la première fois (une requête par an).
