# ⚖️ Crédits et mentions légales

## 🏆 Crédits

LibreFolio est un projet né d'une passion, conçu pour donner aux individus la souveraineté sur leurs données financières.

### 👥 Équipe principale

* **Emanuele Alfano** - *Créateur et développeur principal*
    * Concept, architecture, backend (FastAPI), frontend (SvelteKit) et DevOps.
* **Nicoleta Alfano** - *Création graphique et design*
    * Conception du logo, palette de couleurs et identité visuelle.

### 🤖 Développement assisté par IA

Ce projet a été développé avec le soutien d'assistants de codage IA avancés, en utilisant une méthodologie structurée **Planification -> Développement -> Test -> Revue**.

* **Méthodologie** : Chaque fonctionnalité commence par un plan écrit détaillé, suivi d'un développement itératif, de tests rigoureux et d'une revue.
* **Transparence** : Les plans et leur historique sont conservés par le mainteneur dans un dépôt local séparé consacré au journal de développement (`LibreFolio_developer_journal`). Ce dépôt séparé ne fait pas partie du présent dépôt public.

### 🌐 Traductions de la documentation

La documentation multilingue (italien, français, espagnol) a été générée automatiquement à l'aide d'[**Aphra**](https://github.com/DavidLMS/aphra) — un workflow de traduction agentique open-source basé sur un LLM, conçu par David LMS. Le pipeline de traduction intègre le workflow Analyser → Traduire → Critiquer → Affiner d'Aphra avec un système personnalisé de diff structurel pour l'assurance qualité.

---

## 📜 Mentions légales et licence

LibreFolio est un logiciel open-source sous licence **GNU Affero General Public License v3.0 (AGPL-3.0)**.

### 📋 Ce que cela signifie pour vous

* ✅ **Utilisation** : Vous êtes libre d'utiliser ce logiciel à des fins privées ou commerciales.
* ✅ **Modification** : Vous pouvez modifier le code source pour l'adapter à vos besoins.
* ✅ **Distribution** : Vous pouvez partager des copies du logiciel.
* 🔄 **Partage à l'identique** : Si vous modifiez le logiciel et le mettez à la disposition d'autrui (même via un réseau), vous **devez** publier vos modifications sous la même licence AGPL-3.0.

### 📄 Texte intégral de la licence

Le texte intégral de la licence est disponible dans le fichier [LICENSE](https://github.com/Librefolio/LibreFolio/blob/main/LICENSE) du dépôt.

```text
GNU AFFERO GENERAL PUBLIC LICENSE
Version 3, 19 November 2007

Copyright (C) 2007 Free Software Foundation, Inc. <https://fsf.org/>
Everyone is permitted to copy and distribute verbatim copies
of this license document, but changing it is not allowed.
...
(See repository for full text)
```

---

## 🧩 Composants tiers open-source

LibreFolio repose sur les épaules de la communauté open-source. Ses capacités quantitatives, en particulier, sont rendues possibles par :

| Bibliothèque | Licence | Utilisée pour |
|---------|---------|----------|
| [QuantLib](https://www.quantlib.org/) | BSD 3-Clause | Moteur de simulation (analyse des risques) |
| [Riskfolio-Lib](https://github.com/dcajasn/Riskfolio-Lib) | BSD 3-Clause | Optimisation de portefeuille et contribution au risque |
| [TA-Lib](https://github.com/TA-Lib/ta-lib) | BSD | Routines natives d'analyse technique |
| [pandas-ta-classic](https://github.com/xgboosted/pandas-ta-classic) | MIT | Indicateurs techniques |
| [NumPy](https://numpy.org/) · [SciPy](https://scipy.org/) · [pandas](https://pandas.pydata.org/) | BSD 3-Clause | Fondations numériques et de données |

Toutes ces bibliothèques sont sous des licences permissives et pleinement compatibles avec la licence AGPL-3.0 de LibreFolio. Leurs mentions de copyright sont reproduites — comme l'exigent leurs licences pour la redistribution binaire telle que notre image Docker — dans [**THIRD_PARTY_LICENSES.md**](https://github.com/Librefolio/LibreFolio/blob/main/THIRD_PARTY_LICENSES.md), qui contient également la liste complète des attributions et la citation demandée par l'auteur de Riskfolio-Lib.
