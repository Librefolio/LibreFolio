# 🎉 3. Configuration d'accueil et visite rapide {: #welcome-setup }

La première fois que vous vous connectez, LibreFolio ouvre une page **Bienvenue** avant le tableau de bord.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="onboarding" data-name="welcome-setup" alt="La page Bienvenue de la première connexion : le bloc de photo de profil avec l'avatar à initiales et Choisir une image, Langue et Devise par défaut préremplies, la note indiquant que votre préférence de thème reste inchangée, ainsi que les boutons Ignorer définitivement la configuration d'accueil et Continuer" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. 🌍 Vérifiez **Langue** et **Devise par défaut** : elles reprennent les valeurs par défaut de votre administrateur.
2. 🖼️ Ajoutez une **photo de profil** si vous le souhaitez ; sinon, vos initiales sont affichées.
3. ✅ Cliquez sur **Continuer** pour enregistrer, ou sur **Ignorer définitivement la configuration d'accueil** pour conserver les paramètres actuels.

**Se déconnecter** se trouve en haut à droite ; sous la carte, les [mentions légales](../settings/about/index.md#legal-notice) de votre
instance.

---

## 🗺️ La visite rapide {: #quick-tour }

Une courte animation de bienvenue suit, puis la **Visite rapide** démarre d'elle-même : **Commencer la visite** démarre tout de suite,
**✕** l'ignore. Elle montre où se trouvent les choses : le bouton de menu, puis **Tableau de bord**, **Transactions**, **Courtiers**, **FX**, **Actifs**,
**Outils** et **Paramètres**. Elle ne fait qu'indiquer : elle n'ouvre jamais de formulaire et ne crée aucune donnée.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="onboarding" data-name="core-tour-step" alt="La visite rapide sur le tableau de bord à l'étape 5 sur 8, taux de change : un cadre et un curseur sur l'entrée Taux de change de la barre latérale, et le panneau de message avec Précédent et Suivant" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

??? info "Données d'une version antérieure"

    Si votre compte existait avant l'ajout des guides, LibreFolio ne vous les fait pas parcourir :
    la configuration d'accueil est considérée comme **Terminée**, la visite et chaque guide comme **Ignorés**. Vous pouvez néanmoins
    les relancer à tout moment depuis
    **[Paramètres → Préférences → Prise en main et guides](../settings/preferences.md#onboarding-and-guides)**.

??? warning "⚠️ La configuration d'accueil ne se charge pas — que faire"

    Si vos paramètres ou la progression de vos guides ne peuvent pas être chargés, une page **Impossible de charger la prise en main**
    propose **Réessayer** et **Se déconnecter**. Si votre configuration d'accueil est déjà terminée, vous pouvez plutôt voir le
    tableau de bord, avec une bannière **Réessayer** en haut.

---

## 🧭 Guides contextuels {: #contextual-guides }

Plus tard, de courts guides démarrent la première fois que vous arrivez à un endroit où ils sont utiles :

| Zone | Guides contextuels |
|---|---|
| **Transactions** | Vue d'ensemble de la page, formulaire Ajouter une transaction, espace de travail groupé et assistant d'importation |
| **Courtiers** | Page Courtiers, formulaire Ajouter un courtier et détails du courtier |
| **FX** | Page FX, formulaire Ajouter une paire FX et détails de la paire FX |
| **Actifs** | Page Actifs, formulaire Ajouter un actif et détails de l'actif |
| **Outils** | Page Outils : aperçu et actualisation |

- Ils pointent vers de vrais contrôles et ne cliquent jamais, ne téléversent jamais, ne modifient jamais et n'enregistrent jamais à votre place.
- Un cadre pulsant marque la zone dont parle une étape ; un petit curseur marque un bouton que vous pouvez essayer.
  Cliquer dessus effectue son action normale et fait avancer le guide.
- Le panneau de message s'estompe légèrement au bout d'un instant, pour que vous puissiez voir la page derrière ; survolez-le pour
  le faire réapparaître.
- Quittez une page au milieu d'un guide et son guide reprend à la même étape lorsque vous revenez ; fermer un formulaire
  redémarre le guide de ce formulaire.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="onboarding" data-name="contextual-guide" alt="Le guide de la page FX à l'étape 2 sur 4, sur le filtrage des dates, des devises et des vues : un cadre autour des filtres de devises, et le panneau de message avec Précédent et Suivant" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Vous pouvez relancer n'importe quel guide depuis
**[Paramètres → Préférences → Prise en main et guides](../settings/preferences.md#onboarding-and-guides)**.

---

## 🔗 Voir aussi

- 🧭 **[Prise en main et guides](../settings/preferences.md#onboarding-and-guides)** — Relancez la configuration, la visite ou un guide

<nav class="lf-step-nav" markdown>
[← 2. Connexion](sign-in.md){ .lf-step-nav__prev }
[4. Importez votre premier relevé →](first-import.md){ .lf-step-nav__next }
</nav>
